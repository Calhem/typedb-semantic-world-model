# DI-35 / DI-36 regression records (LABS-1.075)

One directory per production part, named `<part>-<revision>`, each produced by `scripts/gate.sh <rev> <part>` against
the previous part's record (35-A is compared with the DI-28 merge, `4c4143f`, whose E2 results are in
`../di28-causal/regression/e2/3826195/` and whose sweep is `../di28-causal/regression/3826195/sweep/`).

Each gate runs, in this order: the focused test files of the part and the causal test files on both query paths
(`WM_SELECTIVE=1` and `0`); the causal sweep (`probes/di28_causal_sweep.py`, every causal reader over every E2 and e2s
fixture at every boundary time, both paths); E1 (original and revised); the diagnostics; freeze verification of the
three E2 freezes; the frozen E2 and e2s corpora under evaluator revision e2-r1; freeze verification again.

Files per part: `status.txt` (the gate log), `focus-summary.txt`, `sweep-causal-<rev>.json.gz`, `attr-sweep.json`
(`scripts/attr_part.py`: every changed sweep answer, field by field, with its attribution; an answer that matches no
rule of the part is `UNEXPLAINED` and fails the gate), `dx.json`, `e1/`, `e2/`, `e2s/`, `e2-vs-di28.txt` or
`e2-vs-<previous part>.txt` (`scripts/compare_e2.py`).

**Attestation ids are not stable between builds.** An attestation written without a fixture id (for example a
describes link written by a helper) gets a random id (`model.py`, `uuid4`). Every gate builds fresh databases, so such
ids differ from run to run at the same revision (checked: two loads of `e2-sup-pumphall-causes` at `e435d5b` give
different `lifted_via` support ids). `attr_part.py` normalises them; such answers are reported as `build-id`.

## 35-A (`e435d5b`): causal claims judged timelessly

| Check | Result |
|---|---|
| focused tests (35-A file, causal files, decision and evidence-role tests) | 205 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 22 changed: 12 SD-CAU-7 (timeless claim judgement), 10 build-id; 0 unexplained |
| E1 | original 267/272, revised 272/272 (unchanged from DI-28) |
| diagnostics | unchanged except DX-9, which differs only by build ids |
| freezes | verified before and after (FREEZE-final, e2s FREEZE, FREEZE-r1) |
| E2 (192) | 178 → **179**: C-007 gained (targeted; `cc-sleet` cited); nothing lost; forbidden citations unchanged (X-024 only); fabricated 0 |
| e2s (29) | 19 → 19, no question changed |

The 12 SD-CAU-7 sweep changes are all `causes_of(o-frost)` in `e2-c-plant`: `cc-sleet` is attested for [T20, T22) and
was judged "not yet effective" before T20 and "denied" after T22; it is now accepted at every t (the C-007 correction).

**C-029 (untargeted): incorrect → execution-error.** C-029 asks `changes` for the inverted window T7 to T3 and expects
the documented refusal `{refused: true}` (SD-CAU-8). Before 35-A the reader answered with no transitions (incorrect);
it now refuses with a `ValueError`, as SD-CAU-8 decides. The frozen evaluator (e2-r1) lists no documented refusal for the
`changes` template (`evaluation/e2/readers.py`), so it scores any exception as an execution error. The library is
correct against the approved contract; the evaluator cannot score this refusal. Recorded as evaluator finding **EF-4**
(proposed for the next evaluator revision, with EF-1 and EF-3); the frozen evaluator is not changed. Correctness is
unchanged (C-029 was not correct before and is not now); the failure category changes.

## 35-B (`e44e06a`): `accepted_change` from world-state transitions

The gate ran at `bb460a0`. One focused test failed there on both paths (`test_h_b1_events`): it, and
`test_k_d1_mechanical` (not then in the focused set; it is now), expected the old rule, under which fitting bearing-3 in
the gearbox world (UNKNOWN to held) was an accepted change. LABS-1.075 item 37 decides it is not. Both tests were
updated, citing the decision, and the commit amended to `e44e06a`; source, evaluator, benchmark and probes are identical
to `bb460a0` (checked with `git diff`), so the sweep, E1, diagnostics and E2 results below stand for `e44e06a`. The
focused tests were rerun at `e44e06a`: 241 passed on both paths.

| Check | Result |
|---|---|
| focused tests | 241 passed, both paths (at `e44e06a`) |
| causal sweep (against 35-A) | 5,388 answers, path agreement 5,388/5,388; 730 changed: 612 the additive `transitions` field only, 108 `accepted_change` changed with it (each checked against the new transitions: true exactly when one is a timing-consistent world-state transition complete by t), 10 build-id; 0 unexplained |
| E1 | original 267/272, revised 272/272 (unchanged) |
| diagnostics | DX-14 no longer reproduced (`accepted_change` false for UNKNOWN to held); the rest unchanged |
| freezes | verified before and after |
| E2 (192) | 179 → **181**: C-012 and C-013 gained (both targeted); nothing lost; forbidden citations unchanged; fabricated 0 |
| e2s (29) | 19 → **20**: SU-C-09 gained (targeted); nothing lost |

**C-013, evidence (separate from correctness).** Correct, but supporting recall stays 0.667 (unchanged): `att-crack`,
the assertion from T14 that establishes the delayed change, is not cited. The frozen evaluator takes `effects_of`
evidence from the claim and the judged states at the event's start and end (T10, T11), where the denial holds; it does
not read `transitions`, which carries no support ids yet. Recorded for the DI-29 provenance plan and the proposed
evaluator revision; not changed here.

## 35-C, inclusion and timing (`3aa75d5`)

| Check | Result |
|---|---|
| focused tests (35-A, 35-B, 35-C files, every test that calls `explain`, causal, decision and evidence-role tests) | 300 passed, both paths |
| causal sweep (against 35-B) | 5,388 answers; 10 changed, all build-id (the DI-28 sweep does not call `explain`: see the temporal sweep below) |
| E1 | original 267/272, revised 272/272 (unchanged) |
| diagnostics | DX-12 corrected (an accepted initiator with no usable account is kept); DX-11 partly (the unreviewed `ev-rumour` is no longer listed; that initiating claims list no attestations is DI-29); the rest unchanged |
| freezes | verified before and after |
| E2 (192) | 181 → **182**: C-018 gained; nothing lost; forbidden citations unchanged; fabricated 0 |
| e2s (29) | 20 → **22**: SU-C-07 and SU-C-08 gained (both targeted); nothing lost |

**C-018 (not tagged with a target).** Its gold tests exactly the SD-CAU-2 inclusion rule: e-crack starts at T10,
certainly after t = T9, and is excluded; e-tremor's start window [T8, T10] contains t, so it is kept. Before 35-C it
was dropped (its representative account had not certainly ended by T9). The question carries no `targets` entry; the
gain is attributable to 35-C.

**Evidence (separate from correctness).** C-018 and SU-C-08 are correct with supporting recall 0.5 (unchanged): the
initiating claim's attestation (`ce-tremor`, `ce-drain`) is required, but `explain` entries carry no attestation ids.
That is DI-29 (DX-11, "explain initiating claims list no attestations"), planned, not implemented here.

## The causal-temporal sweep (`probes/di35_temporal_sweep.py`, item 110)

The DI-28 sweep calls only `causes_of` and `effects_of`. The temporal sweep calls `explain`, `changes` (consecutive,
leading and empty windows), `before` and `interval` in the same contexts: 8,659 answers on both query paths (path
agreement 8,659/8,659 at every revision). It was run at the DI-28 merge and after each part (`temporal-sweep/`), and is
part of the gate from 35-C part two on. Attribution (`attr_part.py`, rule sets `t35a`, `t35b`, `t35c1`, `t35c2`):

| Part | Changed | Attribution |
|---|---|---|
| 35-A | 6 | `changes` over an empty window (t1 = t2) now reports no transitions (SD-CAU-8) |
| 35-B | 0 | (the sweep does not call `effects_of`) |
| 35-C inclusion | 205 | `explain`: 139 `timing` added only; 66 `initiated_by` changes, checked answer by answer: removed only unaccepted claims (8 unreviewed, 2 disputed), added only accepted ones (21 consistent, 36 unresolved), no accepted claim removed, none certainly starting after t |
| 35-C alternatives | 798 | `explain`: `alternatives` added, nothing else; each entry not accepted |

No unexplained change in any part. 35-A's timeless claims changed no `explain` answer in these fixtures (none has an
effect claim whose attestation interval excludes the questions' times).

## 35-C, alternatives (`6e0986e`)

| Check | Result |
|---|---|
| focused tests | 316 passed, both paths |
| causal sweep (against 35-C inclusion) | 10 changed, all build-id |
| temporal sweep | 798 changed, all the additive `alternatives` (above) |
| E1 | original 267/272, revised 272/272 (unchanged) |
| diagnostics | unchanged |
| freezes | verified before and after |
| E2 (192), e2s (29) | 182 and 22, no question changed |
| E2 probes | 23 of 35 pass (25 at 35-B): G-C-06 (`timing`) and G-C-07 (`alternatives`) now return the approved values and the frozen probes, which accept only "absent", score them `fabricated-answer` (EF-5; G-C-09, `applies` from DI-28, is the third) |

**Invalidated run.** A first gate of this part (`status-invalid-run-sleep.txt`) is invalid: the Mac slept during it
(power log: sleep at 20:20:53 UTC, between the focused tests and the sweep). It also showed one failing focused test,
`test_zz_e2_decisions::test_unimplemented_paths_are_refused_in_scored_questions_and_allowed_in_probes`: it used
`alternatives` as its example of an unimplemented path. It was updated in the commit (the probe now finds the field;
the frozen scorer raises on the list, EF-2; the r1 scorer reports a fabricated answer, EF-5; a still-absent path
passes). The gate above is the repeat, with the computer kept awake, and is valid.

## 35-B, entry attribution, and the temporal sweep in the gate (`442738d`)

`d932e16` adds the `attribution` field SD-CAU-1 reserved to each `effects_of` entry; `442738d` adds the temporal sweep
(no library change). Gate at `442738d` against 35-C alternatives (`6e0986e`):

| Check | Result |
|---|---|
| focused tests | 318 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 730 changed: 720 the additive entry `attribution` only, each equal to the summary of the entry's own `transitions` (ambiguous if any is, unique if any is, otherwise null), 10 build-id; 0 unexplained |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 0 changed |
| E1 | original 267/272, revised 272/272 (unchanged) |
| freezes | verified before and after |
| E2 (192), e2s (29) | 182 and 22; no question's verdict or evidence changed; forbidden citations unchanged (X-024 only); fabricated 0 |

**Invalidated runs (kept, LABS-1.075-A A8; not acceptance evidence).** Two earlier gates of this revision are kept with
their reasons: `status-invalid-run-sleep.txt` (the Mac slept at 21:52:34 UTC, between the two sweeps) and
`status-invalid-run-overlap.txt` (a database test run of mine overlapped the focused tests; the test teardown deletes
every `wm-test-*` database, the cause registered as INFRA-1). The gate above is the third run, alone and awake.

## The DI-35 boundary (`442738d`, items 98-115)

`scripts/regress-boundary.sh 442738d di35-boundary di35`, compared with the DI-28 merge (`4c4143f`; DI-28's reference
snapshots, `../di28-causal/regression/3826195/`). Record: `di35-boundary-442738d/`. The run was alone, on mains power,
and the Mac did not sleep (`pmset -g log`: last sleep 21:37 UTC, woken 21:46; the run started 21:49 and ended 01:06).

| Check | Result |
|---|---|
| full suite, four configurations (`WM_SELECTIVE` × `WM_PROFILES`) | 1,439 passed in each (`suite-summary.txt`; DI-28: 1,344) |
| retained databases `wm-probe-stage-e`, `wm-probe-pre-e-mp-u` (read only) | 106,752 answers each; 90 changed, all explained (below) |
| a fresh build, base and new code on the same database (then dropped) | 106,752 answers; the same 90 changed, all explained |
| a migrated disposable copy of `wm-probe-pre-e-mp-u` (then dropped) | migration compatible, counts identical; the same 90 changed, all explained |
| occurrence views (`probes/pre_e_d_impact.py`), all four databases | 398 views, same views; judgements different 0, existing fields different 0, role-presentation changes different 0 |
| E1, E2, e2s, freezes | at this revision in the 35-B entry-attribution gate above (E1 267/272 and 272/272; E2 182/192; e2s 22/29; freezes verified before and after) |

The 90 changed answers, identical on every database (`attribution/attr-*.json.gz`, rule set `di35`, field by field):
- 80 `effects_of` answers: 31 gain only the additive `transitions` and `attribution` (35-B); 49 also change
  `state.accepted_change`, each to the value its own new transitions give (a timing-consistent world-state transition
  complete by t; SD-CAU-1/6).
- 10 `replacement` answers (mechanical profile, `ev-cmms-replacement`, worlds `actual` and `plan-rig-control`): only
  `effects[i].accepted_change`, true to false (14 fields). `mechanical.replacement` copies `effects_of`'s
  `state.accepted_change` entry by entry; the rule checks that each new value equals the `effects_of` answer at the same
  key and that that answer's own change is explained by its transitions. So these are 35-B seen through a profile
  reader, not a separate change. The causal sweep does not run `replacement`, which is why the per-part gates did not
  show them.
- No `causes_of`, `explain` or `changes` answer changed on these databases (they hold no timeless causal claims and no
  empty windows).

**What failed in the run, and what was redone.** The run's own attribution step failed on all four databases
(`status-as-run.txt`): `scripts/snap2sweep.py` assumed four-part snapshot keys, but the snapshot keys vary (readers
without a time omit it; a perspective is a reader suffix, `facts_about@cm-1`; subjects can have several parts). The
converter was fixed and the four attributions rerun from the run's stored snapshots, with no database access. The
snapshots themselves (34 MB each) are not committed, as for DI-28.

## 36-A, occurrence ordering by temporal kind (`8c80b11`, gated at `e9881a5`)

`8c80b11` orders occurrences by temporal kind (SD-CAU-5) and retires the internal `certainly_before`; `e9881a5` fixes
its reader-test fixture (an `account` step cannot write an open account, so those tests had errored at setup and never
run). Defect tests: at `442738d` all 8 fail (including both reader tests on both query paths); at `e9881a5` they pass.
Gate at `e9881a5` against the 35-B entry-attribution record (`442738d`), alone, on mains power, no sleep:

| Check | Result |
|---|---|
| focused tests (36-A, DI-33 instant, core, every DI-35 file, the causal files) | 339 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 10 changed, all build-id |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 10 `before` answers changed, each confirmed by `scripts/di36_check.py` (`check-tsweep.json`): one side an instant, one account each; the old answer is the pre-36-A endpoint rule and the new one `occurrence_precedes` (`e2-p-timing`: `ev-b1`/`ev-b2` with `ev-i3`, two worlds; `e2-sup-cip-line`: `swab-a`/`swab-b`) |
| E1 | original 267/272, revised 272/272 (unchanged) |
| freezes | verified before and after |
| E2 (192) | 182 → 185: P-012, P-013, P-014 gained, none lost; no other question's verdict or evidence changed; forbidden citations unchanged (X-024 only); fabricated 0 |
| e2s (29) | 22 → 23: SU-P-03 gained, none lost |

**P-012 is not tagged DI-36 but is 36-A's.** It asks whether two instants at exactly the same moment are ordered (SD-CAU-5
row 3); the old endpoint rule ordered them, `occurrence_precedes` does not
(`test_defect_simultaneous_instants_are_unordered`). P-013 (row 4), P-014 (row 5) and SU-P-03 (touching instant
windows) are the targeted questions.

**Item 107 (shared temporal helpers).** At `e9881a5` the changed helpers are called only by `before`, the public
`WorldModel.certainly_before` (called by `tests/test_m1_core.py` only) and the B-time of `changes`, `effects_of` and
`explain` (`git grep` on `occurrence_precedes`, `endpoint_before`, `b_time(`, `certainly_before`). No spatial or
measurement reader calls them, so 36-A needs no spatial or measurement regression; the DI-36 boundary covers every
reader on the reference databases.

**Invalidated run (kept, A8; not evidence).** `status-invalid-run-wrong-focus.txt`: the first gate named a test file
that does not exist and omitted another, so its focused tests could not run; stopped by hand after a minute and rerun.

## 36-B, temporal certainty across every admissible account (`2681a8f`)

`2681a8f` judges `before` and the B-time of `changes`, `effects_of` and `explain` across every admissible account
(SD-CAU-10), adds the reader `temporal_accounts` and `usable_accounts` on `effects_of` and `process_steps`. Defect
tests: at `e9881a5` each fails under at least one id order (the `before` defect only when the agreeing account has the
lower id: the id dependence removed); at `2681a8f` the file passes with 36-A, DI-33 instant and core (120). Gate at
`2681a8f` against the 36-A record (`e9881a5`), alone, on mains power, no sleep:

| Check | Result |
|---|---|
| focused tests (36-B, 36-A, DI-33 instant, core, every DI-35 file, the causal files) | 395 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 730 changed: 720 the additive `usable_accounts` on `effects_of` only, 10 build-id; 0 unexplained. Each of the 720 confirmed by `scripts/di36_check.py` (`check-sweep.json.gz`): the list holds exactly the admissible accounts, computed independently from the fixture, and every transition timing equals the across-accounts timing. No E2 or e2s fixture's `effects_of` timing changed |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 2 `before` answers changed (`e2-sup-cip-line`, `flush-1` and `sanitise-1`, both directions), each confirmed: `flush-1` has two admissible accounts that disagree, so the new answer is `precedes_across` (no order) |
| E1 | original 267/272, revised 272/272 (unchanged) |
| freezes | verified before and after |
| E2 (192) | 185, unchanged; no question's verdict or evidence changed; forbidden citations unchanged (X-024 only) |
| e2s (29) | 23 → 24: SU-P-01 gained (the targeted question), none lost |

**Item 107.** 36-B changes no shared temporal helper's behaviour: `interval()` returns the same representative, and the
profile readers (DI-39 row of the inventory) still call it. No spatial or measurement reader is affected.

## 36-C, explicitly empty intervals (`d9f6804` readers, `dbd126e` writers)

Two subcommits (item 85). `d9f6804` applies D-33-D uniformly (OD-2): an account whose stated end equals its exact start
orders nothing and gives B-time no time. `dbd126e` makes `record_event` without an end, and so `move`, write an instant
(OD-3, option B) for new writes. Defect tests: the 12 reader defects fail at `2681a8f` and the 4 writer defects at
`d9f6804`, and all pass at `dbd126e`. The full suite (one configuration, alone) passes at each subcommit: 1,531 at
`d9f6804`, 1,541 at `dbd126e` (`suites/`). An earlier full-suite run at `d9f6804` overlapped one of my test runs and
is kept as invalid with its reason (`suites/status-invalid-run-overlap.txt`; INFRA-1; not evidence).

Gate at `dbd126e` against the 36-B record (`2681a8f`), alone, on mains power, no sleep:

| Check | Result |
|---|---|
| focused tests (36-C, 36-B, 36-A, DI-33 instant, core, every DI-35 file, the causal files) | 423 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 310 changed, all build-id (random attestation ids, now also in 36-B's `usable_accounts`); 0 semantic changes |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 0 changed |
| E1 | original 267/272, revised 272/272; every answer identical (only timings and run metadata differ): `lab-2`'s `move` is now an instant, and no E1 answer depends on its old form |
| freezes | verified before and after |
| E2 (192), e2s (29) | 185 and 24, unchanged; no question's verdict or evidence changed |

This confirms the static reading of the plan (§3.2): no frozen E2 or e2s step writes an explicitly empty interval, so
D-33-D changes no frozen fixture load (item 94).

**Historical records (items 91-93; `recount/`, `scripts/empty_orderings.py`).** Read-only, on the 12 retained databases
of the DI-33 equal-ended inventory, at `2681a8f` and at `dbd126e`: for every world, each description with an empty-
interval admissible account is paired with every other description with an admissible account, and `before` is asked
both ways.

| Database | description-world pairs with an empty account | `before` pairs asked | orderings lost |
|---|---|---|---|
| wm-probe-stage-e, wm-probe-pre-e-d, -d-new, -d-u, -mp-new, -mp-u (each) | 9 | 76 | 76 |
| wm-probe-pre-e-d-x | 110 | 2,862 | 2,862 |
| wm-reference-gearbox | 1 | 16 | 16 |
| wm-reference-gearbox-c | 2 | 24 | 24 |
| wm-reference-gearbox-d1 | 2 | 20 | 20 |
| wm-reference-organisation | 6 | 12 | 12 |
| wm-reference-lab | 0 | 0 | 0 |
| **total** | **175** | **3,390** | **3,390** |

Every pair that involves an empty interval was ordered before 36-C (True or False) and is unordered now (None); no
other answer changed. For example, in `wm-reference-gearbox` the inspector's `ev-sign-off` (an equal-ended record) was
ordered after the disassembly, the inspection report and the maintenance record, and is now unordered with each. This
is the uniform loss OD-2 accepted: no record is migrated, reinterpreted or exempted. A description counts once per
world it is visible in, so inherited worlds repeat it.

## The DI-36 boundary (`dbd126e`, items 98-115)

`scripts/regress-boundary2.sh dbd126e di36-boundary none <di35-boundary outputs> 442738d`, compared with the end of
DI-35 (`442738d`): the retained databases and the migrated copy against the DI-35 boundary's stored snapshots, and a
fresh build snapshotted with both codes. Record: `di36-boundary-dbd126e/`. The run was alone, on mains power, and the
Mac did not sleep (`pmset -g log`: no sleep or wake between the start at 03:04 UTC and the end at 06:17 UTC). It ran
with no attribution rules (`none`), so its own attribution step reports every change as UNEXPLAINED
(`status-as-run.txt`); the attribution below was made afterwards from the run's stored snapshots, with no further
database writes.

| Check | Result |
|---|---|
| full suite, four configurations (`WM_SELECTIVE` × `WM_PROFILES`) | 1,541 passed in each (`suite-summary.txt`; DI-35: 1,439) |
| retained databases `wm-probe-stage-e`, `wm-probe-pre-e-mp-u` (read only) | 106,752 answers each; 103 changed, all explained (below) |
| a fresh build (new code), snapshotted with the DI-35 and the DI-36 code (then dropped) | 106,752 answers; the same 103 changed, all explained |
| a migrated disposable copy of `wm-probe-pre-e-mp-u` (DI-33 copy migration; then dropped) | migration compatible, counts identical; the same 103 changed, all explained |
| occurrence views (`probes/pre_e_d_impact.py`), all four databases | 398 views, same views; judgements different 0, existing fields different 0, role-presentation changes different 0 |
| E1, E2, e2s, freezes | at this revision in the 36-C gate above (E1 267/272 and 272/272; E2 185/192; e2s 24/29; freezes verified before and after) |

The 103 changed answers, the same on every database (`attribution/attr-*.json.gz`, rule set `di36`): every changed
field is the additive SD-CAU-10 field `usable_accounts` (36-B), and no existing field of any answer changed.
- 80 `effects_of` answers (165 entries) and 23 `process_steps` answers (109 steps) gain `usable_accounts`.
- 82 answers have only non-empty lists. 21 have some empty lists (56 lists), labelled CHECK by the rule set:
  `ev-inspector-replacement` (worlds `actual`, `plan-rig-control`: the inspector's account is not accepted by the
  system), `ev-split-c` (`lab`: `bo`'s account is not accepted), and the steps of the hypothetical worlds
  `lab-plan-recal` and `plan-relubricate-only` (they inherit no base account before their branch point, so their steps
  already had no start).
- `scripts/accounts_check.py` recomputes, read-only and independently of the library's `_admissible_accounts`, the
  admissible accounts (positive, usable for the perspective at as_of) for every one of the 274 lists on both retained
  databases: every list holds exactly those attestations, the empty ones included (`accounts-check/`, 0 differing).
  The fresh build and the copy were dropped by the run, so the check covers the two retained databases; their
  attribution rows are the same answers with the same fields.
- In 10 `effects_of` answers (`ev-appoint-fay`, worlds `org`, `org-plan-reorg`) the fresh build and the copy list acme's
  account as an instant, where the retained databases list it as an explicitly empty interval. In the fresh build the
  account was written by the new `record_event` (OD-3); in the copy, `att:a80732fa60274a39` is one of the two records
  that the DI-33 copy migration (LABS-1.073, unchanged since the DI-35 boundary) migrates in disposable copies. Neither
  is a migration by DI-36. In all four databases these answers have no transitions and `accepted_change` false, with
  either code, so D-33-D changes nothing else in them.
- No `causes_of`, `changes`, `replacement` or profile-reader answer changed: in particular no profile reader that
  judges occurrence status (DI-39) changed. The reference snapshot does not ask `before` or `explain`. The `before`
  orderings that D-33-D removes from these databases are counted by the read-only recount above (76 in each probe
  database).
