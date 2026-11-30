"""Stage E2 harness, LABS-1.068: regression tests for CL-12 (measurement supersession in the loader) and H-E (authored
names in intermediate plan selectors).

Harness mechanics only, on synthetic fixtures and answers: no E2 question, fixture or gold is used.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.e2.names import fixture_names  # noqa: E402
from evaluation.e2.plan import PlanError, resolve, run_plan  # noqa: E402
from evaluation.e2.values import PathError, select  # noqa: E402
from evaluation.loader import FixtureError, drop, load  # noqa: E402

pytestmark = pytest.mark.own_profiles


def measure(sid, value, start, **kw):
    return {"op": "measure", "id": sid, "world": "w", "bearer": "bar", "quality": "mass", "value": value,
            "unit": "kilogram", "uncertainty": 0.01, "k": 2, "start": start, "persists": True, **kw}


BASE = [{"op": "world", "id": "w", "kind": "actual"},
        {"op": "entity", "kind": "category", "id": "measurement"},
        {"op": "entity", "kind": "physical-object", "id": "bar", "name": "bar"},
        {"op": "entity", "kind": "physical-object", "id": "scale", "name": "scale"},
        {"op": "define_unit", "id": "kilogram", "name": "kilogram", "dimension": "mass", "si_factor": 1, "si_offset": 0},
        {"op": "define_unit", "id": "gram", "name": "gram", "dimension": "mass", "si_factor": 0.001, "si_offset": 0},
        {"op": "define_quality_kind", "id": "mass", "name": "mass", "dimension": "mass"}]


def fixture(*steps, fid="e2-final-selftest"):
    return {"id": fid, "description": "LABS-1.068 harness self-test (synthetic, not E2).",
            "profiles": ["organisation", "laboratory"], "steps": BASE + list(steps)}


# ---- CL-12: a measurement supersedes the earlier measurement's reported content -------------------------------------
def test_measurement_supersession_targets_only_the_reported_content(driver):
    fx = fixture(measure("m-a", 2.50, "T2"), measure("m-other", 7.0, "T2"),
                 measure("m-b", 2.51, "T2", supersedes="m-a"))
    L = load(fx, driver)
    try:
        vis = L.wm.visible("w")
        content_a, content_b = L.contents["m-a"], L.contents["m-b"]
        assert content_a in L.written["m-a"] and content_b in L.written["m-b"]
        assert [r.id for r in vis[content_a].superseded_by] == [content_b]
        # the activity account, produced and reports of the superseded measurement are not superseded
        names = fixture_names(L, fx)[0]
        assert names[content_a] == "m-a" and names[content_b] == "m-b"
        others = [a for a in L.written["m-a"] if a != content_a]
        assert sorted(names[a] for a in others) == ["m-a/activity", "m-a/kind:measurement", "m-a/produced",
                                                    "m-a/reports"]
        assert all(not vis[a].superseded_by for a in others)
        # an unrelated multi-attestation step is untouched
        assert all(not vis[a].superseded_by for a in L.written["m-other"])
    finally:
        drop(L)


def test_measurement_supersession_does_not_rely_on_list_position(driver):
    """The superseded content is the writer's own `content`, recorded per step, whatever order `written` has."""
    fx = fixture(measure("m-a", 2.50, "T2"))
    L = load(fx, driver)
    try:
        assert L.contents["m-a"] == L.written["m-a"][0]                 # the loader lists it first today...
        L.written["m-a"] = list(reversed(L.written["m-a"]))              # ...but resolution does not depend on it
        from evaluation.loader import _superseded_content
        assert _superseded_content(L, {"id": "m-b", "supersedes": "m-a"}) == L.contents["m-a"]
    finally:
        drop(L)


@pytest.mark.parametrize("bad, message", [
    ({"supersedes": "nope"}, "names no earlier step"),                                    # invalid reference
    ({"supersedes": "acc"}, "must name a step that wrote one attestation"),               # ambiguous: 3 attestations
])
def test_invalid_and_ambiguous_measurement_supersession_is_refused(driver, bad, message):
    acc = {"op": "account", "id": "acc", "world": "w", "roles": {"patient": "bar"}, "start": "T1", "end": "T2",
           "kind": "measurement", "occurrence": "occ-1"}
    fx = fixture({"op": "entity", "kind": "occurrence", "id": "occ-1"}, acc, measure("m-b", 2.51, "T3", **bad))
    with pytest.raises(FixtureError, match=message):
        load(fx, driver)


# ---- H-E: authored names in intermediate plan selectors -------------------------------------------------------------
NAMES = {"att:111": "m7", "att:222": "m8", "att:333": "x1", "att:444": "x1"}


def test_a_generated_measurement_id_is_selected_by_its_name_and_passed_on_raw():
    ans = [{"attestation": "att:111", "range": [1.0, 2.0]}, {"attestation": "att:222", "range": [3.0, 4.0]}]
    assert select(ans, "[attestation=m7].range[0]", NAMES) == 1.0
    assert select(ans, "[attestation=m8]", NAMES) == ans[1]                    # the raw item, raw id included
    assert resolve({"from": "s1", "path": "[attestation=m7].attestation"}, {"s1": ans}, NAMES) == "att:111"
    with pytest.raises(PathError):
        select(ans, "[attestation=m7].range[0]")                               # without names: no match (as before)


def test_a_raw_id_still_selects_and_a_missing_name_is_a_plan_error():
    ans = [{"attestation": "att:111", "v": 1}, {"attestation": "att:999", "v": 2}]   # att:999 has no name
    assert select(ans, "[attestation=att:999].v", NAMES) == 2
    with pytest.raises(PlanError, match="matches 0 items"):
        resolve({"from": "s1", "path": "[attestation=m9].v"}, {"s1": ans}, NAMES)


@pytest.mark.parametrize("answer", [
    [{"attestation": "att:333", "v": 1}, {"attestation": "att:444", "v": 2}],          # shared name (two ids, one name)
    [{"attestation": "att:111", "v": 1}, {"attestation": "att:111", "v": 2}],          # a restatement listed twice
    [{"attestation": "m7", "v": 1}, {"attestation": "att:111", "v": 2}],               # raw value and a name both match
])
def test_an_ambiguous_selector_is_an_explicit_plan_error(answer):
    name = "x1" if answer[0]["attestation"] == "att:333" else "m7"
    with pytest.raises(PlanError, match="matches 2 items, not one"):
        resolve({"from": "s1", "path": f"[attestation={name}].v"}, {"s1": answer}, NAMES)


def test_a_real_plan_feeds_a_generated_measurement_id_by_name(driver):
    fx = fixture(measure("m-a", 2.50, "T2"), measure("m-c", 3.00, "T4"))
    L = load(fx, driver)
    try:
        names = fixture_names(L, fx)[0]
        q = {"plan": [{"step": "s1", "reader": "measurements", "params": {"world": "w", "bearer": "bar",
                                                                       "quality": "mass"}},
                      {"step": "s2", "reader": "convert", "params": {
                          "value": {"from": "s1", "path": "[attestation=m-c].range[0]"}, "unit": "kilogram",
                          "to": "gram"}}]}
        out = run_plan(L, q, True, names=names)
        assert "plan_error" not in out and "error" not in out, out
        raw = [m for m in out["steps"][0]["answer"] if names.get(m["attestation"]) == "m-c"][0]
        assert raw["attestation"] != "m-c" and out["steps"][1]["params"]["value"] == raw["range"][0]
        assert "plan_error" in run_plan(L, q, True)                     # without names: the old plan error
    finally:
        drop(L)


# ---- CL-6 option A: a probe with an authored premise set still rejects every unusable premise ----------------------
from evaluation.e2 import evidence as EV, score as SC  # noqa: E402

PFX = {"id": "pfx", "steps": [
    {"op": "world", "id": "w"}, {"op": "world", "id": "v", "kind": "hypothetical"},
    {"op": "relate_frames", "id": "ok-edge", "world": "w"}, {"op": "position", "id": "ok-pos", "world": "w"},
    {"op": "relate_frames", "id": "denied-edge", "world": "w"},       # denied by an accepted denial
    {"op": "relate_frames", "id": "old-edge", "world": "w"},          # superseded by a correction
    {"op": "position", "id": "expired-pos", "world": "w"},            # its interval ended before t
    {"op": "position", "id": "other-world-pos", "world": "v"},        # another world: invisible
    {"op": "anchor_frame", "id": "anchor", "world": "w"}]}            # not a rule input
PN = {f"att:{s['id']}": s["id"] for s in PFX["steps"] if s["op"] != "world"}


def gprobe(premises):
    q = {"id": "G-9", "family": "S", "class": "G", "scenario": "pfx", "gap": "x",
         "probe": {"path": "status", "accept": ["UNKNOWN", "absent"]}, "admissible_premises": ["ok-edge", "ok-pos"],
         "plan": [{"step": "s1", "reader": "where", "params": {"world": "w"}}]}
    run = {"run": {"steps": [{"step": "s1", "reader": "where", "params": {"world": "w"}, "answer": {"status": "UNKNOWN"},
                              "ms": 1.0, "cited": {r: [] for r in EV.ROLES} | {"entries": []},
                              "derivations": [{"rule": "frame-transform/v1", "at": "c", "premises": premises}]}],
                   "ms": 1.0}}
    return SC.probe(q, run, PN, set(PN), PFX)


def test_an_authored_probe_set_accepts_its_usable_premises():
    assert gprobe(["att:ok-edge", "att:ok-pos"])["probe"] == "pass"


@pytest.mark.parametrize("premise, why", [
    ("att:denied-edge", "not an admissible premise"), ("att:old-edge", "not an admissible premise"),
    ("att:expired-pos", "not an admissible premise"), ("att:other-world-pos", "not visible"),
    ("att:anchor", "not applicable"), ("att:never-recorded", "unattributed")])
def test_an_authored_probe_set_rejects_unusable_premises(premise, why):
    r = gprobe(["att:ok-edge", premise])
    assert r["probe"] == "fabricated-derivation" and why in r["fabricated"][0]["why"]
