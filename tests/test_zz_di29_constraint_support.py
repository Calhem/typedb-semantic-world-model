"""DI-29 part 29-E (SD-CORE-3 (a); LABS-1.077 item 45): `facts_about` entries carry `constraint_support`, from the same
canonical record as `holds()` (DI-19's form): per applied attested constraint, the attestations deciding it. Additive:
every other field is unchanged; empty where no attested constraint applies (one holder, no constraint, a declared
slot). The defect test fails at the preceding revision, where the field is missing."""

from datetime import datetime, timezone

import pytest

from conftest import FakeClock
from worldmodel import CORE_MODULES, WorldModel, organisation as o
from worldmodel.semantics import Status
import wm_runs

pytestmark = pytest.mark.own_profiles


def T(d, h=9):
    return datetime(2026, 11, d, h, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def world(driver):
    name = wm_runs.db_name()
    wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES, clock=FakeClock())
    try:
        wm.install_profile("organisation")
        w = wm.create_world("w", id="w")
        for kind, ids in (("person", ("bea", "cal")), ("organisation", ("acme", "depot-7", "depot-9")),
                          ("social-role", ("site-manager",)), ("place", ("dock", "yard")),
                          ("physical-object", ("box",))):
            for i in ids:
                wm.add_entity(kind, i, id=i)
        apps = {}
        for who, ctx in (("bea", "depot-7"), ("cal", "depot-7"), ("bea", "depot-9")):
            apps[who, ctx] = o.appoint(wm, w, who, "site-manager", ctx, start=T(1), attester="acme")
            wm.accept(apps[who, ctx])
        c = o.declare_exclusive(wm, w, "site-manager", "depot-7", start=T(3), attester="acme")
        wm.accept(c)
        loc = wm.attest(w, "located-at", {"located": "box", "place": "dock"}, start=T(1), until_superseded=True)
        yield wm, w, c, apps, loc
    finally:
        driver.databases.get(name).delete()


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def model(world, request):
    wm = world[0]
    wm.selective = request.param
    yield world
    wm.selective = True


def entry(wm, w, who, ctx, t):
    (f,) = [f for f in wm.facts_about(w, who, t) if wm.is_a(f["type"], "office-holding")
            and f["roles"]["context"] == [ctx]]
    return f


def test_defect_a_constraint_dispute_cites_the_constraint(model):
    wm, w, c, apps, _ = model
    f = entry(wm, w, "bea", "depot-7", T(5))
    assert f["status"] == Status.DISPUTED
    (cs,) = f["constraint_support"]
    assert cs["support"] == (c,) and cs["value_role"]


def test_the_same_record_as_holds(model):
    wm, w, c, apps, _ = model
    f = entry(wm, w, "bea", "depot-7", T(5))
    ans = wm.holds(w, "office-holding", {"classified": "bea", "class": "site-manager", "context": "depot-7"}, T(5))
    assert [dict(x) for x in ans.constraint_support] == f["constraint_support"]


@pytest.mark.parametrize("who,ctx,t", [("bea", "depot-9", 5), ("bea", "depot-7", 2)])
def test_no_applied_attested_constraint_no_entry(model, who, ctx, t):
    wm, w, *_ = model
    assert entry(wm, w, who, ctx, T(t))["constraint_support"] == []


def test_a_declared_slot_adds_nothing(model):
    wm, w, *_ = model
    (f,) = [f for f in wm.facts_about(w, "box", T(5)) if wm.is_a(f["type"], "located-at")]
    assert f["constraint_support"] == []


def test_29e_changes_no_existing_field(model):
    wm, w, c, apps, _ = model
    f = entry(wm, w, "bea", "depot-7", T(5))
    assert f["conflicts"] and f["judgement"] in ("established", "disputed")
