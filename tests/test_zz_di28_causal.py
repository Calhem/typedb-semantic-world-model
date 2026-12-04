"""DI-28 (LABS-1.074): causal applicability. A causal claim crosses between a description and an occurrence only
through describes links whose canonical judgement is ESTABLISHED, on every side the conclusion needs, and the lifted
answer cites those links with their own attestations. Disposable databases only (wm-eval-*): nothing here touches a
retained database.

The defect tests (`test_defect_*`) use only fields the DI-33 baseline (`a74f71f`) already returns, so they fail there
for the defect itself (LABS-1.074 item 49). Every test runs on both query paths."""

import pytest

from evaluation.loader import T, drop, load

# A small causal world. Occurrences have accepted existence over [T1, T30).
#   o-eff   described by d-eff (established, system), d-eff-alt (unreviewed, contractor)
#   o-c     described by d-c (established, a matcher's link the system accepted; an unreviewed duplicate by the
#           contractor)
# Causes stated between descriptions (all the system's own claims, so accepted):
#   cc-ok        d-c        -> d-eff       both links established: lifts
#   cc-nolink    d-nolink   -> d-eff       cause has no link (missing)
#   cc-denied    d-denied   -> d-eff       cause link denied (only an accepted denial)
#   cc-disputed  d-disputed -> d-eff       cause link asserted and denied, both accepted
#   cc-unrev     d-unrev    -> d-eff       cause link unreviewed (contractor)
#   cc-late      d-late     -> d-eff       cause link starts at T20 (not in effect at T15)
#   cc-empty     d-empty    -> d-eff       cause link explicitly empty [T1, T1)
#   cc-alt       d-c        -> d-eff-alt   effect-side link unreviewed: the competing description does not lift
#   cc-both      d-nolink   -> d-eff-dis   both sides bad: cause missing, effect link disputed
#   cc-effdis    d-c        -> d-eff-dis   effect side only: link of d-eff-dis to o-eff disputed
#   cc-occ       o-c        -> d-eff       an occurrence cause: only the effect side is needed
#   cc-pre       d-pre      -> d-eff       cause link accepted before @review, denied after
#   cc-new       d-new      -> d-eff       cause link written after @review
#   cc-persp     d-persp    -> d-eff       cause link by inspector, accepted by the system only
#   cc-inst      d-inst     -> d-eff       d-inst is an instant account; its link holds from T1 until superseded
OCC = ["o-eff", "o-c", "o-n", "o-d", "o-x", "o-u", "o-l", "o-e", "o-p", "o-new", "o-pe", "o-i"]
FX = {"id": "di28-causal", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("auditor", "contractor", "matcher", "inspector")] +
    [{"op": "entity", "kind": "place", "id": "hall"}] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in OCC] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "account", "id": d, "world": "w", "roles": {"location": "hall"}, "start": "T10", "end": "T11"}
     for d in ("d-eff", "d-eff-alt", "d-eff-dis", "d-c", "d-nolink", "d-denied", "d-disputed", "d-unrev", "d-late",
               "d-empty", "d-pre", "d-new", "d-persp")] +
    [{"op": "account", "id": "d-inst", "world": "w", "roles": {"location": "hall"}, "start": "T10"}] +
    [{"op": "declare_existence", "id": f"ex-{o}", "world": "w", "thing": o, "start": "T1", "end": "T30"}
     for o in OCC] +
    [{"op": "describe_occurrence", "id": "lk-eff", "world": "w", "description": "d-eff", "occurrence": "o-eff",
      "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-eff-alt", "world": "w", "description": "d-eff-alt", "occurrence": "o-eff",
      "start": "T1", "until_superseded": True, "attester": "contractor"},
     {"op": "describe_occurrence", "id": "lk-eff-dis", "world": "w", "description": "d-eff-dis",
      "occurrence": "o-eff", "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-eff-dis-deny", "world": "w", "description": "d-eff-dis",
      "occurrence": "o-eff", "polarity": False, "start": "T1", "until_superseded": True, "attester": "auditor",
      "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-c", "world": "w", "description": "d-c", "occurrence": "o-c",
      "start": "T1", "until_superseded": True, "attester": "matcher", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-c-dup", "world": "w", "description": "d-c", "occurrence": "o-c",
      "start": "T1", "until_superseded": True, "attester": "contractor"},
     {"op": "describe_occurrence", "id": "lk-denied", "world": "w", "description": "d-denied", "occurrence": "o-d",
      "polarity": False, "start": "T1", "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-disputed", "world": "w", "description": "d-disputed",
      "occurrence": "o-x", "start": "T1", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-disputed-deny", "world": "w", "description": "d-disputed",
      "occurrence": "o-x", "polarity": False, "start": "T1", "until_superseded": True, "attester": "auditor",
      "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-unrev", "world": "w", "description": "d-unrev", "occurrence": "o-u",
      "start": "T1", "until_superseded": True, "attester": "contractor"},
     {"op": "describe_occurrence", "id": "lk-late", "world": "w", "description": "d-late", "occurrence": "o-l",
      "start": "T20", "until_superseded": True},
     {"op": "describe_occurrence", "id": "lk-empty", "world": "w", "description": "d-empty", "occurrence": "o-e",
      "start": "T1", "end": "T1"},
     {"op": "describe_occurrence", "id": "lk-pre", "world": "w", "description": "d-pre", "occurrence": "o-p",
      "start": "T1", "until_superseded": True, "attester": "matcher", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-persp", "world": "w", "description": "d-persp", "occurrence": "o-pe",
      "start": "T1", "until_superseded": True, "attester": "inspector", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-inst", "world": "w", "description": "d-inst", "occurrence": "o-i",
      "start": "T1", "until_superseded": True}] +
    [{"op": "claim_cause", "id": cid, "world": "w", "cause": c, "effect": e} for cid, c, e in (
        ("cc-ok", "d-c", "d-eff"), ("cc-nolink", "d-nolink", "d-eff"), ("cc-denied", "d-denied", "d-eff"),
        ("cc-disputed", "d-disputed", "d-eff"), ("cc-unrev", "d-unrev", "d-eff"), ("cc-late", "d-late", "d-eff"),
        ("cc-empty", "d-empty", "d-eff"), ("cc-alt", "d-c", "d-eff-alt"), ("cc-both", "d-nolink", "d-eff-dis"),
        ("cc-effdis", "d-c", "d-eff-dis"), ("cc-occ", "o-c", "d-eff"), ("cc-pre", "d-pre", "d-eff"),
        ("cc-new", "d-new", "d-eff"), ("cc-persp", "d-persp", "d-eff"), ("cc-inst", "d-inst", "d-eff"))] +
    [{"op": "mark", "name": "review"},
     {"op": "accept", "id": "rej-lk-pre", "target": "lk-pre", "holder": "system", "verdict": "rejected"},
     {"op": "describe_occurrence", "id": "lk-pre-deny", "world": "w", "description": "d-pre", "occurrence": "o-p",
      "polarity": False, "start": "T1", "until_superseded": True, "attester": "auditor", "accepted_by": ["system"]},
     {"op": "describe_occurrence", "id": "lk-new", "world": "w", "description": "d-new", "occurrence": "o-new",
      "start": "T1", "until_superseded": True},
     # hypothetical worlds: one inherits everything, one denies the cause link of cc-ok
     {"op": "world", "id": "p-keep", "kind": "hypothetical", "base": "w", "branch_at": "T2"},
     {"op": "world", "id": "p-deny", "kind": "hypothetical", "base": "w", "branch_at": "T2"},
     {"op": "describe_occurrence", "id": "lk-c-plan-deny", "world": "p-deny", "description": "d-c",
      "occurrence": "o-c", "polarity": False, "start": "T1", "until_superseded": True},
     # effects, for SD-CAU-9: d-c (linked to o-c) and d-nolink (linked to nothing) both claim to initiate a state
     {"op": "claim_effect", "id": "ef-c", "world": "w", "event": "d-c", "kind": "initiates", "type": "located-at",
      "roles": {"located": "contractor", "place": "hall"}},
     {"op": "claim_effect", "id": "ef-nolink", "world": "w", "event": "d-nolink", "kind": "initiates",
      "type": "located-at", "roles": {"located": "contractor", "place": "hall"}},
     {"op": "attest", "id": "at-hall", "world": "w", "type": "located-at",
      "roles": {"located": "contractor", "place": "hall"}, "start": "T12", "until_superseded": True}])}

T15 = T("T15")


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


def causes(wm, effect, t=T15, **kw):
    return {(c["cause"], c["effect"]): c for c in wm.causes_of("w" if "world" not in kw else kw.pop("world"), effect,
                                                                  t, **kw)}


def att(L, step):
    return L.written[step][0]


# ---- the established control case (items 37, 46) ------------------------------------------------------------------
def test_established_links_on_both_sides_lift_and_are_cited_with_their_own_attestations(L, wm):
    c = causes(wm, "o-eff")
    e = c[("d-c", "d-eff")]
    assert (e["lifted"], e["level"], e["judgement"], e["applies"]) == (True, "description", "accepted", True)
    assert e["cause_occurrences"] == ["o-c"]
    via = {v["side"]: v for v in e["lifted_via"]}
    assert set(via) == {"effect", "cause"}
    assert (via["effect"]["description"], via["effect"]["occurrence"], via["effect"]["state"]) == (
        "d-eff", "o-eff", "established")
    assert (via["cause"]["description"], via["cause"]["occurrence"], via["cause"]["state"]) == (
        "d-c", "o-c", "established")
    # the links' own attestations, never the claim's: lk-eff, and lk-c (accepted), not the unreviewed duplicate
    assert via["effect"]["support"] == [att(L, "lk-eff")]
    assert via["cause"]["support"] == [att(L, "lk-c")]
    dup = att(L, "lk-c-dup")
    assert {a["attestation"]: a["acceptance"] for a in via["cause"]["attestations"]}[dup] == "unreviewed"
    claim = {a["attestation"] for a in e["attestations"]}
    assert claim == {att(L, "cc-ok")} and not claim & {i for v in via.values() for i in v["support"]}


def test_an_occurrence_cause_needs_only_the_effect_side_link(L, wm):
    e = causes(wm, "o-eff")[("o-c", "d-eff")]
    assert (e["lifted"], e["level"], e["applies"]) == (True, "mixed", True)
    assert [v["side"] for v in e["lifted_via"]] == ["effect"]


# ---- each non-established link on the cause side (items 20-22, 38, 39) ---------------------------------------------
@pytest.mark.parametrize("cause", ["d-nolink", "d-denied", "d-disputed", "d-unrev", "d-late", "d-empty"])
def test_defect_a_cause_description_without_an_established_link_does_not_lift(L, wm, cause):
    c = causes(wm, "o-eff")
    assert (cause, "d-eff") not in c
    assert ("d-c", "d-eff") in c                         # the control still lifts in the same answer


@pytest.mark.parametrize("cause,state", [("d-nolink", "missing"), ("d-denied", "denied"), ("d-disputed", "disputed"),
                                         ("d-unrev", "unreviewed"), ("d-late", "not in effect"),
                                         # an explicitly empty [T1, T1) link: the judgement layer gives UNKNOWN
                                         # (end unknown) after T1, so "not established"; never an instant, never lifts
                                         ("d-empty", "not established")])
def test_each_link_state_is_reported_distinctly(L, wm, cause, state):
    occ = {"d-nolink": "o-n", "d-denied": "o-d", "d-disputed": "o-x", "d-unrev": "o-u", "d-late": "o-l",
           "d-empty": "o-e"}[cause]
    r = wm.describes_link("w", cause, occ, T15)
    assert r["state"] == state
    if state == "denied":                                 # a denial decides it: never support for a lift
        assert r["support"] == [att(L, "lk-denied")]
    if state == "disputed":
        assert {a["attestation"] for a in r["attestations"]} == {att(L, "lk-disputed"), att(L, "lk-disputed-deny")}


# ---- the effect side, and both sides (item 39) --------------------------------------------------------------------
def test_defect_an_effect_description_whose_link_is_disputed_does_not_lift(L, wm):
    c = causes(wm, "o-eff")
    assert ("d-c", "d-eff-dis") not in c                  # effect side disputed, cause side established
    assert ("d-nolink", "d-eff-dis") not in c             # both sides fail


def test_competing_descriptions_of_one_occurrence_lift_only_through_the_established_one(L, wm):
    c = causes(wm, "o-eff")
    assert ("d-c", "d-eff") in c
    assert ("d-c", "d-eff-alt") not in c                  # its link to o-eff is only the contractor's (unreviewed)
    assert wm.describes_link("w", "d-eff-alt", "o-eff", T15)["state"] == "unreviewed"


# ---- the claim itself is preserved; no negative is inferred (items 23-26, 41, 48) ---------------------------------
def test_an_accepted_claim_that_cannot_be_lifted_stays_at_the_description_level(L, wm):
    d = causes(wm, "d-eff")
    for cause in ("d-nolink", "d-denied", "d-disputed", "d-unrev", "d-late", "d-empty"):
        e = d[(cause, "d-eff")]
        assert (e["lifted"], e["level"], e["judgement"], e["lifted_via"]) == (False, "description", "accepted", None)


def test_unsupported_lifting_gives_no_negative_causal_conclusion(L, wm):
    c = causes(wm, "o-eff")
    # nothing is reported about the unliftable claims at the occurrence level: no entry, so no denial, no
    # applies False and no "did not cause"
    assert all(e["judgement"] != "denied" and e["applies"] is not False for e in c.values())
    assert {k for k in c} == {("d-c", "d-eff"), ("o-c", "d-eff"), ("d-persp", "d-eff"), ("d-new", "d-eff"),
                              ("d-inst", "d-eff")}


def test_no_unestablished_link_is_cited_as_support(L, wm):
    bad = {att(L, s) for s in ("lk-c-dup", "lk-denied", "lk-disputed", "lk-disputed-deny", "lk-unrev", "lk-late",
                               "lk-empty", "lk-eff-alt", "lk-eff-dis", "lk-eff-dis-deny", "lk-pre", "lk-pre-deny")}
    for effect in ("o-eff", "d-eff", "o-c"):
        for e in causes(wm, effect).values():
            for v in e["lifted_via"] or []:
                assert v["state"] == "established" and not set(v["support"]) & bad


# ---- knowledge time, perspectives and worlds (items 42-44) --------------------------------------------------------
def test_defect_a_link_rejected_and_denied_after_review_lifts_before_and_not_after(L, wm):
    before = causes(wm, "o-eff", as_of=L.at("@review"))
    assert before[("d-pre", "d-eff")]["lifted"] is True
    assert ("d-pre", "d-eff") not in causes(wm, "o-eff")
    assert wm.describes_link("w", "d-pre", "o-p", T15)["state"] in ("denied", "disputed")


def test_a_link_recorded_after_review_lifts_only_from_then(L, wm):
    assert ("d-new", "d-eff") not in causes(wm, "o-eff", as_of=L.at("@review"))
    assert wm.describes_link("w", "d-new", "o-new", T15, as_of=L.at("@review"))["state"] == "missing"
    assert causes(wm, "o-eff")[("d-new", "d-eff")]["lifted"] is True


def test_perspectives_with_different_acceptance_lift_differently(L, wm):
    assert causes(wm, "o-eff")[("d-persp", "d-eff")]["lifted"] is True             # the system accepted lk-persp
    assert wm.describes_link("w", "d-persp", "o-pe", T15, perspective="contractor")["state"] == "unreviewed"
    assert ("d-persp", "d-eff") not in causes(wm, "o-eff", perspective="contractor")


def test_hypothetical_worlds_inherit_or_override_the_links(L, wm):
    assert causes(wm, "o-eff", world="p-keep")[("d-c", "d-eff")]["lifted"] is True
    assert wm.describes_link("p-deny", "d-c", "o-c", T15)["state"] != "established"
    assert ("d-c", "d-eff") not in causes(wm, "o-eff", world="p-deny")
    assert causes(wm, "o-eff")[("d-c", "d-eff")]["lifted"] is True                 # the base world is unchanged


# ---- DI-33 representations (items 33, 45) -------------------------------------------------------------------------
def test_an_instant_account_lifts_through_its_established_link(L, wm):
    e = causes(wm, "o-eff")[("d-inst", "d-eff")]
    assert e["lifted"] is True and e["cause_occurrences"] == ["o-i"]
    assert wm.interval("w", "d-inst")[2].end_basis == "instant"


def test_an_explicitly_empty_link_is_not_treated_as_an_instant():
    from evaluation.loader import T as t_
    from worldmodel.judgement import ContentJudgement, Judgement, ENDED
    from worldmodel.dynamics import link_state
    rec = ContentJudgement(("describes", (), ()), ("w", t_("T15"), None, "system"), Judgement.NOT_HOLDING, (ENDED,))
    assert link_state(rec) == "not in effect"
    assert link_state(None) == "missing"


INST_FX = {"id": "di28-instant-link", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "place", "id": "hall"}] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in ("o-a", "o-b")] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "account", "id": d, "world": "w", "roles": {"location": "hall"}, "start": "T10", "end": "T11"}
     for d in ("d-a", "d-b")] +
    [{"op": "declare_existence", "id": f"ex-{o}", "world": "w", "thing": o, "start": "T1", "end": "T30"}
     for o in ("o-a", "o-b")] +
    [{"op": "describe_occurrence", "id": "lk-b", "world": "w", "description": "d-b", "occurrence": "o-b",
      "start": "T1", "until_superseded": True},
     {"op": "claim_cause", "id": "cc-ab", "world": "w", "cause": "d-a", "effect": "d-b"}])}


@pytest.fixture(scope="module")
def LI(driver):
    loaded = load(INST_FX, driver)
    loaded.written["lk-a-instant"] = [loaded.wm.attest("w", "describes", {"description": "d-a", "occurrence": "o-a"},
                                                       start=T("T12"), instant=True)]
    yield loaded
    drop(loaded)


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_an_instant_link_holds_only_at_its_instant(LI, selective):
    wm = LI.wm
    wm.selective = selective
    try:
        assert wm.describes_link("w", "d-a", "o-a", T("T12"))["state"] == "established"
        assert wm.describes_link("w", "d-a", "o-a", T15)["state"] != "established"      # never open-ended
        assert ("d-a", "d-b") not in causes(wm, "o-b")
        lifted = causes(wm, "o-b", t=T("T12"))[("d-a", "d-b")]
        assert lifted["lifted"] is True
        assert {v["side"]: v["support"] for v in lifted["lifted_via"]}["cause"] == LI.written["lk-a-instant"]
    finally:
        wm.selective = True


# ---- SD-CAU-9: effects_of and changes carry occurrence status and applies ------------------------------------------
def test_effect_claims_carry_occurrence_status_and_applies(L, wm):
    e = wm.effects_of("w", "d-c", T15)
    assert e and all(x["occurrence_status"] == {"o-c": "accepted"} and x["applies"] is True for x in e)
    n = wm.effects_of("w", "d-nolink", T15)
    assert n and all(x["occurrence_status"] == {} and x["applies"] is True for x in n)


def test_changes_explanations_carry_occurrence_status_and_applies(L, wm):
    ch = wm.changes("w", "contractor", T("T11"), T15)
    exps = [x for tr in ch["transitions"] for x in tr["explanations"]]
    assert exps
    for x in exps:
        assert set(x) >= {"occurrence_status", "applies"}
        assert set(x["occurrence_status"]) == set(x["occurrences"])
