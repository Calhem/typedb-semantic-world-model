"""DI-29 parts 29-A, 29-B, 29-C and 29-G (LABS-1.077 items 38-41, 47, 51-56): provenance of the causal readers. Every
field is additive: no existing field changes value. Provenance is reported, never inferred from the presence of an
attestation: `claim_support` and `support` list only deciding attestations, `attestations` lists every one with its
acceptance, and an alternative never carries support.

- 29-A `explain`: `attestations` on `initiated_by` and `alternatives`; `claim_support` on `initiated_by` only.
- 29-B `changes`: `attestations` and `claim_support` on explanations (SD-CAU-4); each state side cites its deciding
  attestations by what they say (`sides`: {for, against}), so a state that does not hold cites the denial (DX-13).
- 29-C `effects_of`: each transition's `support` (the outcome's attestations deciding the state the transition enters
  in the claimed direction) and `sides`; `changes` began/ended entries carry the same `sides`.
- 29-G: `links_considered` on causes_of, effects_of, explain initiators and changes explanations: every describes link
  the reader judged, with its state (DI-28), after DI-39.

Defect tests (`test_defect_*`) read the new fields and fail at the preceding revision, where they are missing. Both
query paths. Disposable databases only (wm-eval-*)."""

import pytest

from evaluation.loader import T, drop, load

OBJ = ["k1", "k4", "k5", "k8", "k9", "k10"]


def acc(i, start, end, world="w"):
    return {"op": "account", "id": i, "world": world, "roles": {"location": "bay"}, "start": start, "end": end}


def content(k):
    return {"classified": k, "class": "sealed"}


def effect(i, event, k, kind="initiates", polarity=True, attester=None, accepted_by=None):
    s = {"op": "claim_effect", "id": i, "world": "w", "event": event, "kind": kind, "type": "classified-as",
         "roles": content(k), "polarity": polarity}
    if attester:
        s["attester"] = attester
    if accepted_by:
        s["accepted_by"] = accepted_by
    return s


FX = {"id": "di29-causal", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("inspector", "auditor")] +
    [{"op": "entity", "kind": "place", "id": "bay"}, {"op": "entity", "kind": "category", "id": "sealed"}] +
    [{"op": "entity", "kind": "physical-object", "id": k} for k in OBJ] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in ("o-acc", "o-dis", "o-cause")] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    # states: k4, k8, k9 hold from T2; k8's assertion ends at T6 and the system denies it from T6 (holds -> does not
    # hold); k9 is denied by
    # the auditor from T6, accepted (holds -> disputed); k10 holds from T4 (after e-init starts)
    [{"op": "attest", "id": f"h-{k}", "world": "w", "type": "classified-as", "roles": content(k), "start": "T2",
      "until_superseded": True} for k in ("k4", "k9")] +
    [{"op": "attest", "id": "h-k8", "world": "w", "type": "classified-as", "roles": content("k8"), "start": "T2",
      "end": "T6"}] +
    [{"op": "deny", "id": "deny-k8", "world": "w", "type": "classified-as", "roles": content("k8"), "start": "T6",
      "until_superseded": True},
     {"op": "deny", "id": "deny-k9", "world": "w", "type": "classified-as", "roles": content("k9"), "start": "T6",
      "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "attest", "id": "att-k10", "world": "w", "type": "classified-as", "roles": content("k10"), "start": "T4",
      "until_superseded": True}] +
    [acc("e-acc", "T1", "T1h12"), acc("e-c", "T1", "T1h12"), acc("e-a", "T3", "T4"), acc("e-dis", "T3", "T4"),
     acc("e-term", "T5", "T6"), acc("e-init", "T3", "T4"), acc("e-cause", "T1", "T1h06")] +
    [effect("ef-acc", "e-acc", "k4"), effect("ef-c", "e-c", "k4", attester="inspector"),
     effect("ef-a", "e-a", "k1", attester="inspector"),
     effect("ef-dis", "e-dis", "k5"),
     effect("ef-dis-aud", "e-dis", "k5", polarity=False, attester="auditor", accepted_by=["system"]),
     effect("ef-term", "e-term", "k8", kind="terminates"), effect("ef-init", "e-init", "k10")] +
    # describes links of e-acc: one established, one disputed; one of the cause
    [{"op": "describe_occurrence", "id": "lk-acc", "world": "w", "description": "e-acc", "occurrence": "o-acc",
      "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-dis", "world": "w", "description": "e-acc", "occurrence": "o-dis",
      "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-dis-deny", "world": "w", "description": "e-acc", "occurrence": "o-dis",
      "polarity": False, "start": "T1", "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-cause", "world": "w", "description": "e-cause", "occurrence": "o-cause",
      "start": "T1", "until_superseded": True},
     {"op": "declare_existence", "id": "ex-acc", "world": "w", "thing": "o-acc", "start": "T1", "end": "T30"},
     {"op": "claim_cause", "id": "cc", "world": "w", "cause": "e-cause", "effect": "e-acc"},
     {"op": "mark", "name": "m1"},
     effect("ef-new", "e-a", "k1", attester="auditor")])}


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


def ex(wm, k, t="T10", **kw):
    a = wm.explain("w", "classified-as", content(k), T(t), **kw)
    return {e["event"]: e for e in a["initiated_by"]}, {e["event"]: e for e in a["alternatives"]}


def att_ids(entries):
    return sorted(x["attestation"] for x in entries)


def track(wm, k, t1="T3", t2="T10"):
    (tr,) = wm.changes("w", k, T(t1), T(t2))["transitions"]
    return tr


# ---- 29-A: explain -------------------------------------------------------------------------------------------------
def test_defect_initiating_claims_cite_their_attestations(wm, L):
    inits, _ = ex(wm, "k4")
    e = inits["e-acc"]
    assert att_ids(e["attestations"]) == ids(L, "ef-acc") and e["claim_support"] == ids(L, "ef-acc")
    assert e["attestations"][0]["acceptance"] == "accepted"


def test_alternatives_cite_attestations_and_never_support(wm, L):
    _, alts = ex(wm, "k4")
    a = alts["e-c"]
    assert att_ids(a["attestations"]) == ids(L, "ef-c") and a["attestations"][0]["acceptance"] == "unreviewed"
    assert "claim_support" not in a and "causes" not in a


def test_a_disputed_claim_lists_both_sides_as_an_alternative(wm, L):
    _, alts = ex(wm, "k5")
    got = {x["attestation"]: x["polarity"] for x in alts["e-dis"]["attestations"]}
    assert got == {ids(L, "ef-dis")[0]: True, ids(L, "ef-dis-aud")[0]: False}


def test_knowledge_time_bounds_the_attestations(wm, L):
    _, alts = ex(wm, "k1")
    assert att_ids(alts["e-a"]["attestations"]) == ids(L, "ef-a", "ef-new")
    _, alts = ex(wm, "k1", as_of=L.marks["m1"])
    assert att_ids(alts["e-a"]["attestations"]) == ids(L, "ef-a")


def test_29a_changes_no_existing_explain_field(wm):
    inits, alts = ex(wm, "k4")
    assert inits["e-acc"]["claim"] == "accepted" and inits["e-acc"]["timing"] == "consistent"
    assert alts["e-c"]["claim"] == "unreviewed"


# ---- 29-B: changes -------------------------------------------------------------------------------------------------
def test_defect_a_state_that_does_not_hold_cites_the_denial(wm, L):
    tr = track(wm, "k8")
    assert tr["before"]["holds"] is True and tr["after"]["holds"] is False
    assert tr["after"]["support"] == []                                # unchanged (additive correction)
    # the ended assertion's end and the denial both decide that it no longer holds (the answer's own support)
    assert tr["after"]["sides"] == {"for": [], "against": ids(L, "deny-k8", "h-k8")}
    assert tr["before"]["sides"] == {"for": ids(L, "h-k8"), "against": []}


def test_a_disputed_state_cites_both_sides(wm, L):
    tr = track(wm, "k9")
    assert tr["after"]["sides"] == {"for": ids(L, "h-k9"), "against": ids(L, "deny-k9")}


def test_defect_changes_explanations_cite_their_attestations(wm, L):
    tr = track(wm, "k8")
    (e,) = tr["explanations"]
    assert e["event"] == "e-term" and att_ids(e["attestations"]) == ids(L, "ef-term")
    assert e["claim_support"] == ids(L, "ef-term")
    (ended,) = wm.changes("w", "k8", T("T3"), T("T10"))["ended"]
    assert att_ids(ended["claimed_events"][0]["attestations"]) == ids(L, "ef-term")


def test_only_accepted_claims_explain_so_no_alternative_attestation_is_cited(wm, L):
    for tr in wm.changes("w", "k4", T("T1"), T("T10"))["transitions"]:
        for e in tr["explanations"]:
            assert e["event"] != "e-c"


# ---- 29-C: effects_of transitions ----------------------------------------------------------------------------------
def test_defect_an_initiation_cites_the_outcome_attestation(wm, L):
    (entry,) = wm.effects_of("w", "e-init", T("T10"))
    (tr,) = entry["transitions"]
    assert tr["support"] == ids(L, "att-k10")
    assert tr["sides"]["after"]["for"] == ids(L, "att-k10") and tr["sides"]["before"] == {"for": [], "against": []}


def test_a_termination_cites_what_decides_that_it_no_longer_holds(wm, L):
    (entry,) = wm.effects_of("w", "e-term", T("T10"))
    (tr,) = entry["transitions"]
    assert tr["support"] == ids(L, "deny-k8", "h-k8")      # the denial and the ended assertion's end
    assert tr["sides"]["before"]["for"] == ids(L, "h-k8")
    assert tr["sides"]["after"] == {"for": [], "against": ids(L, "deny-k8", "h-k8")}


def test_29c_changes_no_existing_effects_of_field(wm):
    (entry,) = wm.effects_of("w", "e-term", T("T10"))
    assert entry["state"]["accepted_change"] is True and entry["claim"] == "accepted"   # k8 holds, then does not


# ---- 29-G: links considered ----------------------------------------------------------------------------------------
def states(reports):
    return {(r["side"], r["description"], r["occurrence"]): r["state"] for r in reports}


def test_defect_effects_of_lists_every_link_it_judged(wm):
    (entry,) = wm.effects_of("w", "e-acc", T("T10"))
    assert states(entry["links_considered"]) == {("event", "e-acc", "o-acc"): "established",
                                                 ("event", "e-acc", "o-dis"): "disputed"}
    assert entry["occurrence_status"] == {"o-acc": "accepted"}           # unchanged: established links only


def test_explain_initiators_list_the_links_judged(wm):
    inits, alts = ex(wm, "k4")
    assert states(inits["e-acc"]["links_considered"]) == {("event", "e-acc", "o-acc"): "established",
                                                          ("event", "e-acc", "o-dis"): "disputed"}
    assert "links_considered" not in alts["e-c"]


def test_causes_of_lists_both_sides(wm):
    (c,) = [c for c in wm.causes_of("w", "e-acc", T("T10")) if c["cause"] == "e-cause"]
    assert states(c["links_considered"]) == {("cause", "e-cause", "o-cause"): "established",
                                             ("effect", "e-acc", "o-acc"): "established",
                                             ("effect", "e-acc", "o-dis"): "disputed"}
    assert c["lifted"] is False


def test_lifted_claims_list_the_bridge_links(wm):
    lifted = [c for c in wm.causes_of("w", "o-acc", T("T10")) if c["cause"] == "e-cause"]
    (c,) = lifted
    assert c["lifted"] is True
    got = states(c["links_considered"])
    assert got[("effect", "e-acc", "o-acc")] == "established" and got[("cause", "e-cause", "o-cause")] == "established"


def test_a_considered_link_is_never_established_by_being_listed(wm):
    (entry,) = wm.effects_of("w", "e-acc", T("T10"))
    dis = [r for r in entry["links_considered"] if r["occurrence"] == "o-dis"]
    assert dis[0]["judgement"] != "established" and "o-dis" not in entry["occurrence_status"]
