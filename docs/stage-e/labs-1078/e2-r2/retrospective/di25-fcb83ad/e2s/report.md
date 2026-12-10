# Stage E2 evaluation results

Run 2026-12-10T11:33:27+00:00 on commit `fcb83ad`. Questions: `benchmark/e2s/questions/C.jsonl, benchmark/e2s/questions/F.jsonl, benchmark/e2s/questions/M.jsonl, benchmark/e2s/questions/P.jsonl, benchmark/e2s/questions/X.jsonl`; gold frozen at `f9aee19`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 4 | 4 | 4 | 100.0 | 100.0 | 80.0 | 100.0 | 0 | 16 / 63 | 11 / 19 | 4 / 0 / 0 / 0 |
| M | 9 | 9 | 4 | 44.4 | 44.4 | 88.9 | 90.9 | 0 | 74 / 138 | 73 / 118 | 9 / 0 / 0 / 0 |
| C | 10 | 10 | 5 | 50.0 | 50.0 | 66.7 | 83.3 | 0 | 80 / 124 | 104 / 151 | 10 / 0 / 0 / 0 |
| P | 3 | 3 | 1 | 33.3 | 33.3 | – | – | 0 | 32 / 86 | 28 / 61 | 3 / 0 / 0 / 0 |
| X | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 110 / 112 | 23 / 34 | 3 / 0 / 0 / 0 |
| X, identity subset | 2 | 2 | 2 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 64 / 110 | 12 / 34 | 2 / 0 / 0 / 0 |
| class A | 3 | 3 | 3 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 17 / 39 | 12 / 13 | 3 / 0 / 0 / 0 |
| class H | 26 | 26 | 14 | 53.8 | 53.8 | 75.9 | 88.9 | 0 | 74 / 124 | 79 / 146 | 26 / 0 / 0 / 0 |
| **all scored** | 29 | 29 | 17 | 58.6 | 58.6 | 78.1 | 90.0 | 0 | 64 / 124 | 73 / 146 | 29 / 0 / 0 / 0 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| M | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| C | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 2 | 0 | 2 | 0 | 3 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| all | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 2 | 0 | 3 | 1 | 5 | 0 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness F (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall F | 0.8 | >= 0.90 | fail |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.4444 | >= 0.95 | fail |
| supporting evidence recall M | 0.8889 | >= 0.90 | fail |
| correctness C (correct / scheduled, timeouts included) | 0.5 | >= 0.95 | fail |
| supporting evidence recall C | 0.6667 | >= 0.90 | fail |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.3333 | >= 0.95 | fail |
| correctness X (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall X | 1.0 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9 | = 1.0 | fail |
| inadmissible conflicting evidence | 1 | = 0 | fail |
| conflicting evidence precision (reported) | 0.8333 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 2 | = 0 | fail |
| selective p95 latency (ms; lower bound if timeouts) | 123.5 | < 1000 | pass |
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
| SU-C-04 | C | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s1", "path": "[*].cause", "reason": "different"}, {"step": "s1", "path": "[*].lifted", "reason": "different"}]` |
| SU-C-03 | C | H | missing-evidence | `{"supporting": {"cited": ["c3"], "unattributed": [], "required": ["c3", "lk-overfill", "lk-spill"], "found": ["c3"], "recall": 0.333, "admissible": ["c3", "lk-overfill", "lk-spill"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [], "` |
| SU-C-05 | C | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s1", "path": ".", "reason": "different"}]` |
| SU-C-06 | C | H | missing-evidence | `{"supporting": {"cited": ["c6"], "unattributed": [], "required": ["c6", "lk-blackout", "lk-breaker"], "found": ["c6"], "recall": 0.333, "admissible": ["c6", "lk-blackout", "lk-breaker"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [` |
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
| r1 | 29 | 17 | 3 |
| r2 | 29 | 17 | 3 |

R-8 refusals provided by this revision: `{"changes": [], "holds": [], "value_at": []}`. Transitions not applied (capability not implemented here): G-S-04, G-S-05, G-C-05, G-C-06, G-C-07, G-C-08, G-X-04.

## Changes from r1 on the same answers (1; unattributed: none)

| Question | r1 | r2 | Changed facts and rules |
|---|---|---|---|
| SU-M-06 | incorrect; failures incorrect; agreement agree | incorrect; failures incorrect; agreement agree | `+supporting.cited='cal-m5b'` R-6 |
