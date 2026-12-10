"""Evaluator revision e2-r2 (LABS-1.078; specification docs/stage-e/labs-1078/e2-r2/specification.md): every rule's
positive and negative controls (§2), on synthetic answers shaped like the readers' output; that no rule switched on
gives the frozen extraction; the R-8 refusals and their limits; the R-9 schedule on revisions with and without each
capability; attribution; and that the frozen evaluators and their freezes are unchanged. No database.

The controls use synthetic answers only: no recorded corpus answer is scored under r2 before the freeze (LABS-1.078
items 73-74, 94). The corpus questions each rule touches are reported by the first scored run."""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import worldmodel  # noqa: E402
from evaluation.e2 import evidence as F  # noqa: E402
from evaluation.e2 import score as FS  # noqa: E402
from evaluation.e2.check import read_fixtures, read_questions  # noqa: E402
from evaluation.e2.readers import READERS as FROZEN_READERS, documented_refusal  # noqa: E402
from evaluation.e2r2 import check as C, readers as RD, score as S  # noqa: E402
from evaluation.e2r2.evidence import EVIDENCE_RULES, RULE_READERS, extract  # noqa: E402

ALL = frozenset(EVIDENCE_RULES)
NONE = frozenset()


def roles(reader, answer, rules=ALL):
    ev = extract(reader, answer, rules)
    return {r: set(ev[r]) for r in ("supporting", "conflicting", "alternative")}


def att(i, acceptance="accepted", polarity=True):
    return {"attestation": i, "attester": "system", "polarity": polarity, "basis": "testimony", "stance": "asserts",
            "acceptance": acceptance}


def link(side, sup, atts, state="established"):
    return {"side": side, "description": f"a-{side}", "occurrence": f"o-{side}", "state": state,
            "judgement": "accepted" if state == "established" else state, "status": "ASSERTED", "support": sup,
            "attestations": atts}


def lifted(judgement="accepted", applies=True, via=None, considered=None):
    return {"cause": "a-surge", "effect": "a-trip", "level": "description", "lifted": True, "applies": applies,
            "lifted_via": via, "links_considered": considered or [], "judgement": judgement, "status": "ASSERTED",
            "attestations": [att("cc-surge")]}


# ---- null rule set ---------------------------------------------------------------------------------------------------
SAMPLES = {
    "causes_of": [[lifted(via=[link("cause", ["dl-surge"], [att("dl-surge"), att("dl-dup", "unreviewed")])])]],
    "where": [{"status": "DISPUTED", "candidates": [
        {"x": [1, 1], "status": "DISPUTED", "verified": True, "position_support": ["deny", "pos"],
         "position_sides": {"for": ["pos"], "against": ["deny"]},
         "chain": [{"support": ["rf"], "disputed": False, "sides": {"for": ["rf"], "against": []}}]}]}],
    "poses": [[{"status": "DISPUTED", "support": ["den", "pos"], "conflicts": [],
                "sides": {"for": ["pos"], "against": ["den"]}}]],
    "frame_info": [{"parents": [{"status": "DISPUTED", "support": ["a", "b"], "sides": {"for": ["a"], "against": ["b"]}}],
                    "children": [{"status": "ASSERTED", "support": ["c"], "sides": {"for": ["c"], "against": []}}]}],
    "calibration_status": [{"judgement": "established", "support": ["cal-a"], "certificates": [
        {"certificate": "a", "judgement": "established", "evidence": [att("cal-a")]},
        {"certificate": "b", "judgement": "not yet effective", "evidence": [att("cal-b")]}]}],
    "changes": [{"transitions": [{"before": {"status": "ASSERTED", "holds": False, "support": [], "conflicts": [],
                                             "sides": {"for": [], "against": ["deny-full"]}},
                                  "after": {"status": "ASSERTED", "holds": True, "support": ["att-full"],
                                            "conflicts": [], "sides": {"for": ["att-full"], "against": []}},
                                  "explanations": [{"attestations": [att("ce-fill")], "claim_support": ["ce-fill"]}]}]}],
    "effects_of": [[{"claim": "accepted", "attestations": [att("ce-crack")], "state": {},
                     "transitions": [{"support": ["att-crack"], "sides": {}, "category": "world-state"}]}]],
    "explain": [{"holds": {"status": "ASSERTED", "support": ["att-jam"]},
                 "initiated_by": [{"event": "e-jam", "claim": "accepted", "causes": [],
                                   "attestations": [att("ce-jam")], "claim_support": ["ce-jam"]}],
                 "alternatives": [{"event": "e-kick", "claim": "unreviewed",
                                   "attestations": [att("ce-kick", "unreviewed")]}]}],
    "measurement_calibration": [[{"attestation": "m1", "usable": True, "attested": {
        "judgement": "expired", "support": ["cal-a"], "certificates": [
            {"certificate": "a", "judgement": "expired", "evidence": [att("cal-a")]},
            {"certificate": "b", "judgement": "not yet effective", "evidence": [att("cal-b")]}]}}]],
    "compare_measurements": [{"measurements": [{"attestation": "m1", "disputed_by": ["d1"]},
                                               {"attestation": "m2", "disputed_by": []}],
                              "status": "DISPUTED", "pairs": [],
                              "denials": [{"attestation": "d1", "acceptance": "accepted",
                                                        "polarity": False, "denies": ["m1"]}],
                              "alternatives": [], "statements": [{"attestation": "d1"}]}],
    "measurements": [[{"attestation": "d1", "kind": "statement", "polarity": False, "acceptance": "accepted",
                       "usable": False, "denies": ["m1"]}]],
}


@pytest.mark.parametrize("reader", sorted(SAMPLES))
def test_no_rule_is_exactly_the_frozen_extraction(reader):
    for a in SAMPLES[reader]:
        assert F.as_lists(extract(reader, a, NONE)) == F.as_lists(F.EXTRACTORS[reader](a))


@pytest.mark.parametrize("rule", EVIDENCE_RULES)
def test_each_rule_changes_only_its_own_readers(rule):
    for reader, answers in SAMPLES.items():
        for a in answers:
            if reader not in RULE_READERS[rule]:
                assert F.as_lists(extract(reader, a, frozenset({rule}))) == F.as_lists(F.EXTRACTORS[reader](a))


def test_readers_without_a_rule_use_the_frozen_extractor():
    for reader in set(F.EXTRACTORS) - set().union(*RULE_READERS.values()):
        for a in SAMPLES.get(reader, []):
            assert F.as_lists(RD.READERS[reader].evidence(a)) == F.as_lists(F.EXTRACTORS[reader](a))


# ---- R-1 -------------------------------------------------------------------------------------------------------------
def test_r1_established_links_support_an_accepted_applying_lifted_claim():
    a = [lifted(via=[link("effect", ["dl-trip"], [att("dl-trip")]), link("cause", ["dl-surge"], [att("dl-surge")])])]
    r = roles("causes_of", a)
    assert {"dl-trip", "dl-surge", "cc-surge"} <= r["supporting"]


def test_n1_an_unreviewed_listed_attestation_is_alternative_never_supporting():
    via = [link("cause", ["lk-breaker"], [att("lk-breaker"), att("lk-breaker-dup", "unreviewed")])]
    considered = [link("cause", ["lk-breaker"], [att("lk-breaker"), att("lk-breaker-dup", "unreviewed")])]
    r = roles("causes_of", [lifted(via=via, considered=considered)])
    assert "lk-breaker" in r["supporting"]
    assert "lk-breaker-dup" not in r["supporting"] and "lk-breaker-dup" in r["alternative"]


@pytest.mark.parametrize("state", ["disputed", "missing", "denied"])
def test_n1_a_link_not_established_cites_nothing(state):
    r = roles("causes_of", [lifted(via=[link("cause", ["dl-x"], [att("dl-x")], state=state)])])
    assert "dl-x" not in r["supporting"] | r["conflicting"]


@pytest.mark.parametrize("judgement,applies", [("disputed", True), ("unreviewed", True), ("accepted", False),
                                               ("accepted", None), ("denied", True)])
def test_n1_a_claim_that_does_not_rest_cites_no_link_support(judgement, applies):
    r = roles("causes_of", [lifted(judgement, applies, via=[link("cause", ["dl-x"], [att("dl-x")])])])
    assert "dl-x" not in r["supporting"]


@pytest.mark.parametrize("via", [None, "not a list", [], {"description": "a-x", "occurrence": "o-x"},
                                 [{"description": "a-x", "occurrence": "o-x"}], [{"state": "established"}],
                                 [{"state": "established", "support": "dl-x"}]])
def test_r1_falls_back_without_lifted_via(via):
    a = [lifted(via=via)]
    assert F.as_lists(extract("causes_of", a)) == F.as_lists(F.ev_causes_of(a))


def test_n1_listing_fields_are_never_read():
    considered = [link("cause", ["lk-a"], [att("lk-a"), att("lk-b", "unreviewed")])]
    a = [lifted(via=[link("cause", ["dl-x"], [att("dl-x")])], considered=considered)]
    cited = set().union(*roles("causes_of", a).values())
    assert not {"lk-a", "lk-b"} & cited


def test_n1_an_id_supporting_and_listed_unaccepted_in_the_same_link_is_reported():
    a = [lifted(via=[link("cause", ["dl-x"], [att("dl-x", "unreviewed")])])]
    assert ["[0].lifted_via[0]", "dl-x"] in F.alternatives_as_support(F.as_lists(extract("causes_of", a)))


def test_r1_ignores_an_entry_that_is_not_lifted():
    a = [{**lifted(via=[link("cause", ["dl-x"], [att("dl-x")])]), "lifted": False}]
    assert "dl-x" not in roles("causes_of", a)["supporting"]


# ---- R-2 -------------------------------------------------------------------------------------------------------------
def where(*cands, **top):
    return {"status": "DISPUTED", "candidates": list(cands), "conflicts": [], "conflict_details": [],
            "incomparable": [], "alternatives": [], **top}


def disputed_candidate(**over):
    c = {"x": [1.2, 1.2], "status": "DISPUTED", "verified": True, "position_support": ["deny-rod", "pos-rod"],
         "position_sides": {"for": ["pos-rod"], "against": ["deny-rod"]},
         "chain": [{"support": ["rf"], "disputed": False, "sides": {"for": ["rf"], "against": []}}],
         "search": {"verified": True, "inconsistent": []}}
    c.update(over)
    return c


def test_r2_a_polarity_disputed_candidate_splits_by_its_sides_and_its_undisputed_chain_supports():
    r = roles("where", where(disputed_candidate()))
    assert r["supporting"] == {"pos-rod", "rf"} and r["conflicting"] == {"deny-rod"}


def test_r2_r1_made_every_id_of_a_disputed_candidate_conflicting():
    r = roles("where", where(disputed_candidate()), NONE)
    assert r["conflicting"] == {"pos-rod", "deny-rod", "rf"} and not r["supporting"]


def test_n2_a_sides_id_listed_as_alternative_is_reported_alternative_as_support():
    ev = F.as_lists(extract("where", where(disputed_candidate(), alternatives=["pos-rod"])))
    assert ["candidates[0]", "pos-rod"] in F.alternatives_as_support(ev)
    ev = F.as_lists(extract("where", where(disputed_candidate(), incomparable=[{"support": ["rf"]}])))
    assert ["candidates[0]", "rf"] in F.alternatives_as_support(ev)


@pytest.mark.parametrize("over", [
    {"status": "ASSERTED"},                                               # not disputed
    {"verified": None},                                                   # unverified: alternative
    {"x": None},                                                          # no position (CL-8)
    {"position_sides": {"for": ["pos-rod"], "against": []}},             # no denial: not a polarity dispute
    {"search": {"verified": True, "inconsistent": [{"support": ["z"]}]}},  # chains that disagree
    {"position_sides": None}, {"position_sides": {"for": "pos-rod", "against": []}},
    {"position_sides": {"for": [1], "against": ["deny-rod"]}}, {"position_sides": ["pos-rod"]},
    {"chain": [{"support": ["rf"], "disputed": False}]}, {"chain": [{"support": ["rf"], "sides": "x"}]},
    {"chain": None}])
def test_n2_outside_a_well_formed_polarity_dispute_where_is_r1(over):
    a = where(disputed_candidate(**over))
    assert F.as_lists(extract("where", a)) == F.as_lists(F.ev_where(a))


def test_n2_a_side_of_a_verified_conflict_pair_is_r1():
    a = where(disputed_candidate(), disputed_candidate(position_support=["p2"],
                                                       position_sides={"for": ["p2"], "against": ["deny-rod"]}),
              conflicts=[[0, 1]], conflict_details=[{"pair": [0, 1], "unverified": False}])
    assert F.as_lists(extract("where", a)) == F.as_lists(F.ev_where(a))


def test_r2_a_disputed_chain_step_keeps_r1():
    c = disputed_candidate(chain=[{"support": ["rf", "rf-deny"], "disputed": True,
                                   "sides": {"for": ["rf"], "against": ["rf-deny"]}}])
    r = roles("where", where(c))
    assert {"rf", "rf-deny"} <= r["conflicting"] and "rf" not in r["supporting"]


def test_r2_only_the_polarity_candidate_changes_others_keep_r1():
    other = {"x": [3, 3], "status": "ASSERTED", "verified": True, "position_support": ["p3"], "chain": []}
    a = where(disputed_candidate(), other)
    ev = F.as_lists(extract("where", a))
    assert ["candidates[1]", "supporting", "p3"] in ev["entries"]


def test_r2_poses_polarity_dispute():
    r = roles("poses", SAMPLES["poses"][0])
    assert r["supporting"] == {"pos"} and r["conflicting"] == {"den"}


@pytest.mark.parametrize("e", [
    {"status": "DISPUTED", "support": ["a", "b"]},                                         # no sides
    {"status": "ASSERTED", "support": ["a"], "sides": {"for": ["a"], "against": ["z"]}},   # not disputed
    {"status": "DISPUTED", "support": ["a", "b"], "conflicts": ["c"],                       # a slot dispute (rivals)
     "sides": {"for": ["a"], "against": ["b"]}},
    {"status": "DISPUTED", "support": ["a", "b"], "sides": {"for": ["a", "b"], "against": []}},
    {"status": "DISPUTED", "support": ["a", "b"], "sides": {"for": "a", "against": ["b"]}}])
def test_n2_poses_outside_a_well_formed_polarity_dispute_is_r1(e):
    assert F.as_lists(extract("poses", [e])) == F.as_lists(F.ev_poses([e]))


def test_n2_frame_info_keeps_r1():
    a = SAMPLES["frame_info"][0]
    assert F.as_lists(extract("frame_info", a)) == F.as_lists(F.ev_frame_info(a))


# ---- R-3 -------------------------------------------------------------------------------------------------------------
def test_r3_a_justified_negative_side_rests_on_its_denial():
    r = roles("changes", SAMPLES["changes"][0])
    assert r["supporting"] == {"deny-full", "att-full"}


def test_n3_explanations_are_never_cited():
    assert "ce-fill" not in set().union(*roles("changes", SAMPLES["changes"][0]).values())


@pytest.mark.parametrize("side", [
    {"status": "UNKNOWN", "holds": None, "support": [], "sides": {"for": [], "against": ["deny"]}},
    {"status": "NOT_YET_KNOWN", "holds": False, "support": [], "sides": {"for": [], "against": ["deny"]}},
    {"status": "ASSERTED", "holds": False, "support": [], "sides": {"for": ["x"], "against": ["deny"]}},
    {"status": "ASSERTED", "holds": False, "support": [], "sides": {"for": [], "against": []}},
    {"status": "ASSERTED", "holds": True, "support": ["a"], "sides": {"for": ["a"], "against": ["deny"]}},
    {"status": "ASSERTED", "holds": False, "support": [], "sides": {"for": [], "against": "deny"}},
    {"status": "ASSERTED", "holds": False, "support": [], "sides": ["deny"]},
    {"holds": False, "support": [], "sides": {"for": [], "against": ["deny"]}}])
def test_n3_only_a_justified_negative_cites_its_denial(side):
    a = {"transitions": [{"before": side, "after": {}}]}
    assert "deny" not in roles("changes", a)["supporting"]


def test_r3_a_disputed_side_keeps_r1():
    a = {"transitions": [{"before": {"status": "DISPUTED", "holds": None, "support": ["a"], "conflicts": [],
                                     "sides": {"for": ["a"], "against": ["d"]}}}]}
    assert F.as_lists(extract("changes", a)) == F.as_lists(F.ev_changes(a))


def test_r3_falls_back_without_sides():
    a = {"transitions": [{"before": {"status": "ASSERTED", "holds": False, "support": []}}]}
    assert F.as_lists(extract("changes", a)) == F.as_lists(F.ev_changes(a))


# ---- R-4 -------------------------------------------------------------------------------------------------------------
def test_r4_world_state_transition_support_of_an_accepted_claim_in_its_own_component():
    ev = F.as_lists(extract("effects_of", SAMPLES["effects_of"][0]))
    assert ["[0].transitions[0]", "supporting", "att-crack"] in ev["entries"]


@pytest.mark.parametrize("claim", ["unreviewed", "disputed", "denied", "rejected", None])
def test_n4_a_transition_of_a_claim_not_accepted_cites_nothing(claim):
    a = copy.deepcopy(SAMPLES["effects_of"][0])
    a[0]["claim"] = claim
    assert "att-crack" not in set().union(*roles("effects_of", a).values())


@pytest.mark.parametrize("tr", [{"support": ["att-crack"], "category": "judgement"},
                                {"support": ["att-crack"]}, {"support": "att-crack", "category": "world-state"},
                                {"category": "world-state"}, "not a dict"])
def test_n4_only_a_well_formed_world_state_transition_is_cited(tr):
    a = copy.deepcopy(SAMPLES["effects_of"][0])
    a[0]["transitions"] = [tr]
    assert "att-crack" not in roles("effects_of", a)["supporting"]


def test_r4_falls_back_without_transitions():
    for t in (None, "x", []):
        a = [{"claim": "accepted", "attestations": [att("ce-crack")], "state": {}, "transitions": t}]
        assert F.as_lists(extract("effects_of", a)) == F.as_lists(F.ev_effects_of(a))


# ---- R-5 -------------------------------------------------------------------------------------------------------------
def test_r5_an_initiating_claim_supports_and_alternatives_stay_alternative():
    r = roles("explain", SAMPLES["explain"][0])
    assert {"att-jam", "ce-jam"} <= r["supporting"]
    assert "ce-kick" in r["alternative"] and "ce-kick" not in r["supporting"] | r["conflicting"]


def test_n5_an_accepted_attestation_in_alternatives_is_still_only_alternative():
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["alternatives"][0] = {"event": "e-kick", "claim": "disputed",
                            "attestations": [att("ce-kick"), att("ce-kick-deny", polarity=False)]}
    r = roles("explain", a)
    assert {"ce-kick", "ce-kick-deny"} <= r["alternative"]
    assert not {"ce-kick", "ce-kick-deny"} & (r["supporting"] | r["conflicting"])


def test_n5_an_unaccepted_entry_of_an_initiator_is_alternative_in_the_same_component():
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["initiated_by"][0]["attestations"].append(att("ce-jam", "unreviewed"))
    ev = F.as_lists(extract("explain", a))
    assert ["initiated_by[0]", "ce-jam"] in F.alternatives_as_support(ev)


@pytest.mark.parametrize("claim", ["unreviewed", "disputed", "rejected", None])
def test_n5_claim_support_of_an_initiator_not_accepted_is_not_supporting(claim):
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["initiated_by"][0]["claim"] = claim
    r = roles("explain", a)
    assert "ce-jam" not in r["supporting"] and "ce-jam" in r["alternative"]


def test_n5_an_id_in_claim_support_and_in_alternatives_is_reported():
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["alternatives"][0]["attestations"].append(att("ce-jam", "unreviewed"))
    assert ["initiated_by[0]", "ce-jam"] in F.alternatives_as_support(F.as_lists(extract("explain", a)))


@pytest.mark.parametrize("cs", [None, "ce-jam", [1], {"ce-jam": 1}])
def test_r5_falls_back_without_well_formed_claim_support(cs):
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["initiated_by"][0]["claim_support"] = cs
    del a["alternatives"]
    assert F.as_lists(extract("explain", a)) == F.as_lists(F.ev_explain(a))


def test_r5_nested_causes_keep_r1():
    a = copy.deepcopy(SAMPLES["explain"][0])
    a["initiated_by"][0]["causes"] = [lifted(via=[link("cause", ["dl-x"], [att("dl-x")])])]
    assert "dl-x" not in set().union(*roles("explain", a).values())


# ---- R-6 -------------------------------------------------------------------------------------------------------------
def test_r6_the_accepted_claim_of_a_not_yet_effective_certificate_supports():
    r = roles("measurement_calibration", SAMPLES["measurement_calibration"][0])
    assert {"cal-a", "cal-b"} <= r["supporting"]
    assert "cal-b" not in roles("measurement_calibration", SAMPLES["measurement_calibration"][0], NONE)["supporting"]


def test_r6_an_established_overall_judgement_with_a_not_yet_effective_renewal():
    r = roles("calibration_status", SAMPLES["calibration_status"][0])
    assert r["supporting"] == {"cal-a", "cal-b"}


def test_n6_an_unaccepted_entry_stays_alternative_and_expired_adds_nothing():
    a = copy.deepcopy(SAMPLES["measurement_calibration"][0])
    a[0]["attested"]["certificates"][1]["evidence"] = [att("cal-b", "unreviewed")]
    r = roles("measurement_calibration", a)
    assert "cal-b" in r["alternative"] and "cal-b" not in r["supporting"]
    b = copy.deepcopy(SAMPLES["measurement_calibration"][0])
    b[0]["attested"]["certificates"][1]["judgement"] = "expired"
    assert F.as_lists(extract("measurement_calibration", b)) == F.as_lists(F.ev_measurement_calibration(b))


def test_n6_a_disputed_overall_judgement_is_the_frozen_branch():
    a = copy.deepcopy(SAMPLES["measurement_calibration"][0])
    a[0]["attested"]["judgement"] = "disputed"
    assert F.as_lists(extract("measurement_calibration", a)) == F.as_lists(F.ev_measurement_calibration(a))


@pytest.mark.parametrize("certs", [None, "x", ["x"], [{"certificate": "b"}],
                                   [{"certificate": "b", "judgement": "not yet effective", "evidence": "cal-b"}]])
def test_n6_malformed_certificates_are_r1(certs):
    a = {**SAMPLES["calibration_status"][0], "certificates": certs}
    try:
        expected = F.as_lists(F.ev_calibration_status(a))
    except Exception as e:                                     # the frozen extractor raises: r2 raises the same way
        with pytest.raises(type(e)):
            extract("calibration_status", a)
        return
    assert F.as_lists(extract("calibration_status", a)) == expected


# ---- R-7 -------------------------------------------------------------------------------------------------------------
def test_r7_an_accepted_denial_of_a_listed_measurement_conflicts():
    assert "d1" in roles("compare_measurements", SAMPLES["compare_measurements"][0])["conflicting"]


@pytest.mark.parametrize("change", [
    {"status": "ASSERTED"},
    {"denials": [{"attestation": "d1", "acceptance": "accepted", "polarity": False, "denies": []}]},
    {"denials": [{"attestation": "d1", "acceptance": "accepted", "polarity": False, "denies": ["m1"]}],
     "measurements": [{"attestation": "m1", "disputed_by": []}]},
    {"denials": None}, {"denials": "d1"}, {"denials": [{"acceptance": "accepted"}]}])
def test_n7_only_an_accepted_denial_disputing_a_listed_measurement_in_a_disputed_answer_conflicts(change):
    a = {**SAMPLES["compare_measurements"][0], **change}
    assert "d1" not in roles("compare_measurements", a)["conflicting"]


def test_n7_an_unaccepted_denial_is_alternative():
    a = copy.deepcopy(SAMPLES["compare_measurements"][0])
    a["denials"][0]["acceptance"] = "unreviewed"
    r = roles("compare_measurements", a)
    assert "d1" in r["alternative"] and "d1" not in r["conflicting"]


def test_n7_the_measurements_reader_keeps_r1():
    a = SAMPLES["measurements"][0]
    assert F.as_lists(extract("measurements", a)) == F.as_lists(F.ev_measurements(a))
    assert "d1" not in roles("measurements", a)["conflicting"]


# ---- malformed input: never an exception where r1 gives none ---------------------------------------------------------
JUNK = [None, "x", 3, [], {}, [None], [{"x": 1}], {"a": [1, None]}]


@pytest.mark.parametrize("reader", sorted(SAMPLES))
def test_malformed_answers_raise_only_where_the_frozen_extractor_raises(reader):
    for j in JUNK:
        try:
            F.EXTRACTORS[reader](j)
        except Exception:
            continue
        extract(reader, j)                                    # must not raise when r1 does not

# ---- R-8 -------------------------------------------------------------------------------------------------------------
def refusal(template, exc):
    return documented_refusal(RD.READERS[template], exc)


def test_r8_the_documented_refusals_are_recognised():
    ref = refusal("changes", ValueError("changes: t1 (2026-11-07 09:00:00+00:00) is after t2 (2026-11-03 09:00:00+00:00);"
                                        " the window (t1, t2] must not be inverted"))
    assert ref.name == "inverted-window" and ref.established
    assert refusal("holds", worldmodel.IncompleteContentError("office-holding", ["class"], ["class", "classified"])
                   ).name == "incomplete-content"
    assert refusal("value_at", worldmodel.SlotQuestionError("located-at", "half-specified", "located", None)
                   ).name == "half-specified-slot"


@pytest.mark.parametrize("template,exc", [
    ("changes", ValueError("changes: the window must not be inverted")),
    ("changes", ValueError("t1 is after t2")),
    ("changes", KeyError("changes: t1 (a) is after t2 (b); the window (t1, t2] must not be inverted")),
    ("changes", TypeError("changes: t1 (a) is after t2 (b); the window (t1, t2] must not be inverted")),
    ("changes", RuntimeError("TypeDBDriverException: [TSV7] Query error")),
    ("holds", ValueError("'office-holding' content needs its mandatory role(s) 'class' (mandatory: ['class']): the "
                         "question is malformed (SD-CORE-1; nothing answered)")),
    ("value_at", ValueError("'located-at': key_role='located', value_role=None name no declared functional slot "
                            "(half-specified; give both key_role and value_role, or neither; nothing answered)")),
    ("holds", worldmodel.SlotQuestionError("located-at", "half-specified", "located", None)),
    ("value_at", worldmodel.IncompleteContentError("office-holding", ["class"], ["class"])),
    ("effects_of", worldmodel.IncompleteContentError("office-holding", ["class"], ["class"])),
    ("value_at", worldmodel.SlotQuestionError("office-holding", "no-declared-slot", "holder", "office")),
    ("holds", ValueError("x content needs its mandatory role(s) 'class'")),
])
def test_n8_other_exceptions_stay_execution_errors(template, exc):
    assert refusal(template, exc) is None


def test_n8_r8_adds_refusals_only_to_three_templates_and_keeps_the_frozen_ones():
    for n, r in RD.READERS.items():
        frozen = FROZEN_READERS[n].refusals
        assert r.refusals[len(r.refusals) - len(frozen):] == frozen
        if n not in ("changes", "holds", "value_at"):
            assert r.refusals == frozen


def test_r8_a_revision_without_the_classes_adds_no_refusal(monkeypatch):
    monkeypatch.delattr(worldmodel, "SlotQuestionError")
    assert RD._optional("SlotQuestionError", "x", "y", "z") is None


def refused_run(name, message, step="s1"):
    return {"run": {"ms": 1.0, "steps": [{"step": step, "reader": "changes", "params": {}, "ms": 1.0,
                                           "answer": {"refused": True, "refusal": name, "established": True,
                                                      "message": message},
                                           "cited": F.as_lists(F.Ev()), "derivations": []}]}}


def test_r8_without_r8_a_refusal_is_the_execution_error_r1_records():
    msg = "ValueError: changes: t1 (a) is after t2 (b); the window (t1, t2] must not be inverted"
    p = S.path_as(refused_run("inverted-window", msg), frozenset())
    assert p["run"]["error"] == {"step": "s1", "message": msg}
    assert "answer" not in p["run"]["steps"][0]
    assert S.path_as(refused_run("inverted-window", msg), frozenset({"R-8"}))["run"].get("error") is None
    # a frozen refusal (not R-8) is never converted
    assert "error" not in S.path_as(refused_run("unknown-role", "UnknownRoleError: x"), frozenset())["run"]


def test_r8_a_refusal_on_a_step_that_does_not_expect_one_stays_incorrect():
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "plan": [
        {"step": "s1", "reader": "changes", "params": {}, "expected": {"transitions": []}}]}
    msg = "ValueError: changes: t1 (a) is after t2 (b); the window (t1, t2] must not be inverted"
    sel = refused_run("inverted-window", msg)
    rec = S.score(q, sel, sel, {}, set(), 5.0)
    assert not rec["correct"] and "unexpected-refusal" in rec["failures"]
    assert rec["r1"]["failures"] == ["execution-error"]


def test_r8_a_step_expecting_a_refusal_is_correct_only_under_r8():
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "plan": [
        {"step": "s1", "reader": "changes", "params": {}, "expected": {"refused": True}}]}
    msg = "ValueError: changes: t1 (a) is after t2 (b); the window (t1, t2] must not be inverted"
    sel = refused_run("inverted-window", msg)
    rec = S.score(q, sel, sel, {}, set(), 5.0)
    assert rec["correct"] and rec["agreement"] == "agree"
    assert not rec["r1"]["correct"] and rec["r1"]["agreement"] == "consistent-failure"
    assert set(rec["attribution"].values()) == {"R-8"}


# ---- attribution -----------------------------------------------------------------------------------------------------
def step(reader, answer):
    return {"step": "s1", "reader": reader, "params": {}, "ms": 1.0, "answer": answer,
            "cited": F.as_lists(F.EXTRACTORS[reader](answer)), "derivations": []}


def test_every_difference_is_attributed_to_the_rule_that_makes_it():
    a = SAMPLES["explain"][0]
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "required_evidence": ["att-jam", "ce-jam"],
         "admissible_evidence": ["att-jam", "ce-jam"], "plan": [{"step": "s1", "reader": "explain", "params": {}}]}
    sel = {"run": {"ms": 1.0, "steps": [step("explain", a)]}}
    names = {i: i for i in ("att-jam", "ce-jam", "ce-kick")}
    rec = S.score(q, sel, sel, names, set(names), 5.0)
    assert rec["r1"]["failures"] == ["missing-evidence"] and rec["failures"] == []
    assert rec["attribution"] and set(rec["attribution"].values()) == {"R-5"}


def test_a_difference_two_rules_make_together_is_attributed_to_the_combination():
    base = {"supporting": {"cited": [], "recall": 0.0}}
    now = {"supporting": {"cited": ["a", "b"], "recall": 1.0}}
    single = {"R-1": {"supporting": {"cited": ["a"], "recall": 0.5}},
              "R-5": {"supporting": {"cited": ["b"], "recall": 0.5}}}
    out = S.attribute(base, now, single, lambda rules: now if rules == {"R-1", "R-5"} else base)
    assert out["+supporting.cited='a'"] == "R-1" and out["+supporting.cited='b'"] == "R-5"
    assert out["+supporting.recall=1.0"] == "R-1+R-5"


def test_an_unexplained_difference_is_unattributed():
    base = {"correct": False}
    now = {"correct": True}
    out = S.attribute(base, now, {"R-1": base, "R-2": base}, lambda rules: base)
    assert set(out.values()) == {"unattributed"}
    out = S.attribute(base, now, {"R-1": now, "R-2": now}, lambda rules: base)
    assert set(out.values()) == {"unattributed"}              # two rules each claim it, and together they do not


def test_a_fact_two_rules_each_make_is_attributed_to_their_combination_when_it_reproduces():
    base = {"supporting": {"cited": [], "recall": 0.0}}
    now = {"supporting": {"cited": ["a", "b"], "recall": 1.0}}
    single = {"R-1": {"supporting": {"cited": ["a"], "recall": 0.5}},
              "R-5": {"supporting": {"cited": ["b"], "recall": 0.5}}}
    out = S.attribute(base, now, single, lambda rules: now if rules == {"R-1", "R-5"} else base)
    assert "unattributed" not in out.values()                  # D-2: "-supporting.recall=0.0" too
    assert out["-supporting.recall=0.0"] == "R-1+R-5"
    out = S.attribute(base, now, {"R-1": now, "R-2": now}, lambda rules: now if rules == {"R-1", "R-2"} else base)
    assert set(out.values()) == {"R-1+R-2"}


# ---- D-1: the r1 view of a converted refusal keeps no later error ----------------------------------------------------
def test_d1_a_converted_refusal_drops_a_later_plan_error():
    refused = {"step": "s1", "reader": "changes", "params": {}, "ms": 1.0,
               "answer": {"refused": True, "refusal": "inverted-window", "message": "ValueError: changes: t1 ..."}}
    later = {"step": "s2", "reader": "changes", "params": {}, "ms": 1.0, "answer": {}, "cited": F.as_lists(F.Ev())}
    path = {"run": {"ms": 2.0, "steps": [refused, later], "plan_error": {"step": "s3", "message": "bad ref"}}}
    r1 = S.path_as(path, NONE)["run"]
    assert "plan_error" not in r1 and r1["error"]["step"] == "s1" and len(r1["steps"]) == 1
    assert S.path_as(path, frozenset({"R-8"}))["run"]["plan_error"] == path["run"]["plan_error"]


# ---- D-3: R-2 never drops a cited id -----------------------------------------------------------------------------
@pytest.mark.parametrize("over", [
    {"position_support": ["deny-rod", "pos-rod", "forb"]},                      # an id the sides omit
    {"chain": [{"support": ["rf", "forb"], "disputed": False, "sides": {"for": ["rf"], "against": []}}]},
    {"position_support": "pos-rod"}])
def test_d3_sides_that_do_not_account_for_the_support_give_r1(over):
    a = where(disputed_candidate(**over))
    assert F.as_lists(extract("where", a)) == F.as_lists(F.ev_where(a))


def test_d3_a_forbidden_id_in_support_only_is_still_reported():
    a = where(disputed_candidate(position_support=["deny-rod", "pos-rod", "forb"]))
    assert "forb" in set().union(*roles("where", a).values())
    p = [{"status": "DISPUTED", "support": ["den", "pos", "forb"], "conflicts": [],
          "sides": {"for": ["pos"], "against": ["den"]}}]
    assert F.as_lists(extract("poses", p)) == F.as_lists(F.ev_poses(p))


def test_d3_concealment_is_detected():
    base = {"correct": True, "failures": ["forbidden-evidence"], "forbidden_cited": ["forb"],
            "alternative_as_support": [["c", "x"]]}
    now = {"correct": True, "failures": [], "forbidden_cited": [], "alternative_as_support": []}
    out = S.concealed(base, now)
    assert len(out) == 3
    assert S.concealed({"correct": False}, {"correct": True}) == ["incorrect answer made correct by evidence extraction"]
    assert S.concealed({"correct": False}, {"correct": True}, refused={"correct": True}) == []   # R-8's own effect
    assert S.concealed({"probe": "fabricated-derivation"}, {"probe": "passed"})


# ---- D-4: malformed nested ids never raise --------------------------------------------------------------------------
NESTED = {
    "causes_of": [[lifted(via=[link("cause", ["dl-x", 5], [{"attestation": 7, "acceptance": "unreviewed"}])])]],
    "explain": [{"initiated_by": [{"event": "e", "claim": "accepted", "claim_support": ["a"],
                                   "attestations": [{"attestation": 3, "acceptance": "unreviewed"}]}],
                 "alternatives": [{"attestations": [{"attestation": 9}]}, "x", {"attestations": "y"}]},
                {"initiated_by": [{"claim_support": ["a"]}], "alternatives": "x"}],
    "calibration_status": [{"judgement": "established", "certificates": [
        {"judgement": "not yet effective", "evidence": [{"attestation": 4, "acceptance": "accepted"}]}]}],
    "compare_measurements": [{"status": "DISPUTED", "measurements": [{"disputed_by": 5}, {"disputed_by": "d1"}],
                              "denials": [{"attestation": "d1", "acceptance": "accepted", "denies": 3}]}],
    "effects_of": [[{"claim": "accepted", "attestations": [], "transitions": [
        {"category": "world-state", "support": ["s", 2, None]}]}]],
}


@pytest.mark.parametrize("reader,answer", [(r, a) for r, xs in NESTED.items() for a in xs])
def test_d4_malformed_nested_ids_raise_nowhere_r1_does_not(reader, answer):
    try:
        F.EXTRACTORS[reader](answer)
    except Exception:
        pytest.skip("the frozen extractor raises too")
    ev = extract(reader, answer)
    assert all(isinstance(i, str) for r in ("supporting", "conflicting", "alternative") for i in ev[r])


# ---- D-5: P8, rules and refusals by ancestry --------------------------------------------------------------------------
def test_d5_rules_apply_only_where_their_commit_is_an_ancestor():
    from evaluation.e2r2.evidence import PREREQUISITES
    none = S.active_rules(implemented=lambda c: False)
    assert none == {"R-6"}                                     # no refusal either (re-check N-2)
    part = S.active_rules(implemented=lambda c: c in {"c33c904", "d2a4656"})
    assert part - {"R-8"} == {"R-1", "R-6", "R-7"}
    assert S.active_rules(implemented=lambda c: True) - {"R-8"} == set(PREREQUISITES)


def test_d5_a_rule_not_active_leaves_the_r1_outcome():
    a = SAMPLES["explain"][0]
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "required_evidence": ["att-jam", "ce-jam"],
         "admissible_evidence": ["att-jam", "ce-jam"], "plan": [{"step": "s1", "reader": "explain", "params": {}}]}
    sel = {"run": {"ms": 1.0, "steps": [step("explain", a)]}}
    names = {i: i for i in ("att-jam", "ce-jam", "ce-kick")}
    rec = S.score(q, sel, sel, names, set(names), 5.0, rules=S.active_rules(implemented=lambda c: c != "c7813c4"))
    assert rec["changed"] is False and rec["failures"] == ["missing-evidence"]


@pytest.mark.parametrize("implemented,cls_present,expected", [
    (lambda c: True, True, True), (lambda c: False, True, False), (lambda c: True, False, False)])
def test_d5_a_refusal_needs_both_its_commit_and_its_class(implemented, cls_present, expected):
    class M:
        pass
    if cls_present:
        M.IncompleteContentError = worldmodel.IncompleteContentError
    r = RD._optional("IncompleteContentError", "incomplete-content", "^x$", "s", implemented=implemented, module=M)
    assert (r is not None) is expected
    w = RD._optional("ValueError", "inverted-window", "^x$", "s", implemented=implemented, module=M)
    assert (w is not None) is implemented("e435d5b")


def test_d5_is_ancestor_on_a_throwaway_repository(tmp_path):
    import subprocess
    g = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(g + ["commit", "-q", "--allow-empty", "-m", "a"], check=True)
    first = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run(g + ["checkout", "-q", "-b", "side"], check=True)
    subprocess.run(g + ["commit", "-q", "--allow-empty", "-m", "b"], check=True)
    side = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run(g + ["checkout", "-q", first], check=True)
    assert RD.is_ancestor(first, tmp_path) is True
    assert RD.is_ancestor(side, tmp_path) is False
    with pytest.raises(RuntimeError):
        RD.is_ancestor("0" * 40, tmp_path)


def test_r9_a_partial_capability_set_schedules_only_its_checks():
    ov = C.active(C.read_overlay(), implemented=lambda c: c in {"831df8f", "3aa75d5", "6e0986e"})
    retired = {r["probe"] for r in ov["transitions"]["retired"]}
    assert retired == {"G-S-04", "G-S-05", "G-C-06", "G-C-07"}
    qs = sorted((ROOT / "benchmark" / "e2" / "questions").glob("*.jsonl"))
    ids = {q["id"] for _, _, q in C.schedule(qs, ov)}
    assert {"K-C-06", "K-C-07", "G-C-05", "G-C-08", "G-X-04"} <= ids and not {"G-C-06", "G-C-07", "K-C-05"} & ids
    assert C.check(qs, read_fixtures(ROOT / "benchmark" / "e2" / "fixtures"), ov) == []
    e2s = sorted((ROOT / "benchmark" / "e2s" / "questions").glob("*.jsonl"))
    assert [q["id"] for _, _, q in C.schedule(e2s, ov)] == [q["id"] for _, _, q in read_questions(e2s)]


def test_d10_conformance_rows_name_their_file_line():
    ov = C.active(C.read_overlay(), implemented=lambda c: True)
    qs = sorted((ROOT / "benchmark" / "e2" / "questions").glob("*.jsonl"))
    for f, n, q in C.schedule(qs, ov):
        if q["id"].startswith("K-"):
            line = (ROOT / f).read_text().splitlines()[n - 1]
            assert json.loads(line)["id"] == q["id"]


# ---- incorrect answers cannot become correct; fabrication and forbidden evidence are not concealed (items 71-72) ----
def test_broader_extraction_never_makes_a_wrong_answer_correct():
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "plan": [
        {"step": "s1", "reader": "explain", "params": {}, "expected": {"holds.status": "DISPUTED"}}],
        "required_evidence": ["ce-jam"], "admissible_evidence": ["ce-jam", "att-jam"]}
    sel = {"run": {"ms": 1.0, "steps": [step("explain", SAMPLES["explain"][0])]}}
    rec = S.score(q, sel, sel, {"ce-jam": "ce-jam", "att-jam": "att-jam"}, set(), 5.0)
    assert not rec["correct"] and "incorrect" in rec["failures"] and not rec["r1"]["correct"]


def test_newly_cited_forbidden_evidence_is_reported():
    q = {"id": "Q", "class": "H", "family": "C", "scenario": "s", "plan": [
        {"step": "s1", "reader": "explain", "params": {}}],
        "required_evidence": ["att-jam"], "admissible_evidence": ["att-jam"], "forbidden_evidence": ["ce-jam"]}
    sel = {"run": {"ms": 1.0, "steps": [step("explain", SAMPLES["explain"][0])]}}
    rec = S.score(q, sel, sel, {"ce-jam": "ce-jam", "att-jam": "att-jam"}, set(), 5.0)
    assert "forbidden-evidence" in rec["failures"] and "forbidden-evidence" not in rec["r1"]["failures"]


def test_fabricated_derivations_are_scored_by_the_frozen_check_unchanged():
    a = {"transform": {"t": [0, 0, 0]}, "rule": "frame-transform/v1", "chain": [], "status": "INFERRED"}
    q = {"id": "Q", "class": "H", "family": "S", "scenario": "s", "plan": [
        {"step": "s1", "reader": "transform_between", "params": {}}], "admissible_premises": []}
    st = step("transform_between", a)
    st["derivations"] = [{"rule": "frame-transform/v1", "premises": [], "at": "transform"}]
    sel = {"run": {"ms": 1.0, "steps": [st]}}
    rec = S.score(q, sel, sel, {}, set(), 5.0)
    assert "fabricated-derivation" in rec["failures"] and rec["failures"] == rec["r1"]["failures"]


# ---- R-9 schedule ----------------------------------------------------------------------------------------------------
def test_r9_a_transition_applies_only_where_its_capability_is_implemented():
    ov = C.read_overlay()
    none = C.active(ov, implemented=lambda c: False)
    assert none["transitions"]["retired"] == [] and none["conformance"] == []
    assert {x["probe"] for x in none["not_applied"]} == {r["probe"] for r in ov["transitions"]["retired"]}
    every = C.active(ov, implemented=lambda c: True)
    assert len(every["transitions"]["retired"]) == len(ov["transitions"]["retired"])
    assert {q["id"] for q in every["conformance"]} == {r["superseded_by"] for r in ov["transitions"]["retired"]}


def test_r9_each_transition_names_its_implementing_commit_and_its_frozen_probe_is_unchanged():
    ov = C.read_overlay()
    for r in ov["transitions"]["retired"]:
        assert r.get("production") or any(x["id"] == r["gap"] for x in ov["transitions"]["implemented"])
    assert C.frozen_line_problems(ov) == []


def test_r9_the_schedule_keeps_the_probe_where_the_capability_is_missing():
    qs = [ROOT / f"benchmark/e2/questions/{x}.jsonl" for x in ("S", "F", "M", "C", "P", "X", "XI")]
    ov = C.read_overlay()
    probes = {r["probe"] for r in ov["transitions"]["retired"]}
    ids = {q["id"] for _, _, q in C.schedule(qs, C.active(ov, implemented=lambda c: False))}
    assert probes <= ids
    ids = {q["id"] for _, _, q in C.schedule(qs, C.active(ov, implemented=lambda c: True))}
    assert not probes & ids


def test_r9_every_conformance_check_passes_the_checker():
    qs = [ROOT / f"benchmark/e2/questions/{x}.jsonl" for x in ("S", "F", "M", "C", "P", "X", "XI")]
    fx = read_fixtures(ROOT / "benchmark/e2/fixtures")
    assert C.check(qs, fx, C.active(C.read_overlay(), implemented=lambda c: True)) == []


# ---- frozen code unchanged -------------------------------------------------------------------------------------------
def test_the_frozen_templates_are_unchanged_by_r2():
    for n, r in FROZEN_READERS.items():
        assert r.evidence is F.EXTRACTORS[n]
    assert FS.ORDER[0] == "timeout"


# ---- end to end on the synthetic harness fixture (a database; no corpus question) ------------------------------------
def test_e2e_the_r2_runner_writes_results_with_the_r1_outcome_and_no_difference(tmp_path, driver):
    from evaluation.e2r2.run import main
    fx_doc = json.loads((ROOT / "tests" / "fixtures" / "e2" / "harness-synthetic.json").read_text())
    qs = tmp_path / "q.jsonl"
    q = {"id": "S-1", "family": "S", "class": "H", "scenario": fx_doc["id"], "question": "?", "competency": "x",
         "plan": [{"step": "s1", "reader": "transform_between", "params": {"world": "w", "source": "C", "target": "A",
                                                                            "t": "T3"}, "expected": {"status": "INFERRED"}}],
         "admissible_evidence": ["ab", "bc"], "admissible_conflict_evidence": [], "admissible_premises": ["ab", "bc"],
         "justification": "x", "spec": ["x"], "case_type": "positive", "uncertainty": "none", "adversarial": False,
         "difficulty": "easy"}
    qs.write_text(json.dumps(q) + "\n")
    fx = tmp_path / "fixtures"
    fx.mkdir()
    (fx / "f.json").write_text(json.dumps(fx_doc))
    assert main(["--questions", str(qs), "--fixtures", str(fx), "--out", str(tmp_path / "out")]) == 0
    res = json.loads((tmp_path / "out" / "results.json").read_text())
    r = res["results"][0]
    assert r["correct"] and r["changed"] is False and r["attribution"] == {}
    assert r["r1"]["correct"] and res["meta"]["evaluator_revision"] == "e2-r2"
    assert res["meta"]["refusals_available"] == {"changes": ["inverted-window"], "holds": ["incomplete-content"],
                                                 "value_at": ["half-specified-slot"]}
    assert res["summary"]["unattributed"] == []
    assert "Changes from r1 on the same answers" in (tmp_path / "out" / "report.md").read_text()
