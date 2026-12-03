"""Shared set-up for the DI-33 tests (LABS-1.073): disposable databases (wm-test-*) and a pre-DI-33 world with
equal-ended records as the old writers stored them. Nothing here touches a retained database."""

import uuid

import pytest

from conftest import T, FakeClock
from worldmodel import CORE_MODULES, WorldModel
from worldmodel.model import INSTANT_MODULE

LEGACY = tuple(m for m in CORE_MODULES if m != INSTANT_MODULE)
MIGRATE = ("e1", "e2", "den", "sup", "evd")


def name():
    return f"wm-test-{uuid.uuid4().hex[:10]}"


@pytest.fixture
def dbs(driver):
    made = []

    def make(modules=CORE_MODULES, selective=True):
        wm = WorldModel.create(name(), driver=driver, modules=modules, clock=FakeClock())
        wm.selective = selective
        made.append(wm.database)
        return wm
    yield make
    for db in made:
        if driver.databases.contains(db):
            driver.databases.get(db).delete()


def setup_world(wm):
    w = wm.create_world("actual", id="w")
    for kind, i in (("physical-object", "box"), ("place", "shelf"), ("social-object", "ann")):
        wm.add_entity(kind, i, id=i)
    return w


def legacy_world(dbs, selective=True):
    """A pre-DI-33 database with equal-ended records as the old writers stored them, across perspectives, worlds,
    acceptances, denials, supersession and evidence."""
    wm = dbs(LEGACY, selective=selective)
    w = setup_world(wm)
    wm.add_entity("social-object", "bob", id="bob")
    ev = lambda i, t, by="ann": wm.account(w, {"actor": by, "patient": "box"}, t, t, attester=by, id=i)
    out = {"w": w}
    out["e1"], out["e2"], out["e3"], out["amb"] = ev("e1", T("10:00")), ev("e2", T("11:00"), "bob"), \
        ev("e3", T("12:00")), ev("amb", T("13:00"))
    a = {k: wm.account_attestations(w, out[k])[0] for k in ("e1", "e2", "e3", "amb")}
    wm.accept(a["e1"])                                              # system accepts e1
    wm.accept(a["e2"], holder="ann")                                # ann accepts bob's e2
    wm.accept(a["e2"], verdict="rejected")                          # the system rejects it
    out["den"] = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("10:00"), end=T("10:00"),
                           polarity=False, attester="ann")          # a denial, equal-ended
    wm.accept(out["den"])
    out["sup"] = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("09:00"), end=T("09:00"),
                           attester="ann")
    out["sup_new"] = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("09:00"),
                               end=T("09:30"), attester="ann", supersedes=out["sup"])   # already superseded
    wm.add_entity("information-object", "report", id="report")
    out["evd"] = wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("14:00"), end=T("14:00"),
                           attester="ann", evidence=[lambda tx: "report"])
    out["h"] = wm.create_world("what-if", kind="hypothetical", base=w, branch_at=T("15:00"), id="h")
    out["att"] = {**a, "den": out["den"], "sup": out["sup"], "evd": out["evd"]}
    return wm, out


def classification(db, out, ids):
    from worldmodel import migration as M        # imported here: the representation tests do not need it
    return [{"database": db, "attestation": out["att"][k], "class": M.INSTANT_CLASS, "evidence_digest": f"d-{k}",
             "justification": f"test: {k}"} for k in ids] + \
           [{"database": db, "attestation": out["att"]["amb"], "class": M.INSTANT_CLASS,
             "owner_decision": "unchanged", "evidence_digest": "x"},
            {"database": db, "attestation": out["att"]["e3"], "class": "ambiguous or insufficient provenance",
             "evidence_digest": "x"}]

