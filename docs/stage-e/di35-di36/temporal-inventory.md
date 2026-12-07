# DI-36 inventory: occurrence ordering, B-time and the representative account (LABS-1.075 items 57, 64-66, 69-74)

Every place where the library compares occurrence times, or chooses one account's times, at `442738d` (the end of
DI-35). Each is classified, and the part that changes it is named. "Representative" means `interval()`'s choice: the
lowest-id usable account of a description.

## 1. The helpers (src/worldmodel/semantics.py)

| Helper | Before DI-36 | After 36-A |
|---|---|---|
| `certainly_before(a, b)` (internal) | endpoint comparison used as occurrence ordering: a's `end.latest`, or **its `start.latest` when it has no end** (the open-end defect), ≤ b's `start.earliest` | **retired**: raises `NotImplementedError` naming its replacements, so no caller can silently keep the old rule |
| `occurrence_precedes(a, b)` | (new) | strict occurrence precedence by temporal kind (SD-CAU-5): bounded interval: `end.latest ≤ b.start.earliest`; instant: `start.latest < b.start.earliest`; open (unknown, until superseded): never; b without a start: never. An explicitly empty interval keeps its endpoint ordering until 36-C (D-33-D) |
| `endpoint_before(end, start)` | (new) | endpoint comparison only (`end.latest ≤ start.earliest`), false when either is missing; never substitutes one endpoint for another |
| `b_time(start, early, late)` | (inline in three readers) | the B-time rule (SD-CAU-5, SD-CAU-2): excluded / consistent / unresolved; not precedence |
| `occupied_end(a)` | used by `explain` (DI-33) to ask whether an event had ended by t | no caller since 35-C (`explain` uses B-time inclusion); kept, as it describes the DI-33 matrix |

## 2. Callers

| Caller | What it does with times | Class | Part |
|---|---|---|---|
| `dynamics.before` | orders two descriptions | **occurrence ordering** | 36-A: `occurrence_precedes`; 36-B: across every account; 36-C: D-33-D |
| `WorldModel.certainly_before` (public; model.py; used by `tests/test_m1_core.py`) | orders two `events()` entries | **occurrence ordering** | 36-A: kept, corrected (`occurrence_precedes`; LABS-1.075-A, A5); 36-B: across every account is `before`'s, not this per-entry method's |
| `dynamics.changes` (`timing`) | an explanation's event start against a transition window | **B-time** | 36-A: `b_time` (no behaviour change); 36-B: across every account |
| `dynamics._outcome_transitions` (`effects_of`, 35-B) | the event's start against each transition | **B-time** | 36-A: `b_time` (no behaviour change); 36-B: across every account |
| `dynamics.explain` (35-C) | the event's start against t | **B-time** | 36-A: `b_time(start, t, t)` (no behaviour change); 36-B: across every account |
| `dynamics.effects_of` (`state.before`, `state.after`) | judges the outcome at the representative's start and end | reporting at representative instants | 36-B: kept as a compatibility presentation (documented); every account is in `usable_accounts`; `accepted_change` comes from transitions timed across every account |
| `dynamics._events_claiming` | `start` and `end` of each claimed event | reporting (representative) | 36-B: kept for compatibility; every account reported where the reader carries `usable_accounts` |
| `dynamics.process_steps` | sorts steps by the representative's `start.earliest` | **listing order**, not a certainty claim | 36-B: `usable_accounts` per step; the listing order is unchanged (a sort key, never reported as precedence) |
| `WorldModel.events` (model.py) | sorts accounts by start | listing order | unchanged |
| `agency.check_action`, `laboratory` sampling, `mechanical.replacement`, `organisation.official_act` | report the representative's `start`/`end`; judge `occurrence_status` at its `start.earliest` | reporting (representative), and the time at which `occurrence_status` is judged | not changed by DI-36 (none is a reader SD-CAU-10 names). Registered under DI-39 as a **potential semantic correctness defect** (LABS-1.075-A, A6): with several usable accounts, the time the status is judged at depends on which account has the lowest id |
| `qualities` measurement activities | report each activity's representative `start`/`end` | reporting (representative) | not changed by DI-36; recorded for DI-39 |
| `judgement.undecided` | which accepted claims have begun by t | validity (not ordering) | 35-A: timeless claims bypass it; otherwise unchanged |

No caller of an occurrence-ordering helper remains on the retired one (checked: `grep -rn certainly_before src/`
finds only the retired definition and the model wrapper, which now calls `occurrence_precedes`).

## 3. Tests that pinned the old ordering

- `tests/test_zz_di33_instant.py::test_ordering_an_instant_orders_exactly_as_its_old_empty_representation_did`
  (DI-33 deliberately left instants ordering as [s, s)): renamed `test_ordering_an_instant_by_its_kind` and updated to
  SD-CAU-5 (an instant at 12 does not precede an interval that starts at 12).
- `tests/test_zz_di33_instant.py::test_ordering_of_an_equal_ended_interval_is_unchanged_until_di36`: unchanged by
  36-A (it now calls `occurrence_precedes`); 36-C applies D-33-D to it.

## 4. After 36-B

Every reader that judges temporal certainty takes its accounts from `_admissible_accounts` (dynamics.py), the one
mechanism (LABS-1.075-A A3): `interval` (its representative), `temporal_accounts`, `before` (`precedes_across`),
`changes` timing, `effects_of` transitions and `explain` timing (`b_time_across`), `_events_claiming` and
`process_steps`. The representative (`_representative`, the lowest id) is used only for presentation: `interval()`'s
tuple, `start` / `end` fields, `state.before` / `state.after`, and the `process_steps` listing order. The profile
readers in the DI-39 row above still call `interval()` and are unchanged.

## 5. After 36-C (readers)

`occurrence_precedes` answers False when either account is an explicitly empty interval (D-33-D), so `before`
(`precedes_across`) and `WorldModel.certainly_before` establish no ordering from one. B-time takes each account's start
through `occurrence_start`, which is None for an empty interval (the two start-collection sites in dynamics.py:
`effects_of`'s transitions and `_events_claiming`, which feeds `changes` and `explain`). `endpoint_before` remains the
endpoint comparison and has no caller in dynamics.py. Tests that pinned the old ordering:
`test_zz_di33_instant.py::test_ordering_of_an_equal_ended_interval_is_unchanged_until_di36` became
`test_an_equal_ended_interval_orders_nothing`; `test_m1_core.py::test_event_order_uses_windows_and_does_not_guess`
records the interim effect on `record_event` without an end ([s, s) until the 36-C writer subcommit).

## 6. After 36-C (writers): callers of `record_event` and `move` (item 88)

At the writer subcommit (`git grep`), the callers that write without an end, and so now write instants:

| Caller | Uses | Frozen? |
|---|---|---|
| `WorldModel.move` (model.py) | `record_event` without an end | docstring frozen in `benchmark/e1/spec/reader-docs.md` (unchanged) |
| `evaluation/loader.py` | `record_event` op (end optional), `move` op | frozen loader code, unchanged; no frozen E2 or e2s fixture uses either op |
| `evaluation/run.py`, `benchmark/e1/fixtures/lab-2.json` | E1 runs `move` | E1 inputs frozen; the movement becomes an instant (measured in the 36-C gate) |
| `tests/fixtures/e2/harness-synthetic.json`, `tests/fixtures/evaluation-smoke.json` | `record_event` / `move` ops | test fixtures |
| probes and scripts (`pre_e_a_atomicity`, `pre_e_a_write_bench`, `pre_e_mp_move_origin`, `stage_e_core03_selective`, `stage_e_scale`, `bench_query_paths`, `experiment_main_query`, `measure_identity_cost`, `profile_query_kinds`, `profile_write_path`) | benchmarks and measurements | not evidence for answers; unchanged |
| tests (`test_m1_core`, `test_p_operations`, `test_f_a0_types`, `test_zz_di33_instant`, `test_c_time_semantics`, `test_h_b1_events`, `test_m1_selective`, `test_u_multiplicity`, `test_v_di9_anchored`) | `record_event` / `move` | `test_m1_core`'s event-order test is restored to its pre-36-C expectations; the DI-33 writer test now expects an instant |

The reference databases are read-only and are not rebuilt by this change; their records keep the form they were written
in. A fresh build at 36-C writes movements and no-end events as instants: the DI-36 boundary compares it with E1 and
the retained databases.
