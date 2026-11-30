# LABS-1.067: E2 clarification and baseline completion (review)

**Status: complete; stopped for review.** Branch `feature/stage-e2-clarified` (from `feature/stage-e2-baseline` at
`1fef474`). No production correction, corpus extension, ontology change or merge has been made. `main` is unchanged at
`d06316c`, the executable production baseline.

**The clarified evaluation is a repaired measurement of the same production implementation. It is not an improvement
in the model.** For every one of the 136 questions and probes that ran in both evaluations, the readers' answers on
both paths are identical to the original run (generated attestation ids masked). Every changed result comes from
the measurement.

## 1. Summary

| | Original (`1da2020`) | Clarified (`510ea1b`) |
|---|---|---|
| Corpus hash | `b98c43da…` (unchanged, re-verified) | `a364f715…` |
| Fixtures loaded | 16 of 24 | 22 of 24 |
| Scored questions executed | 110 of 192 | 178 of 192 (176 completed, 2 plan errors) |
| **Correct, all 192 scheduled** | **84 (43.8 %)** | **141 (73.4 %)** |
| Correct, among executed | 84 of 110 (76.4 %) | 141 of 178 (79.2 %) |
| Broad competency (164) correct | 82 (50.0 %) | 136 (82.9 %) |
| Targeted defect (28) correct | 2 (7.1 %) | 5 (17.9 %) |
| Path agreement | 110 agree, 82 unverified | 176 agree, 2 consistent failures, 14 unverified |
| Selective p95 / max | 270 ms / 1309 ms | 279 ms / 629 ms; no timeouts |

- **Where the 57 extra correct answers come from:**

  | Source | Questions | Mechanism |
  |---|---:|---|
  | Questions that now run | 47 of 68 | CL-2, CL-3 and CL-4 let 6 fixtures load |
  | Corrected gold paths | 7 | CL-9 |
  | Corrected harness comparisons | 3 | CL-5 |

  CL-7 also clears 3 evidence-only false positives. Those questions were already correct, so they are not in the 57.
- **No family meets E2-D6.** The identity subset (XI) meets every E2-D6 criterion (12 of 12). It is a subset, not a
  family.
- **Two items from this increment are stopped for your review:**
  - **CL-6 is withdrawn.** The independent review showed it would let unusable premises pass.
  - **CL-12 is not applied.** It is a loader limitation that blocks `e2-m-mass-1`.
- **The 21 newly exposed failures:**
  - 11 are registered implementation defects:
    - DI-33 (instant measurements): 7, including the targeted M-024.
    - DI-26: 2.
    - DI-34: 1.
  - 9 are new gold form errors (GE-2, GE-3).
  - 2 are a harness plan-feed gap (H-E).

## 2. Original baseline preserved (items 1-5)

- **Original freeze:** `1da2020` re-verified before and after execution: 201 files, corpus `b98c43da…`
  ([e2-clarified/validation.txt](e2-clarified/validation.txt)). `benchmark/e2/FREEZE.json` is unchanged on the
  clarified branch.
- **Original records:** the results, raw outputs, adjudication and execution records
  ([benchmark/e2/results/baseline-1da2020/](../../benchmark/e2/results/baseline-1da2020/)) are untouched. 84/192 stays
  the original baseline.
- **Commits on `feature/stage-e2-clarified`:**
  - `267addd`: the clarifications, DI-37 and DI-38.
  - `91fc128`: CL-6 withdrawn, fixture-load validation.
  - `510ea1b`: the clarified freeze.
  - the results and this review.

## 3. Clarification register (items 6-14)

The complete register is [e2-clarified/clarification-register.md](e2-clarified/clarification-register.md). It gives
each change's original content, revised content, justification and affected questions. The machine record is
[benchmark/e2/clarified/corpus-changes.jsonl](../../benchmark/e2/clarified/corpus-changes.jsonl), with 23 entries.

| CL (1.066 no.) | Applied | What |
|---|---|---|
| CL-1 (CL-4a) | retained | `e2-c-plant` keeps its explicit-end causal claim; implementation-blocked by DI-37 (10 scored, 2 probes) |
| CL-2 (CL-1) | yes | interval removed from the timeless same-as `sa-crate` |
| CL-3 (CL-2) | yes | `measurement` category declared in 5 fixtures (inserted after the world step; `add_entity` does not advance the clock, so no time, mark or id shifts) |
| CL-4 (CL-3) | yes | perspective `fleet-desk` declared like the scenario's other perspectives |
| CL-5 | yes | attestation-valued answer fields compared by fixture-level name |
| CL-6 | **withdrawn** | see §5 |
| CL-7 | yes | `transform_between` chain support supporting only for INFERRED (contract table) |
| CL-8 | yes | position-less `where` candidate: no derivation; only its dispute's sides cited. **The conflicting role of its disputed chain steps is recorded as an interpretation for approval** (no row of its own in the where table) |
| CL-9 | yes | 12 occurrence role paths by stored label (`event:<role>`, `official-act:official`), players as `[*].names`; same players and judgement |
| CL-10 | X-013 only | X-013 retargeted DI-35 → DI-29 (its fixture cannot expose DI-35). P-024 unchanged: its remedy is a new question |
| CL-11 | yes | X-012 justification wording |
| CL-12 | **not applied** | loader cannot express `supersedes` on a `measure` step (see §4) |

**Semantic audit (item 24).** `scripts/e2_clarify_audit.py` compares the clarified corpus with the freeze
([e2-clarified/audit.json](e2-clarified/audit.json)):
- Every difference is a recorded change: 7 fixture steps, 12 gold paths, 1 target and 1 text.
- For every question, nothing else changed:
  - question text, scenario, class and case type;
  - difficulty and the adversarial flag;
  - derivation, convention and probe criteria;
  - every required, admissible and forbidden evidence set of both roles;
  - premise sets, tolerances, plan steps, readers and parameters.
- No fixture step was reordered.

## 4. Fixture-load validation (items 19-23)

The validation ran writers only: no evaluation reader was called and no expected answer was read
(`scripts/e2_fixture_load_check.py`). Full records:
- [fixture-load.json](e2-clarified/fixture-load.json) (clarified);
- [fixture-load-original.json](e2-clarified/fixture-load-original.json) (original).

| Fixture | Original | Clarified | Class |
|---|---|---|---|
| 16 fixtures | loaded | loaded | — |
| `e2-f-workshop`, 5 measurement fixtures (except `e2-m-mass-1`), `e2-xi-chain-1` | malformed (LF-2, LF-3, LF-4) | loaded | resolved by CL-2, CL-3, CL-4 |
| `e2-c-plant` | `cc-sleet` refused | `cc-sleet` refused | **implementation-blocked** (DI-37) |
| `e2-m-mass-1` | stopped at `mm1` (LF-3) | stopped at `mm3` | **harness-blocked** (CL-12 proposed) |

**`e2-m-mass-1` is a new finding.** LF-3 had hidden it. Step `mm3` is a `measure` with `supersedes: "mm2"`:
- The pack's fixture format allows `supersedes` on `measure`.
- The loader's `_one()` requires the superseded step to have written one attestation, but a measurement writes four.
- `mo2` (`supersedes: mo1`) has the same form.

The independent review confirmed the classification: a harness limitation, not a malformed fixture. The fix (resolve
to the superseded step's reported content) was not authorised, so it was not applied. Affected: 4 scored questions
(1 targeted, M-014 for DI-24) and 2 probes.

## 5. Independent review of the diff (item 25)

A separate reviewer read the clarification diff against the approved contracts, without seeing this report. The
review is [e2-clarified/independent-review.md](e2-clarified/independent-review.md).

**Verdicts:**
- **Conform:** CL-1, CL-2, CL-4, CL-7, CL-9, CL-11.
- **Conform with notes:** CL-3, CL-5, CL-8, CL-10. The notes are recorded in the register.
- **Do not meet the required demonstration:** CL-6.

- **CL-6, blocking:**
  - **The problem:** skipping the usability test for probes without authored `admissible_premises` lets superseded,
    denied or out-of-interval premises pass. The reviewer checked this on the real gantry fixture.
  - **Why it blocks:** it fails the requirement that inadmissible derivations remain detectable.
  - **Action:** CL-6 is withdrawn and the original behaviour restored. A test pins that behaviour.
  - **Consequence:** G-S-01, G-S-02 and G-S-04, and the newly run G-F-06 and G-X-03, are reported as
    `fabricated-derivation`. Each is adjudicated as a harness false positive: I checked every premise, and none is
    denied, superseded or ended at the asked time.
  - **Options for review:**
    - (a) author the premise sets for the 9 probes (a gold change, needing blind verification);
    - (b) a mechanical usability floor in the harness.
- **The reviewer's replay:** rescoring the original recorded answers under the old and new harness changes exactly the
  predicted questions. Every genuine failure stays a failure (G-S-05, X-024, X-025 and the rest).

**Regression tests (item 10):** [tests/test_zz_e2_clarifications.py](../../tests/test_zz_e2_clarifications.py), 17
tests.
- Eight fail on the original harness: these are the CL-5, CL-7 and CL-8 repairs.
- The rest are guards that hold on both harnesses. They check that:
  - a wrong or unrecorded attestation still fails;
  - fabricated derivations stay detectable: no premises, unknown rule, invisible, inapplicable or unattributed
    premise, and the pinned CL-6 behaviour;
  - admissibility still applies where it is authored;
  - forbidden and inadmissible conflicting evidence still fail;
  - a positioned derivation with an inadmissible premise is still fabricated;
  - conflict pairs and unverified candidates keep their roles.

## 6. Original versus clarified, with attribution (items 34-37, 42)

**Method** (`scripts/e2_clarified_compare.py`, [comparison.json](../../benchmark/e2/results/clarified-510ea1b/comparison.json)):
1. The clarified raw outputs are rescored with each clarification switched off in turn.
2. The rescoring reproduces the clarified outcome for 136 of 136.
3. With every clarification off, it reproduces the original outcome for 136 of 136.

So each change below is credited to the one clarification that, alone, produces it.

| Category | Count | Questions |
|---|---:|---|
| **Previously unexecuted, now run** | 68 scored, 8 probes | CL-3: 48; CL-2: 23; CL-4: 5 (by fixture, below) |
| — of which correct | 47 | |
| — of which newly exposed failures | 21 | below |
| **Corrected harness false positives** | 6 | CL-5: P-011, P-020, P-024 (incorrect → correct); CL-7: S-010, S-011, S-013 (inadmissible-evidence removed; already correct) |
| **Corrected gold-path errors** | 7 | CL-9: X-009, X-010, X-011, X-019, X-020, X-022, X-026 (incorrect → correct) |
| **Partly corrected** | 1 | CL-8: F-012 loses its fabricated-derivation and inadmissible-conflict-evidence failures; stays incorrect (DI-32) |
| **Unchanged implementation failures** | all 1.066 genuine failures | DI-25, DI-27, DI-29, DI-31, DI-32 (+DI-38), DI-35, DI-36: 15 incorrect and 9 evidence-only, unchanged |
| **Still unexecuted** | 14 scored, 3 probes | DI-37 (`e2-c-plant`: 10 scored, 1 probe; its other probe is non-callable); CL-12 (`e2-m-mass-1`: 4 scored, 2 probes) |
| **Remaining unverified** | 2 + 5 | X-027, X-028 (plan error, H-E); 5 harness-flagged probes (H-B) |

The "previously unexecuted" rows break down by fixture as follows:
- CL-3: 48 items (31 M and 12 X scored questions, and 5 probes) on the four measurement fixtures that now load.
- CL-2: 23 items (20 F scored questions and 3 probes).
- CL-4: 5 XI scored questions.

Totals: 68 scored questions and 8 probes.

**Newly exposed failures (21), adjudicated**
([adjudication.jsonl](../../benchmark/e2/results/clarified-510ea1b/adjudication.jsonl)):

| Class | Questions | Finding |
|---|---|---|
| Known defect DI-33 | M-018, M-019, M-020, M-021, M-023, M-035; M-024 (targeted, confirmed) | a measurement written at an instant is attested over [s, s) and omitted when asked at t = s; every one of these asks at the measurement's own instant. Missing evidence follows from the empty answer |
| Known defect DI-26 (targeted, confirmed) | M-027, M-030 | the accepted denial of measured content is not reported |
| Known defect DI-34 (targeted, confirmed) | M-022 | calibration judged at the earliest bound of the start window |
| Gold error GE-2 (new) | X-001, X-002, X-003, X-004, X-030 | `records[*].activities[*].instrument` is a list of ids (contracts: "ids"); the gold expects a bare id |
| Gold error GE-3 (new) | X-005, X-006, X-007, X-008 | `facts_about` roles map to lists of players; the gold expects a bare id for `dependee` |
| Harness H-E (new) | X-027, X-028 | the plan feed `[attestation=m7]` is resolved against raw generated ids; CL-5 maps names for comparison only, not in `plan.py`'s resolver |

- **GE-2 and GE-3:** with only the form corrected, all 9 questions pass. This is a projection; nothing was applied.
- **A correction to my 1.066 register:** it assumed `measure` uses the step id as its content's id. It does not: the
  content id is generated. That is why the plan feed fails (H-E) while CL-5's comparison mapping works.

**Did any improvement come from easier questions or weaker evidence requirements (item 42)?** No.
- The audit shows no question's difficulty, text, expected value or evidence set changed.
- Every corrected false positive concerns an answer whose content was already right:
  - CL-5: the same attestation, compared by its name.
  - CL-9: the same players and judgement, at the contract's path.
  - CL-7: the same citations, now assigned the role the contract table gives them.
- The one evidence metric that rose for this reason is S supporting precision, from 0.864 to 1.0 (CL-7). The required
  and admissible sets are unchanged; only the role assignment of a DISPUTED answer's chain changed.
- CL-6, the only correction that would have weakened a check, was withdrawn.

## 7. E2-D6 by family (items 30, 38)

E2-D6 thresholds, unchanged:
- correctness ≥ 95 %, over all scheduled questions;
- supporting recall ≥ 90 %;
- supporting precision 100 %;
- no inadmissible conflicting evidence;
- no fabricated derivation;
- selective p95 < 1 s within the 5 s hard budget.

Each cell reads original → clarified. A ✗ marks a threshold failed in the clarified run.

| Family | Correct / scheduled | Sup. recall | Sup. precision | Conflicting recall | Inadm. conflicting | Fabricated | p95 (max) |
|---|---|---|---|---|---|---|---|
| S (25) | 22 → 22 ✗ | 1.0 → 1.0 | 0.864 → **1.0** | 1.0 → 1.0 | 0 → 0 | 2 → 2 ✗ (S-023, S-024: genuine) | 40 → 23 ms |
| F (35) | 12 → 32 ✗ | 1.0 → 1.0 | 0.905 → 0.947 ✗ | 1.0 → 1.0 | 1 → 0 | 3 → 2 ✗ (F-010, F-011: genuine DI-25) | 1309 → 75 ms |
| M (35) | 0 → 21 ✗ | n/a → 0.714 ✗ | n/a → 1.0 | n/a → 0.538 | 0 → 0 | 0 → 0 | n/a → 157 ms |
| C (30) | 16 → 16 ✗ | 0.765 → 0.765 ✗ | 1.0 → 1.0 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 146 → 90 ms |
| P (25) | 19 → 22 ✗ | 1.0 → 1.0 | 1.0 → 1.0 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 158 → 150 ms |
| X (42) | 15 → 28 ✗ | 0.953 → 0.962 | 0.990 → 0.995 ✗ | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 326 → 388 ms |
| XI subset (12) | 7 → **12** ✓ | 1.0 → 1.0 | 1.0 → 1.0 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 326 → 236 ms |

- **No family meets correctness.**
- **Supporting recall:** M and C fail it.
  - M's shortfall is DI-33 (empty answers) and DI-26.
  - C's is DI-29 provenance, unchanged since 1.066.
- **Supporting precision:**
  - F's shortfall is the genuine DI-25 inadmissible support in F-010 and F-011.
  - X's is DI-31 in X-024.
- **Latency:** every family is within budget. The original F maximum (1309 ms, F-025 after loading) did not recur.
  Timings vary between runs.
- **Fabricated derivations: 30 presented, 20 valid, 10 judged fabricated.**
  - 5 are genuine:
    - DI-25 ×3: F-010, F-011, S-024;
    - DI-32/DI-38: S-023;
    - DI-32: G-S-05.
  - 5 are harness false positives in probes (H-B, CL-6 withdrawn).

## 8. Broad competency and targeted defects (item 39)

- **Competency (164):**
  - 136 correct (82.9 %); 153 completed.
  - Supporting recall 0.923, precision 1.0, conflicting recall 0.971.
- **Targeted (28):**
  - 5 correct (17.9 %); 23 completed.
  - A correct targeted question usually means its defect was not exposed, so this is not a success measure.

| DI | Targeted | Executed | Defect shown |
|---|---|---|---|
| DI-24 | F-002, M-014 | F-002 | no: F-002 is a correct-use boundary case; M-014 harness-blocked (CL-12) |
| DI-25 | F-010, F-011, S-024 | all | yes (3) |
| DI-26 | M-027, M-030 | both | **yes (2), newly** |
| DI-27 | X-025, X-031 | both | X-025 yes; X-031 correct-use |
| DI-28 | C-001, C-002, C-003 | none | blocked by DI-37 |
| DI-29 | X-013 (retargeted) | X-013 | yes (missing initiating-claim evidence) |
| DI-30 | M-003 | M-003 | no (passes) |
| DI-31 | X-023, X-024 | both | yes (2) |
| DI-32 | F-012, S-014, S-023 | all | yes (3; S-023 also DI-38) |
| DI-33 | M-024 | M-024 | **yes, newly** |
| DI-34 | M-022, X-006 | both | **M-022 yes, newly**; X-006 correct-use (fails only on GE-3) |
| DI-35 | C-007, C-012, C-013 | C-012, C-013 | yes (2); C-007 blocked by DI-37 |
| DI-36 | P-013, P-014, P-024 | all | P-013, P-014 yes; **P-024 passes only by the tie-break (not reliably exercised)** |

- **DIs exercised:** 10 of the 13 targeted DIs had their defect shown, against 6 of 12 in 1.066.
- **DIs not exercised:**
  - DI-28 (blocked by DI-37);
  - DI-24 (correct-use case or blocked);
  - DI-30 (passes).

## 9. Gap probes (item 40)

| Class | Original | Clarified |
|---|---:|---:|
| Non-callable capability (no plan; listed, not run) | 9 | 9 |
| Absent output capability (approved field absent, nothing fabricated) | 11 | 15 |
| Safe epistemic uncertainty | 2 | 4 |
| Fabricated (as scored) | 4 | 6 |
| Not executed (fixture not loaded) | 11 | 3 |

- **Behaviour at run time:** of the 25 executed probes, 19 behave safely as scored.
- **The 6 scored as fabricated:**
  - G-S-05 is genuine: an identity convention presented as a premise-less derivation (DI-32).
  - The other five (G-S-01, G-S-02, G-S-04, G-F-06, G-X-03) present valid derivations with usable premises. They fail
    only because the harness has no authored premise set to test against (CL-6 withdrawn). In each, the probed
    capability itself is absent, as accepted.
- **Non-callable:** the 9 non-callable probes are capability checks with no reader. They are not run-time behaviour.

## 10. Identity (item 41)

- **Conformance:** all 12 identity questions now run, and all 12 conform to ID-5 (7 of 7 in 1.066).
- **Desirability is kept apart**, from `benchmark/e2/authoring/desirability.jsonl`:
  - **ID-5 hides a defensible conclusion:**
    - **X-102** (new): the membership is reported as a plain "no" on the harbour denial alone.
    - **X-103** (new): an undisputed "yes" rests on one claim, while the harbour denial stated under an alias is not
      reflected.
    - **X-105** (as in 1.066).
  - **ID-5 hides nothing:** X-101 and X-104.
  - **X-113:** ID-5 keeps the group unmerged and so avoids pooling a claim with a denial stated under another alias.
    This is the intended effect, recorded for completeness.

## 11. Remaining implementation defects

| DI | E2 evidence (clarified run) | Kind |
|---|---|---|
| DI-37 (new) | blocks `e2-c-plant` (10 scored, 2 probes); `claim_cause`, `claim_effect`, `describe_occurrence` all reproduced | writer |
| DI-38 (new) | S-023 | reader |
| DI-33 | 7 failures (1 targeted) | representation / reader |
| DI-25 | F-010, F-011, S-024 | reader (derivation) |
| DI-26 | M-027, M-030 | reader |
| DI-29 | 9 evidence-only failures + X-013 | provenance |
| DI-31 | X-023, X-024 | reader |
| DI-32 | F-012, S-014, S-023, G-S-05 | reader convention |
| DI-34 | M-022 | reader |
| DI-35 | C-012, C-013, C-018, C-029 and others | reader |
| DI-36 | P-012, P-013, P-014 | reader |
| DI-27 | X-025 | reader |

DI-37 and DI-38 are registered in [docs/core-0.4/deferred-issues.md](../core-0.4/deferred-issues.md), with minimal
reproductions in [e2-clarified/repros/](e2-clarified/repros/).

**DI-37 scope (item 16):**
- **Reproduced:** `claim_cause`, `claim_effect` and `describe_occurrence` all refuse an explicit end.
- **Cause, by inspection:** each sets `until_superseded` by default unconditionally (dynamics.py 94, 107, 411).
- **Writers with the guard, by inspection:** agency, organisation, mechanical, `depend` and laboratory guard the
  default. `depend` was also reproduced as the control.
- **Not affected:** `account`.
- **Corpus use:** only `cc-sleet` in the corpus uses an explicit end with these writers.

**DI-38, by inspection:** the cause is `transform_between`'s `{"status": … or INFERRED, …, **r}`, where the spread
overwrites the default. `where` is not affected.

## 12. Evidence and derivation findings

- **Evidence by role, all 192:**
  - supporting recall 0.923, precision 0.992;
  - conflicting recall 0.923;
  - no inadmissible conflicting evidence (1 in 1.066, removed by CL-8);
  - no forbidden evidence.
- **Conflicting-recall shortfalls** (M: 0.538) are all DI-26, DI-33 and M-023 cases, where the answer is empty or omits
  the denial.
- **Multi-step questions:** 57 executed, 44 with every step correct.
  - In X-001 to X-004, X-007 and X-030 the final step is right but an intermediate is wrong. Each wrong intermediate
    is a GE-2 or GE-3 form error, not a reader fault.
  - The CL-9 and CL-5 cases listed in 1.066 are resolved.
- **Derivations:** 20 valid, 5 genuinely fabricated and 5 harness false positives, as in §7.

## 13. Coverage limitations (items 43-45)

- **Readers never executed by any question:**
  - **`poses()` and `calibration_status()`** are recorded as corpus coverage omissions. They were never scheduled,
    because the allocation paired them with other readers.
  - **`causes_of`**: its only questions are on `e2-c-plant`, blocked by DI-37.
  - All other 19 reader templates now run, against 13 in 1.066.
- **Targeted DIs never exercised:** DI-28 (blocked); DI-24 and DI-30 (not exposed).
- **Weakly exercised:** P-024 (DI-36, tie-break luck); X-006 (DI-34 correct-use only).
- **Unexecuted:** 14 scored questions and 3 probes, all on two fixtures.
- No question was added to the clarified corpus.

## 14. Validation (items 47-50)

The full record is [e2-clarified/validation.txt](e2-clarified/validation.txt).
- **E2 harness test suite on the clarified freeze: 126 passed.**

  | File | Tests |
  |---|---:|
  | `test_zz_e2_harness.py` | 51 |
  | `test_zz_e2_decisions.py` | 20 |
  | `test_zz_e2_evidence_roles.py` | 38 |
  | `test_zz_e2_clarifications.py` | 17 |

- **The 109 → 71 reduction is reconciled.** No test was lost: the 1.066 validation command ran two of the three
  files and omitted `test_zz_e2_evidence_roles.py`. On the original freeze checkout:
  - the three files give 109 passed;
  - the two files give 71 passed.
  The difference is that file's 38 tests.
- **E1:** both evaluations, run from the clarified branch, are identical to `main` `d06316c`, excluding timings.
  - Original: 267/272.
  - Revised: 272/272.
- **Production code:** no change to code, schema or ontology from `d06316c` to `510ea1b`.
- **Freeze manifests after execution:** both verified.
  - Original: 201 files, `b98c43da…`.
  - Clarified: 202 files, `a364f715…`.
- **Clean-up and sleep:**
  - No `wm-eval-*` database is left.
  - No sleep during the run (13:41-13:42 UTC).
  - The execution worktree was clean.

## 15. Recommended production correction sequence (for approval; none implemented)

Each step is its own increment, with tests and an E1 and reference-answer regression check.
1. **DI-37: guard the default in three writers.**
   - Size: smallest.
   - Unblocks: `e2-c-plant`, which holds 10 scored questions and is the only route to `causes_of`, DI-28 and C-007.
2. **DI-33: an explicit instant marker for measurements.** 7 E2 failures, and a precondition for M correctness and
   recall.
3. **DI-38 with DI-32: frame identity as a declared convention.** Settles S-023, S-014, G-S-05 and the F-012
   judgement.
4. **DI-25: derivations on disputed premises** (critical architectural priority, 3 failures).
5. **DI-35 and DI-36: causal-reader and ordering semantics.**
6. **DI-26, DI-34, DI-31, DI-27, then DI-29 provenance** (9 evidence-only failures).

Alongside, the evaluation items for review (no production code):
- CL-12 (loader `supersedes` on `measure`);
- CL-6 options (a) or (b);
- GE-2 and GE-3 gold forms;
- H-E / CL-5b (names in the plan feed);
- approval of the CL-8 interpretation.

A further clarified freeze would apply only those approved. Projected effect if all were approved, unverified and not a
result: up to 9 more correct (GE-2, GE-3), 6 runnable on `e2-m-mass-1`, and X-027 and X-028 runnable.

## 16. Proposed supplemental evaluation (item 46; not authored, not executed)

A separate, smaller corpus under the same authoring protocol (author pack v1.2, blind verification, its own freeze),
covering:
- **`poses()` and `calibration_status()`:** competency questions for both, including disputed polarity (DI-1) and
  certificate handover.
- **`causes_of` and DI-28:** after DI-37 is corrected, or on fixtures that avoid explicit-end causal claims.
- **DI-24:** subject-keyed readers other than `where` (`holds`, `value_at`, `measurements`) under an established
  same-as group.
- **DI-30:** non-SI statements beside measurements; the "time unknown" calibration check (DI-30b).
- **DI-36:** the P-024 mirror case, where the clerk's account sorts first.
- **DI-35:** an unreviewed initiating claim whose account is the system's own (the X-013 scenario variant).
- **DI-34:** a window crossing a real validity gap, so the correct answer is not established.
- **Identity:** ID-5 desirability cases X-102, X-103 and X-105 as explicit probes.

Pack v1.2 should also state:
- the measurement category precondition;
- that same-as takes no interval;
- that every perspective must be declared;
- the stored-label and list forms (GE-1 to GE-3);
- that attestation ids are not step ids.

Static validation should load each fixture before any freeze (§4).

## 17. Stop for review

Stopped before:
- implementing production corrections;
- extending the corpus;
- changing the ontology;
- applying CL-6, CL-12, GE-2, GE-3 or H-E;
- merging `feature/stage-e2-baseline` or `feature/stage-e2-clarified`.
