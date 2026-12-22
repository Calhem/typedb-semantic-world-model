"""A campaign that did not finish can never be reported as complete (no Docker or database needed)."""
import json

import campaign as C
import pytest

WORLDS = ["a", "b"]
PLAN = [{"id": "1", "kind": "compare", "reader": "judgement", "worlds": WORLDS},
        {"id": "2", "kind": "compare", "reader": "judgement", "worlds": WORLDS}]


def result(worlds=WORLDS, different=0, calls=4):
    return {"summary": {"calls": calls, "different": different}, "fixtures": worlds, "calls": [{}] * calls}


@pytest.fixture
def runner(tmp_path, monkeypatch):
    monkeypatch.setenv("CONTAINER", "wm-b2-test")
    monkeypatch.setenv("WM_TYPEDB_ADDRESS", "127.0.0.1:1")
    monkeypatch.setattr(C, "RESULTS", tmp_path)
    monkeypatch.setattr(C, "on_mains", lambda: True)
    monkeypatch.setattr(C, "code_digest", lambda root=None: "same")
    return C.Runner("t")


def saved(r):
    return json.loads(r.record_file.read_text())


def test_complete_only_when_every_step_passed(runner, capsys):
    runner.step = lambda s: {"questions": 4}
    assert runner.run(PLAN) == 0
    assert saved(runner)["status"] == "complete"
    assert "COMPLETE - 2 of 2" in capsys.readouterr().out


@pytest.mark.parametrize("why", [C.WATCHDOG[70], C.WATCHDOG[71], C.WATCHDOG[72], "exit status 1"])
def test_a_stopped_step_ends_the_campaign_as_incomplete(runner, capsys, why):
    seen = []

    def step(s):
        seen.append(s["id"])
        raise C.Failed(why)
    runner.step = step
    assert runner.run(PLAN) == 1
    assert seen == ["1"]                    # no later step, no retry
    assert saved(runner)["status"] == "incomplete" and why in saved(runner)["failure"]
    assert "INCOMPLETE" in capsys.readouterr().out.splitlines()[-1]


def test_an_interrupted_campaign_is_incomplete(runner):
    def step(s):
        raise KeyboardInterrupt
    runner.step = step
    with pytest.raises(KeyboardInterrupt):
        runner.run(PLAN)
    assert C.verdict(saved(runner)) == 1


def test_a_killed_campaign_still_reads_as_incomplete(runner):
    states = []
    runner.step = lambda s: states.append(C.verdict(saved(runner))) or {}
    runner.run(PLAN)
    assert states == [1, 1]                 # what a reader of the record sees while it runs, or after a kill


def test_a_complete_record_that_misses_a_step_is_refused():
    assert C.verdict({"campaign": "t", "status": "complete", "planned": ["1", "2"], "passed": {"1": {}}, "failure": None}) == 1


def test_a_step_on_battery_is_repeated_not_counted(runner, monkeypatch):
    class Lost(C.Power):
        n = 0

        def __enter__(self):
            super().__enter__()
            Lost.n += 1
            if Lost.n == 1:
                self.lost = "battery power"
            return self
    monkeypatch.setattr(C, "Power", Lost)
    runner.step = lambda s: {}
    assert runner.run(PLAN) == 0
    assert Lost.n == 3 and len(saved(runner)["invalid"]) == 1


def test_a_watchdog_stop_is_not_excused_by_lost_power(runner, monkeypatch):
    class Lost(C.Power):
        def __enter__(self):
            super().__enter__()
            self.lost = "battery power"
            return self
    monkeypatch.setattr(C, "Power", Lost)

    def step(s):
        raise C.Failed(C.WATCHDOG[70])
    runner.step = step
    assert runner.run(PLAN) == 1


def test_changed_code_cannot_continue_an_earlier_campaign(runner, monkeypatch):
    runner.step = lambda s: {}
    runner.run(PLAN)
    monkeypatch.setattr(C, "code_digest", lambda root=None: "other")
    with pytest.raises(SystemExit, match="INCOMPLETE"):
        runner.run(PLAN)


def test_result_files_must_cover_the_plan():
    assert C.check_compare({"f": result()}, WORLDS, 4)["questions"] == 4
    for bad in (result(["a"]), result(different=1), result(calls=0)):
        with pytest.raises(C.Failed):
            C.check_compare({"f": bad}, WORLDS, 0)
    with pytest.raises(C.Failed, match="expected"):
        C.check_compare({"f": result(calls=3)}, WORLDS, 4)


def test_a_stopped_or_wrong_memory_level_fails():
    level = {"path": "canonical", "clients": 1, "stopped": None, "wrong": 0, "failed": [], "completed": 4, "planned": 4,
             "peak_current_mb": 9}
    rec = lambda **k: {"finished": "x", "levels": [{**level, **k}]}      # noqa: E731
    assert C.check_memcompare(rec(), ["canonical"], [1])["levels"] == 1
    for bad in ({"stopped": "soft"}, {"wrong": 1}, {"failed": ["x"]}, {"completed": 3}):
        with pytest.raises(C.Failed):
            C.check_memcompare(rec(**bad), ["canonical"], [1])
    with pytest.raises(C.Failed):
        C.check_memcompare(rec(), ["canonical"], [1, 2])


def test_wrong_answers_after_a_kill_fail():
    r = {"finished": "x", "calls_planned": 4, "mode": "kill", "kills": 2, "interrupted": 2, "checked_after": 5,
         "wrong_before": 0, "wrong_after": 0}
    assert C.check_stress(r, {"n": 2})
    for bad in ({"wrong_after": 1}, {"kills": 1}, {"checked_after": 0}, {"finished": None}):
        with pytest.raises(C.Failed):
            C.check_stress({**r, **bad}, {"n": 2})
