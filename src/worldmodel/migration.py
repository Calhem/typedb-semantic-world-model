"""DI-33 (LABS-1.073): the X1 representation migration (decisions D-33-A, D-33-B, M1; design
docs/stage-e/di33-compatibility-prerequisites/di33-design.md §2-4).

A representation migration corrects how an attestation was **stored**, not what anyone claimed: an equal-ended `stated`
interval [s, s) that its writer intended as an instant becomes an `instant` at s, **in place**. The attestation keeps
its id, attester, stance, basis, polarity, world, start, recorded-at, acceptances and denials, supersession links and
evidence (`rests-on`), because none of them is touched. No replacement assertion is written and no system-authored
domain claim is made: the only new data is a `representation-migration` record per corrected attestation and one
`migration-run` per run. Ordinary supersession is never used.

**The record** (`representation-migration`, module core-0.4-e-instant) holds the prior representation (`prior-end-basis`,
`prior-valid-to-earliest`, `prior-valid-to-latest`), the new one (`new-end-basis`), the migration version, the
execution time (`migrated-at`: **migration time, never a domain knowledge time**), the justification and the source
provenance (`provenance-digest`: the classification evidence's digest), and `record-digest` (SHA-256 over its own
fields). Its id is deterministic (`mig:` + a hash of the attestation id and the version), so a repeat finds it. It is
not an attestation: no attester, stance, basis or polarity; it plays no role in acceptance, supersession, rests-on or
any reader's evidence.

**Procedure** (`migrate`): (1) start: the module and a run marked `in-progress` with the plan's digest, together;
(2) one write transaction per target: the correction and its record, atomically (a half-migrated record never exists);
a target that already has its record is checked and skipped; (3) complete: every target verified, the run digest (over
the sorted record digests) written, the run marked `complete`. While a run is `in-progress` the compatibility gate
refuses every reader and exporter (`migration-incomplete`); running `migrate` again with the same plan resumes it; on a
completed run it does nothing; a different plan for the same version is refused.

**Scope (M1):** only targets classified `demonstrably intended instant` by verified record-level provenance, and not
held unchanged by an owner decision, are migrated (`plan`). This procedure migrates one representation (`stated`
equal-ended to `instant`) and nothing else: it is not a general schema-migration framework.

**Protection and its limits.** TypeDB 3.x has no per-record permissions. Prevention is by the library: nothing but this
module writes the migration types, and it only inserts records and moves a run from `in-progress` to `complete` (no
library API changes or deletes them; tested). Detection is by digests: `verify` recomputes every record digest and the
run digest, and compares with a digest committed outside the database (the migration report) when given. Anyone with
direct administrative access (a driver, TypeDB Studio) can still alter or delete records: that is detected when a
digest no longer matches, not prevented; a database copied without its report has only its own digests, which a
determined writer could recompute.

This module reads and writes with raw transactions, because the gate refuses a database whose migration is in
progress; it reads only the attestations it targets and the migration types.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from typedb.driver import TransactionType

from . import typeql as q

READ, WRITE, SCHEMA = TransactionType.READ, TransactionType.WRITE, TransactionType.SCHEMA
VERSION = "di33-instant/1"
INSTANT_CLASS = "demonstrably intended instant"
MODULE = "core-0.4-e-instant"


class MigrationError(Exception):
    """The migration was refused or found an inconsistency; the message says what and what to do."""


def _iso(t):
    return None if t is None else t.astimezone(timezone.utc).isoformat()


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def record_id(attestation, version=VERSION):
    return "mig:" + hashlib.sha256(f"{attestation}|{version}".encode()).hexdigest()[:16]


def run_id(version=VERSION):
    return "migrun:" + hashlib.sha256(version.encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Target:
    attestation: str
    justification: str           # the class and the provenance that justifies it
    provenance_digest: str       # digest of the record-level evidence (classification)


@dataclass(frozen=True)
class Plan:
    version: str
    targets: tuple               # Target, sorted by attestation id

    @property
    def digest(self):
        return _sha({"version": self.version, "targets": [[t.attestation, t.justification, t.provenance_digest]
                                                          for t in self.targets]})


def plan(classification, database, version=VERSION):
    """The migration plan for `database` from a classification (a list of per-record entries with `database`,
    `attestation`, `class`, optional `owner_decision`, `evidence_digest` and `justification`). Only entries classified
    INSTANT_CLASS without an owner decision holding them unchanged become targets; every other entry is left
    unchanged (M1: intent is never inferred)."""
    targets = []
    for e in classification:
        if e["database"] != database or e["class"] != INSTANT_CLASS or e.get("owner_decision"):
            continue
        targets.append(Target(e["attestation"], e.get("justification") or justification(e),
                              e.get("evidence_digest") or evidence_digest(e)))
    return Plan(version, tuple(sorted(targets, key=lambda t: t.attestation)))


EVIDENCE_FIELDS = ("database", "attestation", "class", "class_reasons", "signature", "correspondence",
                   "build_provenance", "replays", "decided_on_replays")


def evidence_digest(entry):
    """SHA-256 over a classification entry's record-level evidence (docs/stage-e/di33-instant/classification)."""
    return _sha({k: entry.get(k) for k in EVIDENCE_FIELDS})


def justification(entry):
    """The migration record's justification: the class and the provenance that justifies it, in words."""
    b = entry.get("build_provenance") or {}
    site = next((r.get("builder_call_site") for r in entry.get("replays", []) if r.get("database_reproduced")), {}) or {}
    return (f"{entry['class']}: built by {b.get('builder')} at {b.get('build_commit')}; the replay reproduced the "
            f"database exactly and this record one-to-one; the builder call {site.get('file')}:{site.get('line')} "
            f"gave no end to a writer documenting no end as an instant")


def record_fields(rec):
    """The fields a record digest covers (canonical JSON)."""
    return {k: rec[k] for k in ("id", "attestation", "run", "version", "migrated_at", "prior_end_basis",
                                "prior_valid_to_earliest", "prior_valid_to_latest", "new_end_basis", "justification",
                                "provenance_digest")}


def _stored(tx, aid):
    rows = q.rows(tx, """match $a isa attestation, has wm-id == $id, has end-basis $eb;
        try { $a has valid-from-earliest $se; }; try { $a has valid-from-latest $sl; };
        try { $a has valid-to-earliest $te; }; try { $a has valid-to-latest $tl; };""", {"id": aid})
    if len(rows) != 1:
        return None
    r = rows[0]
    return {k: q.opt(r, v) for k, v in (("end_basis", "eb"), ("se", "se"), ("sl", "sl"), ("te", "te"), ("tl", "tl"))}


def _records(tx, version=None):
    """{attestation id: record dict} of the representation-migration records (optionally of one version)."""
    out = {}
    for r in q.rows(tx, """match $m isa representation-migration (migrated: $a, run: $r), has wm-id $id,
        has migration-version $v, has migrated-at $at, has prior-end-basis $peb, has prior-valid-to-earliest $pte,
        has new-end-basis $neb, has justification $j, has provenance-digest $pd, has record-digest $rd;
        $a has wm-id $aid; $r has wm-id $rid; try { $m has prior-valid-to-latest $ptl; };"""):
        rec = {"id": q.opt(r, "id"), "attestation": q.opt(r, "aid"), "run": q.opt(r, "rid"),
               "version": q.opt(r, "v"), "migrated_at": _iso(q.opt(r, "at")), "prior_end_basis": q.opt(r, "peb"),
               "prior_valid_to_earliest": _iso(q.opt(r, "pte")), "prior_valid_to_latest": _iso(q.opt(r, "ptl")),
               "new_end_basis": q.opt(r, "neb"), "justification": q.opt(r, "j"), "provenance_digest": q.opt(r, "pd"),
               "record_digest": q.opt(r, "rd")}
        if version is None or rec["version"] == version:
            if rec["attestation"] in out:
                raise MigrationError(f"two migration records for {rec['attestation']!r}")
            out[rec["attestation"]] = rec
    return out


def _run(tx, version):
    rows = q.rows(tx, """match $r isa migration-run, has wm-id $id, has migration-version == $v, has run-status $s,
        has plan-digest $pd, has planned-count $n, has migrated-at $at; try { $r has run-digest $rd; };""",
                  {"v": version})
    if not rows:
        return None
    r = rows[0]
    return {"id": q.opt(r, "id"), "status": q.opt(r, "s"), "plan_digest": q.opt(r, "pd"), "planned": q.opt(r, "n"),
            "started_at": _iso(q.opt(r, "at")), "run_digest": q.opt(r, "rd")}


def _modules(tx):
    return {q.opt(r, "n"): q.opt(r, "v") for r in
            q.rows(tx, "match $m isa schema-module, has module-name $n, has module-version $v;")}


def status(driver, database, version=VERSION):
    """The run of `version` in the database ({id, status, plan_digest, planned, started_at, run_digest, migrated}), or
    None. Read-only; works whatever the gate says."""
    with driver.transaction(database, READ) as tx:
        if MODULE not in _modules(tx):
            return None
        run = _run(tx, version)
        if run is not None:
            run["migrated"] = len(_records(tx, version))
        return run


def run_digest(records):
    return _sha(sorted(r["record_digest"] for r in records))


def migrate(wm, plan, clock=None, stop_after=None):
    """Run (or resume) the migration `plan` on wm's database. Returns a report: {run, status, migrated (this call),
    skipped (already migrated), targets, run_digest}. `stop_after` (tests: an interruption) stops after that many
    corrections in this call, leaving the run in progress. See the module docstring for the steps and guarantees."""
    from .model import INSTANT_MODULE, utcnow
    driver, db = wm.driver, wm.database
    now = (clock or utcnow)()
    with driver.transaction(db, READ) as tx:
        installed = INSTANT_MODULE in _modules(tx)
        run = _run(tx, plan.version) if installed else None
    if run is not None:
        if run["plan_digest"] != plan.digest:
            raise MigrationError(f"run {run['id']} of {plan.version} was started with a different plan "
                                 f"({run['plan_digest'][:12]}…, this one {plan.digest[:12]}…): refused, nothing written")
        if run["status"] == "complete":
            return {"run": run["id"], "status": "complete", "migrated": 0, "skipped": len(plan.targets),
                    "targets": len(plan.targets), "run_digest": run["run_digest"], "already_complete": True}
    # (1) start: the module and the in-progress marker together
    if run is None:
        with driver.transaction(db, READ) as tx:      # plan check before anything is written
            for t in plan.targets:
                _check_target(tx, t.attestation)
        values = {"id": run_id(plan.version), "v": plan.version, "pd": plan.digest, "n": len(plan.targets),
                  "at": now}
        insert = """insert $r isa migration-run, has wm-id == $id, has migration-version == $v,
            has run-status "in-progress", has plan-digest == $pd, has planned-count == $n, has migrated-at == $at;"""
        if installed:
            with driver.transaction(db, WRITE) as tx:
                q.run(tx, insert, values)
                tx.commit()
        else:
            with wm.operation(schema=True) as op:
                wm.upgrade_to_instant()
                q.run(op.tx, insert, values)
        run = {"id": values["id"]}
    # (2) one transaction per target
    migrated = skipped = 0
    for t in plan.targets:
        if stop_after is not None and migrated >= stop_after:
            return {"run": run["id"], "status": "in-progress", "migrated": migrated, "skipped": skipped,
                    "targets": len(plan.targets), "run_digest": None}
        with driver.transaction(db, WRITE) as tx:
            done = _records(tx, plan.version).get(t.attestation)
            if done is not None:
                _check_migrated(tx, t.attestation, done)
                skipped += 1
                continue
            _correct(tx, t, run["id"], plan.version, now)
            tx.commit()
        migrated += 1
    # (3) complete
    with driver.transaction(db, WRITE) as tx:
        records = _records(tx, plan.version)
        missing = sorted({t.attestation for t in plan.targets} - set(records))
        extra = sorted(set(records) - {t.attestation for t in plan.targets})
        if missing or extra:
            raise MigrationError(f"run {run['id']}: records missing for {missing}, unplanned records {extra}")
        for aid, rec in records.items():
            _check_migrated(tx, aid, rec)
        digest = run_digest(records.values())
        q.run(tx, """match $r isa migration-run, has wm-id == $id, has run-status $s; delete has $s of $r;""",
              {"id": run["id"]})
        q.run(tx, """match $r isa migration-run, has wm-id == $id;
            insert $r has run-status "complete", has run-digest == $rd;""", {"id": run["id"], "rd": digest})
        tx.commit()
    wm._reset_caches()
    return {"run": run["id"], "status": "complete", "migrated": migrated, "skipped": skipped,
            "targets": len(plan.targets), "run_digest": digest}


def _check_target(tx, aid):
    s = _stored(tx, aid)
    if s is None:
        raise MigrationError(f"target {aid!r} is not an attestation of this database: refused, nothing written")
    if not (s["end_basis"] == "stated" and s["se"] is not None and s["se"] == s["sl"] == s["te"] == s["tl"]):
        raise MigrationError(f"target {aid!r} is not an equal-ended stated interval with an exact start (stored: "
                             f"{s['end_basis']}, start [{s['se']}, {s['sl']}], end [{s['te']}, {s['tl']}]): refused, "
                             f"nothing written")


def _check_migrated(tx, aid, rec):
    s = _stored(tx, aid)
    if s is None or s["end_basis"] != rec["new_end_basis"] or s["te"] is not None or s["tl"] is not None:
        raise MigrationError(f"{aid!r} has a migration record but its stored representation is {s}: the database was "
                             f"changed outside the migration")
    if rec["record_digest"] != _sha(record_fields(rec)):
        raise MigrationError(f"the migration record of {aid!r} does not match its digest")


def _correct(tx, t, run, version, now):
    """The correction of one attestation and its record, in the caller's transaction (committed together)."""
    _check_target(tx, t.attestation)
    s = _stored(tx, t.attestation)
    rec = {"id": record_id(t.attestation, version), "attestation": t.attestation, "run": run, "version": version,
           "migrated_at": _iso(now), "prior_end_basis": s["end_basis"], "prior_valid_to_earliest": _iso(s["te"]),
           "prior_valid_to_latest": _iso(s["tl"]), "new_end_basis": "instant", "justification": t.justification,
           "provenance_digest": t.provenance_digest}
    rec["record_digest"] = _sha(record_fields(rec))
    q.run(tx, """match $a isa attestation, has wm-id == $id, has valid-to-earliest $te, has end-basis $eb;
        delete has $te of $a; has $eb of $a;""", {"id": t.attestation})
    q.run(tx, """match $a isa attestation, has wm-id == $id, has valid-to-latest $tl; delete has $tl of $a;""",
          {"id": t.attestation})
    q.run(tx, """match $a isa attestation, has wm-id == $id; $r isa migration-run, has wm-id == $run;
        insert $a has end-basis "instant";
        $m isa representation-migration (migrated: $a, run: $r), has wm-id == $mid, has migration-version == $v,
        has migrated-at == $at, has prior-end-basis == $peb, has prior-valid-to-earliest == $pte,
        has prior-valid-to-latest == $ptl, has new-end-basis "instant", has justification == $j,
        has provenance-digest == $pd, has record-digest == $rd;""",
          {"id": t.attestation, "run": run, "mid": rec["id"], "v": version, "at": now, "peb": s["end_basis"],
           "pte": s["te"], "ptl": s["tl"], "j": t.justification, "pd": t.provenance_digest,
           "rd": rec["record_digest"]})


def verify(driver, database, version=VERSION, expected_run_digest=None):
    """Check the migration records of `version`: every record digest, the run digest, the run's status and count, and
    each migrated attestation's stored representation; and, when given, the run digest committed outside the database.
    Returns a list of problems ([] when everything verifies). Read-only."""
    problems = []
    with driver.transaction(database, READ) as tx:
        if MODULE not in _modules(tx):
            return [f"the database does not record {MODULE}"]
        run = _run(tx, version)
        records = _records(tx, version)
        if run is None:
            return [f"no migration run of {version}"] if records else []
        if run["status"] != "complete":
            problems.append(f"run {run['id']} is {run['status']}")
        if run["planned"] != len(records):
            problems.append(f"run {run['id']} planned {run['planned']} records; {len(records)} exist")
        for aid, rec in sorted(records.items()):
            if rec["record_digest"] != _sha(record_fields(rec)):
                problems.append(f"record {rec['id']} ({aid}) does not match its digest")
            s = _stored(tx, aid)
            if s is None or s["end_basis"] != "instant" or s["te"] is not None or s["tl"] is not None:
                problems.append(f"{aid} has a migration record but is stored as {s}")
        if run["status"] == "complete" and run["run_digest"] != run_digest(records.values()):
            problems.append(f"run {run['id']}: the run digest does not match its records")
        if expected_run_digest is not None and run["run_digest"] != expected_run_digest:
            problems.append(f"run {run['id']}: the run digest differs from the committed report's")
    return problems


def representation_history(driver, database, attestation):
    """The stored representations of an attestation (read-only): [{"end_basis", "end", "from", "record"}], the
    pre-migration one first when the attestation was migrated (reconstructed from its record: the current
    representation with the prior end basis and end), then the current one. `from` is the migration time for the
    current representation of a migrated attestation (None otherwise); it is never a domain knowledge time."""
    with driver.transaction(database, READ) as tx:
        s = _stored(tx, attestation)
        if s is None:
            raise MigrationError(f"no attestation {attestation!r}")
        recs = _records(tx) if "representation-migration" in {
            r.get("t").get_label() for r in q.rows(tx, "match relation $t;")} else {}
    current = {"end_basis": s["end_basis"], "end": None if s["te"] is None else (_iso(s["te"]), _iso(s["tl"])),
               "from": None, "record": None}
    rec = recs.get(attestation)
    if rec is None:
        return [current]
    prior = {"end_basis": rec["prior_end_basis"], "end": (rec["prior_valid_to_earliest"], rec["prior_valid_to_latest"]),
             "from": None, "record": None}
    return [prior, {**current, "from": rec["migrated_at"], "record": rec["id"]}]


def now_utc():
    return datetime.now(timezone.utc)
