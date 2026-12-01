"""DI-37 (LABS-1.069): `claim_cause`, `claim_effect` and `describe_occurrence` accept an explicit end.

Before the correction each of the three writers set `until_superseded=True` by default whether or not an end was
given, and `attest` refused both. The correction applies the default only when no end is supplied (as the other
writers with the same default do). These tests pin:
1. an explicit bounded interval: written with end basis "stated"; half-open boundaries ([start, end));
2. no end: the until-superseded default is unchanged (also for an explicit `end=None`), and no interval at all;
3. caller-supplied end-basis arguments are kept (`until_superseded=False` with or without an end);
4. contradictory arguments (an end with `until_superseded=True`) are still refused by `attest`;
5. an equal-ended interval keeps its stated meaning (no reinterpretation as an instant), and the attestation's
   attester, polarity, world, roles and id are preserved, as is supersession.
Plus a cross-writer scenario read through both query paths. The suite runs in the four established configurations
(WM_SELECTIVE, WM_PROFILES).
"""

import uuid
from datetime import datetime, timezone

import pytest

from conftest import FakeClock
from worldmodel import DYNAMICS_MODULES, WorldModel
from worldmodel.semantics import verdict


def T(d, h=9):
    return datetime(2026, 11, d, h, tzinfo=timezone.utc)


@pytest.fixture
def space(driver):
    name = f"wm-test-{uuid.uuid4().hex[:10]}"
    wm = WorldModel.create(name, driver=driver, modules=DYNAMICS_MODULES, clock=FakeClock())
    try:
        w = wm.create_world("actual", id="actual")
        for kind, n in (("physical-object", "pump"), ("occurrence", "o-a"), ("occurrence", "o-b"),
                        ("category", "primed"), ("social-object", "analyst")):
            wm.add_entity(kind, n, id=n)
        wm.account(w, {"patient": "pump"}, T(1), T(2), id="acc")
        yield wm, w
    finally:
        driver.databases.get(name).delete()


WRITERS = {
    "claim_cause": lambda wm, w, **kw: wm.claim_cause(w, "o-a", "o-b", **kw),
    "claim_effect": lambda wm, w, **kw: wm.claim_effect(w, "acc", "initiates", "classified-as",
                                                         {"classified": "pump", "class": "primed"}, **kw),
    "describe_occurrence": lambda wm, w, **kw: wm.describe_occurrence(w, "acc", "o-a", **kw),
}
CONTENT = {"claim_cause": "causes", "claim_effect": "initiates", "describe_occurrence": "describes"}


def record(wm, w, aid):
    return wm.visible(w)[aid]


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_explicit_bounded_interval_is_written_with_half_open_boundaries(space, writer):
    wm, w = space
    a = record(wm, w, WRITERS[writer](wm, w, start=T(3), end=T(5)))
    assert a.end_basis == "stated" and a.start.earliest == T(3) and a.end.earliest == a.end.latest == T(5)
    assert a.kind == CONTENT[writer]
    assert verdict(a, T(3)) is True and verdict(a, T(4)) is True       # inside [start, end)
    assert verdict(a, T(5)) is False and verdict(a, T(6)) is False     # at and after the stated end
    assert verdict(a, T(2)) is None                                     # before the start: silent


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_without_an_end_the_until_superseded_default_is_unchanged(space, writer):
    wm, w = space
    for kw in ({"start": T(3)}, {"start": T(3), "end": None}, {}):
        a = record(wm, w, WRITERS[writer](wm, w, **kw))
        assert a.end_basis == "until-superseded" and a.end is None, kw
        assert verdict(a, T(9)) is True                                 # holds until superseded


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_caller_supplied_end_basis_arguments_are_kept(space, writer):
    wm, w = space
    a = record(wm, w, WRITERS[writer](wm, w, start=T(3), end=T(5), until_superseded=False))
    assert a.end_basis == "stated" and a.end.earliest == T(5)
    b = record(wm, w, WRITERS[writer](wm, w, start=T(3), until_superseded=False))
    assert b.end_basis == "unknown" and b.end is None                   # the caller's choice, not the default
    assert verdict(b, T(9)) is None                                      # no invented continuity


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_contradictory_end_arguments_are_still_refused(space, writer):
    wm, w = space
    with pytest.raises(ValueError, match="give either an end or until_superseded, not both"):
        WRITERS[writer](wm, w, start=T(3), end=T(5), until_superseded=True)


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_equal_ends_attester_polarity_and_supersession_are_preserved(space, writer):
    wm, w = space
    eq = record(wm, w, WRITERS[writer](wm, w, start=T(3), end=T(3)))
    assert eq.end_basis == "stated" and eq.end.earliest == eq.start.earliest == T(3)   # not an instant
    assert verdict(eq, T(3)) is False                                    # [s, s) is empty, as before
    aid = WRITERS[writer](wm, w, start=T(3), end=T(5), attester="analyst", id=f"{writer}-x")
    a = record(wm, w, aid)
    assert (aid, a.attester, a.world, a.polarity) == (f"{writer}-x", "analyst", w, True)
    fix = WRITERS[writer](wm, w, start=T(3), end=T(6), attester="analyst", supersedes=aid)
    assert [r.id for r in record(wm, w, aid).superseded_by] == [fix]
    if writer == "claim_cause":                                          # a denial with an explicit end
        d = record(wm, w, WRITERS[writer](wm, w, start=T(3), end=T(5), polarity=False))
        assert d.polarity is False and d.end_basis == "stated"


def test_a_scenario_using_all_three_writers_with_explicit_ends_reads_the_same_on_both_paths(space):
    """Cross-writer: an account linked to an occurrence by a bounded describes link, a bounded effect claim and a
    bounded causal claim, read through both query paths. Reader semantics are not changed by DI-37; the test checks
    that the writes succeed, the stored intervals are the stated ones, and both paths answer alike."""
    wm, w = space
    links = [wm.describe_occurrence(w, "acc", "o-a", start=T(1), end=T(8)),
             wm.claim_effect(w, "acc", "initiates", "classified-as", {"classified": "pump", "class": "primed"},
                             start=T(2), end=T(8)),
             wm.claim_cause(w, "o-a", "o-b", start=T(2), end=T(8))]
    vis = wm.visible(w)
    assert all(vis[a].end_basis == "stated" and vis[a].end.earliest == T(8) for a in links)
    answers = []
    for selective in (True, False):
        wm.selective = selective
        answers.append((repr(wm.causes_of(w, "o-b", T(4))), repr(wm.explain(w, "classified-as",
                        {"classified": "pump", "class": "primed"}, T(4)))))
    assert answers[0] == answers[1]
