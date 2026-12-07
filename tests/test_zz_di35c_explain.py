"""DI-35 part 35-C (LABS-1.075 items 45-55): `explain` lists only ACCEPTED initiates claims in `initiated_by`, under
B-time (SD-CAU-2 (c)): an event is excluded only if its accepted occurrence certainly starts after t; an uncertain or
unavailable time keeps it, marked `timing: unresolved`; otherwise `timing: consistent`. An unreviewed account's times
are never used. An unreviewed claim is not an explanation; an accepted claim whose account is unreviewed is one.
Disposable databases only; both query paths.

Defect tests (`test_defect_*`) fail at the 35-B revision (`bb460a0`), where `initiated_by` listed claims of any
judgement and only events whose representative account had certainly ended by t."""

import pytest

from evaluation.loader import T, drop, load

OBJ = [f"k{i}" for i in range(1, 8)]


def acc(i, start, end, attester=None):
    s = {"op": "account", "id": i, "world": "w", "roles": {"location": "bay"}, "start": start, "end": end}
    if attester:
        s["attester"] = attester
    return s


def held(i, k):
    """classified-as(k, sealed) by the system from T2 until superseded: holds at every question time"""
    return {"op": "attest", "id": i, "world": "w", "type": "classified-as", "roles": {"classified": k, "class": "sealed"},
            "start": "T2", "until_superseded": True}


def init(i, event, k, polarity=True, attester=None):
    s = {"op": "claim_effect", "id": i, "world": "w", "event": event, "kind": "initiates", "type": "classified-as",
         "roles": {"classified": k, "class": "sealed"}, "polarity": polarity}
    if attester:
        s["attester"] = attester
    return s


FX = {"id": "di35c-explain", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("contractor", "inspector")] +
    [{"op": "entity", "kind": "place", "id": "bay"}] +
    [{"op": "entity", "kind": "physical-object", "id": k} for k in OBJ] +
    [{"op": "entity", "kind": "category", "id": "sealed"}] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [held(f"h-{k}", k) for k in OBJ] +
    # X1 finished before t; X2 running at t (started T9, ends T14); X3 starts after t (T12); X4 start window [T8, T12]
    [acc("e-done", "T3", "T4"), init("ef-done", "e-done", "k1"),
     acc("e-run", "T9", "T14"), init("ef-run", "e-run", "k2"),
     acc("e-late", "T12", "T13"), init("ef-late", "e-late", "k3"),
     acc("e-win", ["T8", "T12"], "T13"), init("ef-win", "e-win", "k4"),
     # X5 an accepted claim whose event has only the contractor's (unreviewed) account, which says T20: never used
     acc("e-noacc", "T20", "T21", attester="contractor"), init("ef-noacc", "e-noacc", "k5"),
     # X6 the inspector's claim, unreviewed by the system, about an event with the system's own account
     acc("e-unrev", "T3", "T4"), init("ef-unrev", "e-unrev", "k6", attester="inspector"),
     # X7 a denied claim
     acc("e-den", "T3", "T4"), init("ef-den", "e-den", "k7", polarity=False)])}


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


def initiators(wm, k, t, **kw):
    ans = wm.explain("w", "classified-as", {"classified": k, "class": "sealed"}, T(t), **kw)
    assert ans["holds"].holds is True                        # SD-CAU-3: listed beside the answer, which holds
    return {e["event"]: e for e in ans["initiated_by"]}


def test_an_accepted_finished_event_is_consistent(wm):
    got = initiators(wm, "k1", "T10")
    assert list(got) == ["e-done"] and got["e-done"]["timing"] == "consistent" and got["e-done"]["claim"] == "accepted"


def test_defect_an_event_running_at_t_is_kept_b_time_not_strict_precedence(wm):
    got = initiators(wm, "k2", "T10")
    assert list(got) == ["e-run"] and got["e-run"]["timing"] == "consistent"


def test_an_event_that_certainly_starts_after_t_is_excluded(wm):
    assert initiators(wm, "k3", "T10") == {}
    assert initiators(wm, "k3", "T12")["e-late"]["timing"] == "consistent"      # simultaneity allowed


def test_defect_an_uncertain_start_is_kept_as_unresolved(wm):
    got = initiators(wm, "k4", "T10")
    assert list(got) == ["e-win"] and got["e-win"]["timing"] == "unresolved"
    assert initiators(wm, "k4", "T12")["e-win"]["timing"] == "consistent"
    assert initiators(wm, "k4", "T7") == {}


def test_defect_an_accepted_claim_with_an_unreviewed_account_is_kept_unresolved(wm):
    # the contractor's account says T20, after t: it must not be used to exclude the event (item 46)
    got = initiators(wm, "k5", "T10")
    assert list(got) == ["e-noacc"]
    assert got["e-noacc"]["timing"] == "unresolved" and got["e-noacc"]["start"] is None
    assert got["e-noacc"]["claim"] == "accepted"


def test_defect_an_unreviewed_claim_is_not_an_explanation(wm):
    assert initiators(wm, "k6", "T10") == {}


def test_defect_a_denied_claim_is_not_an_explanation(wm):
    assert initiators(wm, "k7", "T10") == {}



def test_the_claim_is_judged_for_the_perspective(wm):
    # for the contractor, neither the system's state nor the system's claim is accepted: no explanation is listed
    ans = wm.explain("w", "classified-as", {"classified": "k5", "class": "sealed"}, T("T10"), perspective="contractor")
    assert ans["holds"].holds is None and ans["initiated_by"] == []
