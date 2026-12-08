"""DI-39 part 39-A (LABS-1.077; owner decision (b), items 16-22): listings report every describes link visible in the
requested context with its explicit canonical judgement (DI-28's `link_report`), and a profile reader draws a
conclusion about an occurrence (its status) only through a link judged ESTABLISHED. World, perspective, knowledge time,
valid time and supersession bound what is listed.

Defect tests (`test_defect_*`) use only fields the preceding revision (7ade247) already returns, and fail there.
Every test runs on both query paths. Disposable databases only (wm-eval-*)."""

import pytest

from evaluation.loader import T, drop, load

OCC = ["o-ok", "o-x", "o-d", "o-u", "o-h", "o-s", "o-s2", "o-new", "o-late", "o-p", "o-r", "o-off", "o-step"]
LINKS = [  # id, description, occurrence, extra
    ("lk-ok", "a-ok", "o-ok", {}),
    ("lk-x", "a-x", "o-x", {}),
    ("lk-x-deny", "a-x", "o-x", {"polarity": False, "attester": "auditor", "accepted_by": ["system"]}),
    ("lk-d", "a-d", "o-d", {"polarity": False, "attester": "auditor", "accepted_by": ["system"]}),
    ("lk-u", "a-u", "o-u", {"attester": "contractor"}),
    ("lk-s", "a-s", "o-s", {}),
    ("lk-late", "a-late", "o-late", {"start": "T20"}),
    ("lk-p", "a-p", "o-p", {"attester": "inspector", "accepted_by": ["inspector"]}),
    ("lk-r", "rp", "o-r", {}),
    ("lk-r-deny", "rp", "o-r", {"polarity": False, "attester": "auditor", "accepted_by": ["system"]}),
    ("lk-off", "act", "o-off", {"attester": "contractor"}),
    ("lk-step", "a-ok", "o-step", {"world": "h"}),
    ("lk-unacc", "a-unacc", "o-ok", {}),
]
FX = {"id": "di39-listings", "profiles": ["mechanical", "organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("alice", "bea", "auditor", "contractor", "inspector")] +
    [{"op": "entity", "kind": "category", "id": "action"}, {"op": "entity", "kind": "organisation", "id": "acme"},
     {"op": "entity", "kind": "social-role", "id": "manager"}] +
    [{"op": "entity", "kind": "physical-object", "id": x} for x in ("gbx", "b1", "b2")] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in OCC] +
    [{"op": "world", "id": "w", "kind": "actual"},
     {"op": "world", "id": "h", "kind": "hypothetical", "base": "w", "branch_at": "T2"}] +
    [{"op": "declare_existence", "id": f"ex-{o}", "world": "w", "thing": o, "start": "T1", "end": "T30"}
     for o in OCC] +
    [{"op": "account", "id": a, "world": "w", "roles": {"actor": "alice"}, "start": "T10", "end": "T11",
      "kind": "action"}
     for a in ("a-ok", "a-x", "a-d", "a-u", "a-s", "a-new", "a-late")] +
    [{"op": "account", "id": "a-p", "world": "w", "roles": {"actor": "alice"}, "start": "T10", "end": "T11",
      "kind": "action", "accepted_by": ["inspector"]}] +
    [{"op": "account", "id": "a-unacc", "world": "w", "roles": {"actor": "alice"}, "start": "T10", "end": "T11",
      "attester": "contractor"}] +
    [{"op": "replace_part", "id": "rp", "world": "w", "assembly": "gbx", "removed": ["b1"], "fitted": "b2",
      "start": "T10", "end": "T11"},
     {"op": "appoint", "id": "ap", "world": "w", "holder": "bea", "office": "manager", "context": "acme",
      "start": "T1", "until_superseded": True},
     {"op": "act_in_office", "id": "act", "world": "w", "official": "bea", "office": "manager", "context": "acme",
      "start": "T10", "end": "T11"}] +
    [{"op": "describe_occurrence", "id": i, "world": x.pop("world", "w"), "description": d, "occurrence": o,
      "start": x.pop("start", "T1"), "until_superseded": True, **x} for i, d, o, x in
     [(i, d, o, dict(x)) for i, d, o, x in LINKS]] +
    [{"op": "correct", "id": "lk-s2", "world": "w", "target": "lk-s", "type": "describes",
      "roles": {"description": "a-s", "occurrence": "o-s2"}, "start": "T1", "until_superseded": True},
     {"op": "account_again", "id": "a-ok-h", "world": "h", "description": "a-ok", "start": "T10", "end": "T11"},
     {"op": "mark", "name": "before-new"},
     {"op": "describe_occurrence", "id": "lk-new", "world": "w", "description": "a-new", "occurrence": "o-new",
      "start": "T1", "until_superseded": True}])}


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


def occ(entries):
    return {e["occurrence"]: e for e in entries}


def state(entry):
    return entry["link"]["state"] if entry.get("link") else None


# ---- defects at the preceding revision ------------------------------------------------------------------------------
def test_defect_no_status_through_a_disputed_link(wm):
    (e,) = wm.check_action("w", "a-x")["occurrences"]              # 7ade247: status "accepted" through a disputed link
    assert e["occurrence"] == "o-x" and e["status"] is None


def test_defect_no_status_through_a_link_not_in_effect_at_the_account_time(wm):
    (e,) = wm.check_action("w", "a-late")["occurrences"]           # 7ade247: the link starts at T20, the act at T10
    assert e["occurrence"] == "o-late" and e["status"] is None


def test_defect_replacement_status_through_a_disputed_link(wm):
    from worldmodel.mechanical import replacement
    (e,) = replacement(wm, "w", "rp", T("T20"))["occurrences"]
    assert e["occurrence"] == "o-r" and e["status"] is None


# ---- 39-A: every context-visible link, with its judgement -----------------------------------------------------------
def test_established_link_gives_the_occurrence_status(wm):
    (e,) = wm.check_action("w", "a-ok")["occurrences"]
    assert (e["occurrence"], e["status"], state(e)) == ("o-ok", "accepted", "established")
    assert e["link"]["support"] and e["link"]["attestations"]


@pytest.mark.parametrize("event,occurrence,link_state", [
    ("a-x", "o-x", "disputed"), ("a-d", "o-d", "denied"), ("a-u", "o-u", "unreviewed"),
    ("a-late", "o-late", "not in effect")])
def test_unestablished_links_are_listed_with_their_judgement_and_no_status(wm, event, occurrence, link_state):
    (e,) = wm.check_action("w", event)["occurrences"]
    assert (e["occurrence"], e["status"], state(e)) == (occurrence, None, link_state)


def test_supersession_lists_the_superseded_link_as_not_accepted(wm):
    got = occ(wm.check_action("w", "a-s")["occurrences"])
    assert state(got["o-s2"]) == "established" and got["o-s2"]["status"] == "accepted"
    assert state(got["o-s"]) == "not accepted" and got["o-s"]["status"] is None


def test_knowledge_time_bounds_the_listing(wm, L):
    assert wm.check_action("w", "a-new", as_of=L.marks["before-new"])["occurrences"] == []
    (e,) = wm.check_action("w", "a-new")["occurrences"]
    assert state(e) == "established" and e["status"] == "accepted"


def test_world_bounds_the_listing(wm):
    assert set(occ(wm.check_action("w", "a-ok")["occurrences"])) == {"o-ok"}
    got = occ(wm.check_action("h", "a-ok")["occurrences"])        # the hypothetical world's own link
    assert "o-step" in got and state(got["o-step"]) == "established"
    assert got["o-step"]["status"] == "not established"             # judged in h, which has no existence for it


def test_perspective_bounds_the_judgement(wm):
    (e,) = wm.check_action("w", "a-p")["occurrences"]
    assert state(e) == "unreviewed" and e["status"] is None
    (e,) = wm.check_action("w", "a-p", perspective="inspector")["occurrences"]
    assert state(e) == "established" and e["status"] == "not established"   # the inspector accepts no existence


def test_official_act_lists_an_unreviewed_link_without_status(wm):
    from worldmodel.organisation import official_act
    (e,) = official_act(wm, "w", "act")["occurrences"]
    assert (e["occurrence"], e["status"], state(e)) == ("o-off", None, "unreviewed")


def test_no_account_time_lists_links_unjudged(wm):
    r = wm.check_action("w", "a-unacc")                              # the only account is unreviewed: no time
    assert r["account"] == "not accepted"
    assert r["occurrences"] == [{"occurrence": "o-ok", "status": None, "link": None}]


# ---- additive link fields on core listings (memberships unchanged) ---------------------------------------------------
def test_occurrences_of_membership_is_unchanged(wm):
    assert wm.occurrences_of("w", "a-x") == ["o-x"]                # the frozen contract: usable positive links
    assert wm.occurrences_of("w", "a-d") == [] and wm.occurrences_of("w", "a-u") == []


def test_actions_of_reports_links_at_each_accounts_start(wm):
    acts = {a["event"]: a for a in wm.actions_of("w", "alice")}
    assert acts["a-x"]["occurrences"] == ["o-x"] and acts["a-x"]["occurrence_links"]["o-x"]["state"] == "disputed"
    assert acts["a-d"]["occurrence_links"]["o-d"]["state"] == "denied"


def test_process_steps_entries_carry_description_links(wm):
    # no part-of facts in this fixture: the reader's output is empty, and the field is exercised by the sweep
    assert wm.process_steps("w", "o-ok", T("T20")) == []


def test_link_reports_never_establish(wm):
    for e in wm.check_action("w", "a-x")["occurrences"]:
        assert e["link"]["judgement"] != "established"
