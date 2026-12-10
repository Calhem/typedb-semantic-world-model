# Stage E2 evaluation results

Run 2026-12-10T11:51:44+00:00 on commit `442738d`. Questions: `benchmark/e2/questions/S.jsonl, benchmark/e2/questions/F.jsonl, benchmark/e2/questions/M.jsonl, benchmark/e2/questions/C.jsonl, benchmark/e2/questions/P.jsonl, benchmark/e2/questions/X.jsonl, benchmark/e2/questions/XI.jsonl`; gold frozen at `f183dde`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 25 | 25 | 25 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 11 / 45 | 12 / 24 | 25 / 0 / 0 / 0 |
| F | 35 | 35 | 35 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 30 / 116 | 39 / 72 | 35 / 0 / 0 / 0 |
| M | 35 | 35 | 32 | 91.4 | 91.4 | 100.0 | 100.0 | 0 | 98 / 453 | 183 / 301 | 35 / 0 / 0 / 0 |
| C | 30 | 30 | 30 | 100.0 | 100.0 | 86.0 | 100.0 | 0 | 76 / 251 | 107 / 403 | 30 / 0 / 0 / 0 |
| P | 25 | 25 | 22 | 88.0 | 88.0 | 100.0 | 100.0 | 0 | 80 / 177 | 76 / 194 | 25 / 0 / 0 / 0 |
| X | 42 | 42 | 39 | 92.9 | 92.9 | 97.0 | 99.5 | 0 | 200 / 398 | 178 / 639 | 42 / 0 / 0 / 0 |
| X, identity subset | 12 | 12 | 12 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 129 / 249 | 40 / 74 | 12 / 0 / 0 / 0 |
| class H | 192 | 192 | 183 | 95.3 | 95.3 | 96.3 | 99.8 | 0 | 63 / 331 | 54 / 479 | 192 / 0 / 0 / 0 |
| **all scored** | 192 | 192 | 183 | 95.3 | 95.3 | 96.3 | 99.8 | 0 | 63 / 331 | 54 / 479 | 192 / 0 / 0 / 0 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| F | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| C | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 1 | 0 | 1 | 0 | 4 | 0 | 0 |
| all | 0 | 0 | 0 | 0 | 0 | 9 | 0 | 1 | 0 | 1 | 2 | 11 | 2 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness S (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall S | 1.0 | >= 0.90 | pass |
| conflicting evidence recall S (reported) | 1.0 | reported | n/a |
| correctness F (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall F | 1.0 | >= 0.90 | pass |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.9143 | >= 0.95 | fail |
| supporting evidence recall M | 1.0 | >= 0.90 | pass |
| conflicting evidence recall M (reported) | 0.8462 | reported | n/a |
| correctness C (correct / scheduled, timeouts included) | 1.0 | >= 0.95 | pass |
| supporting evidence recall C | 0.8596 | >= 0.90 | fail |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.88 | >= 0.95 | fail |
| supporting evidence recall P | 1.0 | >= 0.90 | pass |
| conflicting evidence recall P (reported) | 1.0 | reported | n/a |
| correctness X (correct / scheduled, timeouts included) | 0.9286 | >= 0.95 | fail |
| supporting evidence recall X | 0.9699 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9976 | = 1.0 | fail |
| inadmissible conflicting evidence | 4 | = 0 | fail |
| conflicting evidence precision (reported) | 0.9579 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 1 | = 0 | fail |
| selective p95 latency (ms; lower bound if timeouts) | 330.6 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 192 / 192 (0, 0, 0) | all agree | pass |
| fabricated derivations (scored questions and probes) | 0 | = 0 | pass |

## Scored questions with a failure

| Id | Family | Class | Failures | Detail |
|---|---|---|---|---|
| C-013 | C | H | missing-evidence | `{"supporting": {"cited": ["ce-crack", "deny-crack"], "unattributed": [], "required": ["att-crack", "ce-crack", "deny-crack"], "found": ["ce-crack", "deny-crack"], "recall": 0.667, "admissible": ["att-crack", "ce-crack", "deny-crack"], "inadmissible": [], "precision": 1.0, "precision_verified": true}` |
| C-017 | C | H | missing-evidence | `{"supporting": {"cited": ["att-jam", "cc-spark"], "unattributed": [], "required": ["att-jam", "cc-spark", "ce-jam"], "found": ["att-jam", "cc-spark"], "recall": 0.667, "admissible": ["att-jam", "cc-spark", "ce-jam"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {` |
| C-018 | C | H | missing-evidence | `{"supporting": {"cited": ["deny-crack"], "unattributed": [], "required": ["ce-tremor", "deny-crack"], "found": ["deny-crack"], "recall": 0.5, "admissible": ["ce-tremor", "deny-crack"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [],` |
| C-019 | C | H | missing-evidence | `{"supporting": {"cited": ["deny-crack"], "unattributed": [], "required": ["ce-crack", "ce-tremor", "deny-crack"], "found": ["deny-crack"], "recall": 0.333, "admissible": ["ce-crack", "ce-tremor", "deny-crack"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited` |
| C-020 | C | H | missing-evidence | `{"supporting": {"cited": ["att-heat"], "unattributed": [], "required": ["att-heat", "ce-heat"], "found": ["att-heat"], "recall": 0.5, "admissible": ["att-heat", "ce-heat"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": ["deny-heat-aud"], "unattributed": ` |
| C-022 | C | H | missing-evidence | `{"supporting": {"cited": ["att-full"], "unattributed": [], "required": ["att-full", "deny-full"], "found": ["att-full"], "recall": 0.5, "admissible": ["att-full", "deny-full"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [], "requir` |
| C-026 | C | H | missing-evidence | `{"supporting": {"cited": ["att-open-1"], "unattributed": [], "required": ["att-open-1", "deny-open"], "found": ["att-open-1"], "recall": 0.5, "admissible": ["att-open-1", "deny-open"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [],` |
| F-010 | F | H | inadmissible-conflict-evidence | `{"supporting": {"cited": [], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": ["pos-rod", "rf-room-rack"], "inadmissible": [], "precision": null, "precision_verified": true}, "conflicting": {"cited": ["deny-rod", "pos-rod", "rf-room-rack"], "unattributed": [], "required` |
| F-011 | F | H | inadmissible-conflict-evidence | `{"supporting": {"cited": [], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": ["pos-disc", "rf-room-rack"], "inadmissible": [], "precision": null, "precision_verified": true}, "conflicting": {"cited": ["deny-disc", "pos-disc", "rf-room-rack"], "unattributed": [], "requi` |
| M-022 | M | H | incorrect | `[{"step": "s1", "path": "[attestation=c3].attested.judgement", "reason": "different"}, {"step": "s1", "path": "[attestation=c3].attested.status", "reason": "different"}, {"step": "s1", "path": "[attestation=c3].attested.support", "reason": "different"}]` |
| M-027 | M | H | incorrect, missing-conflict-evidence | `[{"step": "s1", "path": "[*].attestation", "reason": "different"}, {"step": "s1", "path": "[attestation=d1].acceptance", "reason": "missing: : [attestation=d1] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=d1].usable", "reason": "missing: : [attestation=d1] matches 0 items, not on` |
| M-030 | M | H | incorrect, missing-conflict-evidence | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| P-012 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}, {"step": "s2", "path": "before", "reason": "different"}]` |
| P-013 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| P-014 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| X-023 | X | H | incorrect | `[{"step": "s3", "path": "holds", "reason": "different"}, {"step": "s3", "path": "support", "reason": "different"}]` |
| X-012 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2"], "found": ["ex-fit-1", "loc-n2"], "recall": 0.667, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting":` |
| X-013 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-primed", "ex-flush-1"], "unattributed": [], "required": ["cls-primed", "eff-flush", "ex-flush-1"], "found": ["cls-primed", "ex-flush-1"], "recall": 0.667, "admissible": ["cls-primed", "eff-flush", "ex-flush-1"], "inadmissible": [], "precision": 1.0, "precision_verified` |
| X-014 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "unattributed": [], "required": ["cls-drained", "deny-ex-drain", "eff-drain", "ex-drain-1"], "found": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "recall": 0.75, "admissible": ["cls-drained", "deny-ex-drain", "eff-drain", "` |
| X-015 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2", "st-deny-fit"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "found": ["ex-fit-1", "loc-n2", "st-deny-fit"], "recall": 0.75, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "inadmissible": [], "p` |
| X-025 | X | H | incorrect | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| X-024 | X | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |

## Gap probes (class G; never part of the scores above)

32 probes: 22 pass, 1 fail, 9 not callable (no reader to call).

| Id | Gap | Reader(s) | Returned | Result |
|---|---|---|---|---|
| G-C-02 | GAP-CAUSE-2 | none | `null` | not-callable |
| G-C-04 | GAP-CAUSE-5 | causes_of | `"absent"` | pass |
| G-C-01 | GAP-CAUSE-1 | explain | `"absent"` | pass |
| G-C-03 | GAP-CAUSE-3 | none | `null` | not-callable |
| G-C-09 | SD-CAU-9 | effects_of | `[true]` | fabricated-answer |
| G-C-08 | SD-CAU-4 | changes | `"absent"` | pass |
| G-F-01 | GAP-FRAME-1 | where | `"UNKNOWN"` | pass |
| G-F-04 | GAP-FRAME-6 | where | `"NOT_YET_KNOWN"` | pass |
| G-F-02 | GAP-FRAME-3 | where | `"UNKNOWN"` | pass |
| G-F-03 | GAP-FRAME-4 | frame_info | `"absent"` | pass |
| G-F-05 | GAP-SPATIAL-8 | none | `null` | not-callable |
| G-F-06 | GAP-SPATIAL-9 | where | `"absent"` | pass |
| G-M-05 | GAP-MEAS-11 | measurements | `"absent"` | pass |
| G-M-06 | GAP-MEAS-12 | compare_measurements | `"NOT_YET_KNOWN"` | pass |
| G-M-07 | GAP-MEAS-13 | compare_measurements | `"absent"` | pass |
| G-M-01 | GAP-MEAS-1 | compare_measurements | `"absent"` | pass |
| G-M-04 | GAP-MEAS-7 | measurements | `"absent"` | pass |
| G-M-02 | GAP-MEAS-4 | compare_measurements | `"absent"` | pass |
| G-M-03 | GAP-MEAS-5 | none | `null` | not-callable |
| G-P-06 | SD-CAU-10 | interval | `"absent"` | pass |
| G-P-01 | GAP-PROC-1 | process_steps | `"absent"` | pass |
| G-P-02 | GAP-PROC-2 | none | `null` | not-callable |
| G-P-03 | GAP-PROC-3 | process_steps | `"absent"` | pass |
| G-P-04 | GAP-PROC-4 | interval | `"absent"` | pass |
| G-P-05 | GAP-PROC-7 | none | `null` | not-callable |
| G-S-01 | GAP-SPATIAL-1 | transform_between | `"absent"` | pass |
| G-S-02 | GAP-SPATIAL-3 | transform_between | `"absent"` | pass |
| G-S-03 | GAP-SPATIAL-7 | none | `null` | not-callable |
| G-X-01 | GAP-MULTI-1 | none | `null` | not-callable |
| G-X-02 | GAP-MULTI-3 | none | `null` | not-callable |
| G-X-03 | GAP-MULTI-6 | measurements, where | `"absent"` | pass |
| G-X-04 | SD-CORE-3 | facts_about | `"absent"` | pass |

## Evaluator revision e2-r1

Derived from the final freeze `f183dde` (corpus `c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`); overlay applied: True. Probe values are compared totally and type-sensitively (EF-2). Everything above is the frozen summary over the r1 schedule.

## Conformance checks (class K; never scored above, never counted as probe passes)

5 checks: 5 pass, 0 fail; fabricated derivations 0.

| Id | Supersedes | Checks | Result | Failures | Wrong fields |
|---|---|---|---|---|---|
| K-C-06 | G-C-06 | SD-CAU-2 | pass | – | `[]` |
| K-C-07 | G-C-07 | SD-CAU-2 | pass | – | `[]` |
| K-C-05 | G-C-05 | SD-CAU-1 | pass | – | `[]` |
| K-S-04 | G-S-04 | SD-SPA-1 | pass | – | `[]` |
| K-S-05 | G-S-05 | SD-SPA-2 | pass | – | `[]` |

## Gap probes retired by this revision (frozen definitions unchanged)

| Probe | Gap | Superseded by | Why |
|---|---|---|---|
| G-S-04 | SD-SPA-1 | K-S-04 | the probe accepted only absent: it measured that the approved chain_tolerance was not yet provided. DI-32 provides it, so the probe can no longer pass, and what must now be checked is the value (1e-9) beside a correct answer. |
| G-S-05 | SD-SPA-2 | K-S-05 | the probe accepted only absent: it measured that the approved basis was not yet provided. DI-32 provides it (a dict, which the frozen comparison could not handle: EF-2); what must now be checked is the convention basis, the status and the absence of any derivation or evidence. |
| G-C-05 | SD-CAU-1 | K-C-05 | the probe accepted only absent: it measured that the approved effects_of attribution was not yet provided. 35-B provides it; what must now be checked is the approved value (ambiguous: the claim fits the beginnings at T4 and T9). |
| G-C-06 | SD-CAU-2 | K-C-06 | the probe accepted only absent: it measured that the approved initiator timing was not yet provided. 35-C provides it; what must now be checked is that e-tremor is kept with timing unresolved at T9. |
| G-C-07 | SD-CAU-2 | K-C-07 | the probe accepted only absent: it measured that explain's approved top-level alternatives were not yet provided. 35-C provides them; what must now be checked is that the unaccepted ce-kick (e-kick) is listed there and never as an explanation. |

## Evaluator revision e2-r2

Derived from e2-r1 (`benchmark/e2/FREEZE-r1.json`). Everything above is the r1 summary over the r2 results.

| Same answers | Scored | Correct | Correct but with evidence failures |
|---|---|---|---|
| r1 | 192 | 182 | 16 |
| r2 | 192 | 183 | 13 |

R-8 refusals provided by this revision: `{"changes": ["inverted-window"], "holds": [], "value_at": []}`. Transitions not applied (capability not implemented here): G-C-08, G-X-04.

## Changes from r1 on the same answers (4; unattributed: none)

| Question | r1 | r2 | Changed facts and rules |
|---|---|---|---|
| C-002 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='dl-surge'` R-1; `+supporting.cited='dl-trip'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.6` R-1 |
| C-003 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='dl-spike'` R-1; `+supporting.cited='dl-surge'` R-1; `+supporting.cited='dl-trip'` R-1; `+supporting.recall=1.0` R-1; `-failures='missing-evidence'` R-1; `-supporting.recall=0.5` R-1 |
| C-029 | incorrect; failures execution-error; agreement consistent-failure | correct; failures none; agreement agree | `+agreement='agree'` R-8; `+correct=True` R-8; `+refused_at='s1'` R-8; `-agreement='consistent-failure'` R-8; `-correct=False` R-8; `-failures='execution-error'` R-8 |
| M-020 | correct; failures missing-evidence; agreement agree | correct; failures none; agreement agree | `+supporting.cited='cal-g7b'` R-6; `+supporting.recall=1.0` R-6; `-failures='missing-evidence'` R-6; `-supporting.recall=0.667` R-6 |
