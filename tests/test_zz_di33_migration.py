"""DI-33 (LABS-1.073): the X1 representation migration, in place, on disposable databases (wm-test-*) only:
identity, authority, visibility and evidence preserved, retroactive for knowledge time with the history
reconstructable, atomic per record, interruption, resumption, repetition, tampering and the gate."""

from datetime import timedelta

import pytest
from typedb.driver import TransactionType

from conftest import T
from di33_support import MIGRATE, classification, dbs, legacy_world  # noqa: F401  (dbs is a fixture)
from worldmodel import WorldModel
from worldmodel import compatibility as C
from worldmodel import migration as M
from worldmodel.model import INSTANT_MODULE

READ, WRITE = TransactionType.READ, TransactionType.WRITE
# each test chooses its modules (legacy databases without the instant module included), so the core-protection run
# (WM_PROFILES=1) leaves them alone
pytestmark = pytest.mark.own_profiles


def snapshot(wm, out, perspective, early):
    """What a perspective sees, at knowledge times, in the base and the hypothetical world: every attestation's
    acceptance, supersession, world and evidence, and the readers' verdicts."""
    from worldmodel.semantics import acceptance_state, superseded, usable
    res = {}
    for world in (out["w"], out["h"]):
        for as_of in (None, early):
            recs = wm._load(world, as_of, perspective=perspective)
            res[(world, str(as_of))] = sorted(
                (a.id, a.attester, a.world, a.stance, a.polarity, str(a.start), a.recorded_at.isoformat(),
                 acceptance_state(a, perspective, as_of), superseded(a, perspective, as_of),
                 usable(a, perspective, as_of), tuple(sorted(r.id for r in a.superseded_by)))
                for a in recs.values())
    res["evidence"] = wm.evidence_of(out["evd"])
    return res


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_migration_preserves_identity_authority_visibility_and_evidence(dbs, driver, selective):
    wm, out = legacy_world(dbs, selective)
    early = wm.clock.now - timedelta(seconds=3)                       # a historical knowledge time
    before = {p: snapshot(wm, out, p, early) for p in ("system", "ann", "bob")}
    with driver.transaction(wm.database, READ) as tx:
        count = len(list(tx.query("match $a isa attestation;").resolve().as_concept_rows()))
    plan = M.plan(classification(wm.database, out, MIGRATE), wm.database)
    assert {t.attestation for t in plan.targets} == {out["att"][k] for k in MIGRATE}     # never the ambiguous ones
    report = M.migrate(wm, plan)
    assert report["status"] == "complete" and report["migrated"] == len(MIGRATE)
    fresh = WorldModel(driver, wm.database, clock=wm.clock)
    fresh.selective = selective
    after = {p: snapshot(fresh, out, p, early) for p in ("system", "ann", "bob")}
    assert after == before                                      # ids, attesters, acceptance, supersession, worlds, evidence
    recs = fresh._load(out["w"], None)
    assert all(recs[out["att"][k]].end_basis == "instant" and recs[out["att"][k]].end is None for k in MIGRATE)
    assert recs[out["att"]["amb"]].end_basis == "stated" and recs[out["att"]["e3"]].end_basis == "stated"
    assert M.verify(driver, wm.database, expected_run_digest=report["run_digest"]) == []
    # no replacement assertion and no system-authored claim: the attestation count is unchanged
    with driver.transaction(wm.database, READ) as tx:
        assert len(list(tx.query("match $a isa attestation;").resolve().as_concept_rows())) == count


@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
def test_migration_is_retroactive_for_knowledge_time_and_history_is_reconstructable(dbs, driver, selective):
    wm, out = legacy_world(dbs, selective)
    a = out["att"]["e1"]
    early = wm.clock.now                                     # a knowledge time before the migration
    assert wm._load(out["w"], early)[a].end_basis == "stated"
    report = M.migrate(wm, M.plan(classification(wm.database, out, ["e1"]), wm.database))
    fresh = WorldModel(driver, wm.database)
    fresh.selective = selective
    assert fresh._load(out["w"], early)[a].end_basis == "instant"        # D-33-B: retroactive
    assert fresh.interval(out["w"], out["e1"])[2].end is None
    hist = M.representation_history(driver, wm.database, a)
    assert [h["end_basis"] for h in hist] == ["stated", "instant"]
    assert hist[0]["end"] == (T("10:00").isoformat(), T("10:00").isoformat()) and hist[1]["record"] == M.record_id(a)
    assert report["run_digest"]


def test_an_interrupted_migration_is_refused_by_readers_and_resumes(dbs, driver):
    wm, out = legacy_world(dbs)
    plan = M.plan(classification(wm.database, out, MIGRATE), wm.database)
    first = M.migrate(wm, plan, stop_after=2)
    assert first["status"] == "in-progress" and first["migrated"] == 2
    for call in (lambda: WorldModel.open(wm.database, driver=driver),
                 lambda: WorldModel(driver, wm.database).visible(out["w"])):
        with pytest.raises(C.MigrationIncompleteError, match="Resume it"):
            call()
    assert M.status(driver, wm.database)["migrated"] == 2
    second = M.migrate(WorldModel(driver, wm.database), plan)
    assert second["status"] == "complete" and second["migrated"] == 3 and second["skipped"] == 2
    third = M.migrate(WorldModel(driver, wm.database), plan)
    assert third["migrated"] == 0 and third.get("already_complete")
    assert M.verify(driver, wm.database) == []
    with driver.transaction(wm.database, READ) as tx:
        assert len(list(tx.query("match $m isa representation-migration;").resolve().as_concept_rows())) == 5
        assert len(list(tx.query("match $r isa migration-run;").resolve().as_concept_rows())) == 1


def test_an_interruption_before_the_first_record_and_a_different_plan(dbs, driver):
    wm, out = legacy_world(dbs)
    plan = M.plan(classification(wm.database, out, ["e1"]), wm.database)
    M.migrate(wm, plan, stop_after=0)                                   # module and marker only
    with pytest.raises(C.MigrationIncompleteError):
        WorldModel.open(wm.database, driver=driver)
    other = M.plan(classification(wm.database, out, ["e1", "e2"]), wm.database)
    with pytest.raises(M.MigrationError, match="different plan"):
        M.migrate(WorldModel(driver, wm.database), other)
    assert M.migrate(WorldModel(driver, wm.database), plan)["status"] == "complete"


def test_the_migration_refuses_a_target_that_is_not_equal_ended(dbs, driver):
    wm, out = legacy_world(dbs)
    bad = [{"database": wm.database, "attestation": out["sup_new"], "class": M.INSTANT_CLASS, "evidence_digest": "d"}]
    with pytest.raises(M.MigrationError, match="not an equal-ended stated interval"):
        M.migrate(wm, M.plan(bad, wm.database))
    assert INSTANT_MODULE not in WorldModel.open(wm.database, driver=driver).modules()   # nothing written


def test_tampering_is_detected(dbs, driver):
    wm, out = legacy_world(dbs)
    report = M.migrate(wm, M.plan(classification(wm.database, out, ["e1", "e2"]), wm.database))
    with driver.transaction(wm.database, WRITE) as tx:              # direct administrative access
        tx.query('match $m isa representation-migration, has justification $j; delete has $j of $m;').resolve()
        tx.query('match $m isa representation-migration; insert $m has justification "edited";').resolve()
        tx.commit()
    problems = M.verify(driver, wm.database, expected_run_digest=report["run_digest"])
    assert any("does not match its digest" in p for p in problems)


def test_no_library_api_writes_or_deletes_migration_records():
    """Prevention by the library: only worldmodel/migration.py names the migration types in a write."""
    import re
    from pathlib import Path
    src = Path(C.__file__).parent
    for f in src.rglob("*.py"):
        if f.name == "migration.py":
            continue
        text = f.read_text()
        for m in re.finditer(r'(insert|delete|update|put)[^"]*?(representation-migration|migration-run)', text):
            raise AssertionError(f"{f.name} writes a migration type: {m.group(0)[:80]}")


def test_old_implementations_see_each_record_either_migrated_or_not(dbs, driver, monkeypatch):
    """Between transactions a record is either fully migrated (instant, no end) or not (stated, its end): never an
    instant with an end (falsely certain in pre-DI-33 code, LABS-1.071)."""
    wm, out = legacy_world(dbs)
    plan = M.plan(classification(wm.database, out, MIGRATE), wm.database)
    for n in range(len(MIGRATE) + 1):
        M.migrate(WorldModel(driver, wm.database), plan, stop_after=1) if n < len(MIGRATE) else None
        with driver.transaction(wm.database, READ) as tx:
            rows = list(tx.query('match $a isa attestation, has end-basis "instant", has valid-to-earliest $e;')
                        .resolve().as_concept_rows())
        assert rows == []

