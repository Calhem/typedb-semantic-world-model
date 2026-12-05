"""DI-35 part 35-B (LABS-1.075 items 36-44): `effects_of.state.accepted_change` comes from the canonical world-state
transitions of `changes()` (SD-CAU-1, SD-CAU-6), and the additive `transitions` field reports them with their window,
timing, attribution and the events that explain them. Three things stay independent: the outcome changed, the effect
claim is accepted, and a particular occurrence caused the change (never concluded). Disposable databases only; both
query paths.

Defect tests (`test_defect_*`) fail at the 35-A revision (`e435d5b`), where `accepted_change` compared the judged
states at the event's start and end."""

import pytest

from evaluation.loader import T, drop, load

CATS = ["cat-oiled", "cat-cracked", "cat-sealed", "cat-full", "cat-empty", "cat-open", "cat-hot", "cat-late"]
OBJ = ["k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8", "k9"]


def cls(k, c):
    return {"classified": k, "class": c}


def acc(i, start, end, attester=None):
    s = {"op": "account", "id": i, "world": "w", "roles": {"location": "bay"}, "start": start, "end": end}
    if attester:
        s["attester"] = attester
    return s


def eff(i, event, roles, polarity=True, attester=None, typ="classified-as"):
    s = {"op": "claim_effect", "id": i, "world": "w", "event": event, "kind": "initiates", "type": typ,
         "roles": roles, "polarity": polarity}
    if attester:
        s["attester"] = attester
        s["accepted_by"] = ["system"]
    return s


def deny(i, roles, start, end, typ="classified-as"):
    return {"op": "deny", "id": i, "world": "w", "type": typ, "roles": roles, "start": start, "end": end}


def att(i, roles, start, end=None, typ="classified-as"):
    s = {"op": "attest", "id": i, "world": "w", "type": typ, "roles": roles, "start": start}
    if end is None:
        s["until_superseded"] = True
    else:
        s["end"] = end
    return s


FX = {"id": "di35b-change", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("auditor", "p7")] +
    [{"op": "entity", "kind": "place", "id": x} for x in ("bay", "hall", "yard")] +
    [{"op": "entity", "kind": "physical-object", "id": k} for k in OBJ] +
    [{"op": "entity", "kind": "category", "id": c} for c in CATS] +
    [{"op": "world", "id": "w", "kind": "actual"},
     # S1 UNKNOWN -> held (C-012 pattern): nothing decides k1 oiled before T8; the event is T7 to T8
     acc("e-unk", "T7", "T8"), eff("ef-unk", "e-unk", cls("k1", "cat-oiled")), att("at-unk", cls("k1", "cat-oiled"), "T8"),
     # S2 delayed: denied until T14, held from T14; the event is T10 to T11
     acc("e-del", "T10", "T11"), eff("ef-del", "e-del", cls("k2", "cat-cracked")),
     deny("dn-del", cls("k2", "cat-cracked"), "T1", "T14"), att("at-del", cls("k2", "cat-cracked"), "T14"),
     # S3 already established before the event: denied until T3, held from T3; the event is T10 to T11
     acc("e-pre", "T10", "T11"), eff("ef-pre", "e-pre", cls("k3", "cat-sealed")),
     deny("dn-pre", cls("k3", "cat-sealed"), "T1", "T3"), att("at-pre", cls("k3", "cat-sealed"), "T3"),
     # S4 competing initiators: two events claim the one transition at T8
     acc("e-c1", "T5", "T6"), acc("e-c2", "T6", "T7"),
     eff("ef-c1", "e-c1", cls("k4", "cat-full")), eff("ef-c2", "e-c2", cls("k4", "cat-full")),
     deny("dn-c", cls("k4", "cat-full"), "T1", "T8"), att("at-c", cls("k4", "cat-full"), "T8"),
     # S5 a denied claim beside a real change
     acc("e-den", "T5", "T6"), eff("ef-den", "e-den", cls("k5", "cat-empty"), polarity=False),
     deny("dn-den", cls("k5", "cat-empty"), "T1", "T8"), att("at-den", cls("k5", "cat-empty"), "T8"),
     # S6 an uncertain transition window [T6, T8] around the event's start T7
     acc("e-win", "T7", "T8"), eff("ef-win", "e-win", cls("k6", "cat-open")),
     deny("dn-win", cls("k6", "cat-open"), "T1", ["T6", "T8"]), att("at-win", cls("k6", "cat-open"), ["T6", "T8"]),
     # S7 an ambiguous attribution: the claim fits two activations (T5 and T9); the event is T4 to T4h15
     acc("e-amb", "T4", "T4h15"), eff("ef-amb", "e-amb", cls("k7", "cat-open")),
     deny("dn-amb1", cls("k7", "cat-open"), "T1", "T5"), att("at-amb1", cls("k7", "cat-open"), "T5", "T6"),
     deny("dn-amb2", cls("k7", "cat-open"), "T6", "T9"), att("at-amb2", cls("k7", "cat-open"), "T9"),
     # S8 a transition into DISPUTED: denied until T6, then an accepted assertion against an accepted denial
     acc("e-dis", "T5", "T6"), eff("ef-dis", "e-dis", cls("k8", "cat-hot")),
     deny("dn-dis", cls("k8", "cat-hot"), "T1", "T6"), att("at-dis", cls("k8", "cat-hot"), "T6"),
     {"op": "deny", "id": "dn-dis-aud", "world": "w", "type": "classified-as", "roles": cls("k8", "cat-hot"),
      "start": "T6", "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     # S9 A, UNKNOWN, B != A (SD-CAU-6): p7 in the hall until T5, nothing until T8, in the yard from T8
     acc("e-move", "T4", "T5"),
     eff("ef-move", "e-move", {"located": "p7", "place": "yard"}, typ="located-at"),
     att("at-hall", {"located": "p7", "place": "hall"}, "T1", "T5", typ="located-at"),
     att("at-yard", {"located": "p7", "place": "yard"}, "T8", typ="located-at")])}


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


def one(wm, event, t):
    (entry,) = wm.effects_of("w", event, T(t))
    return entry


# ---- UNKNOWN -> held is not a change (items 37) -------------------------------------------------------------------------
def test_defect_unknown_to_held_is_not_an_accepted_change(wm):
    e = one(wm, "e-unk", "T10")
    assert e["claim"] == "accepted"
    assert e["state"]["before"].holds is None and e["state"]["after"].holds is True   # judged states, unchanged
    assert e["state"]["accepted_change"] is False
    assert [(tr["category"], tr["timing"]) for tr in e["transitions"]] == [("judgement", "consistent")]


# ---- delayed effects (item 40) ----------------------------------------------------------------------------------------
def test_defect_a_delayed_effect_is_an_accepted_change(wm):
    e = one(wm, "e-del", "T15")
    assert e["state"]["accepted_change"] is True
    (tr,) = e["transitions"]
    assert tr["category"] == "world-state" and tr["timing"] == "consistent" and tr["attribution"] == "unique"


def test_a_delayed_effect_is_not_yet_a_change_before_it_happens(wm):
    e = one(wm, "e-del", "T12")
    assert e["state"]["accepted_change"] is False and e["transitions"] == []


# ---- already established before the event (item 44) -------------------------------------------------------------------
def test_an_outcome_established_before_the_event_is_no_change_by_it(wm):
    e = one(wm, "e-pre", "T15")
    assert e["state"]["accepted_change"] is False and e["transitions"] == []


# ---- competing initiators and the three independent propositions (items 41, 42, 44) ------------------------------------
def test_competing_initiators_each_see_the_change_and_neither_is_made_the_cause(wm):
    for ev in ("e-c1", "e-c2"):
        e = one(wm, ev, "T10")
        assert e["claim"] == "accepted" and e["state"]["accepted_change"] is True
        (tr,) = e["transitions"]
        assert tr["explained_by"] == ["e-c1", "e-c2"]
        assert "cause" not in e and "caused" not in tr


def test_defect_a_denied_claim_beside_a_real_change(wm):
    e = one(wm, "e-den", "T10")
    assert e["claim"] == "denied"
    assert e["state"]["accepted_change"] is True          # the outcome changed: independent of the claim
    (tr,) = e["transitions"]
    assert tr["attribution"] is None and tr["explained_by"] == []


# ---- uncertainty (item 43) -------------------------------------------------------------------------------------------
def test_an_uncertain_transition_window_around_the_start_is_not_established(wm):
    e = one(wm, "e-win", "T10")
    assert e["state"]["accepted_change"] is False
    (tr,) = e["transitions"]
    assert tr["category"] == "world-state" and tr["timing"] == "unresolved"


def test_defect_an_ambiguous_attribution_is_kept_and_the_change_counts(wm):
    e = one(wm, "e-amb", "T10")
    assert e["state"]["accepted_change"] is True
    assert sorted(tr["attribution"] for tr in e["transitions"]) == ["ambiguous", "ambiguous"]


def test_a_transition_into_dispute_is_not_an_accepted_change(wm):
    e = one(wm, "e-dis", "T10")
    assert e["state"]["accepted_change"] is False
    # changes() reports a content as begun only when it becomes held; a move into DISPUTED is not a beginning, so no
    # transition is reported, and the dispute stays visible in the judged state after the event (ambiguity kept)
    assert e["transitions"] == []
    assert e["state"]["after"].status.value == "DISPUTED"


# ---- SD-CAU-6: A, UNKNOWN, B != A is one world-state transition (item 38) ---------------------------------------------
def test_defect_an_unknown_gap_between_different_accepted_states_is_one_world_state_change(wm):
    e = one(wm, "e-move", "T10")
    assert e["state"]["accepted_change"] is True
    (tr,) = e["transitions"]
    assert tr["category"] == "world-state" and tr["window"] == (T("T5"), T("T8"))


# ---- SD-CAU-1's reserved entry field `attribution` (gaps.md) ---------------------------------------------------------
def test_entry_attribution_summarises_this_events_claim(wm):
    assert one(wm, "e-del", "T15")["attribution"] == "unique"
    assert one(wm, "e-amb", "T10")["attribution"] == "ambiguous"
    assert one(wm, "e-den", "T10")["attribution"] is None        # a denied claim explains nothing
    assert one(wm, "e-pre", "T15")["attribution"] is None        # no transition after the event
    for ev in ("e-c1", "e-c2"):                                  # competing initiators: each attributed, neither caused
        assert one(wm, ev, "T10")["attribution"] == "unique"
