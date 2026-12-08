"""DI-29 parts 29-D and 29-F (LABS-1.077 items 42-46, 51-56): dispute sides and off-chain provenance in the spatial
readers. Additive only: every existing field keeps its value.

- 29-D: `poses` entries, `where` candidates (`position_sides`), frame-chain steps and `frame_info` entries carry the
  deciding accepted attestations on each side, {for, against} (DI-27's form; facts_about's assertions and denials).
- 29-F: `transform_between` lists every disputed transform on any simple chain, on the shortest chain or off it
  (`search.disputed`), and unreviewed transforms by others that bear on the answer as `alternatives` (never edges,
  never support).

Frames: a -> b -> c is the shortest chain; a -> d -> e -> c is a longer simple chain whose e -> c transform is disputed
(asserted by the system, denied by the auditor, accepted). All transforms are identities, so the chains agree.
a -> f is unreviewed (the inspector's). a -> g is an established leaf: no simple chain from g to a meets the dispute. Defect tests fail at the preceding revision. Both query paths."""

import pytest

from evaluation.loader import drop, load, T
from worldmodel.semantics import Status

IDENT = {"translation": [0, 0, 0], "rotation": [1, 0, 0, 0]}
FX = {"id": "di29-spatial", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("auditor", "inspector")] +
    [{"op": "entity", "kind": "spatial-frame", "id": f} for f in ("a", "b", "c", "d", "e", "f", "g")] +
    [{"op": "entity", "kind": "physical-object", "id": x} for x in ("box", "crate", "bench")] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "relate_frames", "id": f"rf-{p}{c}", "world": "w", "parent": p, "child": c, **IDENT, "start": "T1",
      "until_superseded": True} for p, c in (("a", "b"), ("b", "c"), ("a", "d"), ("d", "e"), ("e", "c"), ("a", "g"))] +
    [{"op": "deny", "id": "deny-ec", "world": "w", "type": "frame-transform", "roles": {"parent": "e", "child": "c"},
      "params": {"tx": 0.0, "ty": 0.0, "tz": 0.0, "qw": 1.0, "qx": 0.0, "qy": 0.0, "qz": 0.0}, "start": "T1",
      "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "relate_frames", "id": "rf-af", "world": "w", "parent": "a", "child": "f", **IDENT, "start": "T1",
      "until_superseded": True, "attester": "inspector"},
     {"op": "position", "id": "pos-box", "world": "w", "thing": "box", "frame": "c", "x": 1, "y": 1, "z": 1,
      "start": "T1", "until_superseded": True},
     {"op": "position", "id": "pos-crate", "world": "w", "thing": "crate", "frame": "c", "x": 2, "y": 2, "z": 2,
      "start": "T1", "until_superseded": True},
     {"op": "deny", "id": "deny-crate", "world": "w", "type": "positioned-in",
      "roles": {"positioned": "crate", "frame": "c"},
      "params": {"x-min": 2.0, "x-max": 2.0, "y-min": 2.0, "y-max": 2.0, "z-min": 2.0, "z-max": 2.0},
      "start": "T1", "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "anchor_frame", "id": "anc-c", "world": "w", "frame": "c", "anchor": "bench", "start": "T1",
      "until_superseded": True}])}


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def ids(L, *names):
    return sorted(i for n in names for i in L.written[n])


# ---- 29-D -----------------------------------------------------------------------------------------------------------
def test_defect_a_disputed_pose_cites_both_sides(wm, L):
    (p,) = wm.poses("w", "crate", T("T5"))
    assert p["support_status"] == Status.DISPUTED
    assert p["sides"] == {"for": ids(L, "pos-crate"), "against": ids(L, "deny-crate")}


def test_an_established_pose_has_one_side(wm, L):
    (p,) = wm.poses("w", "box", T("T5"))
    assert p["sides"] == {"for": ids(L, "pos-box"), "against": []}


def test_where_candidates_carry_position_and_chain_sides(wm, L):
    r = wm.where("w", "crate", "c", T("T5"))
    (cand,) = r["candidates"]
    assert cand["position_sides"] == {"for": ids(L, "pos-crate"), "against": ids(L, "deny-crate")}
    assert sorted(cand["position_support"]) == ids(L, "pos-crate", "deny-crate")   # unchanged: every side
    r = wm.where("w", "box", "a", T("T5"))
    (cand,) = r["candidates"]
    assert [s["sides"] for s in cand["chain"]] == [{"for": ids(L, "rf-bc"), "against": []},
                                                   {"for": ids(L, "rf-ab"), "against": []}]


def test_frame_info_cites_anchors_transforms_and_positions(wm, L):
    info = wm.frame_info("w", "c", T("T5"))
    assert info["anchored_to"] == [{"anchor": "bench", "status": info["anchored_to"][0]["status"],
                                    "support": ids(L, "anc-c"), "sides": {"for": ids(L, "anc-c"), "against": []}}]
    parents = {p["parent"]: p for p in info["parents"]}
    assert parents["e"]["sides"] == {"for": ids(L, "rf-ec"), "against": ids(L, "deny-ec")}
    pos = {p["thing"]: p for p in info["positions"]}
    assert pos["crate"]["sides"]["against"] == ids(L, "deny-crate") and info["positioned"] == ["box", "crate"]


# ---- 29-F -----------------------------------------------------------------------------------------------------------
def test_defect_an_off_chain_disputed_transform_is_cited(wm, L):
    r = wm.transform_between("w", "c", "a", T("T5"))
    assert r["status"] == Status.DISPUTED and r["reason"] == "a transform on a chain is disputed"
    assert [s["support"] for s in r["chain"]] == [ids(L, "rf-bc"), ids(L, "rf-ab")]   # the shortest chain: no dispute
    (d,) = r["search"]["disputed"]
    assert (d["parent"], d["child"], d["on_chain"]) == ("e", "c", False)
    assert d["sides"] == {"for": ids(L, "rf-ec"), "against": ids(L, "deny-ec")}


def test_defect_unreviewed_transforms_are_alternatives(wm, L):
    r = wm.transform_between("w", "b", "a", T("T5"))
    assert r["alternatives"] == ids(L, "rf-af")
    assert all(ids(L, "rf-af")[0] not in s["support"] for s in r["chain"])


def test_a_dispute_on_another_simple_chain_is_cited(wm, L):
    r = wm.transform_between("w", "b", "a", T("T5"))         # b -> c -> e -> d -> a is a simple chain
    assert [(d["parent"], d["child"], d["on_chain"]) for d in r["search"]["disputed"]] == [("e", "c", False)]


def test_no_dispute_no_disputed_edges(wm):
    r = wm.transform_between("w", "g", "a", T("T5"))
    assert r["search"]["disputed"] == []


def test_29f_changes_no_existing_field(wm):
    r = wm.transform_between("w", "c", "a", T("T5"))
    assert r["transform"] is None and r["search"]["inconsistent"] == []
