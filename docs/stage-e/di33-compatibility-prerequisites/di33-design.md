# DI-33 design: instants, the X1 migration record, format 4 (LABS-1.072 items 69–85; not implemented)

**Status: design for review. Nothing here is implemented.** This increment adds no instantaneous temporal semantics,
migrates no record and installs the instant module into no retained database. It builds on the DI-33 preparation
(`feature/di33-investigation`, `da6d46f`: `docs/stage-e/stage-e-di33-preparation.md`) and the decisions approved at
LABS-1.071 ([decisions.md](decisions.md)). The compatibility gate it depends on is step 0, implemented in this
increment ([deployment.md](deployment.md)).

## 1. Three kinds of compatibility

They are different questions, answered by different mechanisms, and DI-33 must satisfy all three.

| Kind | Question | Mechanism | DI-33 consequence |
|---|---|---|---|
| **Database compatibility** | can this implementation read this database correctly? | the recorded-module gate: registry of core modules, required capabilities (`compatibility.py`) | `core-0.4-e-instant` needs `instant-end-basis/0.4`; only a DI-33 implementation provides it. A database whose migration is incomplete is refused by every implementation, DI-33 included (§3) |
| **Schema-export compatibility** | can a consumer of an export document interpret it? | the document's `format`, checked by each consumer and by the validator (one JSON schema per format) | format 4 defines `instant`; format 3 is written only when the complete exported representation is format-3-compatible (D-33-C, §5) |
| **Replay compatibility** | can this repository's code reproduce what the database records? Two replays: **module replay** (the schema export's attribution reinstalls the recorded modules into temporary databases) and **builder replay** (the example builders re-run record by record: the provenance that can classify an equal-ended record, decision 6) | module files at the recorded version; builder code at a recorded commit, with a digest of the replayed writes | the module replay must reproduce `core-0.4-e-instant`, including the migration-record types; the builder replay is the only admissible justification for migrating a record (M1) |

## 2. The X1 migration record (D-33-A, D-33-B)

**Principle.** A representation migration corrects how a fact was stored, not what anyone claimed. So it changes the
stored representation of the attestation in place, and records exactly what it changed, why, and when, in a separate
record that carries no evidential authority. **Ordinary supersession is never used** (D-33-A): it would change who
said what, who accepted it, which worlds see it and what cites it (measured at LABS-1.071).

**Schema (in the module `core-0.4-e-instant`, with the four-valued `end-basis`):**

```
attribute migration-version, value string;        # e.g. "di33-instant/1"
attribute migrated-at, value datetime-tz;          # migration time: never a domain knowledge time
attribute prior-end-basis, value string;
attribute prior-valid-to-earliest, value datetime-tz;
attribute prior-valid-to-latest, value datetime-tz;
attribute new-end-basis, value string;
attribute justification, value string;             # the classification and the provenance that justifies it
attribute provenance-digest, value string;         # the builder-replay digest of the write that made the record
attribute record-digest, value string;             # SHA-256 over this record's own fields (canonical JSON)
attribute run-status, value string @values("in-progress", "complete");
attribute plan-digest, value string;
relation representation-migration,
  relates migrated @card(1..1),                    # the attestation (keeps its id, attester, links: unchanged)
  relates run @card(1..1),
  owns wm-id @key, owns migration-version @card(1..1), owns migrated-at @card(1..1),
  owns prior-end-basis @card(1..1), owns prior-valid-to-earliest @card(1..1), owns prior-valid-to-latest @card(0..1),
  owns new-end-basis @card(1..1), owns justification @card(1..1), owns provenance-digest @card(1..1),
  owns record-digest @card(1..1);
entity migration-run,
  plays representation-migration:run,
  owns wm-id @key, owns migration-version @card(1..1), owns run-status @card(1..1), owns plan-digest @card(1..1),
  owns migrated-at @card(1..1);
attestation plays representation-migration:migrated;
```

**What each record holds (item 69):**

| Required | Field |
|---|---|
| identity | `wm-id`, deterministic: `mig:` + a hash of (attestation id, migration version), so that a repeat finds the same id |
| original values | `prior-end-basis` (`stated`), `prior-valid-to-earliest` and `prior-valid-to-latest` (the removed end) |
| replacement values | `new-end-basis` (`instant`); the end is absent afterwards |
| version | `migration-version` |
| execution time | `migrated-at` (when the migration ran). **Domain knowledge time is the attestation's own `recorded-at`, unchanged** (D-33-B) |
| justification | the class (`unambiguous instant`) and why: the replayed builder call gave no end |
| source provenance | `provenance-digest`: the builder-replay digest (builder, commit, call site, replayed arguments) |

**Protection against mutation and deletion, and its limits.** TypeDB 3.x has no per-record write permission, so
protection is by the library and by detection:
- **Prevention, in the library:** no API writes, changes or deletes a `representation-migration` or `migration-run`
  except the migration procedure, which only inserts records and moves a run from `in-progress` to `complete`. Every
  attribute is `@card(1..1)`; `wm-id` is a key.
- **Detection:** `record-digest` covers each record's fields; the run's completion stores a digest over the sorted
  record digests; the migration report committed to this repository records the same run digest (an anchor outside
  the database). The migration verifier (§3) and the format-4 export (§5) recompute both and refuse on a mismatch.
- **Limits, stated:** anyone with raw write access to the database (a driver, TypeDB Studio) can delete or alter a
  record. That is detected if the record or run digest no longer matches the committed report; it is not prevented.
  A database copied without its report has only the in-database digests, which a determined writer could recompute.

**Reconstruction of the original representation.** For a migrated attestation, the pre-migration physical
representation is the current one with `end-basis` replaced by `prior-end-basis` and the end set to
`[prior-valid-to-earliest, prior-valid-to-latest]`. A read-only `representation_history(attestation)` returns both
(before and after `migrated-at`). Nothing else about the attestation changed, so nothing else needs reconstructing.

**No new evidential authority.** The record is not an attestation: it has no attester, stance, polarity or basis; it
plays no role in acceptance, supersession, `rests-on` or any reader's evidence. Readers never cite it. Its
justification is provenance about how the record was written, not evidence about the world.

**Everything else is preserved, because nothing else is touched:** the attestation's id, attester, acceptances and
denials (they name the attestation, which keeps its id), supersession links, world and world inheritance (variant
worlds see the same attestation), evidence references (`rests-on`, gold, fixtures, reference snapshots).

**Atomic per record.** One write transaction per attestation: delete `valid-to-earliest`, `valid-to-latest` and
`end-basis "stated"`, insert `end-basis "instant"` and the `representation-migration` record. A half-migrated record
(end basis changed, end kept) reads as falsely certain in today's code (LABS-1.071), so it must never exist; the
transaction makes it impossible.

## 3. The migration procedure

**Chosen: a resumable procedure with an explicit incomplete-migration state.** (A single transaction for the whole
database would also avoid partial states, but its size grows with the database and it cannot report progress; the
per-record atomicity is needed in either case.)

1. **Plan (read only).** Classify every equal-ended `stated` attestation (§6) and write the plan: the target ids, each
   with its justification. The owner reviews the report before step 2.
2. **Start (one schema transaction).** Redefine `end-basis` (four values), add the migration types, record the module
   `core-0.4-e-instant`, and insert a `migration-run` with `run-status "in-progress"` and the plan digest. The
   module record and the in-progress marker appear together, so there is no moment when the module is recorded
   without the marker.
3. **Migrate (one transaction per target).** Skip a target that already has its record (after checking that its
   stored values equal the record's replacement values); otherwise migrate it (§2).
4. **Complete (one transaction).** Verify every target has its record and its stored values match; write the run
   digest; set `run-status "complete"`.

**Readers refuse a partially migrated database.** Compatibility gate 2 (shipped with DI-33) adds a state,
`migration-incomplete`: a `migration-run` with `in-progress` is refused by every reader and exporter, naming the run
and its progress, with the action "resume the migration". (Implementations with gate 1 already refuse the database
because of the module; pre-gate implementations read each record either fully migrated or not at all, silent but
never falsely certain.)

**Interruption and repeatability.** After an interruption at any point, running the procedure again resumes from the
plan (step 3 skips finished records). On a complete database it finds the run complete and does nothing. A different
plan for the same version is refused (the plan digest differs).

## 4. Reader semantics after migration (D-33-B)

- **Retroactive for domain knowledge time:** every `as_of` reads the stored representation, so a query whose
  knowledge time precedes the migration also reads the instant. The correction says how the fact should always have
  been stored.
- **Migration time is never a knowledge time:** `migrated-at` is not compared with `as_of`, `recorded-at` or any valid
  time. It is only reported (audit, export, `representation_history`).
- **Reconstructable history:** the pre-migration representation is available from the record (§2), for audit and for
  the separate pre-migration reference baseline.

## 5. Format 4 (D-33-C)

**`wm-schema-export/4`** = format 3 plus:
- **required compatibility** (`requires`): the recorded core modules and their versions, the capabilities needed
  (`instant-end-basis/0.4`), and the minimum implementation (`compatibility gate 2, with DI-33`);
- **instant semantics:** `end-basis` has four values; `instant` means "at exactly its start (an exact instant or an
  uncertain window), with no end", defined in the format's documentation and its JSON schema;
- **migration records:** a `migration` section per run: version, status, plan digest, run digest, the count of
  migrated attestations, and the migrated attestation ids with their record digests (the record content stays in the
  database; the export lets a consumer verify it);
- **validation:** a JSON schema for format 4; the validator keeps reading formats 1–3 against their own schemas, and
  refuses a format-4 document whose `migration` run is `in-progress` or whose digests do not verify;
- **replay:** the attribution replay reinstalls `core-0.4-e-instant` from the module files at the recorded version and
  must reproduce the four-valued attribute and the migration types exactly (replay compatibility, §1);
- **downgrade refusal:** `as_format(3)` is refused unless the complete exported representation is format-3-compatible.
  Since the module redefines `end-basis` and adds types format 3 cannot describe, any database recording
  `core-0.4-e-instant` is refused for format 3, naming the module, as format 2 is already refused for set-valued
  event-role constraints. A database without the module exports format 3 unchanged. The module itself cannot be
  removed while it is recorded (a one-way upgrade, like the multiplicity module).

## 6. Migration scope: M1 and the 8 ambiguous records

- **M1 (binding):** only a record classified as an **unambiguous instant** by verified builder replay (the replayed
  call gave no end) is migrated. Content type, writer category and likely defaults are never evidence of intent.
- **The 8 ambiguous records stay unchanged** (owner decision). They are listed individually in every migration report,
  as `ambiguous (unchanged; intent not inferred)`, whatever the replay says. Identified read-only at LABS-1.072
  ([ambiguous-records.out.json](ambiguous-records.out.json); script
  [di33_ambiguous_records.py](di33_ambiguous_records.py)):

| Database | Attestation | World | Attester | Content | Start (= end) |
|---|---|---|---|---|---|
| `wm-probe-stage-e` | `att:0a809644416342ca` | `org` | `acme` | event `ev-appoint-fay` | 2026-11-06 09:00 UTC |
| `wm-probe-stage-e` | `att:2565e19fcc354d2a` | `actual` | `inspector` | event `ev-sign-off` | 2026-11-05 16:00 UTC |
| `wm-probe-stage-e` | `att:574cc64d958d4390` | `org` | `cal` | official act `ev-cal-signs` | 2026-11-09 09:00 UTC |
| `wm-probe-stage-e` | `att:716fb1d1ebb04b68` | `org` | `bea` | official act `ev-bea-signs` | 2026-11-05 09:00 UTC |
| `wm-reference-gearbox` | `att:5817ee467a234b47` | `actual` | `inspector` | event `ev-sign-off` | 2026-11-05 16:00 UTC |
| `wm-reference-organisation` | `att:33af1acacfe04ef7` | `org` | `acme` | event `ev-appoint-fay` | 2026-11-06 09:00 UTC |
| `wm-reference-organisation` | `att:9dd2145159764579` | `org` | `cal` | official act `ev-cal-signs` | 2026-11-09 09:00 UTC |
| `wm-reference-organisation` | `att:c219682cba2b470d` | `org` | `bea` | official act `ev-bea-signs` | 2026-11-05 09:00 UTC |

Each has one acceptance and no supersession link. `wm-reference-lab` has none.

**Found at LABS-1.072, for an owner decision:** the LABS-1.069 inventory covered 4 of the 12 retained databases. The
other 8 hold **52 further** equal-ended `stated` records (60 in all), listed individually in
[equal-ended-all-retained.out.json](equal-ended-all-retained.out.json): 4 each in `wm-probe-pre-e-d`, `-d-new`, `-d-u`,
`-mp-new` and `-mp-u` (the same four events as `wm-probe-stage-e`), 30 in `wm-probe-pre-e-d-x` (16 replacements,
10 official acts and 4 events), and 1 each in `wm-reference-gearbox-c` and `-d1` (`ev-sign-off`). The
approved decision names the 8; nothing here classifies the other 52. They stay unchanged, and M1 applies to them as to
any record: none is migrated without verified provenance and the owner's approval of the migration report.

## 7. The final temporal matrix

Intervals are half-open `[s, e)`; a window `[e₁, l₁]` is the possible values of one uncertain instant (closed,
SD-CAU-5). `before(a, b)` answers True only when the order is **established**; otherwise None, never True for a merely
possible order; across several accounts only when established under every combination (SD-CAU-10).

| Case | Representation after DI-33 | Holds at t | `before(a, b)` against `[s₂, …)` | Owner |
|---|---|---|---|---|
| certain instant at s | start s, no end, `instant` | t = s: **yes**; other t: silent (no information), never "no" | True iff s < s₂; s = s₂: **None** | DI-33 (holds) + DI-36 (before) |
| uncertain instant, window [e₁, l₁] | start window, no end, `instant` | inside the window: **None** (possibly); outside: silent | True iff l₁ < earliest(s₂); equality: **None** | DI-33 + DI-36 |
| bounded interval [s, e) | start, end, `stated` | s ≤ t < e: yes; t ≥ e: no; t < s: silent | True iff latest(e) ≤ earliest(s₂) ("meets" is before) | unchanged |
| **explicitly empty interval [s, s)** | start = end, `stated` (only by an explicit writer choice after DI-33; the 8 ambiguous records stay in this form) | at no instant | **None: it cannot establish occurrence ordering (D-33-D).** Its endpoints are compared only by a reader whose contract explicitly asks about boundaries | DI-36 |
| unknown end | start, no end, `unknown` | from s: silent | **None** unless the end is known (today: True when s ≤ s₂, a false certainty) | DI-36 reader (does not need DI-33) |
| until-superseded end | start, no end, `until-superseded` | from s until superseded: yes | None while unsuperseded; afterwards bounded by the replacement's start | DI-36 reader |
| interval end = instant | `[a, 12)` and instant 12 | — | **True** (12 is outside a) | unchanged |
| instant = interval start | instant 12 and `[12, …)` | — | **None** | DI-33 + DI-36 |
| two instants at the same time | 12 and 12 | — | **None** both ways | DI-33 + DI-36 |
| possible vs established | any windows | — | True only if every possible end precedes every possible start (half-open for intervals, closed for instants) | DI-36 reader |

## 8. Affected writers, readers, exporters and replay paths

| Kind | Component | Change under DI-33 |
|---|---|---|
| writers | `WorldModel.attest` (and `deny`, `record_event`, `declare_existence`, `create_thing`, which call it) | accept an explicit instant (`instant=True`, or `start` with no `end` where the writer's contract says "at an instant"); `end == start` stays an explicit empty interval |
| writers | the five defaulting writers: `dynamics` account (`end or start`), `organisation.act_in_office`, `mechanical.replace_part`, `laboratory.take_sample`, `qualities.measure` | write `instant` when no end is given, instead of `end = start` |
| writers | `WorldModel.end` (adds an end by supersession) | refuse an instant attestation (an instant has no end to add) |
| readers | `semantics.in_interval`, `semantics.certainly_before`, `WorldModel` `certainly_before` (model.py), `dynamics.interval` | instant semantics (§7); `before` rows are DI-36 |
| readers | `holds`, `judgement`, `occurrence_status`, `value_at` and the measurement readers, `changes`, `explain`, `process_steps`, `effects_of` | through `in_interval` / `interval`; tested per matrix row on both query paths |
| gate | `compatibility.py` | provide `instant-end-basis/0.4`; add `migration-incomplete` (gate 2) |
| exporters | `schema_export` (`export.py`, `introspect.py`, `validate.py`, JSON schemas, `docs.py`, `explorer.html`) | format 4 (§5); `as_format(3)` refusal |
| replay | `schema_export/attribution.py` (module replay) | reproduce `core-0.4-e-instant` |
| replay | builder replay (new, read-only) | classification provenance for M1 |
| replay | `evaluation/loader.py` (E2 fixtures), the E1 harness, reference snapshot and view scripts | fixtures that write `measure` without `end` become explicit instants; snapshots regenerated into a **separate** migrated baseline |
| display | `scripts/show_*.py` | print `instant` |

## 9. Bounded plan, with test and migration gates

| Step | Content | Gate |
|---|---|---|
| 0 | the recorded-module gate (**done in this increment**, awaiting review) | 4 configurations; references unchanged ([deployment.md](deployment.md)) |
| 1 | module `core-0.4-e-instant`: the four-valued redefine and the migration types; guarded `upgrade_to_instant()` (refused when the types exist without a record; one-way) | module installs on a disposable database; the gate refuses it in a gate-1 implementation; repeat is a no-op |
| 2 | writers (§8) | writer tests; existing writes without the new flag unchanged |
| 3 | readers: instant semantics in `in_interval` and `interval` (not `before`: DI-36) | one focused test per matrix row, both query paths |
| 4 | gate 2: `instant-end-basis/0.4` provided; `migration-incomplete` refused | tests for every state, every entry point |
| 5 | builder replay and classification report (read-only) for each retained database | report reviewed by the owner; the 8 ambiguous records listed unchanged |
| 6 | migration procedure (§3) on **disposable copies** | interruption at each step and resume; repeat is a no-op; digests verify; old implementation reads every record either migrated or not |
| 7 | format 4 and the `as_format(3)` refusal | export checks; validator for formats 1–4 |
| 8 | separate migrated reference baseline (copies); attribution of every change to SD-MEA-2 or SD-CAU-5 | zero unattributed changes; the pre-migration baseline kept |
| 9 | migration of the retained databases, one at a time, **only after owner approval** | the committed migration report's run digest matches |

Out of scope: DI-36's ordering corrections, any change to supersession, a general schema-migration framework (this
procedure migrates one representation, `stated` equal-ended to `instant`, and nothing else).
