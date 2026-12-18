# Complexity assessment: baseline and projection after B2 (LABS-1.084 §4)

Measured 2026-12-18 on branch `feature/e3-b2-plan` (production code identical to `5938b81`; the B1 library as validated at
`1faf463`). Two tools, both committed:
- `native/b2/complexity.py` (static, no database) → `native/b2/results/complexity.json`
- `native/b2/roundtrips.py` (on a throwaway TypeDB 3.14.1 server) → `native/b2/results/roundtrips.json`

**Lines of code are not used as the measure of complexity or of TypeDB dependence.** They are reported with four other
measures: where each semantic decision is made, how many requests and rows a reader needs, how many rules exist twice, and
how many external dependencies there are.

## 1. Baseline: Python production code
`src/worldmodel`, counting code lines only (no blank lines, comments or docstrings).

| Role | Modules | Code lines | Functions and methods | Classes |
|---|---|---|---|---|
| Facade (`model.py`): loader, core readers, writers, schema | 1 | 1,533 | 112 | 6 |
| Semantic rules in pure Python (`semantics.py`, `judgement.py`) | 2 | 615 | 60 | 12 |
| Domain readers and writers (dynamics, physical, spatial, qualities, agency) | 5 | 1,628 | 111 | 6 |
| Profiles (organisation, laboratory, mechanical) | 3 | 514 | 39 | 0 |
| Schema, profiles, compatibility, migration | 4 | 939 | 65 | 17 |
| Query helpers and keys | 3 | 103 | 15 | 0 |
| Schema-export tooling | 10 | 1,301 | 73 | 13 |
| Example worlds | 5 | 633 | 16 | 0 |
| **Total** | **33** | **7,266** | **491** | **54** |

## 2. Baseline: TypeQL

| Text | Lines | Functions | Canonical or generated |
|---|---|---|---|
| Production schema, 19 module files | 238 | 2 (`parts_in`, `frames_linked`) | canonical |
| B0 experimental functions (`native/functions`) | 484 | 66 | canonical, superseded by B1 for the core |
| B1 layers 1-5 and 7 | 334 | 39 | canonical, hand-written |
| B1 layer 6, core slots only | 233 | 30 | **generated** from the database's slot records |
| B1 layer 6, with the organisation profile | 281 | 38 | **generated** |
| B1 canonical library, organisation profile | 609 | 77 | 39 hand-written and 38 generated |
| B1 shared build, organisation profile | 643 | 82 | the canonical text plus 34 generated lines (5 functions) |

## 3. Where semantic decisions are made today
Every production reader except `convert` reads attestation records into Python through the **loader**
(`WorldModel._load`, with `_view`, `_level`, `_world_chain` and `_supersessions`). It then applies the rules in
`semantics.py` and `judgement.py` in Python. TypeDB filters and joins, and computes one closure (`parts_in`).

| Reader | Uses the Python loader | Python rule functions it can reach | Query sites it can reach |
|---|---|---|---|
| `holds` | yes | 17 | 16 |
| `judgement` | yes | 16 | 16 |
| `value_at` / `value_of` | yes | 9 / 7 | 16 / 16 |
| `visible` / `identity` | yes (they *are* the loader's output) | 0 (the rules sit in the loader itself) | 12 / 12 |
| `history` | yes | 2 | 13 |
| `facts_about` | yes | 16 | 15 |
| `office_holders` | yes | 23 | 16 |
| `parts` | yes | 15 | 14 |
| spatial: `transform_between`, `where`, `poses`, `frame_info` | yes | 15-16 | 15-16 |
| measurement: `measurements`, `compare_measurements`, `measurement_calibration`, `calibration_status` | yes | 17-19 | 16-24 |
| dynamics: `causes_of`, `effects_of`, `explain`, `changes`, `process_steps`, `occurrence`, `occurrence_status` | yes | 17-22 | 15-21 |
| temporal: `before`, `interval` | yes | 7 / 3 | 12 / 12 |
| `convert` (units; no data) | no | 0 | 6 |

Counts come from a static call map and over-approximate: a reachable function is not always called. In total the readers
can reach 30 of the 60 functions in `semantics.py` and `judgement.py`. **The loader is also read by two writers**, `move` and `destroy`, which judge existing records before they write, and by
`exists`.

**After B1**, the same decisions exist natively for the judgement of one statement: 22 B1 functions state which Python
rule they mirror. They cover lineage, visibility, acceptance, supersession, usability, interval, verdict,
applicability, identity reach and members, restatements, restarts, the decision, support, constraints, alternatives,
replacements and the order of the cases. **No production reader uses them yet.**

## 4. Requests and rows per reader (measured)
Each of the 60 B0 questions, production reader called warm, once. For every `holds` question the B1 native path was also
asked, warm. Rows are those returned to Python.

| Reader | Questions | Production queries: min / median / max | Production transactions (median) | Production rows (median) | B0 native requests | B1 native queries: min / median / max | B1 native rows (median) |
|---|---|---|---|---|---|---|---|
| `holds` | 34 | 8 / 12 / 43 | 3 | 10 | 4 | **2 / 2 / 3** | **1** |
| `value_at` | 4 | 9 / 9 / 15 | 3 | 6.5 | 3 | - | - |
| `visible` | 2 | 8 / 17 / 26 | 1 | 33 | 1 | - | - |
| `identity` (members) | 4 | 5 / 5 / 5 | 1 | 45 | 1 | - | - |
| `evidence` (from `holds`) | 2 | 9 / 16.5 / 24 | 2.5 | 19.5 | 4 | - | - |
| `applicability` | 3 | 10 / 10 / 10 | 1 | 52 | 2 | - | - |
| `before` | 4 | 10 / 10 / 10 | 2 | 86 | 1 | - | - |
| `parts` | 2 | 7 / 10.5 / 14 | 2 | 21.5 | 1 | - | - |
| `transform_between` | 1 | 8 | 1 | 35 | 1 | - | - |
| `causes_of` | 3 | 83 / 128 / 139 | 40 | 93 | 4 | - | - |
| `compare_measurements` | 1 | 124 | 39 | 235 | 2 | - | - |

- For `holds`, the native path makes **about six times fewer requests** (median 2 against 12) and returns **ten times
  fewer rows** to Python (median 1 against 10).
- **Bytes are not lower over HTTP:** a native `holds` answer is 11-24 KB, because TypeDB's HTTP response repeats the query
  structure. Production's driver (gRPC) bytes were not measured. A driver-based native client would need measuring.
- The B0 prototypes (not validated to B1's standard) show 1-4 requests where production needs 5-139.

## 5. Duplicated semantic logic
- **22 rules exist twice today:** in Python (the reference, used by production) and in TypeQL (B1, used by nothing in
  production). This is deliberate during migration: the Python is the differential reference.
- **One declaration is copied by hand:** the attested constraint `exclusive-office` is declared in the organisation
  profile (Python) and repeated in `library.py` (`SCOPES`).
- **The B0 experimental functions** (66, `native/functions`) overlap the B1 core. They are kept as prototypes for B3-B5.

## 6. External dependencies

| Part | Dependencies |
|---|---|
| Production package | `typedb-driver==3.14.0` only; the rest is the standard library |
| B1 native client and harness | the standard library only (TypeDB's HTTP API) |
| Server | TypeDB CE 3.14.1, pinned by digest |

## 7. Projection after B2
Assumes the B2 proposal (`docs/stage-e/stage-e3-b2-proposal.md`) is carried out and production integration is later
approved. **These are estimates, not measurements.**

| Measure | Today | After B2, before switching production | After B2 integration (separate approval) | After B3-B5 |
|---|---|---|---|---|
| Readers whose semantic decisions run in TypeDB | 0 of 28 | 0 (native path beside production) | 9 of 28 (`holds`, `judgement`, `value_at`, `value_of`, `visible`, `identity`, `history`, `facts_about`, `office_holders`) | 27 of 28 (`convert` stays) |
| Python rule functions still needed | 30 reachable of 60 | 30 | about 27: the other readers still reach 27 of the 30 | about 0-8 (spatial and measurement maths, see the proposal §3) |
| Python loader | used by 27 readers, by `move` and `destroy`, and by `exists` | unchanged | still used by the later readers and the writers | removable |
| Rules held twice (Python and TypeQL) | 22 | 22 + B2 additions (deliberately, for comparison) | the same until the Python is deleted | 0 |
| TypeQL functions (organisation profile) | 77 (+5 shared) | about 85-95 | about 75-85 after consolidation (proposal §6) | grows with B3-B5 |
| Requests for `holds` (median) | 12 | 2 | 2 | 2 |
| Rows to Python for `holds` (median) | 10 | 1 | 1 | 1 |
| External dependencies | 1 | 1 | 1 | 1 |

**The honest reading.** B2 moves the decisions of the core readers into TypeDB and makes them cheaper in requests and
rows. **On its own it removes almost no Python:** of the 30 rule functions the readers reach, 27 are still needed by
readers outside B2, and the loader is still needed by them and by two writers. Python shrinks only as B3-B5 move the
remaining callers, and at the end the loader and most of `semantics.py` and `judgement.py` (about 640 lines with
docstrings) and about 680 lines of `model.py` can go. The proposal (§4) therefore routes the later readers through the
native core readers wherever they can, so that callers leave the loader as early as possible.
