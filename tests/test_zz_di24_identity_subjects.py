"""DI-24 (LABS-1.076 items 57-60): subject selection under identity (ID-8) in `where`, `poses` and `measurements`.

A position or measured value stated under any established name of the asked thing is the thing's, asked by either
name (as DI-12 did for traversals). ID-5: a pair whose own same-as link is disputed is not merged, so nothing stated
under the other name is selected. Defect tests (`test_defect_*`) fail at the preceding executable revision (DX-2,
DX-3). Both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import Status

U = {"until_superseded": True}
FX = {"id": "di24-identity", "profiles": ["organisation"], "steps": [
    {"op": "entity", "kind": "spatial-frame", "id": "C"},
    *[{"op": "entity", "kind": "physical-object", "id": i} for i in
      ("box", "box-alias", "drum", "drum-b", "crate", "crate-x", "auditor")],
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"}, {"op": "define_unit", "id": "kg", "dimension": "mass"},
    {"op": "define_quality_kind", "id": "mass", "dimension": "mass"},
    {"op": "attest", "id": "same-box", "world": "w", "type": "same-as", "roles": {"same": ["box", "box-alias"]}, **U},
    {"op": "attest", "id": "same-drum", "world": "w", "type": "same-as", "roles": {"same": ["drum", "drum-b"]}, **U},
    # ID-5: the crate pair's own link is asserted and denied (both accepted): disputed, never merged
    {"op": "attest", "id": "same-crate", "world": "w", "type": "same-as", "roles": {"same": ["crate", "crate-x"]}, **U},
    {"op": "deny", "id": "not-crate", "world": "w", "type": "same-as", "roles": {"same": ["crate", "crate-x"]}, **U},
    # stated under the alias / under the first name
    {"op": "position", "id": "pos-box", "world": "w", "thing": "box-alias", "frame": "C", "x": 1.0, "y": 0.0, "z": 0.0,
     "start": "T2", **U},
    {"op": "position", "id": "pos-drum", "world": "w", "thing": "drum", "frame": "C", "x": 2.0, "y": 0.0, "z": 0.0,
     "start": "T2", **U},
    {"op": "position", "id": "pos-crate", "world": "w", "thing": "crate-x", "frame": "C", "x": 3.0, "y": 0.0, "z": 0.0,
     "start": "T2", **U},
    {"op": "measure", "id": "m-box", "world": "w", "bearer": "box-alias", "quality": "mass", "value": 1.5, "unit": "kg",
     "uncertainty": 0.01, "start": "T3", "end": "T4"},
    {"op": "measure", "id": "m-crate", "world": "w", "bearer": "crate-x", "quality": "mass", "value": 2.5,
     "unit": "kg", "uncertainty": 0.01, "start": "T3", "end": "T4"}]}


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


def sup(L, name):
    return tuple(sorted(L.written[name]))


@pytest.mark.parametrize("pair,pos", [(("box", "box-alias"), "pos-box"), (("drum", "drum-b"), "pos-drum")])
def test_defect_poses_by_either_name(wm, L, pair, pos):
    for name in pair:
        p = wm.poses("w", name, T("T3"))
        assert [(x["frame"], tuple(sorted(x["support"])), x["status"]) for x in p] == \
            [("C", sup(L, pos), Status.ASSERTED)], name


@pytest.mark.parametrize("pair,pos", [(("box", "box-alias"), "pos-box"), (("drum", "drum-b"), "pos-drum")])
def test_defect_where_by_either_name(wm, L, pair, pos):
    for name in pair:
        w = wm.where("w", name, "C", T("T3"))
        assert w["status"] == Status.ASSERTED, name
        assert [tuple(sorted(c["position_support"])) for c in w["candidates"]] == [sup(L, pos)], name


@pytest.mark.parametrize("name", ["box", "box-alias"])
def test_defect_measurements_by_either_name(wm, L, name):
    assert [m["attestation"] for m in wm.measurements("w", name, "mass")] == [L.contents["m-box"]]
    assert wm.compare_measurements("w", name, "mass")["status"] == Status.ASSERTED


def test_a_disputed_identity_pair_stays_unmerged(wm, L):
    assert wm.poses("w", "crate", T("T3")) == []
    assert wm.where("w", "crate", "C", T("T3"))["status"] == Status.NOT_YET_KNOWN
    assert wm.measurements("w", "crate", "mass") == []
    assert [x["frame"] for x in wm.poses("w", "crate-x", T("T3"))] == ["C"]         # its own name still answers
    assert [m["attestation"] for m in wm.measurements("w", "crate-x", "mass")] == [L.contents["m-crate"]]
