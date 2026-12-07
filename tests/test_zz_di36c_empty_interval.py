"""DI-36 part 36-C, readers (LABS-1.075 items 81-85; D-33-D, OD-2): an explicitly empty interval establishes nothing
about when its occurrence happened.

An account whose stated end equals its exact start, [s, s), holds at no instant. So, uniformly, for every such account
(historical records included, with no migration or reinterpretation):
- it establishes no occurrence ordering: `before` is None whenever a side's account is empty (with several accounts,
  any empty pair makes the answer None, 36-B);
- it gives its occurrence no time for B-time: timing against it is "unresolved", never "consistent" and never
  excluded (`explain`, `changes`), and `effects_of` finds transitions only from accounts that give a time, as for any
  event with no usable time;
- its endpoints are still comparable by `endpoint_before`, which no ordering reader calls (item 81).
Instants (DI-33) and bounded intervals are unchanged.

Defect tests (`test_defect_*`) fail at `2681a8f` (36-B), which ordered an empty interval by its endpoints. The unit
tests need no database; the reader tests run on both query paths."""

import inspect
from datetime import datetime, timezone

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import AttestationRecord, Window, b_time, endpoint_before, occurrence_precedes


def H(h):
    return datetime(2026, 11, 9, h, tzinfo=timezone.utc)


def rec(start, end=None, basis="stated"):
    w = (lambda x: None if x is None else Window(H(x), H(x)))
    return AttestationRecord(id="a", content="e", ctype="event", roles={}, params={}, attester="system", world="w",
                             stance="asserts", polarity=True, basis="testimony", start=w(start),
                             end=w(end) if basis == "stated" else None, end_basis=basis, recorded_at=H(0))


def order(a, b):
    return True if occurrence_precedes(a, b) else False if occurrence_precedes(b, a) else None


def start_for_b_time(a):
    """the start an account gives B-time (36-C's helper; before it, the stored start)"""
    try:
        from worldmodel.semantics import occurrence_start
    except ImportError:
        return a.start
    return occurrence_start(a)


# ---- the rule (no database) --------------------------------------------------------------------------------------------
def test_defect_an_empty_interval_orders_nothing():
    empty = rec(12, 12)
    assert order(empty, rec(13, 14)) is None             # pre-36-C: True (its end 12 <= 13)
    assert order(rec(8, 9), empty) is None               # pre-36-C: True
    assert order(empty, rec(12, basis="instant")) is None


def test_defect_an_empty_interval_gives_no_time_for_b_time():
    empty = rec(12, 12)
    assert b_time(start_for_b_time(empty), H(13), H(13)) == "unresolved"     # pre-36-C: consistent
    assert b_time(start_for_b_time(empty), H(10), H(10)) == "unresolved"     # pre-36-C: excluded (None)


def test_instants_and_bounded_intervals_are_unchanged():
    assert order(rec(12, basis="instant"), rec(13, 14)) is True
    assert order(rec(10, 12), rec(12, 14)) is True
    assert b_time(start_for_b_time(rec(12, basis="instant")), H(13), H(13)) == "consistent"
    assert b_time(start_for_b_time(rec(12, 13)), H(10), H(10)) is None


def test_endpoints_stay_comparable_but_no_ordering_reader_compares_them():
    empty = rec(12, 12)
    assert endpoint_before(empty.end, rec(13, 14).start) is True           # a boundary comparison, not an ordering
    from worldmodel import dynamics
    assert "endpoint_before" not in inspect.getsource(dynamics)


# ---- the readers, both query paths -------------------------------------------------------------------------------------
K = {"classified": "k1", "class": "sealed"}


def acc(i, start, end):
    return {"op": "account", "id": i, "world": "w", "roles": {"location": "bay"}, "start": start, "end": end}


FX = {"id": "di36c-empty", "profiles": ["organisation"], "steps": [
    {"op": "entity", "kind": "person", "id": "log"}, {"op": "entity", "kind": "place", "id": "bay"},
    {"op": "entity", "kind": "physical-object", "id": "k1"}, {"op": "entity", "kind": "category", "id": "sealed"},
    {"op": "world", "id": "w", "kind": "actual"},
    acc("e-empty", "T5", "T5"), acc("d-b", "T6", "T7"), acc("d-c", "T2", "T3"),
    {"op": "account", "id": "i-inst", "world": "w", "roles": {"location": "bay"}, "start": "T5"},      # an instant
    # z1: a bounded account that orders it before d-b, and an empty one, which establishes nothing
    acc("z1", "T4", "T5"),
    {"op": "account_again", "id": "z-z1", "world": "w", "description": "z1", "start": "T5", "end": "T5",
     "attester": "log", "accepted_by": ["system"]},
    # k1 becomes sealed at T7; y1 (an empty interval at T5) is claimed to have initiated it
    {"op": "deny", "id": "k-not", "world": "w", "type": "classified-as", "roles": K, "start": "T1", "end": "T7"},
    {"op": "attest", "id": "k-held", "world": "w", "type": "classified-as", "roles": K, "start": "T7",
     "until_superseded": True},
    acc("y1", "T5", "T5"),
    {"op": "claim_effect", "id": "ef-y1", "world": "w", "event": "y1", "kind": "initiates", "type": "classified-as",
     "roles": K}]}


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


def test_the_fixture_writes_an_explicitly_empty_interval(wm):
    from worldmodel.semantics import temporal_kind
    assert temporal_kind(wm.interval("w", "e-empty")[2]) == "empty-interval"
    assert temporal_kind(wm.interval("w", "i-inst")[2]) == "certain-instant"


def test_defect_before_with_an_empty_interval(wm):
    assert wm.before("w", "e-empty", "d-b") is None and wm.before("w", "d-b", "e-empty") is None
    assert wm.before("w", "d-c", "e-empty") is None


def test_defect_before_with_an_empty_account_among_several(wm):
    assert wm.before("w", "z1", "d-b") is None           # pre-36-C: True (both accounts end by T5 <= T6)


def test_an_instant_and_bounded_intervals_still_order(wm):
    assert wm.before("w", "i-inst", "d-b") is True and wm.before("w", "d-c", "d-b") is True


def test_defect_explain_timing_of_an_empty_interval(wm):
    (e,) = [x for x in wm.explain("w", "classified-as", K, T("T10"))["initiated_by"] if x["event"] == "y1"]
    assert e["timing"] == "unresolved"                   # pre-36-C: consistent


def test_defect_changes_timing_of_an_empty_interval(wm):
    ch = wm.changes("w", "k1", T("T6"), T("T8"))
    (item,) = [b for b in ch["began"] if b["type"] == "classified-as"]
    assert [(e["event"], e["timing"]) for e in item["claimed_events"]] == [("y1", "unresolved")]


def test_defect_effects_of_an_empty_interval_establishes_no_change(wm):
    (e,) = wm.effects_of("w", "y1", T("T10"))
    assert e["transitions"] == []                        # no occurrence time to search from (pre-36-C: consistent)
    assert e["state"]["accepted_change"] is False
    assert [x["end_basis"] for x in e["usable_accounts"]] == ["stated"]      # the account is still reported


# ---- the writers (OD-3, option B; items 86-90): a write without an end is an instant, for new writes only ------------
def kinds(wm, world):
    from worldmodel.semantics import temporal_kind
    return {a.content: temporal_kind(a) for a in wm._load(world, None, types=["event"]).values()}


def test_defect_record_event_without_an_end_writes_an_instant(wm):
    eid, _ = wm.record_event("w", {"location": "bay"}, start=T("T9"))
    assert kinds(wm, "w")[eid] == "certain-instant"           # pre-36-C: empty-interval
    assert wm.before("w", "d-b", eid) is True                 # so it orders again


def test_record_event_keeps_an_explicit_equal_end_as_an_empty_interval(wm):
    eid, _ = wm.record_event("w", {"location": "bay"}, start=T("T9"), end=T("T9"))
    assert kinds(wm, "w")[eid] == "empty-interval" and wm.before("w", "d-b", eid) is None


def test_record_event_without_an_end_ends_and_starts_effects_at_its_start(wm):
    eid, (fx,) = wm.record_event("w", {"location": "bay"}, start=T("T9"),
                                 effects=[{"type": "located-at", "roles": {"located": "k1", "place": "bay"}}])
    (a,) = [x for x in wm._load("w", None).values() if x.id == fx]
    assert a.start.earliest == T("T9")


def test_defect_move_writes_an_instant(wm):
    eid, _ = wm.move("w", "k1", "bay", T("T9h12"))
    assert kinds(wm, "w")[eid] == "certain-instant"           # pre-36-C: empty-interval


def test_a_record_written_as_an_empty_interval_is_not_changed(wm):
    """No migration or reinterpretation (OD-2): an [s, s) record, as record_event wrote before 36-C, stays one"""
    eid = wm.describe_event({"location": "bay"}, id=f"old-empty-{wm.selective}")     # one per query path
    wm.attest("w", event=eid, start=T("T9"), end=T("T9"))
    assert kinds(wm, "w")[eid] == "empty-interval" and wm.before("w", "d-b", eid) is None
