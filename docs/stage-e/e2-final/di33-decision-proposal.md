# DI-33 architectural decision proposal: explicit instants (LABS-1.068; for decision, not implemented)

## 1. Problem

A happening reported at an instant `s` is stored over `[s, s)`: the writers default the end to the start
(`end = end or start` in `measure`, `account`, `act_in_office`, `replace_part`, `take_sample`). Valid-time intervals
are half-open (SD-CAU-5), so `[s, s)` is **empty**: the content holds at no instant. Consequences found by E2:

- `measurements(t = s)`, `compare_measurements(t = s)` and `measurement_calibration(t = s)` omit a measurement taken at
  `s`; two measurements at one instant are never compared (7 E2 failures in the clarified run: M-018 to M-021, M-023,
  M-024, M-035).
- The writer stores `measure(start=s)` and `measure(start=s, end=s)` identically, so no reader can tell an explicit
  instant from an empty interval (DI-33, inspection).
- DI-36's first component (touching windows of instantaneous events) needs the same distinction for event
  descriptions: "the writer has no explicit instant marker for accounts, as DI-33".

The decision SD-MEA-2 already fixes the semantics: an observation reported at an instant holds at that instant.
What is open is the **representation** and its consequences.

## 2. Options

| | Representation | For | Against |
|---|---|---|---|
| **A (recommended)** | a fourth `end-basis` value, `instant`: the attestation holds exactly at `start` (a point, or, for a start window, at one unknown instant of the window) | one attribute already carries the end's meaning (`stated`, `unknown`, `until-superseded`); every reader already branches on it; the export already lists its values; no new attribute or relation | a schema change to the `@values` constraint of an existing attribute |
| B | a new boolean attribute `instant` on attestation | additive; no change to existing values | two attributes then describe one end (an `instant` with end basis `stated` is contradictory); every reader must check both |
| C | store `end = start + ε` | no schema change | invents precision (against SD-CAU-5 and E2-D's "no invented precision"); ε changes answers near boundaries |
| D | readers treat `end == start` as an instant | no write change | cannot distinguish an explicit empty interval; DI-33's representation component stays open |

**Recommendation: A.**

## 3. Semantics under option A

**Writers.**
- `measure`, `account` and the profile acts given a start and no end write end basis `instant` and **no** end.
  Today they write end = start.
- An explicit `end == start` keeps its stated meaning: an empty interval, end basis `stated`.
- An explicit `end > start` is unchanged.
- `persists=True` (measurement) is unchanged: `until-superseded`.

**Readers.** `in_interval(a, t)` for end basis `instant`:
- With an exact start `s`: True at `t = s`, False after, silent before, as with any start.
- With a start window `[e, l]`, it holds at one unknown instant of the window:
  - certainly not before `e` (silent there, as today);
  - possibly inside the window: None, never True;
  - certainly over after `l`: False.
- Readers that compare or order by time (`compare_measurements`, `before`, `changes`) treat an instant as a closed
  point. A shared possible instant is never discarded (SD-CAU-5).

**Relationship to DI-36.** DI-36 component 1 is the same representation applied to event descriptions. `before`
between two instants or touching windows must keep a shared possible instant. With end basis `instant` on accounts,
`before` can tell an instantaneous event from a durative one ending at the same time. Durative touching intervals
stay "before", as now. Recommendation: **one representation for both**, decided here; DI-36's reader correction
follows DI-33.

## 4. Existing stored records

The stored data cannot tell "written without an end" from "written with end = start", because both are stored as
end = start, end basis `stated`.

| Records | Migrate to `instant`? | Reason |
|---|---|---|
| measurement reported contents and activity accounts with end = start | **yes** | an empty observation interval has no meaning (it would never hold); SD-MEA-2 requires the instant |
| event-description intervals written by `account` and the profile acts with end = start | **yes, with DI-36** | the same writer default; an empty event interval is meaningless |
| any other attestation with end = start (`attest` with an explicit equal end) | **no** | an explicit statement; keep its stated meaning |

The migration is reported per record (id, old and new end basis). It runs once, as a versioned data migration.

## 5. Schema, export, replay

- **Schema:** a new core module version extends `end-basis`'s `@values` with `instant`.
  - The module is replayable like the others, so the schema export's attribution by replay continues to work.
  - TypeDB 3.14.1 must be probed for redefining `@values` on an attribute that already has data, before
    implementation. If an in-place redefinition is refused, a migration path (new attribute value, copy, drop the old
    constraint) is needed and is part of this decision.
- **Export:** export format 3 lists attribute values. The new value appears in the exported schema, and records
  migrated to `instant` appear in exported data.
  - Consumers of format 3 must accept the new value.
  - Proposal: a format-3 minor note, not a new format, because the change is additive at the schema level.
  - A DI-18-style attribution check must show the migrated records reproduced by replay.
- **Replay:** the replay rebuilds stored data from the writers. A replay with the new writers produces `instant`
  where the old one produced end = start. The attribution must therefore compare replays of the same writer version,
  or treat the migration as a recorded step.

## 6. Acceptance gates (for the later implementation increment)

- SD-MEA-2 boundary tests:
  - `measurements(t = s)` includes the instant measurement;
  - two at one instant are compared;
  - a start window gives None inside and False after.
- **Migration report:** every migrated record listed, and no other record changed.
- **E1:** both evaluations unchanged, except any answer that the instant semantics legitimately changes, each listed
  and adjudicated.
- **Reference answers:** the 106,752 rechecked. Every change is listed and attributed to SD-MEA-2, or it is a
  regression.
- **Schema export:** valid, and the export's own fidelity tests pass.
- **E2:** the DI-33 questions (M-018 to M-021, M-023, M-024, M-035) are re-run in a separate evaluation step after
  approval.

## 7. Decisions requested

1. Option A (end basis `instant`), or another option.
2. The migration scope in §4, including event-description intervals together with DI-36.
3. The export versioning: format-3 note or a new format.
4. Whether DI-36's reader correction is sequenced immediately after DI-33.
