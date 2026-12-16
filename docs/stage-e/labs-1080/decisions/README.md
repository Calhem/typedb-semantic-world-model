# LABS-1.080 semantic and design decisions (proposals only)

The owner decided at LABS-1.080 G: **investigate and propose; implement nothing.** No production, schema, test,
evaluation or benchmark file was changed.

The source questions are in `docs/stage-e/stage-e3-labs-1079-review.md` §6 and the LABS-1.079 audit. Each file states:
- the question;
- the affected contracts and code;
- counterexamples, demonstrated by a script beside the file;
- the proposed rule or design options;
- the expected behavioural changes, checked against the frozen E1/E2 corpus (read-only);
- migration;
- the recommendation and open owner points.

Scripts ran on TypeDB 3.14.1:
- experiments on disposable `b0-sem-*` databases on the LAB server, all deleted;
- inventories (`sq4_*`, `d2_*` part 2, `d5_*`) as read-only `match` queries against the retained server.

| Item | File | One-line recommendation |
|---|---|---|
| SQ-1 | [sq-1-describes-link-rule.md](sq-1-describes-link-rule.md) | One canonical `describes` rule (ESTABLISHED; at t for `process_steps`, timeless otherwise) replaces the per-attestation "usable positive" rule. 0 frozen E1/E2 answers change; it reverses a DI-39 frozen membership, so it needs an owner decision and a CC entry |
| SQ-2 | [sq-2-temporal-query-modes.md](sq-2-temporal-query-modes.md) | Explicit modes `At(t)` / `TIMELESS` / unjudged listing. Remove the `FAR` (2200) sentinel and judge `reports`/`produced` timelessly (0 E2 differences in 185 records). Native functions get two entry points, never a sentinel date |
| SQ-3 | [sq-3-writer-end-semantics.md](sq-3-writer-end-semantics.md) | Omitted end = `end=None` = the writer's until-superseded default for all 13 domain writers. "Unknown" must be explicit. `declare_existence` gains the ability to say unknown. No corpus impact |
| SQ-4 | [sq-4-historical-compatibility.md](sq-4-historical-compatibility.md) | One supported generation per release plus an offline one-way upgrader (A0+ window). Drop pre-A0 paths (no retained database needs them). Write only export format 4. Decide per retained database: upgrade a copy, freeze it or regenerate it |
| D-1 | [d-1-slots-and-event-roles-as-schema.md](d-1-slots-and-event-roles-as-schema.md) | Role-valued slots via an abstract `functional-proposition` (re-parenting shown to work on populated data); `@params` slots and event-role constraints as profile/module functions, since role specialisation is blocked (`[DEX19]`, `[SVL14]`). Do this after B1 and a TL-P-1 check |
| D-2 | [d-2-mandatory-cardinality.md](d-2-mandatory-cardinality.md) | Adopt `@card(1..1)` for mandatory attestation attributes and content roles as a new core module with a pre-checked upgrade. It commits on all tested databases, with 0 retained violations, and closes a real gap (the library stores incomplete content today) |
| D-3 | [d-3-epistemic-closure-functions.md](d-3-epistemic-closure-functions.md) | Add `parts_at` / `frames_linked_at` (judged, lineage, identity for parts) and rename the record-level functions `*_recorded_in`, with a one-release alias. Never change `parts_in`'s meaning under its old name |
| D-4 | [d-4-attested-constraints-as-functions.md](d-4-attested-constraints-as-functions.md) | Exclusive office (and future attested constraints) becomes a profile schema function over the native judgement, with the Python object kept only as the report manifest. Needs B1, TL-P-1 safety, and a gate/`upgrade_profile` that admits profile functions |
| D-5 | [d-5-identifier-keys.md](d-5-identifier-keys.md) | Keep both (owner). The evidence: the id equals the hash of the key in 2,257/2,257 retained propositions. `wm-id` is necessary (role players, `outcome_id`), the key is necessary as data, and the double `@key` is redundant (option K1 later) |
| D-6 | [d-6-path-agreement-successor.md](d-6-path-agreement-successor.md) | Keep criterion 3 frozen. Add test-side V-1 (load containment) and V-2 (record-level differential: prototype gives 2,083 comparisons, 0 mismatches) now, and V-3 (native versus Python) as B1 lands. Keep `WorldModel.selective` while frozen harnesses run |

## Scripts and outputs

| Script | Output | Purpose |
|---|---|---|
| `sq1_describes_rules.py` | `.out` | the two describes rules on counterexamples, with the emulated orders |
| `sq1_corpus_sweep.py` | `.out`, `sq1_corpus_sweep_e1.out` (`--e1`) | E2/E1 impact of SQ-1 |
| `sq2_timeless.py` | `.out` | FAR versus TIMELESS, and the E2 measurement sweep |
| `sq3_end_default.py` | `.out` | the end basis written by every writer under three call shapes |
| `sq4_retained_generations.py` | `.out` | retained generations (read-only) |
| `d1_slot_schema.py` | `.out` | re-parenting on populated data; composite keys; event-role specialisation limits |
| `d2_card_constraints.py` | `.out` | generated `@card(1..1)` on 5 fixtures, plus a read-only retained violation scan |
| `d2_library_incomplete.py` | `.out` | the library writes content without a mandatory role |
| `d5_identifiers.py` | `.out` | key / id redundancy (read-only) |
| `d6_record_oracle.py` | `.out` (`_run1.out`: the first, interrupted run with false role-order mismatches) | V-2 prototype |

Run each script from the repository root, for example:

```
WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/<script>
```

The read-only inventory scripts (`sq4_*`, `d5_*`) take no address variable.

## Cross-item dependencies

- B1, the native judgement core (`wm_judged_at`, `wm_judged_timeless`, `wm_same_class`), comes before D-1, D-3, D-4
  and V-3.
- SQ-2's two entry points shape it.
- SQ-4's upgrader carries the module steps of D-1, D-2, D-3, D-4 and D-5/K1.
- TL-P-1 (panic on composed functions) is the shared risk for D-1, D-3 and D-4: test on the crash server first.
