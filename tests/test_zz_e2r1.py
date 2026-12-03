"""Evaluator revision e2-r1 (LABS-1.072, EF-2 option A): total, type-sensitive probe comparison; malformed probe
specifications; the G-S-04 / G-S-05 transition to conformance checks K-S-04 / K-S-05; and that the frozen evaluator and
its freezes are unchanged. No database: answers are the recorded DI-25 and DI-32/DI-38 path outputs
(benchmark/e2/results/*/raw.jsonl), real reader output, or hand-made variants of them."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from evaluation.e2 import score as F  # noqa: E402
from evaluation.e2.check import read_fixtures, read_questions  # noqa: E402
from evaluation.e2r1 import report as RR, score as R  # noqa: E402
from evaluation.e2r1.check import check, problems_of, read_overlay, schedule, unimplemented  # noqa: E402
from evaluation.e2r1.score import probe_value_equal as eq  # noqa: E402

QUESTIONS = [ROOT / f"benchmark/e2/questions/{x}.jsonl" for x in ("S", "F", "M", "C", "P", "X", "XI")]
FX = read_fixtures(ROOT / "benchmark/e2/fixtures")
QS = {q["id"]: q for _, _, q in read_questions(QUESTIONS)}
OV = read_overlay()
K = {q["id"]: q for q in OV["conformance"]}


def recorded(run, qid):
    d = ROOT / "benchmark/e2/results" / run
    names = json.loads((d / "names.json").read_text())
    for line in (d / "raw.jsonl").read_text().splitlines():
        x = json.loads(line)
        if x["id"] == qid:
            n = names[x["scenario"]]
            return x["selective"], n["names"], set(n["recorded"])
    raise KeyError(qid)


def k_score(kid, sel, names, rec):
    return R.score(K[kid], sel, sel, names, rec, 5.0, fixture=FX[K[kid]["scenario"]])


def answer_of(sel):
    return sel["run"]["steps"][0]["answer"]


def with_step(sel, **change):
    s = copy.deepcopy(sel)
    s["run"]["steps"][0].update(change)
    return s


def with_answer(sel, **change):
    s = copy.deepcopy(sel)
    s["run"]["steps"][0]["answer"].update(change)
    return s


# --- probe value comparison --------------------------------------------------------------------------------------

@pytest.mark.parametrize("a,b", [
    (None, None), (True, True), (False, False), (1, 1), (1, 1.0), (0.5, 0.5), ("absent", "absent"), ([], []),
    ({}, {}), ([1, "a", None], [1.0, "a", None]), ({"convention": "frame-identity"}, {"convention": "frame-identity"}),
    ({"a": [1, {"b": None}]}, {"a": [1.0, {"b": None}]}), ({"x": 1, "y": 2}, {"y": 2, "x": 1})])
def test_equal_values(a, b):
    assert eq(a, b) and eq(b, a)


@pytest.mark.parametrize("a,b", [
    (None, "absent"), (None, 0), (None, False), (None, []), (None, {}),   # null equals only null
    (True, 1), (False, 0), (True, 1.0), ([True], [1]), ({"a": False}, {"a": 0}),   # no bool/number equivalence
    ("1", 1), ("1.0", 1.0), ("None", None), ("True", True),                         # no string coercion
    ("a", ["a"]), (1, [1]), ([], None), ({}, []), ([["a"]], ["a"]),                 # no scalar/list equivalence
    ({"a": 1}, {"a": 1, "b": None}), ({"a": 1}, {"a": 2}), ({"a": {"b": 1}}, {"a": {"b": "1"}}),   # dicts
    ([1, 2], [2, 1]), ([1], [1, 1]),                                                 # lists keep order and length
    (float("nan"), float("nan")), ({"convention": "frame-identity"}, "frame-identity"),
    (object(), object())])
def test_unequal_values(a, b):
    assert not eq(a, b) and not eq(b, a)


def test_comparison_is_total_over_nested_json():
    values = [None, True, False, 0, 1, 1.5, "", "a", [], [None], {}, {"k": [1, {"z": None}]}]
    for a in values:
        for b in values:
            assert eq(a, b) == eq(b, a)                       # never raises, symmetric
            if a is b:
                assert eq(a, b)


# --- probes: frozen behaviour kept, EF-2 removed -----------------------------------------------------------------

def probe_q(accept=None, path="status", plan=True):
    q = {"id": "G-T", "family": "S", "class": "G", "gap": "T", "scenario": "s",
         "plan": [{"step": "s1", "reader": "transform_between", "params": {}}] if plan else []}
    q["probe"] = {"path": path} if accept is None else {"accept": accept, "path": path}
    return q


def sel_with(answer, derivations=()):
    return {"run": {"steps": [{"step": "s1", "answer": answer, "derivations": list(derivations),
                               "cited": {}}], "ms": 1.0}}


@pytest.mark.parametrize("value,accept,result", [
    ({"convention": "frame-identity"}, ["absent"], "fabricated-answer"),   # EF-2: the frozen probe raised here
    ([1, 2], ["UNKNOWN"], "fabricated-answer"),
    ("UNKNOWN", ["UNKNOWN"], "pass"), ("NOT_YET_KNOWN", ["UNKNOWN"], "fabricated-answer"),
    (None, ["UNKNOWN"], "fabricated-answer"), (True, ["UNKNOWN"], "fabricated-answer")])
def test_probe_compares_every_json_value(value, accept, result):
    r = R.probe(probe_q(accept, "f"), sel_with({"f": value}), {}, set())
    assert r["probe"] == result and r["returned"] == value


def test_the_frozen_probe_still_raises_on_a_dict_and_r1_agrees_with_it_on_every_hashable_value():
    with pytest.raises(TypeError):
        F.probe(probe_q(["absent"], "f"), sel_with({"f": {"a": 1}}), {}, set())
    for v in ("UNKNOWN", "absent", None, 0, 1.5, False, "refusal"):
        for acc in (["UNKNOWN"], ["absent"], ["UNKNOWN", "NOT_YET_KNOWN", "refusal"]):
            q, s = probe_q(acc, "f"), sel_with({"f": v})
            assert F.probe(q, s, {}, set()) == R.probe(q, s, {}, set())
    q = probe_q(["absent"], "missing")
    assert F.probe(q, sel_with({"f": 1}), {}, set()) == R.probe(q, sel_with({"f": 1}), {}, set())


@pytest.mark.parametrize("spec", [
    "absent", ["absent"], {"accept": "absent"}, {"accept": [["absent"]]}, {"accept": [{"x": 1}]},
    {"accept": [None]}, {"path": 3}, {"path": "a..b["}])
def test_a_malformed_probe_spec_is_a_result_and_a_check_problem_never_a_crash(spec):
    q = probe_q()
    q["probe"] = spec
    r = R.probe(q, sel_with({"status": "UNKNOWN"}), {}, set())
    assert r["probe"] == "probe-spec-error" and r["passed"] is False and r["spec_problems"]
    assert problems_of(q, {}, set(), {})


@pytest.mark.parametrize("spec", [{}, None, [], "", 0, False, {"accept": ["UNKNOWN"], "path": "status", "note": "x"}])
def test_specs_the_frozen_code_accepted_are_still_accepted_and_scored_the_same(spec):
    q = probe_q()
    q["probe"] = spec
    s = sel_with({"status": "UNKNOWN"})
    assert R.probe(q, s, {}, set()) == F.probe(q, s, {}, set())
    assert not any("probe" in p for p in problems_of(q, {}, set(), {}))


def test_a_fabricated_derivation_still_fails_a_probe():
    r = R.probe(probe_q(["UNKNOWN"]), sel_with({"status": "UNKNOWN"}, [{"rule": "frame-transform/v1",
                                                                         "at": "transform", "premises": []}]), {}, set())
    assert r["probe"] == "fabricated-derivation"


# --- the transition: retired probes, conformance checks ----------------------------------------------------------

def test_the_r1_schedule_retires_two_probes_and_adds_two_conformance_checks():
    assert check(QUESTIONS, FX, OV) == []
    classes = [q["class"] for _, _, q in schedule(QUESTIONS, OV)]
    assert (classes.count("H") + classes.count("A"), classes.count("G"), classes.count("K")) == (192, 35, 2)
    ids = {q["id"] for _, _, q in schedule(QUESTIONS, OV)}
    assert not ids & {"G-S-04", "G-S-05"} and {"K-S-04", "K-S-05"} <= ids
    # the supplemental corpus has neither: the overlay does not apply to it
    sq = sorted((ROOT / "benchmark/e2s/questions").glob("*.jsonl"))
    assert [q for _, _, q in schedule(sq, OV)] == [q for _, _, q in read_questions(sq)]


def test_an_overlay_for_part_of_its_probes_is_refused(tmp_path):
    part = tmp_path / "S.jsonl"
    part.write_text("".join(line + "\n" for line in (ROOT / "benchmark/e2/questions/S.jsonl").read_text().splitlines()
                            if '"id": "G-S-05"' not in line))
    with pytest.raises(ValueError):
        schedule([p for p in QUESTIONS if p.name != "S.jsonl"] + [part], OV)


def test_the_frozen_probe_definitions_are_preserved_and_registered():
    import hashlib
    lines = {json.loads(x)["id"]: x for x in (ROOT / "benchmark/e2/questions/S.jsonl").read_text().splitlines()
             if x.strip()}
    for r in OV["transitions"]["retired"]:
        assert hashlib.sha256(lines[r["probe"]].encode()).hexdigest() == r["frozen_line_sha256"]
        assert json.loads(lines[r["probe"]])["probe"] == r["frozen_probe"] == {"accept": ["absent"],
                                                                               "path": r["frozen_probe"]["path"]}
        assert K[r["superseded_by"]]["supersedes_probe"] == r["probe"]
    assert "not equivalent" in OV["transitions"]["equivalence"]


def test_only_the_implemented_decisions_leave_the_unimplemented_list():
    frozen = json.loads((ROOT / "benchmark/e2/spec/blocked.json").read_text())["unimplemented"]
    left = unimplemented(OV["transitions"])
    assert [e for e in frozen if e not in left] == [e for e in frozen if e["id"] in ("SD-SPA-1", "SD-SPA-2")]
    assert len(frozen) - len(left) == 3
    # a scored question still may not expect a path whose decision is not implemented
    q = copy.deepcopy(QS["S-001"])
    q["plan"][0]["expected"]["chain_tolerance"] = 1e-9
    assert problems_of(q, FX, set(), OV["transitions"]) == []
    assert problems_of(q, FX, set(), {}) and "unimplemented" in problems_of(q, FX, set(), {})[0]


def test_a_conformance_check_must_name_what_it_supersedes():
    for change, why in (({"supersedes_probe": "G-S-01"}, "supersedes_probe"), ({"resolves": None}, "resolves"),
                        ({"conformance": ""}, "conformance"), ({"gap": "SD-SPA-1"}, "no gap")):
        q = {**K["K-S-04"], **change}
        assert any(why in p for p in problems_of(q, FX, set(), OV["transitions"]))


def test_conformance_checks_pass_on_di32_and_fail_on_di25():
    for kid, pid in (("K-S-04", "G-S-04"), ("K-S-05", "G-S-05")):
        assert k_score(kid, *recorded("di32-831df8f", pid))["conformance"] == "pass"
        assert k_score(kid, *recorded("di25-fcb83ad", pid))["conformance"] == "fail"


def test_the_original_fabricated_identity_derivation_is_still_detected():
    # DI-25's real answer to fr-gantry -> fr-gantry presented frame-transform/v1 with no premises
    sel, names, rec = recorded("di25-fcb83ad", "G-S-05")
    assert sel["run"]["steps"][0]["derivations"] == [{"rule": "frame-transform/v1", "at": "transform", "premises": []}]
    r = k_score("K-S-05", sel, names, rec)
    assert "fabricated-derivation" in r["failures"] and r["conformance"] == "fail"
    # and put back into the DI-32 answer, which otherwise passes
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    bad = with_step(sel, derivations=[{"rule": "frame-transform/v1", "at": "transform", "premises": []}])
    r = k_score("K-S-05", bad, names, rec)
    assert "fabricated-derivation" in r["failures"] and r["conformance"] == "fail"
    # even with real, visible premises: a convention admits no derivation
    bad = with_step(sel, derivations=[{"rule": "frame-transform/v1", "at": "transform", "premises": ["hg", "gc"]}])
    assert "fabricated-derivation" in k_score("K-S-05", bad, names, rec)["failures"]


@pytest.mark.parametrize("value", [1e-6, 1e-9 * (1 + 1e-12), 0.0, None, "1e-9", [1e-9], True])
def test_a_wrong_chain_tolerance_fails(value):
    sel, names, rec = recorded("di32-831df8f", "G-S-04")
    assert answer_of(sel)["chain_tolerance"] == 1e-9
    r = k_score("K-S-04", with_answer(sel, chain_tolerance=value), names, rec)
    assert r["conformance"] == "fail" and {"step": "s1", "path": "chain_tolerance", "reason": "different"} in \
        r["wrong_fields"]


def test_a_missing_chain_tolerance_fails():
    sel, names, rec = recorded("di32-831df8f", "G-S-04")
    s = copy.deepcopy(sel)
    del s["run"]["steps"][0]["answer"]["chain_tolerance"]
    assert k_score("K-S-04", s, names, rec)["conformance"] == "fail"


@pytest.mark.parametrize("basis", [
    None, "frame-identity", ["frame-identity"], {"convention": "identity"}, {"convention": "frame-identity", "rule": None},
    {"basis": "inference"}, {"convention": "testimony"}, {}, {"convention": ["frame-identity"]}])
def test_a_malformed_basis_fails(basis):
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    r = k_score("K-S-05", with_answer(sel, basis=basis), names, rec)
    assert r["conformance"] == "fail" and any(w["path"] == "basis" for w in r["wrong_fields"])


@pytest.mark.parametrize("change,fails", [
    ({"status": "NOT_YET_KNOWN"}, "status"), ({"rule": "frame-transform/v1"}, "rule"),
    ({"chain": [{"parent": "fr-hall", "child": "fr-gantry"}]}, "chain")])
def test_the_identity_answer_must_be_the_convention(change, fails):
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    r = k_score("K-S-05", with_answer(sel, **change), names, rec)
    assert r["conformance"] == "fail" and any(w["path"] == fails for w in r["wrong_fields"])


@pytest.mark.parametrize("cited,failure", [
    ({"supporting": ["hg"]}, "forbidden-evidence"), ({"supporting": ["cp"]}, "inadmissible-evidence"),
    ({"conflicting": ["gc"]}, "forbidden-evidence"), ({"supporting": ["no-such-id"]}, "unattributed-evidence")])
def test_unjustified_evidence_fails_the_identity_check(cited, failure):
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    full = {"supporting": [], "conflicting": [], "alternative": [], "undetermined": [], "entries": []}
    inv = {v: k for k, v in names.items()}
    c = {**full, **{role: [inv.get(n, n) for n in ids] for role, ids in cited.items()}}
    r = k_score("K-S-05", with_step(sel, cited=c), names, rec)
    assert failure in r["failures"] and r["conformance"] == "fail"


def test_unjustified_evidence_fails_the_tolerance_check():
    sel, names, rec = recorded("di32-831df8f", "G-S-04")
    inv = {v: k for k, v in names.items()}
    s = copy.deepcopy(sel)
    s["run"]["steps"][0]["cited"]["supporting"] = [inv["gc"]]          # hg dropped: required evidence missing
    assert "missing-evidence" in k_score("K-S-04", s, names, rec)["failures"]
    s["run"]["steps"][0]["cited"]["supporting"] = [inv["gc"], inv["hg"], inv["hb"]]   # a forbidden attestation
    assert "forbidden-evidence" in k_score("K-S-04", s, names, rec)["failures"]


def test_conformance_is_reported_apart_from_scores_and_probes():
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    h = R.score(QS["S-023"], sel, sel, names, rec, 5.0, fixture=FX["e2-s-gantry"])
    k = k_score("K-S-05", sel, names, rec)
    gsel, gnames, grec = recorded("di32-831df8f", "G-S-01")
    g = R.score(QS["G-S-01"], gsel, None, gnames, grec, 5.0, fixture=FX[QS["G-S-01"]["scenario"]])
    s = RR.summarise([h, k, g], OV["transitions"])
    assert s["all"]["scheduled"] == 1 and s["probes"]["probes"] == 1
    assert s["conformance"]["checks"] == 1 and s["conformance"]["passed"] == 1
    assert [r["probe"] for r in s["retired"]] == ["G-S-04", "G-S-05"]
    from evaluation.e2 import report as FR
    frozen = FR.summarise([h, g])
    assert s["criteria"][:-1] == frozen["criteria"] and "conformance checks included" in s["criteria"][-1]["criterion"]
    assert {k_: v for k_, v in s.items() if k_ not in ("conformance", "retired", "evaluator_revision",
                                                        "derived_from", "criteria")} == \
        {k_: v for k_, v in frozen.items() if k_ != "criteria"}


def test_a_conformance_check_fails_when_the_full_load_path_disagrees_or_is_unverified():
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    full = with_answer(sel, rule="frame-transform/v1", basis=None)
    r = R.score(K["K-S-05"], sel, full, names, rec, 5.0, fixture=FX["e2-s-gantry"])
    assert r["agreement"] == "disagree" and r["conformance"] == "fail"
    r = R.score(K["K-S-05"], sel, {"timeout": 60}, names, rec, 5.0, fixture=FX["e2-s-gantry"])
    assert r["agreement"] == "unverified" and r["conformance"] == "fail"


def test_a_fabrication_in_a_conformance_check_is_inside_the_acceptance_criteria():
    sel, names, rec = recorded("di32-831df8f", "G-S-05")
    bad = with_step(sel, derivations=[{"rule": "frame-transform/v1", "at": "transform", "premises": []}])
    k = R.score(K["K-S-05"], bad, bad, names, rec, 5.0, fixture=FX["e2-s-gantry"])
    row = RR.summarise([k], OV["transitions"])["criteria"][-1]
    assert row["value"] == 1 and row["verdict"] == "fail"


def test_a_conformance_check_must_match_its_registered_transition():
    q = {**K["K-S-05"], "supersedes_probe": "G-S-04"}
    assert any("registered transition" in p for p in problems_of(q, FX, set(), OV["transitions"]))


@pytest.mark.parametrize("run", ["di25-fcb83ad", "di32-831df8f"])
def test_every_recorded_question_scores_as_the_frozen_evaluator_except_where_it_raised(run):
    d = ROOT / "benchmark/e2/results" / run
    names = json.loads((d / "names.json").read_text())
    raised = []
    for line in (d / "raw.jsonl").read_text().splitlines():
        x = json.loads(line)
        q, n = QS[x["id"]], names[x["scenario"]]
        args = (x["selective"], x["full"], n["names"], set(n["recorded"]), 5.0, x["full_reason"])
        try:
            f = F.score(q, *args, fixture=FX[q["scenario"]])
        except TypeError:
            raised.append(q["id"])
            continue
        assert R.score(q, *args, fixture=FX[q["scenario"]]) == f, q["id"]
    assert raised == ([] if run.startswith("di25") else ["G-S-05"])


def test_the_four_freezes_are_unchanged_and_r1_files_are_outside_them():
    """The final and supplemental freezes verify on this tree with the r1 files present (no r1 file is in a frozen
    file set); the original and clarified freezes verify at their own commits (LABS-1.071), and no manifest changed."""
    for manifest in ("benchmark/e2/FREEZE-final.json", "benchmark/e2s/FREEZE.json"):
        p = subprocess.run([sys.executable, "-I", "scripts/e2_freeze_verify.py", ".", manifest], cwd=ROOT,
                           capture_output=True, text=True)
        assert p.returncode == 0, (manifest, p.stdout[-500:])
    manifests = ["benchmark/e2/FREEZE.json", "benchmark/e2/FREEZE-clarified.json", "benchmark/e2/FREEZE-final.json",
                 "benchmark/e2s/FREEZE.json"]
    p = subprocess.run(["git", "diff", "--quiet", "05f1002", "--", *manifests, "evaluation/e2", "benchmark/e2/spec",
                        "benchmark/e2/questions", "benchmark/e2/fixtures"], cwd=ROOT)
    if p.returncode not in (0, 1):
        pytest.skip("no git history here")
    assert p.returncode == 0
