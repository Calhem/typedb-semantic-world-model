"""DI-25 (LABS-1.070): a frame-transform derivation never rests on a disputed premise or edge.

C1: a derived `where` candidate from a position disputed by an accepted denial (a polarity dispute: the position's own
support is DISPUTED, WH-22) is DISPUTED whatever its chain's status. Under D-25-1 option A it keeps its mapped
coordinates as a conditional computation, presents no `frame-transform/v1` derivation (`rule` None), and makes the
answer DISPUTED; the evidence of the dispute (the assertion and the denial) stays in `position_support`, and the
denial is never cited as supporting. (`position_support` carries no per-id polarity, so which side is which is not in
the answer: a provenance item of DI-29, "dispute sides".) Rival positions (a slot conflict) are compared by `where` itself as
before (D-A2-7, SD-SPA-1).

C2: a truncated search whose reached chain contains a disputed transform gives DISPUTED with no transform
(SD-SPA-3); without a disputed transform the unverified candidate is unchanged (LABS-1.009).

Every case is read through both query paths. Nothing inside the model consumes a `where` candidate or a
`transform_between` result as a premise (the inventory is in docs/stage-e/di25-spatial-epistemic-correctness/): the
last tests pin that a computed candidate is never stored or re-used, which is the strongest guarantee available.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from conftest import FakeClock
from worldmodel import PHYSICAL_MODULES, WorldModel
from worldmodel.physical import RULE
from worldmodel.semantics import Status

from evaluation.e2 import evidence as EV                      # the approved evidence-role classification (contracts)
from evaluation.e2.readers import dv_where                    # what the answer presents as a derivation
from evaluation.e2.values import normalise

T0 = datetime(2026, 11, 2, 8, 0, tzinfo=timezone.utc)
T = T0 + timedelta(hours=2)


@pytest.fixture
def space(driver):
    name = f"wm-test-{uuid.uuid4().hex[:10]}"
    clock = FakeClock()
    wm = WorldModel.create(name, driver=driver, modules=PHYSICAL_MODULES, clock=clock)
    try:
        w = wm.create_world("actual", id="actual")
        for f in ("A", "B", "C"):
            wm.add_entity("spatial-frame", f"frame {f}", id=f)
        for n in ("box", "cam", "tracker"):
            wm.add_entity("physical-object", n, id=n)
        wm.clock_ref = clock
        yield wm, w
    finally:
        driver.databases.get(name).delete()


def link(wm, w, parent, child, t, **kw):
    return wm.relate_frames(w, parent, child, t, start=kw.pop("start", T0), until_superseded=True, **kw)


def pos(wm, w, frame, x, **kw):
    return wm.position(w, "box", frame, x, 0.0, 0.0, start=kw.pop("start", T0), until_superseded=True, **kw)


def deny_position(wm, w, frame, x, accept=True, **kw):
    """An accepted denial of the same position content: a polarity dispute (DI-1)."""
    d = pos(wm, w, frame, x, polarity=False, attester=kw.pop("attester", "tracker"), **kw)
    if accept:
        wm.accept(d)
    return d


def dispute_edge(wm, w):
    """A second accepted transform for the pair (A, B): the edge is disputed (Q5 slot)."""
    wm.accept(link(wm, w, "A", "B", (10.5, 0.0, 0.0), attester="tracker"))


def leaves(wm, w, n=6):
    for i in range(n):                                    # extra edges at A, so a small limit truncates the search
        wm.add_entity("spatial-frame", f"leaf {i}", id=f"L{i}")
        link(wm, w, "A", f"L{i}", (0.0, float(i), 0.0))


def both_paths(wm, ask):
    """Answer on the selective and the full-load path; they must agree."""
    out = []
    for selective in (True, False):
        wm.selective = selective
        out.append(ask())
    wm.selective = True
    assert out[0] == out[1]
    return out[0]


def derived(a):
    return next(c for c in a["candidates"] if not c["direct"])


# ---- C1: position premise x chain ------------------------------------------------------------------------------
def test_established_position_with_established_chain_is_inferred_with_its_derivation(space):
    wm, w = space
    ab = link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    p = pos(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    c = derived(a)
    assert (a["status"], c["status"], c["rule"], c["x"], c["verified"]) == (
        Status.INFERRED, Status.INFERRED, RULE, (11.0, 11.0), True)
    assert dv_where(normalise(a)) == [{"rule": RULE, "at": "candidates[0]", "premises": sorted([ab, p])}]
    assert EV.ev_where(normalise(a))["supporting"] == {ab, p}


def test_disputed_position_with_established_chain_is_disputed_keeps_coordinates_and_presents_no_derivation(space):
    wm, w = space
    ab = link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    p = pos(wm, w, "B", 1.0)
    d = deny_position(wm, w, "B", 1.0)
    assert [e["status"] for e in wm.poses(w, "box", T)] == [Status.DISPUTED]      # the premise, as poses lists it
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    c = derived(a)
    assert a["status"] == Status.DISPUTED                                          # never an undisputed INFERRED
    assert c["status"] == Status.DISPUTED and c["x"] == (11.0, 11.0)              # D-25-1 (a): coordinates kept
    assert c["rule"] is None and c["reason"] == "the position premise is disputed"
    assert c["verified"] is True and c["direct"] is False and c["stated_in"] == "B"   # still a computed mapping
    assert dv_where(normalise(a)) == []                                            # no derivation presented
    assert set(c["position_support"]) == {p, d} and [s["support"] for s in c["chain"]] == [[ab]]  # both sides kept
    assert d not in EV.ev_where(normalise(a))["supporting"]                        # the denial never supports


def test_established_position_with_disputed_chain_has_no_position(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    dispute_edge(wm, w)
    pos(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    c = derived(a)
    assert (a["status"], c["status"], c["x"]) == (Status.DISPUTED, Status.DISPUTED, None)   # WH-21, unchanged
    assert c["reason"] == "chains disagree (ambiguous frame relationships)"          # the two rival edges
    assert dv_where(normalise(a)) == []


def test_disputed_position_with_disputed_chain_has_no_position_and_no_derivation(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    dispute_edge(wm, w)
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    c = derived(a)
    assert (a["status"], c["status"], c["x"], c["rule"]) == (Status.DISPUTED, Status.DISPUTED, None, None)
    assert c["reason"] == "chains disagree (ambiguous frame relationships)"         # the chain's reason comes first
    assert dv_where(normalise(a)) == []


def test_rival_positions_are_compared_by_where_not_treated_as_disputed_premises(space):
    """A slot conflict (two accepted, disjoint positions in one frame) is a disagreement between two premises, each
    with undisputed support: `where` compares the mapped candidates under the question's tolerance, exactly as for
    direct candidates (D-A2-7, SD-SPA-1). Unchanged by DI-25; the answer is DISPUTED through the verified pair."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    p1 = pos(wm, w, "B", 1.0)
    p2 = pos(wm, w, "B", 3.0, attester="cam")
    wm.accept(p2)
    assert {e["status"] for e in wm.poses(w, "box", T)} == {Status.DISPUTED}       # slot conflict in poses
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    assert a["status"] == Status.DISPUTED and a["conflicts"] == [(0, 1)]
    assert [c["status"] for c in a["candidates"]] == [Status.INFERRED, Status.INFERRED]
    assert EV.ev_where(normalise(a))["conflicting"] >= {p1, p2}


def test_a_direct_disputed_position_is_unchanged(space):
    wm, w = space
    pos(wm, w, "A", 1.0)
    deny_position(wm, w, "A", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    c = a["candidates"][0]
    assert (a["status"], c["status"], c["rule"], c["x"]) == (Status.DISPUTED, Status.DISPUTED, None, (1.0, 1.0))


# ---- C2: truncated searches ------------------------------------------------------------------------------------
def test_truncated_search_through_a_disputed_transform_is_disputed_with_no_transform(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    dispute_edge(wm, w)
    leaves(wm, w)
    r = both_paths(wm, lambda: wm.transform_between(w, "B", "A", T, limit=1))
    assert r["search"]["truncated"] and r["search"]["verified"] is False           # still an incomplete search
    assert (r["status"], r["transform"], r["reason"]) == (Status.DISPUTED, None, "a transform on a chain is disputed")
    assert r["chain"] and all(s["disputed"] for s in r["chain"])                    # the reached chain is reported
    pos(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T, limit=1))
    c = derived(a)
    assert (a["status"], c["status"], c["x"], c["verified"]) == (Status.DISPUTED, Status.DISPUTED, None, False)
    assert a["verified"] is False                                                   # truncation is still reported
    assert dv_where(normalise(a)) == []


def test_truncated_search_without_a_disputed_transform_still_gives_an_unverified_candidate(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    leaves(wm, w)
    r = both_paths(wm, lambda: wm.transform_between(w, "B", "A", T, limit=1))
    assert r["search"]["truncated"] and r["status"] == Status.UNKNOWN and r["transform"] is not None
    assert "verification incomplete" in r["reason"]                                 # LABS-1.009, unchanged
    pos(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T, limit=1))
    assert (a["status"], derived(a)["status"], derived(a)["x"]) == (Status.UNKNOWN, Status.UNKNOWN, (11.0, 11.0))


def test_truncation_does_not_hide_a_disputed_position_premise(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    leaves(wm, w)
    p = pos(wm, w, "B", 1.0)
    d = deny_position(wm, w, "B", 1.0)
    a = both_paths(wm, lambda: wm.where(w, "box", "A", T, limit=1))
    c = derived(a)
    assert a["status"] == Status.DISPUTED and a["verified"] is False               # the dispute is established
    assert (c["status"], c["x"], c["rule"], c["verified"]) == (Status.DISPUTED, (11.0, 11.0), None, False)
    assert dv_where(normalise(a)) == []
    assert set(c["position_support"]) == {p, d}                                     # both sides kept
    assert not {p, d} & EV.ev_where(normalise(a))["supporting"]                     # unverified: never supporting


def test_a_complete_search_is_unchanged_in_the_disputed_and_undisputed_cases(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    leaves(wm, w)
    ok = both_paths(wm, lambda: wm.transform_between(w, "B", "A", T))
    assert (ok["status"], ok["search"]["verified"]) == (Status.INFERRED, True)
    dispute_edge(wm, w)
    bad = both_paths(wm, lambda: wm.transform_between(w, "B", "A", T))
    assert (bad["status"], bad["transform"], bad["search"]["verified"]) == (Status.DISPUTED, None, True)


def test_transform_between_and_where_agree(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    tb = wm.transform_between(w, "B", "A", T)
    c = derived(wm.where(w, "box", "A", T))
    assert tb["status"] == Status.INFERRED and tb["rule"] == RULE                   # the transform itself is fine
    assert c["chain"] == tb["chain"] and tb["transform"].apply((1.0, 0.0, 0.0))[0] == c["x"][0] == 11.0
    assert c["status"] == Status.DISPUTED                                           # the premise decides


# ---- knowledge time, perspective, world ---------------------------------------------------------------------------
def test_knowledge_time_before_the_denial_was_accepted_sees_an_inferred_derivation(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    before = wm.clock_ref.now
    deny_position(wm, w, "B", 1.0)
    then = both_paths(wm, lambda: wm.where(w, "box", "A", T, as_of=before))
    now = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    assert (then["status"], derived(then)["rule"]) == (Status.INFERRED, RULE)
    assert (now["status"], derived(now)["rule"]) == (Status.DISPUTED, None)


def test_a_perspective_that_does_not_accept_the_denial_keeps_the_derivation(space):
    wm, w = space
    ab = link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    p = pos(wm, w, "B", 1.0)
    for x in (ab, p):
        wm.accept(x, holder="cam")                                                   # cam's view: the same premises
    deny_position(wm, w, "B", 1.0)                                                   # the denial: accepted by system only
    system = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    cam = both_paths(wm, lambda: wm.where(w, "box", "A", T, perspective="cam"))
    assert (system["status"], derived(system)["status"]) == (Status.DISPUTED, Status.DISPUTED)
    assert (cam["status"], derived(cam)["status"], derived(cam)["rule"]) == (Status.INFERRED, Status.INFERRED, RULE)


def test_a_hypothetical_world_inherits_the_dispute_until_it_restates_the_position(space):
    wm, w = space
    branch = T0 + timedelta(hours=1)
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    h = wm.create_world("plan", kind="hypothetical", base=w, branch_at=branch)
    inherited = both_paths(wm, lambda: wm.where(h, "box", "A", T))
    assert (inherited["status"], derived(inherited)["status"], derived(inherited)["rule"]) == (
        Status.DISPUTED, Status.DISPUTED, None)
    pos(wm, h, "B", 1.0, start=branch)                                               # the plan's own statement
    plan = both_paths(wm, lambda: wm.where(h, "box", "A", T))
    actual = both_paths(wm, lambda: wm.where(w, "box", "A", T))
    assert (plan["status"], derived(plan)["rule"]) == (Status.INFERRED, RULE)       # world override, as before
    assert (actual["status"], derived(actual)["rule"]) == (Status.DISPUTED, None)   # the base world keeps its dispute


# ---- no internal consumption of a computed candidate ---------------------------------------------------------------
def test_a_disputed_candidate_is_never_stored_or_reused_as_a_premise(space):
    """No reader consumes `where` candidates (inventory: only `where` calls `_resolve`, on stated positions from
    `poses`). Pinned: answering writes nothing; the stated positions are unchanged; mapping onward into a third frame
    starts again from the stated (disputed) position, never from the computed candidate, so it is DISPUTED too."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    link(wm, w, "C", "A", (0.0, 5.0, 0.0))
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    stored = dict(wm.visible(w))
    poses = wm.poses(w, "box", T)
    in_a = wm.where(w, "box", "A", T)
    assert dict(wm.visible(w)) == stored and wm.poses(w, "box", T) == poses        # nothing written
    assert [e["frame"] for e in wm.poses(w, "box", T)] == ["B"]                    # no position in A appears
    in_c = both_paths(wm, lambda: wm.where(w, "box", "C", T))
    c = derived(in_c)
    assert c["stated_in"] == "B" and [s["child"] for s in c["chain"]] == ["B", "A"]
    assert (in_c["status"], c["status"], c["rule"]) == (Status.DISPUTED, Status.DISPUTED, None)
    assert derived(in_a)["status"] == Status.DISPUTED
