# Stage E2 evaluation results

Run 2026-12-10T13:03:22+00:00 on commit `dfdbd81`. Questions: `benchmark/e2s/questions/C.jsonl, benchmark/e2s/questions/F.jsonl, benchmark/e2s/questions/M.jsonl, benchmark/e2s/questions/P.jsonl, benchmark/e2s/questions/X.jsonl`; gold frozen at `f9aee19`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 4 | 4 | 4 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 19 / 49 | 15 / 24 | 4 / 0 / 0 / 0 |
| M | 9 | 9 | 9 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 117 / 320 | 91 / 153 | 9 / 0 / 0 / 0 |
| C | 10 | 10 | 10 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 63 / 122 | 124 / 344 | 10 / 0 / 0 / 0 |
| P | 3 | 3 | 3 | 100.0 | 100.0 | – | – | 0 | 22 / 41 | 20 / 43 | 3 / 0 / 0 / 0 |
| X | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 70 / 99 | 18 / 26 | 3 / 0 / 0 / 0 |
| X, identity subset | 2 | 2 | 2 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 59 / 99 | 11 / 26 | 2 / 0 / 0 / 0 |
| class A | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 24 / 72 | 14 / 14 | 3 / 0 / 0 / 0 |
| class H | 26 | 26 | 26 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 63 / 141 | 91 / 233 | 26 / 0 / 0 / 0 |
| **all scored** | 29 | 29 | 29 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 63 / 141 | 74 / 233 | 29 / 0 / 0 / 0 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| C | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| all | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness F (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall F | 1.0 | >= 0.90 | pass |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall M | 1.0 | >= 0.90 | pass |
| correctness C (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall C | 1.0 | >= 0.90 | pass |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| correctness X (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall X | 1.0 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 1.0 | = 1.0 | pass |
| inadmissible conflicting evidence | 0 | = 0 | pass |
| conflicting evidence precision (reported) | 1.0 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 0 | = 0 | pass |
| selective p95 latency (ms; lower bound if timeouts) | 141.4 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 29 / 29 (0, 0, 0) | all agree | pass |
| fabricated derivations (scored questions and probes) | 0 | = 0 | pass |

## Scored questions with a failure

| Id | Family | Class | Failures | Detail |
|---|---|---|---|---|

## Gap probes (class G; never part of the scores above)

2 probes: 2 pass, 0 fail, 0 not callable (no reader to call).

| Id | Gap | Reader(s) | Returned | Result |
|---|---|---|---|---|
| SG-X-01 | B-ID5-desirability | holds | `"NOT_YET_KNOWN"` | pass |
| SG-X-02 | B-ID5-desirability | occurrence_status | `"NOT_YET_KNOWN"` | pass |

## Evaluator revision e2-r1

Derived from the final freeze `f183dde` (corpus `c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`); overlay applied: False. Probe values are compared totally and type-sensitively (EF-2). Everything above is the frozen summary over the r1 schedule.

## Conformance checks (class K; never scored above, never counted as probe passes)

0 checks: 0 pass, 0 fail; fabricated derivations 0.

| Id | Supersedes | Checks | Result | Failures | Wrong fields |
|---|---|---|---|---|---|

## Evaluator revision e2-r2

Derived from e2-r1 (`benchmark/e2/FREEZE-r1.json`). Everything above is the r1 summary over the r2 results.

| Same answers | Scored | Correct | Correct but with evidence failures |
|---|---|---|---|
| r1 | 29 | 29 | 4 |
| r2 | 29 | 29 | 0 |

R-8 refusals provided by this revision: `{"changes": ["inverted-window"], "holds": ["incomplete-content"], "value_at": ["half-specified-slot"]}`. Transitions not applied (capability not implemented here): G-X-04.

## Changes from r1 on the same answers (6; unattributed: none)

| Question | r1 | r2 | Changed facts and rules |
|---|---|---|---|
| SU-M-06 | correct; failures none; agreement agree | correct; failures none; agreement agree | `+supporting.cited='cal-m5b'` R-6 |
| SU-F-02 | correct; failures inadmissible-conflict-evidence, missing-evidence; agreement agree | correct; failures none; agreement agree | `+conflicting.precision=1.0` R-2; `+supporting.cited='pos-pallet'` R-2; `+supporting.precision=1.0` R-2; `+supporting.recall=1.0` R-2; `-conflicting.cited='pos-pallet'` R-2; `-conflicting.precision=0.5` R-2; `-failures='inadmissible-conflict-evidence'` R-2; `-failures='missing-evidence'` R-2; `-supporting.precision=None` R-2; `-supporting.recall=0.0` R-2 |
| SU-C-03 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='lk-overfill'` R-1; `+supporting.cited='lk-spill'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.333` R-1 |
| SU-C-06 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+alternatives='lk-breaker-dup'` R-1; `+supporting.cited='lk-blackout'` R-1; `+supporting.cited='lk-breaker'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.333` R-1 |
| SU-C-07 | correct; failures none; agreement agree | correct; failures none; agreement agree | `+alternatives='ce-seal'` R-5 |
| SU-C-08 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='ce-drain'` R-5; `+supporting.recall=1.0` R-5; `-failures='missing-evidence'` R-5; `-supporting.recall=0.5` R-5 |
