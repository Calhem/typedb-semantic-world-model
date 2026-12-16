# SQ-4: historical compatibility inventory and a bounded migration policy

**Status: proposal (LABS-1.080 G). Nothing implemented.** Source: E3 review §6 SQ-4. Engineering audit EA-15.

## 1. Question

The library carries compatibility paths for every generation of database it has ever written. Which of them must a
first public release keep? What policy should govern compatibility after that?

## 2. Inventory: what the library supports today

| # | Requirement | Code | Contract / decision |
|---|---|---|---|
| H1 | **Pre-A0 databases** (Core 0.3 without proposition ids): readers and writers branch on `has_proposition_ids()` | `model.py:410-433` (`has_proposition_ids`, `upgrade_to_a0`); branches at `model.py:363, 404, 649, 677, 787, 818-832`; `dynamics.py:161` | A0 design. Effects and slots refuse without A0 |
| H2 | **Event-role constraints** (increment D): `upgrade_to_event_roles` | `model.py:466-486` | LABS-1.043, ER-7 |
| H3 | **Event-role multiplicity**: `upgrade_to_event_multiplicity` | `model.py:488-515` | LABS-1.049, MP-1 |
| H4 | **Instant end basis** and the **X1 representation migration**: `has_instants`, `upgrade_to_instant`, `migration.py` (plan / migrate / verify; the gate refuses an `in-progress` run) | `model.py:435-464`, `model.py:942`; `<repo>/src/worldmodel/migration.py` | DI-33, D-33-A/B, M1; CC entries |
| H5 | **Profile version chains**: mechanical 0.1 → 0.2 → 0.3, organisation 0.1 → 0.2 → 0.3, laboratory 0.1 → 0.2; `upgrade_profile` (schema widening, vocabulary, slots, constraints) | `mechanical.py:28-42`, `organisation.py:50-63`, `laboratory.py:35-43`; `profiles.py:84-90`, `profiles.py:396-493` | LABS-1.043, LABS-1.049 |
| H6 | **Compatibility gate**: the registry of 10 exact (module, version) pairs, capability sets, opaque user extensions verified against `LIBRARY_FACTS` | `compatibility.py:1-40`, `compatibility.py:93-111`; `compatibility_schema.json` | LABS-1.072, G-3 |
| H7 | **Schema export formats**: reads `wm-schema-export/1`-`/4` (`validate.py:12-15`); writes 2, 3 and 4 (`export.py:39`); down-conversion with refusal (`export.py:242-283`) | `<repo>/src/worldmodel/schema_export/` | LABS-1.050, LABS-1.078 export |
| H8 | **Legacy representations inside current databases**: equal-ended `stated` intervals that are not migrated (held by owner decision or not demonstrably instants) are read as empty intervals | `semantics.in_interval`; `migration.plan` scope M1 | DI-33 M1, CC-15 |
| H9 | Published **record-level functions** `parts_in`, `frames_linked` (see D-3) | `schema/core/core-0.3.tql` (`parts_in`), `core-0.4-a2.tql` (`frames_linked`); `model.py:2082`, `physical.py:572` | LABS-1.078 export ("records only") |

## 3. Evidence: which generations actually exist

Script: [sq4_retained_generations.py](sq4_retained_generations.py). Output:
[sq4_retained_generations.out](sq4_retained_generations.out). It is **read-only** against the retained server:
- one read transaction per database;
- the `schema-module` records, a count of attestations, equal-ended `stated` attestations, instant records and
  migration runs;
- the presence of the two functions.

| Generation (recorded modules beyond `core=0.3.0` + `core-0.4-a0`) | Profiles | Retained databases |
|---|---|---|
| a, a2, b | none | `wm-reference-gearbox` |
| a, a2, b, c | none | `wm-reference-gearbox-c`, `wm-reference-lab` |
| … d | mechanical 0.1 | `wm-reference-gearbox-d1` |
| … d | organisation 0.1 | `wm-reference-organisation` |
| … d, event-roles | laboratory 0.1, mechanical 0.2, organisation 0.2 | `wm-probe-pre-e-d`, `-d-new`, `-d-u`, `-d-x` |
| … event-multiplicity | laboratory 0.2, mechanical 0.3, organisation 0.3 | `wm-probe-pre-e-mp-new`, `-mp-u`, `wm-probe-stage-e` |
| … + e-instant (current) | organisation 0.3 or none | `wm-eval-*` (evaluation copies) |

Findings:
- **No retained database lacks `core-0.4-a0`.** No pre-A0 database exists, so H1 has no live user.
  - "Core 0.3" is still the **base module** of every database (`core=0.3.0`, `schema/core/core-0.3.tql`). It is not a
    separate generation to drop.
- Every non-evaluation retained database predates the instant basis. Equal-ended `stated` records (the X1
  candidates) are found in 11 of the 12 non-evaluation databases (1 to 30 each; `wm-reference-lab` has none). **No database has a `migration-run`** (the type is absent or the
  count is 0), so X1 has never been run on a retained database.
- Every profile version in every chain (mechanical 0.1-0.3, organisation 0.1-0.3, laboratory 0.1-0.2) occurs in at
  least one retained database.
- D-5 (`d5_identifiers.out`): every one of the 2,257 retained propositions has both identifiers, and its id equals
  `proposition_id(key)`.

## 4. Proposed policy (bounded)

**P-1: one supported generation per release.**
- A public release reads and writes **only databases at its own recorded generation**: the full current core set plus
  the current version of each shipped profile.
- Anything else is refused by the existing compatibility gate (H6) with an actionable message naming the upgrader.
- Readers and writers carry **no generation branches**.

**P-2: an offline, one-way upgrader as a separate entry point** (`python -m worldmodel.upgrade <database>`). It is
the only code that knows old generations.
- It applies the existing steps in order:
  - `upgrade_to_event_roles`;
  - `upgrade_to_event_multiplicity`;
  - `upgrade_to_instant`, plus the X1 plan as a **report** (migration is still an explicit, separate, owner-approved
    step under M1);
  - `upgrade_profile`, for each profile.
- Each step is idempotent and records its module.
- It supports a **bounded window**: generations at or after A0, since every existing database is A0 or later.
- `upgrade_to_a0` and every `has_proposition_ids()` branch (H1) are removed, with the A0 replay kept in history.

**P-3: the window moves only by decision.**
- After the first public release, the upgrader supports **N-1 → N** (the previous public generation) plus the chain
  documented at release time.
- Dropping a generation needs a release note and a period of one release during which the gate's refusal names the
  last library version that can upgrade it.

**P-4: export formats.**
- Write only the current format (4).
- Keep **reading** 1-4, since validation is cheap and does not touch databases.
- The writable formats 2 and 3 (`as_format` down-conversion) are kept only if a named external consumer needs them.
  None is known in the repository (`grep` finds only tests and the LABS-1.078 export).

**P-5: representation legacy inside a database (H8) is data, not code.**
- Unmigrated equal-ended `stated` intervals keep their documented reading (empty interval).
- X1 remains the only way to change them, and it needs owner approval (M1).

**P-6: published functions (H9).** These are part of the schema contract.
- Renames or semantics changes follow D-3: new names for new meanings.
- The old names are kept for one release with their documented "records only" meaning, then removed by a module
  version.

## 5. Expected behavioural changes

- **Readers and writers:** none for current-generation databases.
- **Older-generation databases:** they are refused by the gate until upgraded (today they are read through branches).
- **Frozen corpus:** none. Every E1 and E2 fixture is loaded fresh at the current generation by `evaluation/loader.py`.
- **Tests that exercise pre-A0 or old-generation behaviour in place** would move to upgrader tests. Examples are
  `upgrade_to_a0`, the generation-branch tests, and the `upgrade_profile` chain tests. Inventory at implementation time:
  `grep -rln "upgrade_to_a0\|has_proposition_ids\|upgrade_profile" tests`.

## 6. Migration and compatibility notes

- The retained databases are **reference and probe** databases, not user data. They can be:
  - (a) upgraded once with the P-2 upgrader, on copies, never in place on the retained server without approval;
  - (b) frozen as historical evidence, readable only by the tagged library version that wrote them;
  - (c) regenerated from the scripts that built them (`scripts/show_*.py` reference `wm-reference-*`).
- The upgrade steps are **schema-additive** and recorded. The only data-changing step is X1, which is owner-gated and
  recorded per attestation (`representation-migration`).
- TypeDB server version: the library and all retained databases are on 3.14.1. A public release should state "TypeDB
  3.14.x" and treat a server upgrade as its own compatibility event, outside this policy.

## 7. Recommendation and open points

**Recommendation:** adopt P-1 to P-6.
- Remove the pre-A0 paths (no database needs them).
- Move H2-H5 into a single offline upgrader with an A0+ window.
- Write only export format 4.

Owner decisions needed:
1. For each retained database family, choose (a) upgrade a copy, (b) freeze it with its library tag, or (c)
   regenerate it. Probe databases are cited by earlier evidence, so (b) is suggested for them, and (c) for
   `wm-reference-*`.
2. Should X1 be offered by the upgrader at all for a public release, or stay a project-internal, owner-gated tool?
3. Is a down-converting export (formats 2 and 3) a public feature?
