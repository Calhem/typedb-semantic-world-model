"""INFRA-1 (LABS-1.076 items 15-29): execution-specific test-database ownership and teardown isolation.

- the ownership rule needs namespace, ledger and no protection together; a prefix match alone is never enough;
- two overlapping test executions (child pytest sessions against the live server) keep their own databases, whichever
  finishes, is killed or is cleaned up first;
- interrupted runs leave a stale ledger; their databases are deleted only on explicit request, never by another run;
- databases of uncertain ownership are reported, never deleted;
- cleanup failures are recorded and do not stop the rest of the cleanup;
- run locks: test sessions share the server; an exclusive run (benchmarks, gates) refuses to start beside them, and they
  refuse to start beside it; a killed holder releases its lock.

Every database here is disposable and in a test namespace (or, for the uncertain-ownership case, created by this test
with an old-style name and deleted by it). The children use a temporary state directory, so this test does not touch
the state of the session running it."""

import json
import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

import wm_runs
from worldmodel import connect

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def state(tmp_path, monkeypatch):
    d = tmp_path / "state"
    monkeypatch.setenv("WM_TEST_STATE_DIR", str(d))
    return d


# ---- the ownership rule (no database) ----------------------------------------------------------------------------------
def test_deletable_needs_namespace_ledger_and_no_protection():
    rid = "0123456789ab"
    own = f"wm-test-r{rid}-abc"
    assert wm_runs.deletable(own, rid, [own])
    assert not wm_runs.deletable(own, rid, [])                                   # not created by the run
    other = "wm-test-rfedcba987654-abc"
    assert not wm_runs.deletable(other, rid, [other])                            # a tampered ledger: foreign namespace
    for name in ("wm-test-0123456789", "wm-test-export-1", "wm-probe-stage-e", "wm-reference-lab",
                 "wm-eval-x-1", "wm-copy-pre-e-mp-u-migrated"):
        assert not wm_runs.deletable(name, rid, [name])                          # old-style, prefix-only, protected


def test_run_namespaces_are_unique_and_recorded(state):
    a, b = wm_runs.Run(), wm_runs.Run()
    try:
        assert a.namespace != b.namespace and a.name().startswith(a.namespace)
        a.record_created(a.name())
        assert json.loads(a.ledger.read_text())["databases"] == a.record["databases"]
        assert wm_runs.run_alive(a.id) and wm_runs.run_alive(b.id)
    finally:
        for r in (a, b):
            r.close({"failed": {}, "recorded_not_deletable": []})
    assert not wm_runs.run_alive(a.id)


class _FakeDb:
    def __init__(self, dbs, name):
        self.dbs, self.name = dbs, name

    def delete(self):
        if self.name in self.dbs.fail:
            raise RuntimeError("[DBD2] Cannot delete database since it is in use")
        self.dbs.names.discard(self.name)


class _FakeDatabases:
    def __init__(self, names, fail=(), down=False):
        self.names, self.fail, self.down = set(names), set(fail), down

    def all(self):
        if self.down:
            raise ConnectionError("unreachable")
        return [_FakeDb(self, n) for n in sorted(self.names)]

    def get(self, name):
        return _FakeDb(self, name)

    def create(self, name):
        self.names.add(name)


class _FakeDriver:
    def __init__(self, dbs):
        self.databases = dbs


def test_teardown_deletes_only_its_own_and_records_failures(state):
    run = wm_runs.Run()
    mine, busy, eval_db = run.name(), run.name(), "wm-eval-x-12345678"
    foreign, old = "wm-test-rfedcba987654-x", "wm-test-0123456789"
    dbs = _FakeDatabases([mine, busy, eval_db, foreign, old, "wm-probe-stage-e"], fail=[busy])
    drv = wm_runs.RecordingDriver(_FakeDriver(dbs), run)
    for n in (mine, busy, eval_db):
        drv.databases.create(n)
    report = run.teardown(_FakeDriver(dbs))
    assert report["deleted"] == [mine]
    assert list(report["failed"]) == [busy]                                       # recorded; the rest continued
    assert report["recorded_not_deletable"] == [eval_db]                          # created, but outside the namespace
    assert report["foreign"] == sorted([foreign, old])
    assert {foreign, old, eval_db, busy, "wm-probe-stage-e"} <= dbs.names
    run.close(report)
    assert run.ledger.exists()                                                    # kept for the cleanup command
    assert json.loads(run.ledger.read_text())["cleanup_failed"].keys() == {busy}


def test_teardown_with_the_server_unreachable_keeps_the_ledger(state):
    run = wm_runs.Run()
    run.record_created(run.name())
    report = run.teardown(_FakeDriver(_FakeDatabases([], down=True)))
    assert "<list>" in report["failed"]
    run.close(report)
    assert run.ledger.exists()


# ---- locks -------------------------------------------------------------------------------------------------------------
def test_shared_locks_coexist_and_exclude_an_exclusive_run(state):
    a, b = wm_runs.ServerLock("shared").acquire(), wm_runs.ServerLock("shared").acquire()
    with pytest.raises(wm_runs.LockRefused, match="running test sessions"):
        wm_runs.ServerLock("exclusive", label="bench").acquire()
    a.release(), b.release()
    x = wm_runs.ServerLock("exclusive", label="bench").acquire()
    with pytest.raises(wm_runs.LockRefused, match="exclusive run \\(bench"):
        wm_runs.ServerLock("shared").acquire()
    with pytest.raises(wm_runs.LockRefused):
        wm_runs.ServerLock("exclusive").acquire()
    x.release()


def test_a_killed_exclusive_holder_releases_the_lock(state):
    code = ("import sys, time; sys.path.insert(0, 'tests'); import wm_runs; "
            "wm_runs.ServerLock('exclusive', label='victim').acquire(); print('held', flush=True); time.sleep(60)")
    p = subprocess.Popen([sys.executable, "-c", code], cwd=ROOT, stdout=subprocess.PIPE, text=True,
                         env={**os.environ, "WM_TEST_STATE_DIR": str(state)})
    assert p.stdout.readline().strip() == "held"
    with pytest.raises(wm_runs.LockRefused):
        wm_runs.ServerLock("shared").acquire()
    p.send_signal(signal.SIGKILL)
    p.wait()
    wm_runs.ServerLock("shared").acquire().release()          # released by the system; a stale holder file is harmless


# ---- overlapping executions against the live server --------------------------------------------------------------------
class Child:
    def __init__(self, state, tmp, tag, extra_env=None):
        self.out, self.release = tmp / f"{tag}.json", tmp / f"{tag}.release"
        env = {**os.environ, "WM_TEST_STATE_DIR": str(state), "INFRA1_OUT": str(self.out),
               "INFRA1_RELEASE": str(self.release), **(extra_env or {})}
        env.pop("PYTEST_ADDOPTS", None)
        self.p = subprocess.Popen([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-s",
                                   "tests/infra1_child_session.py"], cwd=ROOT, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def ready(self, timeout=120):
        deadline = time.time() + timeout
        while not self.out.exists():
            assert self.p.poll() is None, self.p.stdout.read()
            assert time.time() < deadline, "the child did not start"
            time.sleep(0.1)
        time.sleep(0.05)
        self.info = json.loads(self.out.read_text())
        return self.info

    def finish(self, timeout=120):
        self.release.touch()
        out, _ = self.p.communicate(timeout=timeout)
        return self.p.returncode, out

    def kill(self):
        self.p.send_signal(signal.SIGKILL)
        self.p.communicate(timeout=30)


def existing():
    return {db.name for db in connect().databases.all()}


def survey(state):
    out = subprocess.run([sys.executable, "-I", "scripts/wm_test_runs.py", "list"], cwd=ROOT, capture_output=True,
                         text=True, env={**os.environ, "WM_TEST_STATE_DIR": str(state)}, check=True).stdout
    return json.loads(out)


def clean(state, run, yes=False):
    p = subprocess.run([sys.executable, "-I", "scripts/wm_test_runs.py", "clean", run] + (["--yes"] if yes else []),
                       cwd=ROOT, capture_output=True, text=True, env={**os.environ, "WM_TEST_STATE_DIR": str(state)})
    return p.returncode, json.loads(p.stdout)


def test_two_overlapping_executions_keep_their_own_databases(driver, state, tmp_path):
    a, b = Child(state, tmp_path, "a"), Child(state, tmp_path, "b")
    ia, ib = a.ready(), b.ready()
    assert ia["run"] != ib["run"] and set(ia["databases"] + ib["databases"]) <= existing()
    rc, out = a.finish()                                            # A's teardown runs while B is active
    assert rc == 0, out
    now = existing()
    assert set(ib["databases"]) <= now and not set(ia["databases"]) & now
    rc, out = b.finish()
    assert rc == 0, out                                             # B's own check: its databases survived A
    assert not set(ib["databases"]) & existing()
    assert not list(state.glob("run-*.json"))                       # both cleaned up completely


def test_a_killed_execution_affects_neither_the_other_nor_is_cleaned_by_it(driver, state, tmp_path):
    a, b = Child(state, tmp_path, "a"), Child(state, tmp_path, "b")
    ia, ib = a.ready(), b.ready()
    a.kill()                                                        # interrupted: no teardown
    assert set(ib["databases"]) <= existing()
    rc, out = b.finish()
    assert rc == 0, out
    assert set(ia["databases"]) <= existing()                       # B never deletes A's databases
    s = survey(state)
    (stale,) = [r for r in s["runs"] if r["run"] == ia["run"]]
    assert not stale["live"] and set(stale["deletable"]) == set(ia["databases"])
    rc, dry = clean(state, ia["run"])                               # a dry run deletes nothing
    assert rc == 0 and set(dry["would_delete"]) == set(ia["databases"]) and set(ia["databases"]) <= existing()
    rc, done = clean(state, ia["run"], yes=True)
    assert rc == 0 and set(done["deleted"]) == set(ia["databases"]) and done["ledger_removed"]
    assert not set(ia["databases"]) & existing()


def test_cleaning_up_a_stale_run_while_another_runs_does_not_affect_it(driver, state, tmp_path):
    a = Child(state, tmp_path, "a")
    ia = a.ready()
    a.kill()
    b = Child(state, tmp_path, "b")
    ib = b.ready()
    rc, refused = clean(state, ib["run"], yes=True)                 # a live run is never cleaned
    assert rc == 1 and "still running" in refused["refused"]
    rc, done = clean(state, ia["run"], yes=True)
    assert rc == 0 and set(done["deleted"]) == set(ia["databases"])
    assert set(ib["databases"]) <= existing()
    rc, out = b.finish()
    assert rc == 0, out


def test_databases_of_uncertain_ownership_are_never_deleted(driver, state, tmp_path):
    raw = connect()                                                 # not this session's recording driver
    old = f"wm-test-{uuid.uuid4().hex[:10]}"                        # an old-style name no ledger records
    raw.databases.create(old)
    try:
        a = Child(state, tmp_path, "a")
        a.ready()
        rc, out = a.finish()
        assert rc == 0, out
        assert old in existing()
        assert old in survey(state)["uncertain_ownership"]
        assert "belong to other or earlier runs" in out
    finally:
        raw.databases.get(old).delete()


def test_a_test_session_refuses_to_start_beside_an_exclusive_run(state, tmp_path):
    x = wm_runs.ServerLock("exclusive", label="bench").acquire()
    try:
        c = Child(state, tmp_path, "c")
        rc, out = c.finish()
        assert rc == 3 and "locked by an exclusive run (bench" in out
        inside = Child(state, tmp_path, "d", {wm_runs.TOKEN_ENV: x.token})       # started inside the exclusive run
        inside.ready()
        rc, out = inside.finish()
        assert rc == 0, out
    finally:
        x.release()
