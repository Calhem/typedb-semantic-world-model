# USWM schema and native function library: compatibility variant (`has-quality:measured-value`)

**A separately labelled variant, not a replacement.** The production export (LABS-1.084) stays the reference, and USWM
keeps the role name `value` (owner's decision, option C). This variant exists only for a server that refuses that name.

**What differs from the LABS-1.084 export.** One name: the `has-quality` role `value` is exported as
**`measured-value`** (`relates measured-value` in `relation has-quality`, and `plays has-quality:measured-value` on
`concept`). TypeDB 3.0.0 to 3.8.x reserve the word `value` and refuse the old schema with SYR16 ("The reserved keyword
'value' cannot be used as an identifier"). Everything else is unchanged, byte for byte: the function libraries, the
inventory, the dependency maps, the queries and the sample data files.

**Not the production schema's name.** The production code, fixtures and databases of the repository still call the role
`value`. A database made by the production code is not compatible with these schema texts, and the production code does
not work on a database that uses these texts. See `docs/compatibility/reserved-value-role/README.md` in the repository.

**Checked:** every TypeQL file in this package has no identifier that any TypeDB 3.x release reserves (both reserved-word
lists are in `MANIFEST.json`, `compatibility.reserved_words_checked`).

## Validated TypeDB versions
**USWM's validated development baseline is TypeDB CE 3.14.1.** No other version is claimed: a server that accepts the
schema text has not, for that reason alone, been shown to give the same answers.

| TypeDB | Production export (LABS-1.084, role `value`) | This compatibility variant (role `measured-value`) |
|---|---|---|
| **3.14.1** (baseline) | validated in full (LABS-1.084) | validated: schemas, libraries, samples, queries and native answers |
| 3.8.3 (one narrow test, 2026-12-18) | **refused**: `SYR16` at line 337 (complete) and 311 (core) | the schemas and all four libraries define; the check query is answered. **Not tested:** the samples, the queries and the answers, because the Python driver 3.14.0 cannot connect (network protocol 8 against the server's 7) |
| any other | not tested | not tested |

From the TypeQL source, 3.0.0 to 3.8.x reserve `value` and 3.10.1 onwards do not. That describes the parser only.

---

## The export (LABS-1.084), as before

**The B1 library in this package is experimental.** It is not part of the USWM production schema, no production reader
uses it, and it has not been approved for production. It is accepted only as an experimental milestone of semantic
correctness. The schemas in `schema/` are the production schemas, read back from TypeDB.

- Engine: TypeDB CE 3.14.1, image `typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`
- Source: repository `typedb-semantic-world-model`, commit `1faf463` (the accepted B1 revision, tag `e3-b1-accepted`)
- Built and checked by `native/b2/export.py`, then renamed and checked again by `native/compat/build_export.py`, in that repository;
  checksums of every file in `MANIFEST.json`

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

## How the compatibility variant was validated on TypeDB 3.14.1
On a throwaway TypeDB CE 3.14.1 server (`native/compat/build_export.py`):
1. TypeDB itself renamed the role (`redefine has-quality:value label measured-value;`) in fresh databases made from the
   five schema texts, and the texts were read back. They hold the same lines as a plain textual rename; TypeDB lists a
   relation's roles alphabetically, so `relates measured-value` comes second.
2. The original and the renamed core and complete schemas were each defined with all four libraries on fresh databases:
   no error, every function listed, the check query answered (8 definitions).
3. Each sample was imported twice from the same data file, with its original and its renamed schema: the same instances
   of every type and the same role players of every role. Every representative query gave the same rows on both, and
   every sample question asked natively on the renamed import gave the production answer, with both builds (36 checks).
   The samples contain no `has-quality` value data.
4. A disposable copy of the frozen fixture `e2-m-length-1`, which has two such contents, showed what migration takes:
   its exported data is **refused** by the renamed schema (`DBI17`: role `has-quality:value` does not exist), and the
   in-place rename keeps every one of its 697 instances, moves both players to the new role and leaves every stored
   proposition key unchanged.

## The test on TypeDB 3.8.3
A disposable TypeDB CE 3.8.3 server (image `typedb/typedb:3.8.3@sha256:6494f28a2a830002eb0b3c4afd5740b8416b1fb62a737d6fb3aefab829916af2`,
1 GB limit, deleted afterwards), `native/compat/check_version.py`; record in `check-typedb-3.8.3.json` beside this folder:
- the production export's core and complete schemas: refused, `[SYR16] The reserved keyword 'value' cannot be used as an
  identifier` (the reported failure, reproduced);
- this variant's core and complete schemas: defined; each with the canonical and the shared library: defined, and
  `wm_status("holds", 0)` answers `INFERRED`, `true`;
- the samples: not imported. The Python driver 3.14.0 that the tools use speaks network protocol 8, and the 3.8.3 server
  speaks 7 ("Incompatible driver version"). So nothing was asked of sample data on 3.8.3, and whether 3.8.3 reads a data
  file written by 3.14.1 is not known. No further compatibility work was done (owner's instruction).

