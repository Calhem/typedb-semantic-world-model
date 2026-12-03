# The recorded-module compatibility gate: limits and deployment sequence (LABS-1.072)

Code: [src/worldmodel/compatibility.py](../../../src/worldmodel/compatibility.py). Tests:
[tests/test_compatibility_gate.py](../../../tests/test_compatibility_gate.py).

## What the gate does

Before any domain reader interprets a database, the implementation reads the database's `schema-module` records and
the list of its types, and nothing else. It decides one of six states:

| State | Meaning | Readable? |
|---|---|---|
| `compatible` | every core module recorded is in the registry at exactly that version, its capabilities are provided and the core modules it needs are recorded; profiles and extensions are well formed | yes |
| `empty` | no types at all (a new database) | yes |
| `unsupported` | a core module is unknown, at an unsupported version, needs a capability this implementation lacks, or lacks a core module it needs | **refused** |
| `malformed` | a module record without exactly one non-empty version, or with an empty or ill-formed name | **refused** |
| `no-metadata` | types but no `schema-module` type | **refused** |
| `incomplete-metadata` | module records but no `core` record | **refused** |

A refusal raises `IncompatibleDatabase` (`UnsupportedModuleError`, `MalformedModuleRecordError`,
`MissingModuleMetadataError`), naming the database, the implementation, every problem and what to do, and saying that
nothing was read or written.

**Where it is enforced:** at the first database access of each `WorldModel` instance (whether it was made by
`WorldModel(driver, db)`, `open`, `create`, or any reader on the selective or full-load path, with profiles or
without), in the schema export's snapshot (so `build_export` and everything that calls it), and in
`install_module` (which refuses to install a core module this implementation would then refuse to read). There is no
other path to the database: every reader and writer goes through `operation()` or `_reading()`, and every export
through `introspect.snapshot`. The tests drive every one of these paths.

**Registry, not version order.** Versions are identities: `core` is supported at `0.3.0` only, so `0.2.9` and `0.3.1`
are both refused, though one sorts before and one after. Each core module states the capabilities it needs (for
example `core-0.4-e-instant` needs `instant-end-basis/0.4`, which this implementation does not provide), so a module
is refused for the capability it lacks, not for its name.

**Cost.** One assessment per `WorldModel` instance, and again only after that instance changes its own schema or
rolls back. No reader operation inspects modules (measured in the review).

## Limits (stated, not solvable here)

1. **Implementations released before the gate cannot be made to refuse a newer database.** They read whatever they
   find. LABS-1.071 measured what that means for an `instant` database: the record is silent at its instant (wrong
   but never falsely certain), as long as each record is migrated atomically. The gate protects only implementations
   that contain it.
2. **The gate trusts the records.** A schema change made outside the library without a module record is not detected
   here; the schema export's replay attribution remains the verifier for that.
3. **Concurrent installation.** An instance that has already checked a database does not see a module another process
   installs later; new instances do.
4. **Export consumers** are outside the gate: format-3 consumers cannot notice a fourth end-basis value. That is why
   DI-33 needs format 4 (D-33-C; [di33-design.md](di33-design.md) §5).

## Deployment sequence

| Step | What | Condition to go on |
|---|---|---|
| 1 | **Release the gate** (this increment, `feature/di33-compatibility-prerequisites`) once reviewed and merged | the suite in 4 configurations; the reference answers and views unchanged; every retained database `compatible` |
| 2 | **Adoption.** Every environment that opens these databases runs a gated implementation: this repository's `main`, the E1/E2 harnesses (they import `src`), any worktree or checkout used for evaluation. Ungated checkouts are not used to open databases written after step 4 | a record of which checkouts are gated (the E1 and E2 harnesses open databases through `WorldModel`, so a gated checkout gates them) |
| 3 | **DI-33 implementation** on its own branch, against disposable databases only: the module, writers, migration and readers ([di33-design.md](di33-design.md) §9). The gate's registry gains the module's capability only in the DI-33 implementation | DI-33's own gates |
| 4 | **Migration of copies, then of retained databases**, one database at a time, after the owner approves the migration report (including the 8 ambiguous records, unchanged) | the migrated reference baseline kept separately; zero unattributed changes |
| 5 | **Format 4 exports** become the default for migrated databases; format 3 only where the whole export is format-3-compatible | export checks |

Until step 3 is released, every database that records `core-0.4-e-instant` is refused by gated implementations, with
the capability it needs named. **No retained database records it**, and none will until step 4.
