# DI-33 architectural review: explicit instants (LABS-1.069)

**Status: investigation only; for decision.** Branch `feature/di33-investigation` from the pre-correction baseline
`a391763`, kept apart from the DI-37 production diff. The explicit `instant` end basis is approved in principle. Its
implementation and migration are **not** authorised, and nothing here changes production code, schema or data. The
probe used disposable databases (`wm-probe-di33-*`), all dropped. The inventory only read the kept reference
databases.

Earlier proposal: [e2-final/di33-decision-proposal.md](e2-final/di33-decision-proposal.md). Material: [di33-investigation/](di33-investigation/).

## 1. Schema probe (TypeDB 3.14.1)

`di33_schema_probe.py` ([output](di33-investigation/schema-probe.out.json)). Each candidate ran on a fresh database
built with the full core modules, holding one attestation of every end basis: stated, unknown, until-superseded, an
equal-ended stated interval, and a measurement written at an instant.

| Transition | Result |
|---|---|
| `define attribute end-basis value string @values(…, "instant");` | **refused** (DEX15: a different `@values` is already defined; "try redefine") |
| `redefine attribute end-basis @values(…);` (annotation only) | **refused** (ANN3: not supported this way) |
| `redefine attribute end-basis value string @values("stated", "unknown", "until-superseded", "instant");` | **accepted**; all 9 existing records preserved (before/after identical) |
| the same redefine, installed as a recorded core module (`core-0.4-e-instant`) | **accepted**; records preserved |

After an accepted transition:

| Check | Result |
|---|---|
| write `instant` (migrating an existing record) | accepted |
| write an undeclared value | refused (CNT8: the constraint still holds) |
| **repeat the same redefine** | **refused** (REX25: already defined). Not idempotent: an upgrade must check the current constraint or module record first, as `upgrade_to_a0` does |
| revert to three values while an `instant` record exists | **refused** (CNT8/SVL58): the database protects existing data; a rollback must migrate the records back first |
| current readers on a migrated record (`end-basis "instant"`, end still equal to start) | no failure; `verdict` False at and after the start. Today's code gives `instant` no meaning; only the reader change does |
| schema export, format 3 | builds and validates with no errors in both cases; the new value appears in the exported schema |
| **export attribution, raw redefine** | **failed**: the 4-value constraint is unresolved ("in the database but not in the replay") |
| **export attribution, recorded module** | **verified**: the constraint is attributed to `core-0.4-e-instant` |

**Conclusions.**
- The extension is safe on TypeDB 3.14.1 by `redefine` (value type and constraint restated), and existing records
  are preserved.
- It must be shipped as a **recorded core module**, so that the export's replay attribution stays verified.
- Its upgrade step must be **guarded**, because the redefine is not repeatable.
- A rollback needs a data migration first.

## 2. Can existing equal-ended records be classified? (items 40-41)

`di33_equal_end_inventory.py` ([output](di33-investigation/equal-end-inventory.out.json)) read every attestation with
end basis `stated` and identical start and end, in the kept databases.

| Database | Attestations | Stated end | Equal-ended | What they are |
|---|---:|---:|---:|---|
| `wm-probe-stage-e` | 322 | 46 | 4 | 2 event descriptions (`account`), 2 official acts (`act_in_office`) |
| `wm-reference-gearbox` | 159 | 18 | 1 | 1 event description |
| `wm-reference-lab` | 45 | 8 | 0 | — |
| `wm-reference-organisation` | 33 | 5 | 3 | 1 event description, 2 official acts |

(The inventory's label match printed the official acts as "other content"; they are event-description intervals.)

**What the database records about intent: nothing that separates the cases.**
- **The ambiguous stored form:** the five writers that default `end = end or start` (`account`, `act_in_office`,
  `replace_part`, `take_sample`, `measure`) store "no end given" and "end given equal to the start" identically:
  `end-basis "stated"`, equal bounds.
- **Content type does not decide intent:** a caller can pass `end == start` on purpose (an explicitly empty interval)
  through any writer, including `attest`.
- **A measurement's link to its result record does not decide intent either:** it identifies a measurement, not
  whether the caller gave an end.
- **What can recover intent:** only provenance outside the stored record:
  - the **writing program**: the example builders behind the reference databases can be re-run with tracing, and
    replay knows which calls passed an end;
  - an **external log**.

So item 41 is confirmed. Writer or content category alone does not establish original intent.

**Classes for migration:**

| Class | How identified | Example |
|---|---|---|
| unambiguous instant | the writing call is known (replay of a known builder, or a log) to have given no end | reference databases built by the example scripts |
| unambiguous explicitly empty interval | the writing call is known to have given `end == start` | none found |
| ambiguous | equal-ended, `stated`, no external provenance | any user database written before the change |

## 3. Migration alternatives (item 42)

| | Policy | Unambiguous records | Ambiguous records | Provenance | Audit and repeatability |
|---|---|---|---|---|---|
| **M1 (recommended)** | migrate only what is unambiguous; ambiguous records are reported and left as they are | migrated to `instant` (end removed, `end-basis "instant"`) by a versioned migration | **kept** as `stated` equal-ended (empty), listed in a per-record report for an owner decision | the original attestation is superseded by a migrated attestation, so the original stays visible at earlier knowledge times; or, if in-place, the old values are recorded in a migration record | a migration record per run (version, counts, ids); re-running is a no-op |
| M2 | category policy: migrate every equal-ended measurement content and event-description interval | migrated | **migrated by assumption** (a writer default is the likely cause) | as M1 | as M1; the assumption is stated in the record |
| M3 | no migration: only new writes use `instant`; old records keep today's meaning | unchanged | unchanged | unchanged | trivial |
| M4 | owner-supplied policy per database (an explicit mapping file: ids or categories to classes) | per mapping | per mapping | as M1 | the mapping file is part of the migration record |

- **Supersession or in place.** Supersession keeps the original record and its knowledge time. Queries `as_of` before
  the migration then still see the old meaning, which is the auditable choice. It doubles the affected records, so
  record counts change. In-place migration keeps counts but needs a migration record to stay auditable.
  **Recommendation: supersession by a system migration attester**, for an honest knowledge-time history.
- **Replay semantics.** A replay with the new writers produces `instant` where the old writers produced equal ends.
  Two rules follow:
  - replay-based attribution must compare replays of the **same writer version**, or treat the migration as a
    recorded step;
  - the reference-answer baselines must be regenerated after the migration as a new, separately identified baseline,
    never silently replaced.

## 4. Export compatibility (item 43)

- **No new format version is needed.** Export format 3 represents attribute value constraints generically: the
  exported schema validated with the fourth value and no format change.
- **The compatibility problems are elsewhere:**
  - **Older exporters:** an older implementation's exporter, reading a migrated database, does not know the module.
    Its attribution reports the constraint as unresolved. The export still builds; attribution is not verified.
  - **Older readers:** older code reading a migrated database treats `instant` as giving no information (silent
    after the start). That is wrong but safe: no false certainty. Older writers can still write the three old values.
- **Recommendation:** a format-3 compatibility note, plus a minimum implementation version recorded in the module
  record, so a consumer can tell that it is too old.

## 5. Inventory of affected writers and readers (item 44)

| Area | Code | Effect of `instant` |
|---|---|---|
| core write rule | `model.attest` (computes `end-basis`) | a new branch: no end and an instant flag → `instant`; `end == start` stays `stated` |
| writers defaulting `end = start` | `dynamics.account`, `organisation.act_in_office`, `mechanical.replace_part`, `laboratory.take_sample`, `qualities.measure` | write `instant` when no end is given |
| interval semantics | `semantics.in_interval`, `semantics.verdict` | one new case: a certain instant holds at `t == start` only; an uncertain instant window gives None inside the window and False after it |
| judgement layer | `judgement.*` (uses `verdict`) | follows from `in_interval` |
| value and state readers | `holds`, `value_at`, `facts_about`, `office_holders`, `occurrence_status`, `poses`, `where`, `transform_between` (edges at t) | follow from `in_interval` |
| measurement readers | `measurements` (t filter), `compare_measurements` (comparability at one instant), `measurement_calibration`, `calibration_status` | instants compared as closed points (SD-MEA-2) |
| ordering and change readers | `interval` (returns the windows), `before`, `changes` (boundaries), `explain`, `effects_of` | `before` must treat an instant as a closed point and never discard a shared possible instant (SD-CAU-5, DI-36) |
| export and replay | `schema_export` (module attribution), reference-answer snapshots | new module; new baseline after migration |

## 6. Temporal categories to keep distinct (items 45-46)

| Category | Stored as (proposed) | Holds | Ordering |
|---|---|---|---|
| certain instant | start exact, `end-basis "instant"` | exactly at the start | a closed point: `before(a, b)` is certain only when a's instant is certainly earlier than every possible instant of b |
| uncertain instant window | start window `[e, l]`, `instant` | at one unknown instant of the window: possible inside (None), certainly over after `l` | **possible** ordering when windows overlap or touch; **established** only when every possible pair is ordered |
| bounded validity interval | start, `stated` end, end > start | over [start, end) (half-open) | durative intervals that touch are "before" (unchanged) |
| explicitly empty interval | start, `stated` end == start | nowhere | not comparable as a happening; kept as stated |
| until superseded / unknown end | as today | as today | as today |

- **Possible versus established ordering:** `before` reports established precedence only. A possible ordering (the
  windows allow either order, or share an instant) is never reported as established (SD-CAU-5, SD-CAU-10).
- **Interaction with DI-36:** the instant representation is a precondition for DI-36's first component. DI-36's
  second component (certainty across every usable account) is independent of it.

## 7. Decisions required

1. **Representation:** confirm `end-basis "instant"`, delivered as the recorded core module `core-0.4-e-instant`
   with a guarded upgrade (§1).
2. **Migration policy:** M1 (unambiguous only; ambiguous reported), M2, M3 or M4 (§3).
3. **Migration mechanics:** supersession by a migration attester (recommended) or in place with a migration record.
4. **Provenance source for "unambiguous":** whether replay of known builders (the reference databases) may establish
   intent.
5. **Export:** a format-3 compatibility note with a minimum implementation version in the module record (recommended),
   or a new format version.
6. **Baselines:** after migration, regenerate the reference answers and views as a new, separately identified
   baseline, attributing every change to SD-MEA-2 or SD-CAU-5.
7. **Sequencing:** DI-33 first, then DI-36 on the same representation, as already in the programme (step 4, then
   step 6).
