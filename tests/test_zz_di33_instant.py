"""DI-33 (LABS-1.073): the explicit instant end basis, the temporal matrix, the guarded upgrade and the writers.
Disposable databases only (wm-test-*); nothing here touches a retained database.

Matrix: docs/stage-e/di33-instant/temporal-matrix.md (the approved matrix of di33-design.md §7, with the DI-33 / DI-36
split)."""

from datetime import timedelta

import pytest
from typedb.driver import TransactionType

from conftest import T
from di33_support import LEGACY, dbs, setup_world  # noqa: F401  (dbs is a fixture)
from worldmodel import WorldModel
from worldmodel.model import INSTANT_MODULE
from worldmodel.semantics import (AttestationRecord, Window, applicability, in_interval, occurrence_precedes,
                                  temporal_kind, verdict)

READ, WRITE = TransactionType.READ, TransactionType.WRITE
S = timedelta(seconds=1)
# each test chooses its modules (legacy databases without the instant module included), so the core-protection run
# (WM_PROFILES=1) leaves them alone
pytestmark = pytest.mark.own_profiles


def rec(start, end=None, basis="stated", polarity=True, kind="located-at"):
    w = lambda x: None if x is None else (x if isinstance(x, Window) else Window(*x) if isinstance(x, tuple)
                                          else Window.at(x))
    return AttestationRecord(id="a", content="c", ctype=kind, roles={}, params={}, attester="x", world="w",
                             stance="asserts", polarity=polarity, basis="testimony", start=w(start), end=w(end),
                             end_basis=basis, recorded_at=T("00:00"))


def test_a_certain_instant_holds_at_its_time_only_and_says_nothing_elsewhere():
    a = rec(T("12:00"), basis="instant")
    assert temporal_kind(a) == "certain-instant"
    assert [in_interval(a, t) for t in (T("12:00") - S, T("12:00"), T("12:00") + S)] == [None, True, None]
    assert [applicability(a, t) for t in (T("11:00"), T("12:00"), T("13:00"))] == [None, "established", None]
    d = rec(T("12:00"), basis="instant", polarity=False)                 # a denial at an instant
    assert [verdict(d, t) for t in (T("11:00"), T("12:00"), T("13:00"))] == [None, False, None]


def test_an_uncertain_instant_window_is_possible_throughout_and_established_nowhere():
    a = rec((T("10:00"), T("12:00")), basis="instant")
    assert temporal_kind(a) == "uncertain-instant"
    times = (T("09:59"), T("10:00"), T("11:00"), T("12:00"), T("12:01"))
    assert [in_interval(a, t) for t in times] == [None] * 5                # never continuous validity
    assert [applicability(a, t) for t in times] == [None, "possible", "possible", "possible", None]


def test_an_explicitly_empty_interval_applies_at_no_time():
    a = rec(T("12:00"), T("12:00"))
    assert temporal_kind(a) == "empty-interval"
    assert in_interval(a, T("11:00")) is None and in_interval(a, T("12:00")) is False
    assert [applicability(a, t) for t in (T("11:00"), T("12:00"), T("13:00"))] == [None, "excluded", "excluded"]


def test_a_bounded_half_open_interval_and_its_boundaries():
    a = rec(T("10:00"), T("12:00"))
    assert temporal_kind(a) == "bounded-interval"
    assert [in_interval(a, t) for t in (T("09:59"), T("10:00"), T("11:59"), T("12:00"))] == [None, True, True, False]
    u = rec((T("10:00"), T("11:00")), (T("12:00"), T("13:00")))             # uncertain start and end
    assert [applicability(u, t) for t in (T("10:30"), T("11:30"), T("12:30"), T("13:00"))] == \
        ["possible", "established", "possible", "excluded"]


def test_unknown_and_until_superseded_ends_keep_their_meaning():
    u, s = rec(T("10:00"), basis="unknown"), rec(T("10:00"), basis="until-superseded")
    assert (temporal_kind(u), temporal_kind(s)) == ("open-unknown", "open-until-superseded")
    assert in_interval(u, T("10:00")) is None and in_interval(u, T("23:00")) is None
    assert in_interval(s, T("10:00")) is True and in_interval(s, T("23:00")) is True


def test_ordering_an_instant_by_its_kind():
    """DI-33 left instants ordering exactly as [s, s) had (True iff 12 <= t2). DI-36 36-A (SD-CAU-5, LABS-1.075) orders
    them by kind: an instant at 12 shares its instant with an interval that starts at 12, so neither precedes the other
    (until LABS-1.075 the instant was "before" it)."""
    later = rec(T("13:00"), T("14:00"))
    for t2 in (T("11:00"), T("12:00"), T("13:00")):                  # strict: True iff 12 < t2
        assert occurrence_precedes(rec(T("12:00"), basis="instant"), rec(t2, T("14:00"))) == (T("12:00") < t2)
    assert occurrence_precedes(rec(T("12:00"), basis="instant"), later) is True
    assert occurrence_precedes(rec(T("10:00"), T("12:00")), rec(T("12:00"), basis="instant")) is True   # meets


def test_an_equal_ended_interval_orders_nothing():
    """D-33-D (an explicitly empty interval cannot establish ordering) is an ordering correction, so it belongs to
    DI-36 (di33-design.md §7). DI-33 and 36-A left the ordering of [s, s) as it was; 36-C applies D-33-D uniformly
    (OD-2): on either side, [s, s) orders nothing, the 40 ambiguous and 4 owner-decided records that stay [s, s)
    included."""
    empty, later, earlier = rec(T("12:00"), T("12:00")), rec(T("13:00"), T("14:00")), rec(T("09:00"), T("10:00"))
    assert occurrence_precedes(empty, later) is False and occurrence_precedes(later, empty) is False
    assert occurrence_precedes(earlier, empty) is False and occurrence_precedes(empty, earlier) is False


def test_a_new_database_has_the_instant_module_and_the_upgrade_is_guarded(dbs, driver):
    wm = dbs()
    assert wm.has_instants() and wm.upgrade_to_instant() is False         # repeat: no second redefine
    old = dbs(LEGACY)
    assert not old.has_instants()
    assert old.upgrade_to_instant() is True and old.upgrade_to_instant() is False
    assert WorldModel.open(old.database, driver=driver).modules()[INSTANT_MODULE] == "0.4.0-e-instant"
    assert WorldModel.open(old.database, driver=driver).compatibility().state == "compatible"


def test_the_upgrade_refuses_a_four_valued_end_basis_without_its_record(dbs, driver):
    wm = dbs(LEGACY)
    with driver.transaction(wm.database, TransactionType.SCHEMA) as tx:
        tx.query('redefine attribute end-basis value string @values("stated", "unknown", "until-superseded", '
                 '"instant");').resolve()
        tx.commit()
    with pytest.raises(ValueError, match="without the core-0.4-e-instant module record"):
        WorldModel(driver, wm.database).upgrade_to_instant()


def test_an_existing_record_keeps_its_meaning_after_the_upgrade(dbs):
    wm = dbs(LEGACY)
    w = wm.create_world("actual", id="w")
    wm.add_entity("physical-object", "box", id="box")
    wm.add_entity("place", "shelf", id="shelf")
    a = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("10:00"), end=T("10:00"))
    before = [wm.holds(w, "located-at", {"located": "box", "place": "shelf"}, t).holds for t in (T("10:00"), T("11:00"))]
    wm.upgrade_to_instant()
    fresh = WorldModel(wm.driver, wm.database)
    assert [fresh.holds(w, "located-at", {"located": "box", "place": "shelf"}, t).holds
            for t in (T("10:00"), T("11:00"))] == before == [None, None]   # [s, s) applies at no time: no answer
    assert fresh._load(w, None)[a].end_basis == "stated"


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_an_instant_attestation_on_both_query_paths(dbs, selective):
    wm = dbs(selective=selective)
    w = setup_world(wm)
    wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("12:00"), instant=True)
    got = [wm.holds(w, "located-at", {"located": "box", "place": "shelf"}, t).holds
           for t in (T("11:59"), T("12:00"), T("12:01"))]
    assert got == [None, True, None]


def test_attest_refuses_contradictory_instant_arguments(dbs):
    wm = dbs()
    w = setup_world(wm)
    roles = {"located": "box", "place": "shelf"}
    for kw, msg in (({"start": T("12:00"), "end": T("13:00")}, "an instant has no end"),
                    ({"start": T("12:00"), "until_superseded": True}, "an instant has no end"),
                    ({}, "an instant needs a start")):
        with pytest.raises(ValueError, match=msg):
            wm.attest(w, "located-at", roles, instant=True, **kw)
    with pytest.raises(ValueError, match="give either an end or until_superseded"):
        wm.attest(w, "located-at", roles, start=T("12:00"), end=T("13:00"), until_superseded=True)


def test_without_the_module_an_instant_is_refused_never_stored_as_an_empty_interval(dbs):
    wm = dbs(LEGACY)
    w = setup_world(wm)
    with pytest.raises(ValueError, match="upgrade_to_instant"):
        wm.account(w, {"actor": "ann", "patient": "box"}, T("12:00"), id="ev")
    assert wm.account(w, {"actor": "ann", "patient": "box"}, T("12:00"), T("12:00"), id="ev2") == "ev2"  # explicit


def profile_world(wm):
    """The operations tests' world (tests/test_p_operations.py) with the three library profiles."""
    for p in ("mechanical", "laboratory", "organisation"):
        if p not in wm.profiles():
            wm.install_profile(p)
    w = wm.create_world("w", id="w")
    for i in ("ana", "bo", "core-1", "housing", "b1", "b2", "box"):
        wm.add_entity("physical-object", i, id=i)
    wm.add_entity("sample", "s-1", id="s-1")
    wm.add_entity("person", "bea", id="bea")
    wm.add_entity("organisation", "depot", id="depot")
    wm.add_entity("social-role", "site-manager", id="site-manager")
    wm.define_quality_kind("mass", dimension="mass", id="mass")
    wm.define_unit("kilogram", "mass", id="kg")
    wm.add_entity("category", "measurement", id="measurement")   # the measurement activity's kind
    return w


def events(wm, w):
    return {a.content: a for a in wm._load(w, None, types=["event"]).values()}


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_writers_write_instants_without_an_end_and_keep_explicit_ends(dbs, selective):
    from worldmodel import laboratory, mechanical, organisation
    wm = dbs(selective=selective)
    w = profile_world(wm)
    made = {"account": wm.account(w, {"actor": "ana", "patient": "box"}, T("12:00"), id="ev-a"),
            "explicit": wm.account(w, {"actor": "ana", "patient": "box"}, T("12:00"), T("12:00"), id="ev-e"),
            "bounded": wm.account(w, {"actor": "ana", "patient": "box"}, T("12:00"), T("13:00"), id="ev-b"),
            "replace": mechanical.replace_part(wm, w, "housing", "b1", "b2", start=T("12:00"), id="ev-r")["event"],
            "replace-explicit": mechanical.replace_part(wm, w, "housing", "b2", "b1", start=T("14:00"),
                                                        end=T("14:00"), id="ev-r2")["event"],
            "sample": laboratory.take_sample(wm, w, "ana", "core-1", "s-1", start=T("12:00"), id="ev-s")["event"],
            "act": organisation.act_in_office(wm, w, "bea", "site-manager", "depot", T("12:00"), id="ev-o")}
    recs = events(wm, w)
    assert {k: temporal_kind(recs[e]) for k, e in made.items()} == {
        "account": "certain-instant", "explicit": "empty-interval", "bounded": "bounded-interval",
        "replace": "certain-instant", "replace-explicit": "empty-interval", "sample": "certain-instant",
        "act": "certain-instant"}
    window = wm.account(w, {"actor": "ana", "patient": "box"}, (T("12:00"), T("12:30")), id="ev-w")
    assert temporal_kind(events(wm, w)[window]) == "uncertain-instant"


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_a_measurement_without_an_end_is_an_instant_and_its_value_holds_then(dbs, selective):
    """SD-MEA-2: before DI-33 the reported content was stored over [s, s) and held at no time."""
    wm = dbs(selective=selective)
    w = profile_world(wm)
    m = wm.measure(w, "box", "mass", 2.0, "kg", 0.1, start=T("12:00"))
    recs = wm._load(w, None)
    assert temporal_kind(recs[m["content"]]) == "certain-instant"
    assert temporal_kind(events(wm, w)[m["activity"]]) == "certain-instant"
    assert [len(wm.measurements(w, "box", "mass", t)) for t in (T("11:59"), T("12:00"), T("12:01"))] == [0, 1, 0]
    explicit = wm.measure(w, "box", "mass", 2.0, "kg", 0.1, start=T("15:00"), end=T("15:00"))
    assert temporal_kind(wm._load(w, None)[explicit["content"]]) == "empty-interval"


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_measurements_at_instants_overlap_only_at_the_same_instant(dbs, selective):
    """SD-MEA-4 with instants: two measurements at different instants have valid times that do not overlap
    (incomparable, as their [s, s) forms were); two at the same instant are comparable (D-ME-6); an instant inside a
    bounded measurement's interval overlaps it. E2 M-028 found the first case reading an instant's missing end as open."""
    wm = dbs(selective=selective)
    w = profile_world(wm)
    def m(v, start, end=None):
        return wm.measure(w, "box", "mass", v, "kg", 0.01, start=T(start), end=T(end) if end else None)["content"]
    m12, m13 = m(2.0, "12:00"), m(3.0, "13:00")
    pairs = wm.compare_measurements(w, "box", "mass")["pairs"]
    assert [(p["relation"], p["reason"]) for p in pairs] == [("incomparable", "valid times do not overlap")]
    m13b, m14, m1430 = m(2.0, "13:00"), m(3.0, "14:00", "15:00"), m(3.0, "14:30")
    rel = {frozenset((p["a"], p["b"])): p["relation"] for p in wm.compare_measurements(w, "box", "mass")["pairs"]}
    assert rel[frozenset((m13, m13b))] == "incompatible"            # the same instant: comparable, ranges disjoint
    assert rel[frozenset((m12, m13b))] == "incomparable"            # different instants
    assert rel[frozenset((m14, m1430))] == "possibly compatible"    # an instant inside [14:00, 15:00)
    assert rel[frozenset((m13, m14))] == "incomparable"             # an instant before the interval


def test_end_refuses_an_instant(dbs):
    wm = dbs()
    w = setup_world(wm)
    a = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("12:00"), instant=True)
    with pytest.raises(ValueError, match="is an instant: it has no end"):
        wm.end(w, a, T("13:00"))


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_explain_lists_an_instant_initiating_event_that_ended_by_t(dbs, selective):
    """A reader that asks whether an event has finished by t treats an instant as ending at its start (as [s, s) did)."""
    wm = dbs(selective=selective)
    w = setup_world(wm)
    ev = wm.account(w, {"actor": "ann", "patient": "box"}, T("10:00"), id="ev-put")
    claim = wm.claim_effect(w, ev, "initiates", "located-at", {"located": "box", "place": "shelf"})
    wm.accept(claim)
    put = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("10:00"), until_superseded=True)
    wm.accept(put)
    out = wm.explain(w, "located-at", {"located": "box", "place": "shelf"}, T("11:00"))
    assert [e["event"] for e in out["initiated_by"]] == ["ev-put"]
    assert wm.explain(w, "located-at", {"located": "box", "place": "shelf"}, T("09:00"))["initiated_by"] == []



@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_changes_reports_a_certain_instant_at_its_time_only(dbs, selective):
    """changes() judges the state at boundaries and carries it to the next one; a certain instant holds at its time
    only, so the return to no information is reported at the instant itself, never at the next unrelated boundary
    (which would give the instant a duration), and as a judgement transition, never as a physical change."""
    wm = dbs(selective=selective)
    w = setup_world(wm)
    wm.add_entity("place", "bench", id="bench")
    seen = wm.attest(w, "located-at", {"located": "box", "place": "bench"}, start=T("10:00"), instant=True)
    wm.accept(seen)
    wm.accept(wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("12:00"),
                        until_superseded=True))
    out = wm.changes(w, "box", T("09:00"), T("13:00"))
    got = [(tr["after"]["values"], tr["category"], tuple(tr["window"])) for tr in out["transitions"]]
    assert got == [
        ([["bench"]], "judgement", (T("10:00"), T("10:00"))),         # seen at the bench at 10:00, and only then
        # one world-state transition whose window is the gap between the instant and the next accepted state: the
        # instant is not carried to 12:00 (before the fix: bench until 12:00, window [12:00, 12:00])
        ([["shelf"]], "world-state", (T("10:00"), T("12:00")))]
    assert wm.value_at(w, "located-at", "box", T("11:00")).values == ()


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_record_event_accepts_an_explicit_instant_and_writes_one_without_an_end(dbs, selective):
    """di33-design.md §7 (writers): record_event accepts an explicit instant. DI-33 kept its no-end default (end =
    start); DI-36 36-C (owner decision OD-3, option B) makes a write without an end an instant too."""
    wm = dbs(selective=selective)
    w = setup_world(wm)
    e1, _ = wm.record_event(w, {"actor": "ann"}, start=T("10:00"), instant=True)
    e2, _ = wm.record_event(w, {"actor": "ann"}, start=T("11:00"))
    recs = {a.content: a for a in wm._load(w, None).values()}
    assert temporal_kind(recs[e1]) == "certain-instant" and temporal_kind(recs[e2]) == "certain-instant"
    with pytest.raises(ValueError, match="an instant has no end"):
        wm.record_event(w, {"actor": "ann"}, start=T("12:00"), end=T("12:30"), instant=True)
