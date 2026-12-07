"""DI-36 part 36-B (LABS-1.075 items 67-80; LABS-1.075-A A1-A4, A7): temporal certainty across every admissible
account (SD-CAU-10).

A description may have several usable accounts of its one occurrence. `before`, and B-time timing in `changes`,
`effects_of` and `explain`, hold only if they hold under every admissible account (and every pair, for `before`); no
admissible account establishes nothing; no account is privileged, so account identifiers cannot change a judgement
(A7; presentation order may differ). Every admissible account is reported: the new reader `temporal_accounts` and the
`usable_accounts` field of `effects_of` entries and `process_steps` steps. `interval()` keeps its representative (the
lowest-id account) as a compatibility presentation.

The second account of each description is written with an id that sorts after (`z-`) or before (`0-`) the first
account's random id, so every reader test runs on both permutations. Defect tests (`test_defect_*`) fail at `8c80b11`
(36-A), which judged from the representative alone. Disposable databases only; both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import AttestationRecord, Window

try:                       # new in 36-B; imported softly so the reader defect tests still run at the previous revision
    from worldmodel.semantics import b_time_across, precedes_across
except ImportError:
    b_time_across = precedes_across = None


def again(prefix, desc, start, end, attester="log", world="w", accepted=True):
    s = {"op": "account_again", "id": f"{prefix}-{desc}", "world": world, "description": desc, "start": start,
         "end": end, "attester": attester}
    if accepted:
        s["accepted_by"] = ["system"]
    return s


def acc(i, start, end, world="w", occurrence=None):
    s = {"op": "account", "id": i, "world": world, "roles": {"location": "bay"}, "start": start, "end": end}
    if occurrence:
        s["occurrence"] = occurrence
    return s


K = {"classified": "k1", "class": "sealed"}


def fixture(prefix):
    return {"id": f"di36b-accounts-{prefix[0]}", "profiles": ["organisation"], "steps": (
        [{"op": "entity", "kind": "person", "id": p} for p in ("log", "rumour")] +
        [{"op": "entity", "kind": "place", "id": "bay"}, {"op": "entity", "kind": "physical-object", "id": "k1"},
         {"op": "entity", "kind": "category", "id": "sealed"}] +
        [{"op": "entity", "kind": "occurrence", "id": o} for o in ("R", "o-a1", "o-d1")] +
        [{"op": "world", "id": "w", "kind": "actual"},
         # SU-P-01's shape: a1's two accounts disagree; only the first makes a1 certainly before b1
         acc("a1", "T5", "T6", occurrence="o-a1"), again(prefix, "a1", "T7", "T9"), acc("b1", "T6h12", "T8"),
         # every account agrees
         acc("c1", "T2", "T3"), again(prefix, "c1", "T2h12", "T3h12"), acc("d1", "T4", "T5", occurrence="o-d1"),
         # opposite conclusions
         acc("e1", "T10", "T11"), again(prefix, "e1", "T14", "T15"), acc("f1", "T12", "T13"),
         # an unaccepted account (the rumour's) is not admissible for the system, but is for the rumour itself
         acc("g1", "T2", "T3"), again(prefix, "g1", "T20", "T21", attester="rumour", accepted=False),
         # a world-state change of k1 at T7 (denied, then held) and an accepted claim that x1 initiated it; x1's
         # accounts start at T5 and T8: certainly before the change under one, certainly after under the other
         {"op": "deny", "id": "k-not", "world": "w", "type": "classified-as", "roles": K, "start": "T1", "end": "T7"},
         {"op": "attest", "id": "k-held", "world": "w", "type": "classified-as", "roles": K, "start": "T7",
          "until_superseded": True},
         acc("x1", "T5", "T6"), again(prefix, "x1", "T8", "T9"),
         {"op": "claim_effect", "id": "ef-x1", "world": "w", "event": "x1", "kind": "initiates",
          "type": "classified-as", "roles": K},
         # a process with two steps (process_steps lists every account of each step's descriptions)
         {"op": "attest", "id": "po-a1", "world": "w", "type": "part-of", "roles": {"part": "o-a1", "whole": "R"},
          "start": "T1", "until_superseded": True},
         {"op": "attest", "id": "po-d1", "world": "w", "type": "part-of", "roles": {"part": "o-d1", "whole": "R"},
          "start": "T1", "until_superseded": True},
         # the hypothetical world p adds a stipulated account of c1 that disagrees; it branches at T10, so it inherits
         # the base accounts that start before then (c1's two, d1's)
         {"op": "world", "id": "p", "kind": "hypothetical", "base": "w", "branch_at": "T10"},
         again(prefix, "c1", "T20", "T21", attester="system", world="p", accepted=False) | {"id": f"{prefix}-c1-p"},
         # h1 gains a disagreeing account after the mark m1
         acc("h1", "T2", "T3"), {"op": "mark", "name": "m1"}, again(prefix, "h1", "T6", "T7")])}


@pytest.fixture(scope="module", params=["z", "0"], ids=["second-sorts-last", "second-sorts-first"])
def L(driver, request):
    loaded = load(fixture(request.param), driver)
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


# ---- the combination rules (no database) -------------------------------------------------------------------------------
def rec(i, s, e):
    from datetime import datetime, timezone
    H = lambda h: Window(datetime(2026, 11, 9, h, tzinfo=timezone.utc), datetime(2026, 11, 9, h, tzinfo=timezone.utc))
    return AttestationRecord(id=i, content="e", ctype="event", roles={}, params={}, attester="system", world="w",
                             stance="asserts", polarity=True, basis="testimony", start=H(s), end=H(e),
                             end_basis="stated", recorded_at=H(0))


def test_no_admissible_account_establishes_nothing():
    assert precedes_across([], [rec("b", 12, 14)]) is None and precedes_across([rec("a", 8, 9)], []) is None
    assert b_time_across([], None, None) == "unresolved"


def test_precedence_needs_every_pair_and_ignores_identifiers():
    a1, a2, b = rec("a1", 8, 9), rec("a2", 10, 13), rec("b", 12, 14)
    assert precedes_across([a1], [b]) is True
    assert precedes_across([a1, a2], [b]) is None and precedes_across([a2, a1], [b]) is None
    assert precedes_across([rec("a", 8, 9), rec("a0", 9, 10)], [b]) is True


def test_b_time_across_accounts():
    from datetime import datetime, timezone
    H = lambda h: datetime(2026, 11, 9, h, tzinfo=timezone.utc)
    early, late = Window(H(8), H(8)), Window(H(13), H(13))
    assert b_time_across([early], H(10), H(10)) == "consistent"
    assert b_time_across([late], H(10), H(10)) is None
    assert b_time_across([early, late], H(10), H(10)) == "unresolved"
    assert b_time_across([late, early], H(10), H(10)) == "unresolved"
    assert b_time_across([early, None], H(10), H(10)) == "unresolved"


# ---- before ------------------------------------------------------------------------------------------------------------
def test_defect_before_needs_every_account(wm):
    assert wm.before("w", "a1", "b1") is None and wm.before("w", "b1", "a1") is None


def test_before_when_every_account_agrees(wm):
    assert wm.before("w", "c1", "d1") is True and wm.before("w", "d1", "c1") is False


def test_before_when_accounts_support_opposite_conclusions(wm):
    assert wm.before("w", "e1", "f1") is None and wm.before("w", "f1", "e1") is None


def test_an_unaccepted_account_is_not_admissible_but_is_for_its_source(wm):
    assert wm.before("w", "g1", "d1") is True
    assert len(wm.temporal_accounts("w", "g1")["usable_accounts"]) == 1
    mine = wm.temporal_accounts("w", "g1", perspective="rumour")["usable_accounts"]
    assert "rumour" in {x["attester"] for x in mine}                     # the rumour uses its own account
    assert wm.before("w", "g1", "d1", perspective="rumour") is None


def test_knowledge_time_changes_the_admissible_set(wm, L):
    assert wm.before("w", "h1", "d1", as_of=L.marks["m1"]) is True
    assert wm.before("w", "h1", "d1") is None


def test_a_hypothetical_world_adds_its_stipulated_account(wm):
    assert wm.before("w", "c1", "d1") is True
    assert wm.before("p", "c1", "d1") is None
    assert len(wm.temporal_accounts("p", "c1")["usable_accounts"]) == 3


def test_supersession_changes_the_admissible_set(driver):
    loaded = load({"id": "di36b-supersede", "profiles": ["organisation"], "steps": [
        {"op": "entity", "kind": "place", "id": "bay"}, {"op": "world", "id": "w", "kind": "actual"},
        acc("i1", "T2", "T3"), acc("d1", "T4", "T5")]}, driver)
    try:
        wm = loaded.wm
        old = wm.temporal_accounts("w", "i1")["usable_accounts"][0]["attestation"]
        assert wm.before("w", "i1", "d1") is True
        wm.attest("w", event="i1", start=T("T6"), end=T("T7"), supersedes=old, id="z-i1")
        assert [x["attestation"] for x in wm.temporal_accounts("w", "i1")["usable_accounts"]] == ["z-i1"]
        assert wm.before("w", "i1", "d1") is False
    finally:
        drop(loaded)


# ---- the reader and the usable_accounts field ------------------------------------------------------------------------
def test_temporal_accounts_reports_every_admissible_account(wm):
    got = wm.temporal_accounts("w", "a1")
    assert got["description"] == "a1"
    spans = sorted((x["start"].earliest, x["end"].latest, x["attester"], x["end_basis"])
                   for x in got["usable_accounts"])
    assert spans == [(T("T5"), T("T6"), "system", "stated"), (T("T7"), T("T9"), "log", "stated")]
    rep = wm.interval("w", "a1")
    assert rep[2].id == got["usable_accounts"][0]["attestation"]         # the representative: lowest id, shown only


def test_a_description_without_admissible_accounts(wm):
    assert wm.temporal_accounts("w", "no-such")["usable_accounts"] == [] and wm.before("w", "no-such", "d1") is None


# ---- B-time: explain, changes, effects_of ------------------------------------------------------------------------------
def explain(wm, t):
    return {e["event"]: e for e in wm.explain("w", "classified-as", K, T(t))["initiated_by"]}


def test_defect_explain_timing_needs_every_account(wm):
    # at T7h12, x1 started by t under one account (T5) and certainly after t under the other (T8)
    assert explain(wm, "T7h12")["x1"]["timing"] == "unresolved"
    assert explain(wm, "T10")["x1"]["timing"] == "consistent"
    assert "_starts" not in explain(wm, "T10")["x1"]


def test_defect_effects_of_needs_every_account(wm):
    (e,) = wm.effects_of("w", "x1", T("T10"))
    assert [(tr["category"], tr["timing"]) for tr in e["transitions"]] == [("world-state", "unresolved")]
    assert e["state"]["accepted_change"] is False
    assert sorted(x["start"].earliest for x in e["usable_accounts"]) == [T("T5"), T("T8")]


def test_defect_changes_timing_needs_every_account(wm):
    ch = wm.changes("w", "k1", T("T6"), T("T8"))
    (item,) = [b for b in ch["began"] if b["type"] == "classified-as"]
    assert [(e["event"], e["timing"]) for e in item["claimed_events"]] == [("x1", "unresolved")]


def test_process_steps_list_every_account(wm):
    steps = {s["occurrence"]: s for s in wm.process_steps("w", "R", T("T10"))}
    assert sorted((x["description"], x["start"].earliest) for x in steps["o-a1"]["usable_accounts"]) == [
        ("a1", T("T5")), ("a1", T("T7"))]
    assert [x["description"] for x in steps["o-d1"]["usable_accounts"]] == ["d1"]


# ---- identifier permutation (A7): the same judgements whichever account sorts first ---------------------------------
def judgements(wm):
    pairs = [("a1", "b1"), ("c1", "d1"), ("e1", "f1"), ("g1", "d1"), ("h1", "d1")]
    (e,) = wm.effects_of("w", "x1", T("T10"))
    return {"before": [wm.before("w", a, b) for a, b in pairs] + [wm.before("w", b, a) for a, b in pairs],
            "explain": [explain(wm, t).get("x1", {}).get("timing") for t in ("T4", "T5", "T7h12", "T8", "T10")],
            "effects_of": (e["state"]["accepted_change"], e["attribution"],
                           [(tr["category"], tr["timing"]) for tr in e["transitions"]]),
            "accounts": sorted((x["start"].earliest, x["end"].latest, x["attester"])
                               for x in wm.temporal_accounts("w", "a1")["usable_accounts"])}


_seen = {}


def test_account_identifiers_do_not_change_judgements(wm, L):
    got = judgements(wm)
    key = wm.selective
    if key in _seen:
        assert got == _seen[key]                                          # the other permutation's answers
    _seen[key] = got
