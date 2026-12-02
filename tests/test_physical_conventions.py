"""DI-32 + DI-38 (LABS-1.071): frame-chain conventions, K1-K7 of docs/stage-e/e2-final/di32-di38-implementation-plan.md.

- K1-K2 (SD-SPA-2, DI-38): a frame mapped into itself is the identity by a declared mathematical convention: status
  INFERRED (never None), no derivation presented (`rule` None, empty chain) and no supporting attestation cited.
- K3: only for a valid, visible frame: an id with no record visible in the world at `as_of` (or no stored thing)
  gives NOT_YET_KNOWN and no transform; a stored thing that is not a frame is refused (P-5 precondition).
- K4: a completed search with no chain is NOT_YET_KNOWN when no frame-transform involving either frame is visible at
  `as_of`, else UNKNOWN; never applied to a truncated search (DI-25's established dispute is kept).
- K5 (SD-SPA-1): the fixed chain-agreement tolerance, 1e-9 rad, reported as `chain_tolerance`.
- K6 (SD-SPA-2): the identity's `basis` is the convention; None for evidence-derived results.
- K7 (SD-SPA-4): the `where` label from compared pairs; geometry never changes an epistemic status (D-32-2).

The frames of the fixture are stored entities with no attestation, so a frame is "visible" only once a record
involving it is written. Every case is read through both query paths.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from conftest import FakeClock
from worldmodel import PHYSICAL_MODULES, WorldModel
from worldmodel.physical import RULE
from worldmodel.semantics import Status

from evaluation.e2 import evidence as EV                      # the approved evidence-role classification
from evaluation.e2.readers import dv_transform, dv_where, generic_derivations
from evaluation.e2.values import normalise

T0 = datetime(2026, 11, 2, 8, 0, tzinfo=timezone.utc)
T = T0 + timedelta(hours=2)
IDENTITY = ((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
ESTABLISHED = {Status.INFERRED, Status.ASSERTED, Status.STIPULATED}


@pytest.fixture
def space(driver):
    name = f"wm-test-{uuid.uuid4().hex[:10]}"
    clock = FakeClock()
    wm = WorldModel.create(name, driver=driver, modules=PHYSICAL_MODULES, clock=clock)
    try:
        w = wm.create_world("actual", id="actual")
        for f in ("A", "B", "C", "D"):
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


def deny_position(wm, w, frame, x):
    d = pos(wm, w, frame, x, polarity=False, attester="tracker")
    wm.accept(d)
    return d


def leaves(wm, w, n=6):
    for i in range(n):                                    # extra edges at A, so a small limit truncates the search
        wm.add_entity("spatial-frame", f"leaf {i}", id=f"L{i}")
        link(wm, w, "A", f"L{i}", (0.0, float(i), 0.0))


def both_paths(wm, ask):
    out = []
    for selective in (True, False):
        wm.selective = selective
        out.append(ask())
    wm.selective = True
    assert out[0] == out[1]
    return out[0]


def tb(wm, *args, **kw):
    return both_paths(wm, lambda: wm.transform_between(*args, **kw))


def wh(wm, *args, **kw):
    return both_paths(wm, lambda: wm.where(*args, **kw))


def identity(r):
    return r["transform"] is not None and (tuple(r["transform"].q), tuple(r["transform"].t)) == IDENTITY


def derived(a):
    return next(c for c in a["candidates"] if not c["direct"])


# ---- K1, K2, K6: the identity as a declared convention ------------------------------------------------------------
def test_identity_of_a_visible_frame_is_an_inferred_convention_with_no_derivation_or_evidence(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    r = tb(wm, w, "A", "A", T)
    assert r["status"] == Status.INFERRED and identity(r)                           # K1: never status None
    assert (r["rule"], r["chain"], r["basis"]) == (None, [], {"convention": "frame-identity"})   # K2, K6
    n = normalise(r)
    assert dv_transform(n) == [] and generic_derivations(n) == []                  # no derivation presented
    ev = EV.ev_transform_between(n)
    assert not ev["supporting"] and not ev["conflicting"]                          # no evidence cited
    assert r["chain_tolerance"] == 1e-9                                        # K5


def test_identity_needs_no_frame_transform_any_visible_record_of_the_frame_will_do(space):
    wm, w = space
    pos(wm, w, "C", 1.0)                                                            # C is used only by a position
    r = tb(wm, w, "C", "C", T)
    assert (r["status"], identity(r), r["rule"]) == (Status.INFERRED, True, None)


def test_an_established_evidence_derived_transform_is_unchanged(space):
    wm, w = space
    ab = link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    r = tb(wm, w, "B", "A", T)
    assert (r["status"], r["rule"], [s["support"] for s in r["chain"]]) == (Status.INFERRED, RULE, [[ab]])
    assert dv_transform(normalise(r)) == [{"rule": RULE, "at": "transform", "premises": [ab]}]
    assert EV.ev_transform_between(normalise(r))["supporting"] == {ab}


def test_the_added_fields_basis_and_chain_tolerance_on_every_transform_answer(space):
    """K5, K6 (D-32-1): additive. `basis` names the identity convention and is None for every evidence-derived or
    unresolved answer; `chain_tolerance` is the fixed 1e-9 rad on every answer."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    for s, t in (("B", "A"), ("A", "C"), ("C", "D"), ("A", "A"), ("C", "C")):
        r = tb(wm, w, s, t, T)
        assert r["chain_tolerance"] == 1e-9, (s, t)
        assert r["basis"] == ({"convention": "frame-identity"} if (s, t) == ("A", "A") else None), (s, t)


# ---- K3: identity needs a valid, visible frame --------------------------------------------------------------------
def test_identity_of_a_frame_with_no_visible_record_is_not_yet_known(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))                                         # C exists but nothing involves it
    r = tb(wm, w, "C", "C", T)
    assert (r["status"], r["transform"], r["rule"], r["basis"], r["chain"]) == (
        Status.NOT_YET_KNOWN, None, None, None, [])
    assert dv_transform(normalise(r)) == []


def test_identity_of_an_absent_frame_is_not_yet_known(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    r = tb(wm, w, "nowhere", "nowhere", T)
    assert (r["status"], r["transform"]) == (Status.NOT_YET_KNOWN, None)


def test_identity_of_a_thing_that_is_not_a_frame_is_refused(space):
    wm, w = space
    pos(wm, w, "A", 1.0)                                                            # box has a visible record
    for selective in (True, False):
        wm.selective = selective
        with pytest.raises(ValueError, match="not a spatial frame"):
            wm.transform_between(w, "box", "box", T)
    wm.selective = True


def test_identity_follows_knowledge_time(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    before = wm.clock_ref.now
    link(wm, w, "A", "C", (0.0, 1.0, 0.0))
    assert tb(wm, w, "C", "C", T, as_of=before)["status"] == Status.NOT_YET_KNOWN
    assert identity(tb(wm, w, "C", "C", T, as_of=before + timedelta(hours=1)))
    assert tb(wm, w, "C", "C", T)["status"] == Status.INFERRED


def test_identity_visibility_does_not_depend_on_acceptance_by_the_perspective(space):
    """Contracts 0.2: the perspective decides what is usable, not what is visible. A frame known only through a
    record cam has not accepted is still a visible frame for cam, so its identity is the convention; the record is
    not usable for cam, so a chain through it is not (UNKNOWN, not NOT_YET_KNOWN: something relevant is visible)."""
    wm, w = space
    x = link(wm, w, "A", "B", (10.0, 0.0, 0.0), attester="tracker")
    wm.accept(x)                                                                    # accepted by system only
    assert tb(wm, w, "B", "A", T)["status"] == Status.INFERRED
    cam = tb(wm, w, "B", "B", T, perspective="cam")
    assert (cam["status"], identity(cam), cam["rule"]) == (Status.INFERRED, True, None)
    chain = tb(wm, w, "B", "A", T, perspective="cam")
    assert (chain["status"], chain["transform"]) == (Status.UNKNOWN, None)


def test_identity_in_a_hypothetical_world_follows_that_world_visibility(space):
    wm, w = space
    branch = T0 + timedelta(hours=1)
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    link(wm, w, "A", "C", (0.0, 1.0, 0.0), start=branch + timedelta(minutes=30))     # after the branch point
    h = wm.create_world("plan", kind="hypothetical", base=w, branch_at=branch)
    assert tb(wm, h, "B", "B", T)["status"] == Status.INFERRED                      # inherited record
    assert tb(wm, h, "C", "C", T)["status"] == Status.NOT_YET_KNOWN                 # not inherited
    assert tb(wm, w, "C", "C", T)["status"] == Status.INFERRED
    assert tb(wm, w, "D", "D", T)["status"] == Status.NOT_YET_KNOWN
    link(wm, h, "A", "D", (0.0, 0.0, 1.0), start=branch)                            # the plan's own frame
    assert tb(wm, h, "D", "D", T)["status"] == Status.INFERRED
    assert tb(wm, w, "D", "D", T)["status"] == Status.NOT_YET_KNOWN                 # never leaks to the base


# ---- K4: no chain, UNKNOWN and NOT_YET_KNOWN -----------------------------------------------------------------------
def test_no_chain_and_no_visible_frame_transform_is_not_yet_known(space):
    wm, w = space
    pos(wm, w, "C", 1.0)                                       # records of C and D that are not frame-transforms
    pos(wm, w, "D", 2.0, attester="cam")
    r = tb(wm, w, "C", "D", T)
    assert (r["status"], r["transform"], r["search"]["complete"]) == (Status.NOT_YET_KNOWN, None, True)
    assert r["rule"] == RULE and r["basis"] is None                                 # the reader's rule; no convention


def test_no_chain_with_a_visible_frame_transform_is_unknown(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    for s, t in (("A", "C"), ("C", "A"), ("C", "B")):
        r = tb(wm, w, s, t, T)
        assert (r["status"], r["transform"]) == (Status.UNKNOWN, None), (s, t)


def test_a_visible_frame_transform_outside_the_valid_time_still_makes_no_chain_unknown(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0), start=T + timedelta(days=1))          # recorded, holds only later
    r = tb(wm, w, "A", "B", T)
    assert (r["status"], r["transform"]) == (Status.UNKNOWN, None)


def test_no_chain_follows_knowledge_time(space):
    wm, w = space
    before = wm.clock_ref.now
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    assert tb(wm, w, "A", "C", T, as_of=before)["status"] == Status.NOT_YET_KNOWN
    assert tb(wm, w, "A", "C", T)["status"] == Status.UNKNOWN


def test_a_truncated_search_is_never_not_yet_known(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    leaves(wm, w)
    r = tb(wm, w, "A", "C", T, limit=1)                                             # C has no frame-transform at all
    assert r["search"]["truncated"] and (r["status"], r["transform"]) == (Status.UNKNOWN, None)


def test_a_truncated_search_through_a_disputed_transform_stays_disputed(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    wm.accept(link(wm, w, "A", "B", (10.5, 0.0, 0.0), attester="tracker"))
    leaves(wm, w)
    r = tb(wm, w, "B", "A", T, limit=1)
    assert (r["status"], r["transform"]) == (Status.DISPUTED, None)                # DI-25 C2, unchanged
    full = tb(wm, w, "B", "A", T)
    assert (full["status"], full["transform"]) == (Status.DISPUTED, None)


# ---- K5: the chain tolerance ----------------------------------------------------------------------------------------
def test_chain_tolerance_is_fixed_and_independent_of_the_question_angle_tolerance(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    link(wm, w, "B", "C", (1.0, 0.0, 0.0))
    link(wm, w, "A", "C", (11.0, 0.0, 0.0), rotation=(1.0, 0.0, 0.0, 1e-6))          # disagrees by about 2e-6 rad
    pos(wm, w, "C", 1.0)
    lenient = wh(wm, w, "box", "A", T, angle_tolerance=1e-3)
    assert (lenient["chain_tolerance"], lenient["angle_tolerance"]) == (1e-9, 1e-3)
    assert lenient["status"] == Status.DISPUTED and derived(lenient)["x"] is None   # chains still disagree
    assert tb(wm, w, "C", "A", T)["chain_tolerance"] == 1e-9


# ---- K7: the where label -------------------------------------------------------------------------------------------
def test_labels_for_no_one_and_two_agreeing_or_conflicting_candidates(space):
    wm, w = space
    assert wh(wm, w, "box", "A", T)["judgement"] is None
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    assert wh(wm, w, "box", "A", T)["judgement"] == "single"
    wm.accept(pos(wm, w, "A", 11.0, attester="cam"))
    two = wh(wm, w, "box", "A", T)
    assert (two["status"], two["judgement"]) == (Status.ASSERTED, "compatible")
    wm.accept(pos(wm, w, "B", 5.0, attester="tracker"))
    three = wh(wm, w, "box", "A", T)
    assert (three["status"], three["judgement"]) == (Status.DISPUTED, "conflicting")


def test_a_position_less_candidate_leaves_the_pairs_uncompared_so_no_label(space):
    """F-012: the derived candidate's chain is disputed, so it has no position; the pair cannot be compared."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    wm.accept(link(wm, w, "A", "B", (10.5, 0.0, 0.0), attester="tracker"))
    pos(wm, w, "B", 1.0)
    pos(wm, w, "A", 3.0)
    a = wh(wm, w, "box", "A", T)
    assert (a["status"], a["conflicts"], a["judgement"]) == (Status.DISPUTED, [], None)
    assert sorted(c["x"] is None for c in a["candidates"]) == [False, True]


def test_an_unverified_candidate_creates_no_compatibility(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    leaves(wm, w)
    pos(wm, w, "B", 1.0)
    pos(wm, w, "A", 11.0)
    a = wh(wm, w, "box", "A", T, limit=1)
    assert derived(a)["verified"] is False and derived(a)["x"] == (11.0, 11.0)      # overlaps, but unverified
    assert (a["status"], a["judgement"]) == (Status.UNKNOWN, None)
    assert wh(wm, w, "box", "A", T)["judgement"] == "compatible"                   # complete search: compared


def test_an_incomparable_statement_leaves_the_pairs_uncompared_so_no_label(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    pos(wm, w, "A", 11.0)
    assert wh(wm, w, "box", "A", T)["judgement"] == "compatible"
    pos(wm, w, "D", 1.0)                                                            # D is related to nothing
    a = wh(wm, w, "box", "A", T)
    assert (len(a["candidates"]), len(a["incomparable"]), a["judgement"]) == (2, 1, None)


def test_a_premise_disputed_candidate_is_compared_but_never_established_by_agreement(space):
    """D-32-2: a premise-disputed candidate with conditional coordinates takes part in the comparison, so the label
    can say `compatible`; the candidate and the answer stay DISPUTED (geometry never resolves a dispute)."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    d = deny_position(wm, w, "B", 1.0)
    wm.accept(pos(wm, w, "A", 11.0, attester="cam"))
    a = wh(wm, w, "box", "A", T)
    c = derived(a)
    assert (c["status"], c["x"], c["rule"]) == (Status.DISPUTED, (11.0, 11.0), None)
    assert a["judgement"] == "compatible" and a["status"] == Status.DISPUTED
    assert a["status"] not in ESTABLISHED and c["status"] not in ESTABLISHED
    assert dv_where(normalise(a)) == [] and d not in EV.ev_where(normalise(a))["supporting"]


def test_a_premise_disputed_candidate_that_disagrees_is_a_conflict(space):
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    pos(wm, w, "A", 20.0)
    a = wh(wm, w, "box", "A", T)
    assert (a["status"], a["judgement"], a["conflicts"]) == (Status.DISPUTED, "conflicting", [(0, 1)])


def test_compatibility_never_elevates_disputed_candidates(space):
    """Two agreeing candidates that are both disputed (a direct polarity dispute and a premise-disputed mapping):
    `compatible`, and every status stays DISPUTED, never INFERRED or ASSERTED."""
    wm, w = space
    link(wm, w, "A", "B", (10.0, 0.0, 0.0))
    pos(wm, w, "B", 1.0)
    deny_position(wm, w, "B", 1.0)
    pos(wm, w, "A", 11.0)
    deny_position(wm, w, "A", 11.0)
    a = wh(wm, w, "box", "A", T)
    assert a["judgement"] == "compatible"
    assert [c["status"] for c in a["candidates"]] == [Status.DISPUTED, Status.DISPUTED]
    assert a["status"] == Status.DISPUTED
    assert dv_where(normalise(a)) == []
