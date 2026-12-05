"""DI-35 part 35-C, alternatives (SD-CAU-2 (c); LABS-1.075 items 48-50, OD-4): `explain` reports initiates claims that
are not accepted in an additive `alternatives` list, with their actual judgement and status, under the same B-time rule,
and only within the reader's context (world, knowledge time, perspective). They are never explanations: an event is in
`initiated_by` or in `alternatives`, never both. Disposable databases only; both query paths.

Every test here fails at the 35-C inclusion revision (`3aa75d5`), which has no `alternatives` field."""

import pytest

from evaluation.loader import T, drop, load

OBJ = [f"k{i}" for i in range(1, 8)]


def acc(i, start, end, world="w"):
    return {"op": "account", "id": i, "world": world, "roles": {"location": "bay"}, "start": start, "end": end}


def held(i, k):
    return {"op": "attest", "id": i, "world": "w", "type": "classified-as", "roles": {"classified": k, "class": "sealed"},
            "start": "T2", "until_superseded": True}


def init(i, event, k, polarity=True, attester=None, accepted_by=None, world="w"):
    s = {"op": "claim_effect", "id": i, "world": world, "event": event, "kind": "initiates", "type": "classified-as",
         "roles": {"classified": k, "class": "sealed"}, "polarity": polarity}
    if attester:
        s["attester"] = attester
    if accepted_by:
        s["accepted_by"] = accepted_by
    return s


FX = {"id": "di35c-alternatives", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("inspector", "auditor")] +
    [{"op": "entity", "kind": "place", "id": "bay"}] +
    [{"op": "entity", "kind": "physical-object", "id": k} for k in OBJ] +
    [{"op": "entity", "kind": "category", "id": "sealed"}] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [held(f"h-{k}", k) for k in OBJ] +
    [acc("e-a", "T3", "T4"), acc("e-b", "T3", "T4"), acc("e-c", "T3", "T4"), acc("e-late", "T12", "T13"),
     acc("e-acc", "T3", "T4"), acc("e-dis", "T3", "T4"), acc("e-new", "T3", "T4"),
     # A1 unreviewed (the inspector's, accepted by nobody); A2 denied by the system
     init("ef-a", "e-a", "k1", attester="inspector"),
     init("ef-b", "e-b", "k2", polarity=False),
     # A3 an unreviewed claim about an event that certainly starts after T10
     init("ef-late", "e-late", "k3", attester="inspector"),
     # A4 an accepted claim and an unreviewed one about the same content
     init("ef-acc", "e-acc", "k4"), init("ef-c", "e-c", "k4", attester="inspector"),
     # A5 disputed: the system's claim against the auditor's accepted denial
     init("ef-dis", "e-dis", "k5"), init("ef-dis-aud", "e-dis", "k5", polarity=False, attester="auditor",
                                         accepted_by=["system"]),
     # A7 only in the hypothetical world p (where a statement is a stipulation)
     {"op": "world", "id": "p", "kind": "hypothetical", "base": "w", "branch_at": "T2"},
     acc("e-plan", "T3", "T4", world="p"), init("ef-plan", "e-plan", "k7", attester="inspector", world="p"),
     # A6 written after the mark m1
     {"op": "mark", "name": "m1"},
     init("ef-new", "e-new", "k6", attester="inspector")])}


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


def ex(wm, k, t, **kw):
    ans = wm.explain(kw.pop("world", "w"), "classified-as", {"classified": k, "class": "sealed"}, T(t), **kw)
    return ({e["event"]: e for e in ans["initiated_by"]}, {e["event"]: e for e in ans["alternatives"]})


def test_an_unreviewed_claim_is_an_alternative_not_an_explanation(wm):
    inits, alts = ex(wm, "k1", "T10")
    assert inits == {} and list(alts) == ["e-a"]
    assert alts["e-a"]["claim"] == "unreviewed" and alts["e-a"]["claimed_by"] == ["inspector"]
    assert alts["e-a"]["timing"] == "consistent" and "causes" not in alts["e-a"]


def test_a_denied_claim_is_an_alternative_with_its_status(wm):
    inits, alts = ex(wm, "k2", "T10")
    assert inits == {} and alts["e-b"]["claim"] == "denied"


def test_alternatives_follow_b_time(wm):
    assert ex(wm, "k3", "T10") == ({}, {})
    assert ex(wm, "k3", "T12")[1]["e-late"]["timing"] == "consistent"


def test_an_event_is_an_explanation_or_an_alternative_never_both(wm):
    inits, alts = ex(wm, "k4", "T10")
    assert list(inits) == ["e-acc"] and list(alts) == ["e-c"]


def test_a_disputed_claim_is_an_alternative(wm):
    inits, alts = ex(wm, "k5", "T10")
    assert inits == {} and alts["e-dis"]["claim"] == "disputed"


def test_alternatives_respect_knowledge_time(wm, L):
    assert ex(wm, "k6", "T10", as_of=L.marks["m1"])[1] == {}
    assert list(ex(wm, "k6", "T10")[1]) == ["e-new"]


def test_alternatives_respect_the_world(wm):
    # the claim exists only in p, so w reports nothing; in the hypothetical world p a statement is a stipulation, so
    # there it is accepted (STIPULATED) and is an explanation, not an alternative
    assert ex(wm, "k7", "T10") == ({}, {})
    inits, alts = ex(wm, "k7", "T10", world="p")
    assert list(inits) == ["e-plan"] and inits["e-plan"]["claim_status"].value == "STIPULATED" and alts == {}


def test_alternatives_respect_the_perspective(wm):
    # the inspector accepts its own claim: for the inspector it is an explanation, not an alternative
    inits, alts = ex(wm, "k1", "T10", perspective="inspector")
    assert list(inits) == ["e-a"] and alts == {}
