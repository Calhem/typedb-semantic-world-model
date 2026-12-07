"""DI-36 part 36-A (LABS-1.075 items 56-66): occurrence ordering by temporal kind (SD-CAU-5).

`before(a, b)` is strict occurrence precedence: True if a certainly ends before b starts, False if b certainly before
a, None otherwise. It now distinguishes the temporal kinds of the stored account instead of comparing endpoints:
- a durative interval [s, e) excludes its end, so it precedes b when every possible end is no later than every
  possible start of b (e.latest <= b.start.earliest): "meets" is before;
- an instant (certain, or uncertain within a window) occupies one instant, so it precedes b only when that instant is
  certainly earlier than every possible start of b (latest < b.start.earliest): a shared possible instant is never
  discarded;
- an interval with no known end (unknown, or until superseded) never certainly ends, so it precedes nothing: the start
  is never substituted for a missing end (the open-end defect);
- a description with no start (from the start of the world) is preceded by nothing.
An explicitly empty interval [s, s) keeps its pre-DI-36 ordering here; D-33-D (it cannot establish occurrence
ordering) is applied by 36-C, in its own commit.

B-time (`b_time`) is a different relation (SD-CAU-5): whether an event's start is consistent with a transition window,
simultaneity allowed. Every SD-CAU-5 boundary example is a test below.

Defect tests (`test_defect_*`) fail at the DI-35 revision (`442738d`), whose `certainly_before` compared endpoints and
took an open interval's start as its end. The unit tests need no database; the reader tests run on both query paths."""

from datetime import datetime, timezone

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import AttestationRecord, Window


def H(h):
    return datetime(2026, 11, 9, h, tzinfo=timezone.utc)


def rec(start, end=None, basis="stated"):
    """an account: start and end are hours or (earliest, latest) windows; basis: stated, instant, unknown,
    until-superseded"""
    w = (lambda x: None if x is None else Window(H(x[0]), H(x[1])) if isinstance(x, tuple) else Window(H(x), H(x)))
    return AttestationRecord(id="a", content="e", ctype="event", roles={}, params={}, attester="system", world="w",
                             stance="asserts", polarity=True, basis="testimony", start=w(start),
                             end=w(end) if basis == "stated" else None, end_basis=basis, recorded_at=H(0))


def order(a, b):
    """what `before` answers for two accounts (the pre-DI-36 helper where the new one does not exist)"""
    try:
        from worldmodel.semantics import occurrence_precedes as precedes
    except ImportError:
        from worldmodel.semantics import certainly_before as precedes
    return True if precedes(a, b) else False if precedes(b, a) else None


# ---- the SD-CAU-5 boundary examples (binding) -------------------------------------------------------------------------
def test_half_open_intervals_that_meet_are_ordered():
    assert order(rec(10, 12), rec(12, 14)) is True and order(rec(12, 14), rec(10, 12)) is False


def test_touching_end_and_start_windows_of_durative_intervals_are_ordered():
    assert order(rec(10, (11, 12)), rec((12, 13), 14)) is True


def test_defect_simultaneous_instants_are_unordered():
    assert order(rec(12, basis="instant"), rec(12, basis="instant")) is None


def test_defect_instant_windows_sharing_a_possible_instant_are_unordered():
    assert order(rec((10, 12), basis="instant"), rec((12, 14), basis="instant")) is None


def test_defect_an_instant_at_the_first_instant_of_an_interval_is_unordered():
    assert order(rec(12, basis="instant"), rec(12, 14)) is None


def test_an_interval_ending_at_an_instant_precedes_it():
    assert order(rec(10, 12), rec(12, basis="instant")) is True


def test_an_instant_certainly_earlier_than_a_start_precedes_it():
    assert order(rec((10, 11), basis="instant"), rec(12, 14)) is True
    assert order(rec(10, basis="instant"), rec(11, basis="instant")) is True


def test_b_time_examples():
    from worldmodel.semantics import b_time
    assert b_time(Window(H(9), H(10)), H(10), H(11)) == "consistent"      # simultaneity allowed
    assert b_time(Window(H(9), H(11)), H(10), H(12)) == "unresolved"      # the start may be after the change
    assert b_time(Window(H(13), H(14)), H(10), H(12)) is None             # certainly after: excluded
    assert b_time(None, H(10), H(12)) == "unresolved"                     # no usable account


# ---- the open-end defect (item 56) -------------------------------------------------------------------------------------
@pytest.mark.parametrize("basis", ["unknown", "until-superseded"])
def test_defect_an_open_interval_precedes_nothing(basis):
    a = rec(10, basis=basis)
    assert order(a, rec(12, 14)) is None                 # pre-DI-36: True (its start taken as its end)
    assert order(a, rec(13, basis="instant")) is None


@pytest.mark.parametrize("basis", ["unknown", "until-superseded"])
def test_an_open_interval_can_follow_a_closed_one(basis):
    assert order(rec(8, 9), rec(10, basis=basis)) is True


def test_nothing_precedes_a_description_without_a_start():
    assert order(rec(8, 9), rec(None, 14)) is None


def test_an_uncertain_end_that_may_pass_the_start_is_unordered():
    assert order(rec(10, (11, 13)), rec(12, 14)) is None


# ---- the reader, both query paths (items 62-63) ------------------------------------------------------------------------
FX = {"id": "di36a-before", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "place", "id": "bay"}, {"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "account", "id": i, "world": "w", "roles": {"location": "bay"}, "start": s, "end": e}
     for i, s, e in (("d-a", "T10", "T12"), ("d-b", "T12", "T14"), ("d-c", "T8", "T9"))])}


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    # an open account (until superseded, no end): the loader's `account` step writes an instant when no end is given,
    # so the description and its account are written through the library
    loaded.wm.describe_event({"location": "bay"}, id="d-open")
    loaded.wm.attest("w", event="d-open", start=T("T10"), until_superseded=True)
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def test_before_orders_meeting_accounts(wm):
    assert wm.before("w", "d-a", "d-b") is True and wm.before("w", "d-b", "d-a") is False


def test_defect_before_does_not_order_an_open_account_by_its_start(wm):
    assert wm.before("w", "d-open", "d-b") is None and wm.before("w", "d-b", "d-open") is None
    assert wm.before("w", "d-c", "d-open") is True
