# USWM schema and native function library: export (LABS-1.084)

**The B1 library in this package is experimental.** It is not part of the USWM production schema, no production reader
uses it, and it has not been approved for production. It is accepted only as an experimental milestone of semantic
correctness. The schemas in `schema/` are the production schemas, read back from TypeDB.

- Engine: TypeDB CE 3.14.1, image `typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`
- Source: repository `typedb-semantic-world-model`, commit `1faf463` (the accepted B1 revision, tag `e3-b1-accepted`)
- Built and checked by `native/b2/export.py` in that repository; checksums of every file in `MANIFEST.json`

## Validated TypeDB version
**TypeDB CE 3.14.1, the USWM development baseline.** No other version is claimed.
- **TypeDB 3.0 to 3.8 refuse this schema:** `[SYR16] The reserved keyword 'value' cannot be used as an identifier`, at
  `relates value` in `relation has-quality` (reproduced on 3.8.3, 2026-12-18). Those versions reserve `value`.
- **TypeDB 3.10.1 and later:** according to the TypeQL source their parser accepts the schema, but USWM has not been
  validated on them.
- **Production keeps the role name `value`** (owner's decision). A separately labelled compatibility variant that
  renames the role to `measured-value` is in the repository, `docs/compatibility/reserved-value-role/`. The production
  code cannot use it.

## Contents

| Path | What it is |
|---|---|
| `schema/uswm-core.tql` | the **core** schema: every core module (`core`, `core-0.4-a0` to `core-0.4-e-instant`), as TypeDB reports it for a new database |
| `schema/uswm-complete.tql` | the **complete** schema: the core and the three registered profiles (laboratory, mechanical, organisation) |
| `library/canonical/uswm-b1-canonical-core.tql` | the canonical library for the core schema: one `define` query, 69 functions |
| `library/canonical/uswm-b1-canonical-complete.tql` | the canonical library for the complete schema: 77 functions |
| `library/canonical/layers/` | the same complete library as seven files, one per layer. Layer 6 is **generated** (see below) |
| `library/shared/uswm-b1-shared-*.tql` | the **generated optimised** build: the canonical text plus a redundant recursive branch on 5 functions, so that TypeDB 3.14.1 keeps their results (74 and 82 functions) |
| `b1-functions.md` | the function inventory: every function, its arguments, what it decides, what it calls and what calls it |
| `dependencies-core.json`, `dependencies-complete.json` | the dependency map as data: function → the functions it calls |
| `samples/<world>.schema.tql`, `samples/<world>.typedb` | three small sample worlds (synthetic test data), exported by TypeDB: schema text and binary data |
| `queries/*.tql` | 18 representative questions against the samples: the exact queries the client sends, with the answer production gives |
| `MANIFEST.json` | versions, function counts, the validation record and checksums |

**Canonical or generated.** Layers 1-5 and 7 are written by hand and are the same for every database. Layer 6
(single-value constraints) is generated from the database's own slot records, because a TypeQL function cannot take a
type or role as an argument. The two files here match the slots that the core and the complete schema declare. A
database with other slots needs its layer 6 generated again (`native/b1/library.py` in the repository).

**Which build to use.** The canonical build is the reference. The shared build gives the same answers and is about four
times faster, but it relies on engine behaviour that TypeDB has not confirmed. Use it for measurement, not for production.

## Install
You need a TypeDB 3.14.1 server that you can throw away. The library defines functions only; it changes no type.

1. Create a database and define the schema: run the whole of `schema/uswm-complete.tql` (or `uswm-core.tql`) as one
   schema transaction. The production code does this itself with `WorldModel.create`; a database built that way also
   records which modules it holds.
2. Define the library: run the whole of `library/canonical/uswm-b1-canonical-complete.tql` (or the core version, matching
   step 1) as one schema transaction. Its functions refer to each other, so they are defined in one query.
3. Check it: in a read transaction, `match let $s, $h in wm_status("holds", 0); select $s, $h;` returns one row,
   `INFERRED`, `true`.

**With a sample world.** Import a sample with the TypeDB driver, for example in Python:
```python
driver.databases.import_from_file("sample", open("samples/org-offices.schema.tql").read(), "samples/org-offices.typedb")
```
Then define the library as in step 2, using the core or complete file whose layer 6 matches the sample's slots (all three
samples match; see `MANIFEST.json`, `sample_library_identical_to_export`), and run the queries in `queries/` in order.

## Representative queries
Each file in `queries/` is one question, for example "is the office `site-manager` at `acme` exclusive (one holder at a
time), at this time, for this perspective?". The file holds the question, the production answer, and the 2 to 3 queries the client
sends. The client combines their rows. What it does with them is mechanical: it does not decide anything.

| Query shape | Functions it calls | In the sample queries |
|---|---|---|
| find the statement | `wm_members` (who counts as the named player), `wm_statement` | all 18 |
| the answer when one statement matches | `wm_answer` (status, truth value, cited attestations), `wm_alternatives` | all 18 |
| what the answer rests on when none decides | `wm_recorded`, `wm_decides`, `wm_outcome`; for a slot also `wm_slot_*_excluding` | 10; the slot form in 2 |
| several matching statements | `wm_contribution`, `wm_combined`, `wm_combined_cites` | none: no sample question matches several statements |
| evidence detail | `wm_replacements` | none: the samples ask for the answer only |

The two shapes without a sample were validated in the repository's full comparison (8,477 judgements).

## How it was validated
On a throwaway TypeDB 3.14.1 server (`native/b2/export.py`):
1. The core and complete schemas were built by the production code in new databases and read back from TypeDB.
2. All four libraries (canonical and shared, for core and complete) were defined on **fresh databases built from the
   exported schema text alone**: no error, every function listed by the server, the check query answered.
3. Each sample world was loaded by the production loader, exported, imported again into a fresh database, given the
   canonical and then the shared library, and asked 6 questions, one of each kind of answer. **All 36 answers equal
   production's** (status, truth value, support, conflicts, alternatives).

The full validation of B1 (8,477 judgements, 60 questions, 21 gold answers, every rule over every record) is in the B1
review of the repository, `docs/stage-e/stage-e3-b1-review.md` on branch `feature/e3-b1-core`.
