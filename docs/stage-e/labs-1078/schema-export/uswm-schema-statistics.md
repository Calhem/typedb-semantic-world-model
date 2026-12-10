# USWM schema statistics (LABS-1.078)

Computed from the two structured exports, which were read from the live databases (`uswm-schema-statistics.json` holds the same figures).

| Measure | Core only | Full |
|---|---|---|
| entity types | 20 | 23 |
| relation types | 27 | 36 |
| attribute types | 70 | 70 |
| types (all kinds) | 117 | 129 |
| roles | 60 | 80 |
| roles that specialise another (as) | 0 | 5 |
| functions | 2 | 2 |
| abstract types | 5 | 5 |
| concrete types | 112 | 124 |
| maximum inheritance depth (edges) | 1 | 2 |
| a deepest chain | anchored-to sub proposition | office-holding sub classified-as sub proposition |
| schema facts (owns, plays, relates, sub, annotations, value types) | 513 | 588 |
| TypeQL lines (schema() text, excluding comments and blank lines) | 456 | 520 |
| TypeQL characters (schema() text) | 10878 | 12486 |
| entity: abstract / concrete | 3 / 17 | 3 / 20 |
| relation: abstract / concrete | 1 / 26 | 1 / 35 |
| attribute: abstract / concrete | 1 / 69 | 1 / 69 |

Inheritance depth counts `sub` edges from a type up to its root (a root type has depth 0). Roles are counted per relation (`relation:role`), including a role that specialises an inherited one (`as`). The TypeQL line count is of TypeDB's own `schema()` text, which carries no comments.

## Per-module contribution (full export)

From the export's verified attribution: the module that adds each declaration when the recorded modules are replayed (reproducibility, not installation history).

| Module | Version | Entity types | Relation types | Attribute types | Existing types extended | Roles declared | Functions | Schema facts |
|---|---|---|---|---|---|---|---|---|
| `core` | 0.3.0 | 16 | 17 | 26 | 0 | 39 | 1 | 262 |
| `core-0.4-a` | 0.4.0-a1 | 0 | 4 | 13 | 3 | 8 | 0 | 68 |
| `core-0.4-a0` | 0.4.0-a0 | 1 | 0 | 4 | 1 | 0 | 0 | 19 |
| `core-0.4-a2` | 0.4.0-a2 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| `core-0.4-b` | 0.4.0-b | 0 | 1 | 0 | 2 | 2 | 0 | 8 |
| `core-0.4-c` | 0.4.0-c | 1 | 4 | 8 | 6 | 8 | 0 | 54 |
| `core-0.4-d` | 0.4.0-d | 0 | 0 | 0 | 2 | 1 | 0 | 3 |
| `core-0.4-e-instant` | 0.4.0-e-instant | 1 | 1 | 13 | 2 | 2 | 0 | 70 |
| `core-0.4-event-multiplicity` | 0.4.0-mp | 0 | 0 | 1 | 2 | 0 | 0 | 7 |
| `core-0.4-event-roles` | 0.4.0-er | 1 | 0 | 5 | 0 | 0 | 0 | 21 |
| `profile:laboratory` | 0.2 | 1 | 2 | 0 | 3 | 5 | 0 | 20 |
| `profile:mechanical` | 0.3 | 0 | 2 | 0 | 2 | 4 | 0 | 17 |
| `profile:organisation` | 0.3 | 2 | 5 | 0 | 3 | 11 | 0 | 38 |

The core-only export's per-module figures are identical for every core module (`uswm-schema-statistics.json`).
