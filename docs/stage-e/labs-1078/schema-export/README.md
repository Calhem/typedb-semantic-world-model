# USWM schema export (LABS-1.078 items 14-38)

The complete schema of the integrated production revision, exported from live TypeDB databases. Nothing here was
reconstructed by hand from the `.tql` source files, simplified, renamed or reordered.

## Files

| File | What it is |
|---|---|
| [`uswm-core-schema.tql`](uswm-core-schema.tql) | **Core only:** the foundational ontology with every core module, exactly as TypeDB returns it (`schema()`), byte for byte |
| [`uswm-full-schema.tql`](uswm-full-schema.tql) | **Full:** the core plus every supported domain profile, exactly as TypeDB returns it |
| [`uswm-schema.json`](uswm-schema.json) | Full structured export, format `wm-schema-export/4` (JSON Schema: `src/worldmodel/schema_export/wm-schema-export-4.schema.json`) |
| [`uswm-core-schema.json`](uswm-core-schema.json) | Core-only structured export, same format |
| `uswm-full-schema-explorer.html`, `uswm-core-schema-explorer.html` | The same exports as offline, single-file browsers (search, a page per type, role, function and module). Open by double-clicking |
| [`uswm-schema-statistics.md`](uswm-schema-statistics.md) (and `.json`) | Counts for both configurations and per-module contribution |
| [`uswm-schema-functions.md`](uswm-schema-functions.md) | Every schema-defined TypeQL function: signature, module, responsibility, text |
| [`validation/`](validation/) | The validation record (below) |
| `uswm-schema-export-labs-1078.zip` | All of the above in one archive |

## Source

| | |
|---|---|
| Git revision (code used to build, export and attribute) | `3810813` on main (DI-29 integrated, production code identical to the tested `7249684`); working tree clean (`code_dirty: false`) |
| TypeDB | TypeDB CE 3.14.1 |
| Export format | `wm-schema-export/4`, exporter `worldmodel.schema_export 1.0.0` (`scripts/export_schema.py --require-verified`) |
| Databases | `wm-export-l1078-core` and `wm-export-l1078-full`, created for this export by `WorldModel.create` with every core module, the full one then `install_profile` for each registered profile in registration order (as `export_schema.py --reference`). Both were dropped after validation |
| Exported | 2026-12-10 |

**Loaded modules and versions** (recorded in each database and in each export's `source.modules`):

| Module | Version | Core only | Full |
|---|---|---|---|
| `core` | 0.3.0 | yes | yes |
| `core-0.4-a0` (time slots, functional constraints) | 0.4.0-a0 | yes | yes |
| `core-0.4-a` (physical structure) | 0.4.0-a1 | yes | yes |
| `core-0.4-a2` (spatial reasoning) | 0.4.0-a2 | yes | yes |
| `core-0.4-b` (dynamics and causality) | 0.4.0-b | yes | yes |
| `core-0.4-c` (qualities, measurement, agency) | 0.4.0-c | yes | yes |
| `core-0.4-d` (dependency kinds) | 0.4.0-d | yes | yes |
| `core-0.4-event-roles` (event-role constraints) | 0.4.0-er | yes | yes |
| `core-0.4-event-multiplicity` | 0.4.0-mp | yes | yes |
| `core-0.4-e-instant` (instant end basis, migration records) | 0.4.0-e-instant | yes | yes |
| profile `mechanical` | 0.3 | – | yes |
| profile `organisation` | 0.3 | – | yes |
| profile `laboratory` | 0.2 | – | yes |

## Core only and full: the exact distinction

- **Core only** is a database holding every core module: `CORE_MODULES`, the set every new database gets. No domain
  profile is installed. That makes it the foundational ontology plus every applicable core module: 117 types, 60 roles,
  2 functions.
- **Full** is the same core plus all three registered domain profiles (mechanical 0.3, organisation 0.3, laboratory
  0.2): 129 types, 80 roles, 2 functions. The profiles add 3 entity types, 9 relation types, 20 roles (5 of which
  specialise an inherited role with `as`) and plays/owns/cardinality declarations on core types. They add no attribute
  types and no functions. The 75 schema facts beyond the core are all attributed to the three profiles.
- **Every supported module coexists in one database**, so there is no incompatible configuration (item 25). The
  profiles install independently and together in any order (`schema/profiles/README.md`). The full database's
  attribution replay installs each profile alone on the core and all together, and reproduces the database exactly.
- **Not included in either, because none is a supported module:** the superseded profile versions are not separate
  configurations: `mechanical-0.1`, `organisation-0.1` and `laboratory-0.1` are applied as steps of their profile's
  current version. Also excluded: draft schemas under `docs/`, test fixture schemas under `tests/fixtures/`, and
  user-defined extensions (the library registers none; `requires.user_extensions` is empty).
- The full `.tql` is byte-identical to the committed reference export `docs/schema/schema.tql` (sha256 `2fe8f3d1…`).

## Schema index

**Foundational modules (core):**
- `core` 0.3.0: module records (`schema-module`), worlds, particulars (physical, social, place, information, occurrence), concepts, reference systems
  (clocks, frames, units), propositions and their kinds (existence, location, parthood, membership, dependency,
  classification, quality, sameness, description, initiation, termination), events, attestation, acceptance,
  supersession and branching; the function `parts_in`.
- `core-0.4-a0`: functional slots (`functional-slot` with `slot-id`, `slot-predicate`, `slot-role`, `value-role`), and
  an extension of `proposition`.
- `core-0.4-a`: physical structure: constitution, positions and frame transforms with their coordinate attributes,
  anchoring.
- `core-0.4-a2`: the function `frames_linked` (spatial reasoning).
- `core-0.4-b`: causation (`causes`) between occurrences and events.
- `core-0.4-c`: measurement and calibration: `produced`, `reports`, `rests-on`, `expressed-in`, units' SI conversion
  (`dimension`, `si-factor`, `si-offset`), raw values, uncertainty and calibration attributes, `capability`; it extends
  `attestation`, `event`, `information-object`, `proposition`, `quality-kind` and `unit`.
- `core-0.4-d`: the kind role on dependency.
- `core-0.4-event-roles`: event-role constraints held as data (`event-role-constraint`).
- `core-0.4-event-multiplicity`: several players per event role per account (`role-multiplicity`).
- `core-0.4-e-instant`: the instant end basis and the representation-migration records (`migration-run`,
  `representation-migration`).

**Domain extensions (profiles):**
- `mechanical` 0.3: connections between objects with joint kinds (`connected-to`), part replacement (`replacement`
  event: `fitted`, `removed` as patient).
- `organisation` 0.3: persons and organisations, employment, office holding, exclusive offices, authorisation, official
  acts (`official` as actor).
- `laboratory` 0.2: samples and sampling (`sampler` as actor, team sampling), calibration (`calibration-of`).

Per-module counts are in [uswm-schema-statistics.md](uswm-schema-statistics.md).

## Validation record (items 26-28)

1. **Exporter checks, on each live database** (`validation/*-export-manifest.json`):
   - the `schema()` text is parsed with every character accounted for;
   - the parse agrees exactly with TypeDB's own query answers;
   - the schema rebuilds identically in an empty database;
   - attribution is **verified**: 513 (core) and 588 (full) facts attributed, 0 shared, 0 unresolved.
2. **Loading the TypeQL into a fresh database without Python**
   ([validation/load-check-http.txt](validation/load-check-http.txt)):
   - Each `.tql` was sent unchanged through TypeDB's HTTP API into a new empty database, as one committed schema
     transaction. Both succeeded (HTTP 200).
   - The loaded database's `schema()` text and type schema, read back over HTTP, are byte-identical to the source
     database's (10,878 and 12,486 bytes). Both functions are present.
   - The loaded schemas are kept as `validation/*-loaded-schema.tql`.
3. **Structured exports** ([validation/structured-validation.txt](validation/structured-validation.txt)):
   - Both validate against the format-4 JSON Schema with the existing checker
     (`worldmodel.schema_export.validate.validate`: 0 errors), and both are consumable by this library (0 problems).
   - Each explorer page embeds exactly its JSON document.
   - Each JSON's `schema_sha256` equals the sha256 of its `.tql`.

## Omissions and limitations (item 29)

- **No instance data.** The `.tql` files hold schema only. The JSON's `module_data` holds the 26 vocabulary and
  constraint records that module installation writes into every database: 16 concepts, 6 event-role constraints and
  4 functional slots. It holds no world, attestation or other domain data, no credentials and no configuration.
- **A database loaded from the `.tql` alone is not a usable world-model database.** It has the exact schema but not the
  module records, which are data. The library refuses to open it ("no 'core' module record", compatibility gate 2),
  by design. To get a working database, use `WorldModel.create` and `install_profile`. The JSON's `module_data`
  carries the records that those calls write.
- **No comments in the `.tql`.** TypeDB's `schema()` does not keep comments. The module files' comments are in the
  JSON's `documentation` section, labelled `repository` provenance and never checked against the database.
- **Annotations and functions are read from the `schema()` text only.** TypeDB 3.14.1 has no query for them. They are
  checked by the exact parse and the round trip, not by a query cross-check.
- **Attribution is reproducibility, not history.** "Module X adds Y" means a replay of the recorded modules reproduces
  the database exactly with X adding Y. It does not record how a database was actually built.
- **DI-18** (open): a structured export's `module_data` lists only the records the replay reproduces. A record held by
  a module version this code cannot replay would be absent. In these two exports every recorded module is replayable
  and module data is verified, so nothing is omitted on that account. The limitation stays for databases holding
  unreplayable module versions.
- `frames_linked` has no comment directly above it, so the exporter's documentation section records none. Its
  responsibility in [uswm-schema-functions.md](uswm-schema-functions.md) is quoted from its module's header comment.
