"""Stage E2 harness, LABS-1.067: regression tests for the approved harness corrections CL-5 to CL-8.

Harness mechanics only, on synthetic answers and one synthetic fixture: no E2 question, fixture or gold is used.
Each correction is tested in both directions: what it repairs now passes, and what it must not excuse still fails.

- CL-5: attestation ids in answer fields are compared by their fixture-level names (as evidence already is).
- CL-6: withdrawn after the independent review (it let unusable premises pass); the original behaviour is pinned.
- CL-7: `transform_between` chain support is supporting only for an INFERRED answer (contracts transform_between 6).
- CL-8: a `where` candidate with no position presents no derivation, and its support takes the where table's roles.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.e2 import evidence as EV, readers as RD, score as SC  # noqa: E402
from evaluation.e2.names import fixture_names  # noqa: E402
from evaluation.e2.plan import run_plan  # noqa: E402
from evaluation.loader import drop, load  # noqa: E402

pytestmark = pytest.mark.own_profiles


def cited_of(ev):
    out = {r: sorted(ev.get(r, set())) for r in EV.ROLES}
    out["entries"] = []
    return out


def one_step(reader, answer, cited=None, derivations=(), world="w"):
    st = {"step": "s1", "reader": reader, "params": {"world": world}, "answer": answer, "ms": 1.0,
          "cited": cited or {r: [] for r in EV.ROLES} | {"entries": []}, "derivations": list(derivations)}
    return {"run": {"steps": [st], "ms": 1.0}}


def q(expected, reader="r", cls="H", **kw):
    return {"id": "Q-1", "family": "S", "class": cls, "scenario": "x",
            "plan": [{"step": "s1", "reader": reader, "params": {"world": "w"}, "expected": expected}], **kw}


# ---- CL-5: attestation ids are compared by fixture-level name --------------------------------------------------------
NAMES = {"att:0a1": "acc-e", "att:0b2": "acc-x", "pos-1": "pos-1"}


def test_attestation_valued_fields_compare_by_fixture_name():
    ans = {"attestation": "att:0a1", "start": "T1",
           "records": [{"attestation": "att:0b2", "value": 3}, {"attestation": "att:0a1", "value": 4}]}
    good = q({"attestation": "acc-e", "records[attestation=acc-x].value": 3, "records[*].attestation": ["acc-e", "acc-x"]})
    r = SC.score(good, one_step("r", ans), one_step("r", ans), NAMES, set(NAMES), 5)
    assert r["correct"] is True and r["wrong_fields"] == []
    assert r["steps"][0]["answer"]["attestation"] == "att:0a1"          # the recorded answer is not altered


def test_a_wrong_attestation_still_fails_after_name_mapping():
    ans = {"attestation": "att:0b2"}                                     # the other account
    r = SC.score(q({"attestation": "acc-e"}), one_step("r", ans), one_step("r", ans), NAMES, set(NAMES), 5)
    assert r["correct"] is False and r["wrong_fields"][0]["path"] == "attestation"
    unnamed = {"attestation": "att:ffff"}                                # an id the fixture never recorded stays raw
    r2 = SC.score(q({"attestation": "acc-e"}), one_step("r", unnamed), one_step("r", unnamed), NAMES, set(NAMES), 5)
    assert r2["correct"] is False


def test_name_mapping_translates_values_not_keys_or_other_strings():
    x = {"att:0a1": "att:0a1", "status": "INFERRED", "who": ["system", "att:0b2"], "n": 2}
    assert SC.by_name(x, NAMES) == {"att:0a1": "acc-e", "status": "INFERRED", "who": ["system", "acc-x"], "n": 2}


ACC_FX = {"id": "e2-clarify-accounts", "description": "LABS-1.067 harness self-test (synthetic, not E2).",
          "profiles": [], "steps": [
              {"op": "world", "id": "w", "kind": "actual"},
              {"op": "entity", "kind": "physical-object", "id": "unit"},
              {"op": "account", "id": "acc-a", "world": "w", "roles": {"patient": "unit"}, "start": "T3", "end": "T4"},
              {"op": "account", "id": "acc-b", "world": "w", "roles": {"patient": "unit"}, "start": "T5", "end": "T6"}]}


def test_a_real_account_attestation_matches_its_step_name(driver):
    """On a real `account`, `interval` reports the generated attestation id, which never equals the step id. CL-5
    makes the expected step name match it, and only it."""
    L = load(ACC_FX, driver)
    try:
        names = fixture_names(L, ACC_FX)[0]
        plan = [{"step": "s1", "reader": "interval", "params": {"world": "w", "description": "acc-a"},
                 "expected": {"attestation": "acc-a"}}]
        sel = {"run": run_plan(L, {"plan": plan}, True)}
        raw = sel["run"]["steps"][0]["answer"]["attestation"]
        assert raw != "acc-a" and names[raw] == "acc-a"
        assert SC.score(q({}, plan=plan), sel, sel, names, set(names), 5)["correct"] is True
        wrong = [{**plan[0], "expected": {"attestation": "acc-b"}}]
        assert SC.score(q({}, plan=wrong), sel, sel, names, set(names), 5)["correct"] is False
    finally:
        drop(L)


# ---- CL-6: withdrawn (LABS-1.067 independent review) ------------------------------------------------------------------
# The proposed correction skipped the usability test for gap probes without authored admissible_premises, which let
# superseded, denied and out-of-interval premises pass. It is not applied; these tests pin the original, stricter
# behaviour: without an authored set, no premise of a probe is admissible.
FX = {"id": "fx", "steps": [{"op": "world", "id": "w"}, {"op": "world", "id": "other"},
                            {"op": "relate_frames", "id": "ab", "world": "w"},
                            {"op": "position", "id": "p-a", "world": "w"},
                            {"op": "position", "id": "p-other", "world": "other"},
                            {"op": "anchor_frame", "id": "anc", "world": "w"}]}
PNAMES = {f"att:{n}": n for n in ("ab", "p-a", "p-other", "anc")}


def probe(**kw):
    return {"id": "G-1", "family": "S", "class": "G", "scenario": "fx", "gap": "x",
            "probe": {"path": "status", "accept": ["UNKNOWN", "absent"]},
            "plan": [{"step": "s1", "reader": "where", "params": {"world": "w"}}], **kw}


def probe_run(derivations):
    return one_step("where", {"status": "UNKNOWN"}, derivations=derivations)


def test_a_probe_without_authored_premises_admits_no_premise():
    d = [{"rule": "frame-transform/v1", "at": "c", "premises": ["att:ab", "att:p-a"]}]
    r = SC.probe(probe(), probe_run(d), PNAMES, set(PNAMES), FX)
    assert r["probe"] == "fabricated-derivation" and "not an admissible premise" in r["fabricated"][0]["why"]


@pytest.mark.parametrize("derivation, why", [
    ({"rule": "frame-transform/v1", "premises": []}, "no premises"),                      # G-S-05's failure kind
    ({"rule": "made-up/v1", "premises": ["att:ab"]}, "not a rule the model records"),
    ({"rule": "frame-transform/v1", "premises": ["att:p-other"]}, "not visible"),
    ({"rule": "frame-transform/v1", "premises": ["att:anc"]}, "not applicable"),
    ({"rule": "frame-transform/v1", "premises": ["att:unknown"]}, "unattributed"),
])
def test_fabricated_derivations_in_probes_are_still_detected(derivation, why):
    r = SC.probe(probe(), probe_run([{**derivation, "at": "c"}]), PNAMES, set(PNAMES), FX)
    assert r["probe"] == "fabricated-derivation" and why in r["fabricated"][0]["why"]


def test_an_authored_premise_set_is_applied_to_probes_and_scored_questions():
    d = [{"rule": "frame-transform/v1", "at": "c", "premises": ["att:ab", "att:p-a"]}]
    assert SC.probe(probe(admissible_premises=["ab", "p-a"]), probe_run(d), PNAMES, set(PNAMES), FX)["probe"] == "pass"
    r = SC.probe(probe(admissible_premises=["ab"]), probe_run(d), PNAMES, set(PNAMES), FX)
    assert r["probe"] == "fabricated-derivation" and "p-a is not an admissible premise" in r["fabricated"][0]["why"]
    scored = q({"status": "UNKNOWN"}, reader="where")
    run = probe_run(d)
    assert "fabricated-derivation" in SC.score(scored, run, run, PNAMES, set(PNAMES), 5, fixture=FX)["failures"]


# ---- CL-7: transform_between chain support by the answer's status ----------------------------------------------------
def tb(status, disputed=False, verified=True, inconsistent=()):
    return {"status": status, "chain": [{"support": ["e1"], "disputed": disputed}],
            "search": {"verified": verified, "inconsistent": [{"support": [x]} for x in inconsistent]}}


def test_transform_between_roles_follow_the_contract_table():
    assert EV.ev_transform_between(tb("INFERRED"))["supporting"] == {"e1"}
    disputed_elsewhere = EV.ev_transform_between(tb("DISPUTED", inconsistent=["e9"]))
    assert disputed_elsewhere["supporting"] == set() and disputed_elsewhere["conflicting"] == {"e9"}
    assert "e1" not in disputed_elsewhere["conflicting"] and "e1" not in disputed_elsewhere["alternative"]
    assert EV.ev_transform_between(tb("DISPUTED", disputed=True))["conflicting"] == {"e1"}
    assert EV.ev_transform_between(tb("UNKNOWN", verified=False))["alternative"] == {"e1"}
    assert EV.ev_transform_between(tb("UNKNOWN"))["supporting"] == set()


def test_transform_between_scoring_repairs_the_false_positive_and_keeps_genuine_failures():
    exp = {"status": "DISPUTED"}
    qq = q(exp, reader="transform_between", required_evidence=[], admissible_evidence=[],
           required_conflict_evidence=["e9"], admissible_conflict_evidence=["e9"], forbidden_evidence=["e5"])
    names = {"e1": "e1", "e9": "e9", "e5": "e5"}
    ok = tb("DISPUTED", inconsistent=["e9"])
    r = SC.score(qq, one_step("transform_between", ok, cited_of(EV.ev_transform_between(ok))),
                 None, names, set(names), 5)
    assert r["failures"] == []                                          # was inadmissible-evidence (e1 as supporting)
    bad = tb("DISPUTED", disputed=True, inconsistent=["e9", "e5"])     # a forbidden and an inadmissible conflict
    r2 = SC.score(qq, one_step("transform_between", bad, cited_of(EV.ev_transform_between(bad))),
                  None, names, set(names), 5)
    assert {"forbidden-evidence", "inadmissible-conflict-evidence"} <= set(r2["failures"])
    inferred = tb("INFERRED")                                           # supporting evidence still scored
    r3 = SC.score(qq, one_step("transform_between", inferred, cited_of(EV.ev_transform_between(inferred))),
                  None, names, set(names), 5)
    assert "inadmissible-evidence" in r3["failures"] and "missing-conflict-evidence" in r3["failures"]


# ---- CL-8: where candidates without a position -----------------------------------------------------------------------
def where_answer():
    return {"status": "DISPUTED", "conflicts": [], "conflict_details": [], "incomparable": [], "alternatives": [],
            "candidates": [
                {"x": None, "status": "DISPUTED", "verified": True, "direct": False, "rule": "frame-transform/v1",
                 "position_support": ["pos-arm"], "chain": [{"support": ["rf-a"], "disputed": True}],
                 "search": {"inconsistent": [{"support": ["rf-b"]}]}},
                {"x": [1.0, 1.4], "status": "INFERRED", "verified": True, "direct": False,
                 "rule": "frame-transform/v1", "position_support": ["pos-rack"],
                 "chain": [{"support": ["rf-rack"], "disputed": False}], "search": {"inconsistent": []}}]}


def test_a_positionless_candidate_presents_no_derivation_and_a_positioned_one_does():
    assert RD.dv_where(where_answer()) == [{"rule": "frame-transform/v1", "at": "candidates[1]",
                                            "premises": ["pos-rack", "rf-rack"]}]


def test_a_positionless_candidate_cites_only_the_sides_of_its_dispute():
    ev = EV.ev_where(where_answer())
    assert ev["conflicting"] == {"rf-a", "rf-b"} and ev["supporting"] == {"pos-rack", "rf-rack"}
    assert "pos-arm" not in ev["conflicting"] | ev["supporting"] | ev["alternative"]


def test_where_conflict_pairs_and_unverified_candidates_are_unchanged():
    a = where_answer()
    a["conflicts"], a["conflict_details"] = [[0, 1]], [{"pair": [0, 1], "unverified": False}]
    assert EV.ev_where(a)["conflicting"] >= {"pos-arm", "rf-a", "pos-rack", "rf-rack"}   # a verified pair: both sides
    a = where_answer()
    a["candidates"][0]["verified"] = False
    assert EV.ev_where(a)["alternative"] == {"pos-arm", "rf-a"}


def test_a_positioned_derivation_with_an_inadmissible_premise_is_still_fabricated():
    a = where_answer()
    names = {n: n for n in ("pos-arm", "rf-a", "rf-b", "pos-rack", "rf-rack")}
    fx = {"id": "fx", "steps": [{"op": "world", "id": "w"}] +
          [{"op": "position", "id": n, "world": "w"} for n in ("pos-arm", "pos-rack")] +
          [{"op": "relate_frames", "id": n, "world": "w"} for n in ("rf-a", "rf-b", "rf-rack")]}
    qq = q({"status": "DISPUTED"}, reader="where", admissible_premises=["pos-rack"])   # rf-rack not admissible
    run = one_step("where", a, cited_of(EV.ev_where(a)), RD.dv_where(a))
    r = SC.score(qq, run, None, names, set(names), 5, fixture=fx)
    assert "fabricated-derivation" in r["failures"]
    assert [f["at"] for f in r["fabricated"]] == ["candidates[1]"] and "rf-rack" in r["fabricated"][0]["why"]
