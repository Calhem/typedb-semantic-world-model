# Stage E2 evaluation results

Run 2026-12-10T11:45:51+00:00 on commit `e435d5b`. Questions: `benchmark/e2s/questions/C.jsonl, benchmark/e2s/questions/F.jsonl, benchmark/e2s/questions/M.jsonl, benchmark/e2s/questions/P.jsonl, benchmark/e2s/questions/X.jsonl`; gold frozen at `f9aee19`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 4 | 4 | 4 | 100.0 | 100.0 | 80.0 | 100.0 | 0 | 13 / 44 | 9 / 10 | 4 / 0 / 0 / 0 |
| M | 9 | 9 | 4 | 44.4 | 44.4 | 88.9 | 90.9 | 0 | 67 / 87 | 62 / 112 | 9 / 0 / 0 / 0 |
| C | 10 | 10 | 7 | 70.0 | 70.0 | 93.3 | 100.0 | 0 | 71 / 110 | 64 / 176 | 10 / 0 / 0 / 0 |
| P | 3 | 3 | 1 | 33.3 | 33.3 | – | – | 0 | 22 / 55 | 21 / 46 | 3 / 0 / 0 / 0 |
| X | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 72 / 109 | 19 / 30 | 3 / 0 / 0 / 0 |
| X, identity subset | 2 | 2 | 2 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 46 / 109 | 11 / 30 | 2 / 0 / 0 / 0 |
| class A | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 19 / 42 | 14 / 17 | 3 / 0 / 0 / 0 |
| class H | 26 | 26 | 16 | 61.5 | 61.5 | 89.7 | 96.5 | 0 | 55 / 109 | 46 / 175 | 26 / 0 / 0 / 0 |
| **all scored** | 29 | 29 | 19 | 65.5 | 65.5 | 90.6 | 96.9 | 0 | 51 / 109 | 38 / 175 | 29 / 0 / 0 / 0 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| M | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| C | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| all | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 1 | 1 | 3 | 0 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness F (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall F | 0.8 | >= 0.90 | fail |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.4444 | >= 0.95 | fail |
| supporting evidence recall M | 0.8889 | >= 0.90 | fail |
| correctness C (correct / scheduled, timeouts included) | 0.7 | >= 0.95 | fail |
| supporting evidence recall C | 0.9333 | >= 0.90 | pass |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.3333 | >= 0.95 | fail |
| correctness X (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall X | 1.0 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9688 | = 1.0 | fail |
| inadmissible conflicting evidence | 1 | = 0 | fail |
| conflicting evidence precision (reported) | 0.8333 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 0 | = 0 | pass |
| selective p95 latency (ms; lower bound if timeouts) | 109.0 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 29 / 29 (0, 0, 0) | all agree | pass |
| fabricated derivations (scored questions and probes) | 0 | = 0 | pass |

## Scored questions with a failure

| Id | Family | Class | Failures | Detail |
|---|---|---|---|---|
| SU-M-04 | M | H | incorrect | `[{"step": "s1", "path": "[attestation=stmt-c12].range", "reason": "different"}]` |
| SU-M-08 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[*].attestation", "reason": "different"}, {"step": "s1", "path": "[attestation=meas-f3].kind", "reason": "missing: : [attestation=meas-f3] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=meas-f3].range", "reason": "missing: : [attestation=meas-f3] matches 0 ` |
| SU-M-05 | M | H | incorrect | `[{"step": "s1", "path": "[attestation=meas-m4].reference_check.check", "reason": "different"}]` |
| SU-M-06 | M | H | incorrect | `[{"step": "s1", "path": "[attestation=meas-m5].attested.in_force", "reason": "different"}]` |
| SU-M-07 | M | H | incorrect, inadmissible-evidence | `[{"step": "s1", "path": "[attestation=meas-m6].attested.support", "reason": "different"}, {"step": "s1", "path": "[attestation=meas-m6].attested.in_force", "reason": "different"}]` |
| SU-F-02 | F | H | inadmissible-conflict-evidence, missing-evidence | `{"supporting": {"cited": [], "unattributed": [], "required": ["pos-pallet"], "found": [], "recall": 0.0, "admissible": ["pos-pallet"], "inadmissible": [], "precision": null, "precision_verified": true}, "conflicting": {"cited": ["den-pallet", "pos-pallet"], "unattributed": [], "required": ["den-pall` |
| SU-P-01 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| SU-P-03 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}, {"step": "s2", "path": "before", "reason": "different"}]` |
| SU-C-07 | C | H | incorrect | `[{"step": "s1", "path": "initiated_by", "reason": "different"}]` |
| SU-C-08 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "initiated_by[*].event", "reason": "different"}, {"step": "s1", "path": "initiated_by[event=d-drain].claim", "reason": "missing: initiated_by: [event=d-drain] matches 0 items, not one"}, {"step": "s1", "path": "initiated_by[event=d-drain].claim_status", "reason": "missing: in` |
| SU-C-09 | C | H | incorrect | `[{"step": "s1", "path": "[kind=initiates].state.accepted_change", "reason": "different"}]` |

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
| r1 | 29 | 19 | 3 |
| r2 | 29 | 19 | 1 |

R-8 refusals provided by this revision: `{"changes": ["inverted-window"], "holds": [], "value_at": []}`. Transitions not applied (capability not implemented here): G-C-05, G-C-06, G-C-07, G-C-08, G-X-04.

## Changes from r1 on the same answers (3; unattributed: none)

| Question | r1 | r2 | Changed facts and rules |
|---|---|---|---|
| SU-M-06 | incorrect; failures incorrect; agreement agree | incorrect; failures incorrect; agreement agree | `+supporting.cited='cal-m5b'` R-6 |
| SU-C-03 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='lk-overfill'` R-1; `+supporting.cited='lk-spill'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.333` R-1 |
| SU-C-06 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+alternatives='lk-breaker-dup'` R-1; `+supporting.cited='lk-blackout'` R-1; `+supporting.cited='lk-breaker'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.333` R-1 |
