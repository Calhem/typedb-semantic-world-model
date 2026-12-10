# E3 preliminary architectural baseline (LABS-1.078 items 109-113)

Measured on main at the integrated DI-29 revision, read only. Method and definitions: the header of `e3-baseline.json`'s generator (`e3_baseline.py`, recorded beside it).

## Totals

| Measure | Value |
|---|---|
| Production Python files (excluding example worlds) | 28 |
| Python code lines | 6,633 |
| Python docstring lines | 1,618 |
| Python functions (incl. methods and nested) | 502 |
| Functions with cyclomatic complexity > 10 / > 20 | 92 / 30 |
| TypeQL embedded in Python: literals / lines | 110 / 198 |
| TypeQL schema files: files / TypeQL lines (excluding comments, blank) | 19 / 238 |
| Schema-defined TypeQL functions | 2 |
| Example worlds (Python, reported apart): files / code lines | 5 / 633 |

## Python modules

| Module | Code lines | Docstring lines | Functions | Classes | CC max | CC mean | CC>10 | CC>20 | TypeQL literals (lines) | Most complex |
|---|---|---|---|---|---|---|---|---|---|---|
| `model.py` | 1,533 | 310 | 118 | 6 | 46 | 6.97 | 22 | 6 | 45 (87) | _question (line 1608): 46; _level (line 1111): 41 |
| `dynamics.py` | 801 | 209 | 51 | 2 | 140 | 12.35 | 11 | 7 | 2 (2) | changes (line 327): 140; _event_roles (line 761): 106 |
| `physical.py` | 411 | 97 | 25 | 1 | 56 | 9.76 | 8 | 2 | 2 (3) | where (line 475): 56; _resolve (line 341): 21 |
| `profiles.py` | 358 | 95 | 22 | 4 | 34 | 7.82 | 6 | 2 | 16 (21) | upgrade_profile (line 396): 34; install_profile (line 297): 26 |
| `judgement.py` | 338 | 85 | 30 | 5 | 38 | 7.2 | 7 | 2 | 0 (0) | _records (line 355): 38; _scope_rivals (line 423): 30 |
| `schema_export/export.py` | 335 | 36 | 15 | 0 | 40 | 7.8 | 3 | 1 | 0 (0) | _schema_section (line 103): 40; _attribution_section (line 188): 19 |
| `compatibility.py` | 306 | 80 | 18 | 7 | 50 | 6.11 | 2 | 1 | 5 (5) | assess (line 325): 50; library_schema_differences (line 178): 13 |
| `semantics.py` | 277 | 119 | 31 | 7 | 29 | 5.58 | 5 | 1 | 0 (0) | __init__ (line 364): 29; decide (line 328): 19 |
| `qualities.py` | 262 | 49 | 21 | 1 | 42 | 7.19 | 3 | 2 | 8 (16) | compare_measurements (line 273): 42; _measurement_entries (line 209): 25 |
| `laboratory.py` | 261 | 96 | 18 | 0 | 29 | 8.28 | 4 | 2 | 4 (6) | provenance (line 112): 29; _calibration_over (line 242): 28 |
| `migration.py` | 239 | 62 | 22 | 3 | 18 | 4.23 | 2 | 0 | 11 (25) | migrate (line 195): 18; verify (line 308): 16 |
| `schema_export/attribution.py` | 206 | 34 | 12 | 3 | 84 | 9.92 | 1 | 1 | 0 (0) | attribute (line 132): 84; contributors (line 202): 7 |
| `schema_export/sourcescan.py` | 178 | 18 | 8 | 2 | 28 | 13.0 | 4 | 1 | 0 (0) | scan (line 175): 28; _clause_facts (line 80): 17 |
| `organisation.py` | 176 | 75 | 17 | 0 | 18 | 4.76 | 3 | 0 | 0 (0) | official_act (line 224): 18; _official_at (line 275): 15 |
| `schema_export/parse.py` | 170 | 34 | 10 | 6 | 21 | 7.0 | 2 | 1 | 2 (15) | parse_schema (line 134): 21; facts (line 197): 11 |
| `schema_export/crosscheck.py` | 114 | 20 | 11 | 1 | 10 | 5.09 | 0 | 0 | 0 (0) | as_answers (line 80): 10; __init__ (line 25): 10 |
| `schema_export/introspect.py` | 100 | 17 | 8 | 1 | 14 | 5.12 | 1 | 0 | 13 (16) | read_answers (line 41): 14; read_module_data (line 74): 10 |
| `schema_export/validate.py` | 98 | 17 | 6 | 0 | 29 | 10.0 | 2 | 1 | 1 (1) | errors (line 33): 29; validate (line 81): 11 |
| `agency.py` | 93 | 45 | 9 | 1 | 18 | 5.67 | 2 | 0 | 1 (1) | check_action (line 101): 18; capable (line 57): 11 |
| `schema_export/docs.py` | 83 | 12 | 3 | 0 | 15 | 8.33 | 1 | 0 | 0 (0) | documentation (line 30): 15; module_data (line 73): 7 |
| `mechanical.py` | 77 | 24 | 6 | 0 | 11 | 5.67 | 1 | 0 | 0 (0) | replacement (line 100): 11; connections (line 61): 10 |
| `typeql.py` | 67 | 12 | 9 | 0 | 14 | 4.33 | 1 | 0 | 0 (0) | run (line 53): 14; _value_type (line 23): 6 |
| `spatial.py` | 61 | 34 | 15 | 1 | 17 | 3.0 | 1 | 0 | 0 (0) | params_compatible (line 106): 17; map_box (line 90): 6 |
| `operations.py` | 36 | 17 | 8 | 3 | 4 | 1.38 | 0 | 0 | 0 (0) | cardinality_error (line 33): 4; wrapper (line 70): 1 |
| `keys.py` | 28 | 13 | 6 | 0 | 6 | 2.5 | 0 | 0 | 0 (0) | proposition_key (line 41): 6; check_id (line 14): 3 |
| `schema_export/explorer.py` | 15 | 5 | 3 | 0 | 2 | 1.33 | 0 | 0 | 0 (0) | render_explorer (line 17): 2; extract_json (line 24): 1 |
| `__init__.py` | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) |  |
| `schema_export/__init__.py` | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) |  |

## TypeQL schema files

| File | TypeQL lines | Functions |
|---|---|---|
| `schema/core/core-0.3.tql` | 92 | 1 |
| `schema/core/core-0.4-a.tql` | 17 | 0 |
| `schema/core/core-0.4-a0-slots.tql` | 7 | 0 |
| `schema/core/core-0.4-a0.tql` | 2 | 0 |
| `schema/core/core-0.4-a2.tql` | 10 | 1 |
| `schema/core/core-0.4-b.tql` | 4 | 0 |
| `schema/core/core-0.4-c1.tql` | 24 | 0 |
| `schema/core/core-0.4-c2.tql` | 2 | 0 |
| `schema/core/core-0.4-d.tql` | 3 | 0 |
| `schema/core/core-0.4-e-instant-basis.tql` | 1 | 0 |
| `schema/core/core-0.4-e-instant.tql` | 26 | 0 |
| `schema/core/core-0.4-event-multiplicity.tql` | 4 | 0 |
| `schema/core/core-0.4-event-roles.tql` | 8 | 0 |
| `schema/profiles/laboratory/laboratory-0.1.tql` | 9 | 0 |
| `schema/profiles/laboratory/laboratory-0.2.tql` | 2 | 0 |
| `schema/profiles/mechanical/mechanical-0.1.tql` | 6 | 0 |
| `schema/profiles/mechanical/mechanical-0.3.tql` | 2 | 0 |
| `schema/profiles/organisation/organisation-0.1.tql` | 17 | 0 |
| `schema/profiles/organisation/organisation-0.3.tql` | 2 | 0 |

## Public readers and writers of `WorldModel`

Classified from the code: a **writer** opens `self.operation(...)` or calls a writer; a **reader** is any other public method taking a `world`; everything else is administration and introspection (schema, modules, identity of types). Methods come from the mixins named; profile readers and writers are module-level functions taking the model as `wm`, classified by the same rule.

### Readers (57)

By module: `model.py` 18, `dynamics.py` 13, `physical.py` 8, `agency.py` 5, `organisation.py` 5, `laboratory.py` 4, `qualities.py` 2, `mechanical.py` 2

`account_attestations`, `actions_of`, `agency_report`, `before`, `capable`, `causes_of`, `changes`, `check_action`, `compare_measurements`, `composition`, `contents`, `dependencies`, `describes_link`, `descriptions`, `direct_dependencies`, `effects_of`, `events`, `exists`, `explain`, `facts_about`, `find`, `frame_info`, `frames_linked_in_database`, `history`, `holds`, `identity`, `interval`, `is_agent`, `judgement`, `materials`, `measurements`, `occurrence`, `occurrence_status`, `occurrences_of`, `parts`, `parts_in_database`, `poses`, `process_steps`, `roles_of`, `temporal_accounts`, `transform_between`, `value_at`, `value_of`, `visible`, `where`, `world_kind`, `mechanical.connections`, `mechanical.replacement`, `organisation.employment`, `organisation.office_holders`, `organisation.offices_of`, `organisation.authorised`, `organisation.official_act`, `laboratory.provenance`, `laboratory.calibration_status`, `laboratory.measurement_calibration`, `laboratory.interpretations`

### Writers (45)

By module: `model.py` 20, `organisation.py` 5, `dynamics.py` 4, `laboratory.py` 4, `physical.py` 3, `qualities.py` 3, `agency.py` 2, `profiles.py` 2, `mechanical.py` 2

`accept`, `account`, `add_entity`, `anchor_frame`, `attest`, `claim_cause`, `claim_effect`, `create_thing`, `create_world`, `declare_existence`, `declare_slot`, `define_capability`, `define_quality_kind`, `define_unit`, `deny`, `depend`, `describe_event`, `describe_occurrence`, `destroy`, `end`, `grant`, `install_module`, `install_profile`, `measure`, `move`, `position`, `proposition`, `record_event`, `relate_frames`, `upgrade_profile`, `upgrade_to_a0`, `upgrade_to_event_multiplicity`, `upgrade_to_event_roles`, `upgrade_to_instant`, `mechanical.connect`, `mechanical.replace_part`, `organisation.employ`, `organisation.appoint`, `organisation.declare_exclusive`, `organisation.authorise`, `organisation.act_in_office`, `laboratory.take_sample`, `laboratory.register_certificate`, `laboratory.calibrate`, `laboratory.interpret`

### Administration and introspection (30)

By module: `model.py` 23, `qualities.py` 3, `profiles.py` 3, `physical.py` 1

`ancestors`, `certainly_before`, `check_complete`, `check_roles`, `compatibility`, `content`, `convert`, `core_role`, `core_type`, `count`, `create`, `event_role_constraints`, `evidence_of`, `has_instants`, `has_proposition_ids`, `is_a`, `is_a_any`, `mandatory_roles`, `modules`, `names`, `open`, `operation`, `profile_status`, `profiles`, `proposition_id`, `proposition_types`, `role_names`, `si_unit`, `slots`, `upgrades_available`

