"""DI-35 part 35-A (LABS-1.075 items 28-35): causal claims (`causes`, `initiates`, `terminates`) are judged
independently of valid-time selection (SD-CAU-7) in causes_of, effects_of, changes and explain, while knowledge time,
acceptance, perspective, world and supersession still apply, and describes links stay judged at the reader's t
(D-OS-3). `changes` refuses an inverted window and answers an empty one with no transitions (SD-CAU-8). Disposable
databases only (wm-eval-*). Every database test runs on both query paths.

Defect tests (`test_defect_*`) fail at the DI-28 baseline (`4c4143f`): the claim was judged at t, so a claim whose
attestation interval excludes t was reported as ended, not yet effective or not established."""

from datetime import datetime, timezone

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import AttestationRecord, Window, verdict

# Descriptions d-1 .. d-12 (accounts over [T10, T11)) claim to cause d-b. Claim attestations, all by the system unless
# stated:
#   cc-bounded  d-1 -> d-b   [T1, T5)             cc-empty    d-2 -> d-b   [T3, T3) (explicitly empty)
#   cc-open     d-3 -> d-b   from T1 until superseded
#   cc-late     d-4 -> d-b   from T20 until superseded (begins after most questions)
#   cc-deny     d-5 -> d-b   a denial over [T1, T2)
#   cc-insp     d-7 -> d-b   by the inspector, [T1, T2), not accepted by the system
#   cc-old      d-8 -> d-b   superseded after @k2 by cc-corr (d-9 -> d-b)
#   cc-new      d-6 -> d-b   written after @k1
#   cc-plan     d-10 -> d-b  only in the hypothetical world p (branch_at T2)
#   cc-inst     d-11 -> d-b  an instant at T3 (written after loading: the fixture language has no instant claims)
#   cc-unknown  d-12 -> d-b  from T1, end unknown (likewise)
# Links (judged at t, D-OS-3): d-1 describes o-a from T1; d-b describes o-b from T12.
# Effects: d-1 initiates located-at(contractor, hall), claim attested over [T1, T5); the state is attested from T12.
DESCS = [f"d-{i}" for i in range(1, 13)] + ["d-b"]
FX = {"id": "di35a-claim-time", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("contractor", "inspector")] +
    [{"op": "entity", "kind": "place", "id": "hall"}] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in ("o-a", "o-b")] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "account", "id": d, "world": "w", "roles": {"location": "hall"}, "start": "T10", "end": "T11"}
     for d in DESCS] +
    [{"op": "describe_occurrence", "id": "lk-a", "world": "w", "description": "d-1", "occurrence": "o-a",
      "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-b", "world": "w", "description": "d-b", "occurrence": "o-b",
      "start": "T12", "until_superseded": True},
     {"op": "claim_cause", "id": "cc-bounded", "world": "w", "cause": "d-1", "effect": "d-b", "start": "T1",
      "end": "T5"},
     {"op": "claim_cause", "id": "cc-empty", "world": "w", "cause": "d-2", "effect": "d-b", "start": "T3",
      "end": "T3"},
     {"op": "claim_cause", "id": "cc-open", "world": "w", "cause": "d-3", "effect": "d-b", "start": "T1"},
     {"op": "claim_cause", "id": "cc-late", "world": "w", "cause": "d-4", "effect": "d-b", "start": "T20"},
     {"op": "claim_cause", "id": "cc-deny", "world": "w", "cause": "d-5", "effect": "d-b", "polarity": False,
      "start": "T1", "end": "T2"},
     {"op": "claim_cause", "id": "cc-insp", "world": "w", "cause": "d-7", "effect": "d-b", "start": "T1",
      "end": "T2", "attester": "inspector"},
     {"op": "claim_cause", "id": "cc-old", "world": "w", "cause": "d-8", "effect": "d-b", "start": "T1"},
     {"op": "claim_effect", "id": "ef-bounded", "world": "w", "event": "d-1", "kind": "initiates",
      "type": "located-at", "roles": {"located": "contractor", "place": "hall"}, "start": "T1", "end": "T5"},
     {"op": "attest", "id": "at-hall", "world": "w", "type": "located-at",
      "roles": {"located": "contractor", "place": "hall"}, "start": "T12", "until_superseded": True},
     {"op": "world", "id": "p", "kind": "hypothetical", "base": "w", "branch_at": "T2"},
     {"op": "claim_cause", "id": "cc-plan", "world": "p", "cause": "d-10", "effect": "d-b", "start": "T1",
      "end": "T2"},
     {"op": "mark", "name": "k1"},
     {"op": "claim_cause", "id": "cc-new", "world": "w", "cause": "d-6", "effect": "d-b", "start": "T1",
      "end": "T2"},
     {"op": "mark", "name": "k2"},
     {"op": "correct", "id": "cc-corr", "world": "w", "target": "cc-old", "type": "causes",
      "roles": {"cause": "d-9", "effect": "d-b"}, "start": "T1", "until_superseded": True}])}

TIMES = [T(x) for x in ("T2", "T4", "T15", "T25")]


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    wm = loaded.wm
    wm.claim_cause("w", "d-11", "d-b", start=T("T3"), instant=True, until_superseded=False, id="cc-inst")
    wm.claim_cause("w", "d-12", "d-b", start=T("T1"), until_superseded=False, id="cc-unknown")
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def causes(wm, effect, t, world="w", **kw):
    return {c["cause"]: c for c in wm.causes_of(world, effect, t, **kw)}


# ---- the timeless marker itself (item 31: valid-time filtering is bypassed, not satisfied) ------------------------------
def _rec(start, end, end_basis, polarity=True):
    w = (lambda x: None if x is None else Window(x, x))
    return AttestationRecord(id="a", content="c", ctype="causes", roles={}, params={}, polarity=polarity,
                             start=w(start), end=w(end), end_basis=end_basis, attester="s", basis="testimony",
                             stance="asserts", recorded_at=None, world="w", depth=0)


def test_timeless_verdict_ignores_every_interval_form():
    from worldmodel.semantics import TIMELESS      # new in 35-A (imported here so the baseline can collect)
    d = datetime(2026, 1, 1, tzinfo=timezone.utc)
    later = datetime(2026, 1, 2, tzinfo=timezone.utc)
    forms = [_rec(d, later, "stated"), _rec(d, d, "stated"), _rec(d, None, "instant"), _rec(d, None, "unknown"),
             _rec(d, None, "until-superseded"), _rec(later, None, "until-superseded")]
    for a in forms:
        assert verdict(a, TIMELESS) is True
    for a in forms:
        neg = _rec(a.start.earliest, a.end.earliest if a.end else None, a.end_basis, polarity=False)
        assert verdict(neg, TIMELESS) is False
    # the bounded and empty forms do decide differently at an ordinary t, so the marker is not a time inside them
    assert verdict(forms[0], later) is False and verdict(forms[1], d) is not True


def test_the_timeless_marker_is_not_a_time():
    from worldmodel.semantics import TIMELESS      # new in 35-A (imported here so the baseline can collect)
    with pytest.raises(TypeError):
        _ = TIMELESS < datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_claim_records_are_judged_in_a_timeless_context(L):
    from worldmodel.semantics import TIMELESS      # new in 35-A (imported here so the baseline can collect)
    recs = L.wm._contents("w", "d-b", ("causes",), TIMELESS)
    assert recs and all(r.context[1] is TIMELESS for r in recs)


# ---- causes_of (items 28, 29, 32) -------------------------------------------------------------------------------------
@pytest.mark.parametrize("cause, form", [("d-1", "bounded"), ("d-2", "explicitly empty"), ("d-4", "begins later")])
def test_defect_a_claim_is_accepted_whatever_t_its_attestation_interval_covers(wm, cause, form):
    for t in TIMES:
        assert causes(wm, "d-b", t)[cause]["judgement"] == "accepted", (form, t)


@pytest.mark.parametrize("cause, form", [("d-3", "until superseded"), ("d-11", "instant"), ("d-12", "unknown end")])
def test_open_and_instant_claims_are_accepted_at_every_t(wm, cause, form):
    for t in TIMES:
        assert causes(wm, "d-b", t)[cause]["judgement"] == "accepted", (form, t)


def test_defect_a_denial_denies_the_claim_at_every_t(wm):
    for t in TIMES:
        assert causes(wm, "d-b", t)["d-5"]["judgement"] == "denied", t


def test_claim_judgements_do_not_depend_on_t_while_occurrence_fields_do(wm):
    """The claim fields are the same at every t. The occurrence fields follow the links at t (D-OS-3): d-b describes
    o-b only from T12, so o-b appears among the occurrences at T25 and not at T4."""
    claim_fields = ("cause", "effect", "lifted", "judgement", "status", "claimed_by", "attestations")
    answers = [wm.causes_of("w", "d-b", t) for t in TIMES]
    views = [[{k: c[k] for k in claim_fields} for c in a] for a in answers]
    assert all(v == views[0] for v in views)
    occ = {t: causes(wm, "d-b", t)["d-1"]["occurrences"] for t in (T("T4"), T("T25"))}
    assert "o-b" not in occ[T("T4")] and "o-b" in occ[T("T25")]


# ---- the other restrictions still apply (items 8, 31) ------------------------------------------------------------------
def test_knowledge_time_still_applies(wm, L):
    assert "d-6" not in causes(wm, "d-b", T("T15"), as_of=L.marks["k1"])
    assert causes(wm, "d-b", T("T15"))["d-6"]["judgement"] == "accepted"


def test_perspective_and_acceptance_still_apply(wm):
    assert causes(wm, "d-b", T("T15"))["d-7"]["judgement"] == "unreviewed"
    assert causes(wm, "d-b", T("T15"), perspective="inspector")["d-7"]["judgement"] == "accepted"


def test_supersession_still_applies(wm, L):
    before = causes(wm, "d-b", T("T15"), as_of=L.marks["k2"])
    assert before["d-8"]["judgement"] == "accepted" and "d-9" not in before
    after = causes(wm, "d-b", T("T15"))
    assert after["d-9"]["judgement"] == "accepted"
    assert after["d-8"]["judgement"] == "superseded"


def test_world_restrictions_still_apply(wm):
    assert "d-10" not in causes(wm, "d-b", T("T15"))
    planned = causes(wm, "d-b", T("T15"), world="p")
    assert planned["d-10"]["judgement"] == "accepted"
    # inheritance is a world rule, not valid-time selection: the variant inherits only what began before branch_at
    assert planned["d-1"]["judgement"] == "accepted" and "d-4" not in planned


# ---- describes links stay judged at t (items 9, 34) ---------------------------------------------------------------------
def test_links_are_still_judged_at_t_while_the_claim_is_timeless(wm):
    early, late = causes(wm, "o-b", T("T4")), causes(wm, "o-b", T("T15"))
    assert "d-1" not in early                       # lk-b (d-b describes o-b) begins at T12: no bridge at T4
    entry = late["d-1"]                             # the claim's own interval [T1, T5) excludes T15: still lifted
    assert entry["judgement"] == "accepted" and entry["lifted"]
    assert [(v["side"], v["description"], v["state"]) for v in entry["lifted_via"]] == [
        ("effect", "d-b", "established"), ("cause", "d-1", "established")]
    assert wm.describes_link("w", "d-b", "o-b", T("T4"))["state"] == "not in effect"


# ---- effects_of, changes, explain (items 28, 33) ------------------------------------------------------------------------
def test_defect_effects_of_judges_the_effect_claim_timelessly(wm):
    for t in TIMES:
        (entry,) = wm.effects_of("w", "d-1", t)
        assert entry["claim"] == "accepted", t


def test_the_effect_state_is_judged_at_the_occurrence_time_not_the_claim_time(wm):
    """The claim's acceptance is timeless; the state change is judged at the event's own account times (T10, T11),
    whatever t is, and is not affected by the claim attestation's interval [T1, T5)."""
    states = [wm.effects_of("w", "d-1", t)[0]["state"] for t in TIMES]
    assert all(s == states[0] for s in states)
    assert states[0]["accepted_change"] is False      # the state is attested only from T12, after the event


def test_defect_changes_explains_with_a_claim_whose_interval_excludes_t2(wm):
    out = wm.changes("w", "contractor", T("T11"), T("T20"))
    exps = [e for tr in out["transitions"] for e in tr["explanations"]]
    assert [(e["event"], e["claim"]) for e in exps] == [("d-1", "accepted")]


def test_defect_explain_lists_an_initiator_whose_claim_interval_excludes_t(wm):
    out = wm.explain("w", "located-at", {"located": "contractor", "place": "hall"}, T("T15"))
    assert [(i["event"], i["claim"]) for i in out["initiated_by"]] == [("d-1", "accepted")]


# ---- changes windows (item 35, SD-CAU-8) ---------------------------------------------------------------------------------
def test_defect_changes_refuses_an_inverted_window(wm):
    with pytest.raises(ValueError, match="inverted"):
        wm.changes("w", "contractor", T("T20"), T("T11"))


def test_changes_with_an_empty_window_answers_no_transitions(wm):
    for t in (T("T11"), T("T12"), T("T20")):
        out = wm.changes("w", "contractor", t, t)
        assert out["transitions"] == [] and out["began"] == [] and out["ended"] == []
        assert isinstance(out["unchanged"], int)
