# Compatibility: the reserved word `value` as a role name (SYR16)

Status: **investigation and corrected export, for review.** Branch `feature/compat-reserved-value-role`, separate from
B2. Nothing in production changed: no schema module, code, fixture, question, gold answer, evaluator or database. The
rename of the production role needs a decision (§6).

## 1. The fault
The LABS-1.084 export does not load on TypeDB 3.0 to 3.8. Line 337 of `schema/uswm-complete.tql` is `relates value,` in
`relation has-quality`, and those versions refuse it:

> [SYR16] The reserved keyword 'value' cannot be used as an identifier.

SYR16 is TypeDB's `IllegalKeywordAsIdentifier` (`query/definable_resolution.rs`). It is raised when a type, role or
function name is a reserved word, as decided by the TypeQL library the server is built with (`typeql::is_reserved_keyword`).

## 2. Affected versions
Read from the source of each release (TypeQL `rust/typeql.rs` and `rust/common/token.rs`; TypeDB `Cargo.toml` or
`dependencies/typedb/repositories.bzl`). **No affected server was run**: only TypeDB 3.14.1 is installed here.

| TypeDB | TypeQL inside | Reserved words | `relates value` |
|---|---|---|---|
| 3.0.0 to 3.8.3, and 3.8.4-rc2 | 3.0.0 to 3.8.2 | every keyword name (token `Kind`, `Keyword`, `Order`, `BooleanValue`): `value`, `label`, `check`, `let`, `abstract`, `groupby` and 30 others (36 words) | **refused (SYR16)** |
| 3.10.0-rc2, 3.10.0-rc3 | 3.8.4-rc0 | an explicit list of 42 words, without `value` | accepted |
| 3.10.1 to 3.16.0-rc1 (3.14.1 included) | 3.10.1 to 3.16.0-rc0 | the same 42 words | accepted |

The change is TypeQL commit `daee7bf7` ("Minor grammar refactor for parser performance improvements", #439,
2026-04-15). Its release notes do not mention reserved words. TypeDB 3.10.0-alpha-1 (TypeQL 3.10.0-alpha-0) could not
be classified. The first TypeDB stable release that accepts the schema is 3.10.1 (2026-04-23).

## 3. Why the export validation passed
The validation ran only on TypeDB 3.14.1, which accepts `value` as a role name, and nothing checked the text against
other versions' reserved words. The export named its server version in `MANIFEST.json` but did not say that it needs
3.10 or later. This is a gap in my validation, not a change in TypeDB 3.14.1. The corrected export is now checked
against both reserved-word lists (`native/compat/reserved.py`). It has still not been run on an affected server (§7).

## 4. Other reserved identifiers
Every name in an identifier position was checked against both lists: types, attributes, roles (declared, played,
scoped and bound) and functions.

| Checked | Identifiers | Reserved in 3.0-3.8 | Reserved in 3.10 onwards |
|---|---|---|---|
| complete schema (export) | 269 | `value` (the role: its declaration and `plays has-quality:value`) | none |
| core schema (export) | 223 | `value` (the same) | none |
| the three sample schemas | the same | `value` (the same) | none |
| B1 libraries (canonical and shared, core and complete), 18 queries | 84 functions, every label | none | none |
| production schema modules (`schema/core`, `schema/profiles`) and the B0 functions | all | `value` in `core-0.3.tql` only | none |

**`value` is the only conflict.** The words that 3.0-3.8 also reserve (`label`, `check`, `let`, `abstract` and so on)
appear only as keywords, never as names.

## 5. Renaming `has-quality:value` to `has-quality:measured-value`: what it touches
From `inventory.json` (`native/compat/inventory.py`; 82 files, 360 uses):

| Area | Uses | Frozen? |
|---|---|---|
| production schema: `schema/core/core-0.3.tql` | the declaration and `plays has-quality:value` | no, but every database is built from it |
| production code: `src/worldmodel/compatibility_schema.json` (the compatibility gate's snapshot), `model.py` (optional roles), `examples/gearbox.py` (a declared slot and 7 attestations) | 12 | no |
| tests: 6 files | 16 | no |
| native: `native_holds.py` (optional roles), B0 question `ST-03.tql` and its manifest | 7 | B0 records |
| **E2 frozen corpus:** fixture `e2-m-length-1.json` (2 contents), question **M-029** (asks `holds` with `"value"`), verification packets, authoring copies; 4 prose lines in the author packs and contracts, which only mention the role | 18 in 10 files | **yes** |
| historical results (E2, e2s) | 48 in 16 files | yes (records) |
| documentation, generated schema pages (`docs/schema`), earlier exports | 249 in 38 files | docs |
| scripts and probes | 7 | no |
| the B1 function library and the 18 export queries | **none** | - |

Two findings decide how a production rename could be done:
1. **Proposition keys contain role names.** A content's stored key is `has-quality|bearer=…|quality=…|value=…`, and its id
   is a hash of the key. If the Python name of the role changed too, a new attestation of an existing statement would get
   a new key and id: the same statement stored twice.
2. **The frozen question M-029 and the frozen fixture name the role `"value"`.** Changing the name readers accept would
   change a frozen evaluation.

## 6. Migration implications, measured on disposable copies (TypeDB 3.14.1)
| Question | Result |
|---|---|
| Can an existing database's data be imported into the renamed schema? | **No.** TypeDB's data export names roles by label: `DBI17` "role type 'has-quality:value' does not exist in the schema" (copy of `e2-m-length-1`) |
| Can an existing database be renamed in place? | **Yes**, on TypeDB 3.12.2 or later: `redefine has-quality:value label measured-value;` kept all 697 instances, moved both role players and left every proposition key unchanged |
| Does the production code work on a renamed database? | **No.** `holds` on `has-quality` raises `UnknownRoleError` ("has no role 'value'") after the rename. A production rename needs code changes |
| Do frozen evaluations change? | Not if the readers keep accepting `"value"` (option A below); yes otherwise |

**Options for the production schema (decision needed):**
- **A. Rename the schema label only (recommended).** The schema says `measured-value`. The Python API, proposition keys,
  fixtures and frozen questions keep `"value"`, and the code translates in one place. Existing databases need the one
  `redefine` above plus the code change, and nothing frozen changes. Proposition ids stay stable.
- **B. Rename everywhere.** This changes the API name, key text and the frozen fixture and question M-029, so it needs a
  new evaluation version, plus a key migration for existing data. Not recommended.
- **C. Keep `value` and require TypeDB 3.10.1 or later.** No change, but the export must say so, and TypeDB 3.0-3.8 users
  cannot load it.

## 7. The corrected export
`uswm-b1-export/` and `uswm-b1-export-r2.zip` (this folder): the LABS-1.084 export with the role renamed in
the five schema texts. Every other file is byte for byte the same, apart from its README and manifest.
- **Checked:** no reserved identifier for any TypeDB 3.x.
- **Validated on TypeDB CE 3.14.1:**
  - the original and the renamed schemas were each defined with all four libraries (8 definitions);
  - the three samples were imported under both schemas, with equal contents;
  - all 18 queries gave the same rows on both;
  - all 36 native answers equalled production;
  - the migration check above.
- **Not validated:** a run on TypeDB 3.0-3.8, where the fault occurs. That needs a TypeDB 3.8.3 image, which is not
  installed here, and pulling one needs your approval.
- **It is not the production schema's name.** A database made by the current production code does not match it, and the
  production code does not work on a database made from it (§6).

## Files
- `native/compat/reserved.py`: both reserved-word lists with their sources; the identifier check; the textual rename
- `native/compat/build_export.py`: builds and validates the corrected export
- `native/compat/inventory.py` → `inventory.json`: every use of the role, by file and kind
