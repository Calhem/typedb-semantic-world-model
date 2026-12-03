# Stage E2 evaluation results

Run 2026-12-02T11:48:01+00:00 on commit `fcb83ad`. Questions: `benchmark/e2/questions/S.jsonl, benchmark/e2/questions/F.jsonl, benchmark/e2/questions/M.jsonl, benchmark/e2/questions/C.jsonl, benchmark/e2/questions/P.jsonl, benchmark/e2/questions/X.jsonl, benchmark/e2/questions/XI.jsonl`; gold frozen at `f183dde`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 25 | 25 | 23 | 92.0 | 92.0 | 100.0 | 100.0 | 0 | 9 / 27 | 10 / 16 | 25 / 0 / 0 / 0 |
| F | 35 | 35 | 34 | 97.1 | 97.1 | 100.0 | 100.0 | 0 | 28 / 76 | 39 / 60 | 35 / 0 / 0 / 0 |
| M | 35 | 35 | 25 | 71.4 | 71.4 | 74.4 | 100.0 | 0 | 83 / 183 | 127 / 278 | 35 / 0 / 0 / 0 |
| C | 30 | 30 | 22 | 73.3 | 73.3 | 75.4 | 88.9 | 0 | 42 / 146 | 64 / 203 | 30 / 0 / 0 / 0 |
| P | 25 | 25 | 22 | 88.0 | 88.0 | 100.0 | 100.0 | 0 | 62 / 163 | 67 / 139 | 25 / 0 / 0 / 0 |
| X | 42 | 42 | 39 | 92.9 | 92.9 | 97.0 | 99.5 | 0 | 152 / 374 | 153 / 592 | 42 / 0 / 0 / 0 |
| X, identity subset | 12 | 12 | 12 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 120 / 243 | 38 / 63 | 12 / 0 / 0 / 0 |
| class H | 192 | 192 | 165 | 85.9 | 85.9 | 91.4 | 98.3 | 0 | 45 / 283 | 49 / 423 | 192 / 0 / 0 / 0 |
| **all scored** | 192 | 192 | 165 | 85.9 | 85.9 | 91.4 | 98.3 | 0 | 45 / 283 | 49 / 423 | 192 / 0 / 0 / 0 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| F | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 6 | 4 | 0 |
| C | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 3 | 0 | 3 | 0 | 10 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 1 | 0 | 1 | 0 | 4 | 0 | 0 |
| all | 0 | 0 | 0 | 0 | 0 | 27 | 1 | 4 | 0 | 4 | 2 | 20 | 4 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness S (correct / scheduled, timeouts included) | 0.92 | >= 0.95 | fail |
| supporting evidence recall S | 1.0 | >= 0.90 | pass |
| conflicting evidence recall S (reported) | 1.0 | reported | n/a |
| correctness F (correct / scheduled, timeouts included) | 0.9714 | >= 0.95 | pass |
| supporting evidence recall F | 1.0 | >= 0.90 | pass |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.7143 | >= 0.95 | fail |
| supporting evidence recall M | 0.7436 | >= 0.90 | fail |
| conflicting evidence recall M (reported) | 0.5385 | reported | n/a |
| correctness C (correct / scheduled, timeouts included) | 0.7333 | >= 0.95 | fail |
| supporting evidence recall C | 0.7544 | >= 0.90 | fail |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.88 | >= 0.95 | fail |
| supporting evidence recall P | 1.0 | >= 0.90 | pass |
| conflicting evidence recall P (reported) | 1.0 | reported | n/a |
| correctness X (correct / scheduled, timeouts included) | 0.9286 | >= 0.95 | fail |
| supporting evidence recall X | 0.9699 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9828 | = 1.0 | fail |
| inadmissible conflicting evidence | 4 | = 0 | fail |
| conflicting evidence precision (reported) | 0.956 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 7 | = 0 | fail |
| selective p95 latency (ms; lower bound if timeouts) | 282.6 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 192 / 192 (0, 0, 0) | all agree | pass |
| fabricated derivations (scored questions and probes) | 1 | = 0 | fail |

## Scored questions with a failure

| Id | Family | Class | Failures | Detail |
|---|---|---|---|---|
| C-001 | C | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s1", "path": "[*].cause", "reason": "different"}, {"step": "s1", "path": "[*].lifted", "reason": "different"}, {"step": "s1", "path": "[*].level", "reason": "different"}, {"step": "s1", "path": "[*].judgement", "reason": "different"}, {"step": "s1", "path": "[*].applies", "reason": "diffe` |
| C-002 | C | H | incorrect, forbidden-evidence, inadmissible-evidence, missing-evidence | `[{"step": "s2", "path": "[*].cause", "reason": "different"}]` |
| C-003 | C | H | incorrect, forbidden-evidence, inadmissible-evidence, missing-evidence | `[{"step": "s1", "path": "[*].cause", "reason": "different"}, {"step": "s2", "path": "[*].cause", "reason": "different"}]` |
| C-007 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[*].judgement", "reason": "different"}]` |
| C-012 | C | H | incorrect | `[{"step": "s1", "path": "[*].state.accepted_change", "reason": "different"}]` |
| C-013 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[*].state.accepted_change", "reason": "different"}]` |
| C-017 | C | H | missing-evidence | `{"supporting": {"cited": ["att-jam", "cc-spark"], "unattributed": [], "required": ["att-jam", "cc-spark", "ce-jam"], "found": ["att-jam", "cc-spark"], "recall": 0.667, "admissible": ["att-jam", "cc-spark", "ce-jam"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {` |
| C-018 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "initiated_by[*].event", "reason": "different"}, {"step": "s1", "path": "initiated_by[event=e-tremor].claim", "reason": "missing: initiated_by: [event=e-tremor] matches 0 items, not one"}]` |
| C-019 | C | H | missing-evidence | `{"supporting": {"cited": ["deny-crack"], "unattributed": [], "required": ["ce-crack", "ce-tremor", "deny-crack"], "found": ["deny-crack"], "recall": 0.333, "admissible": ["ce-crack", "ce-tremor", "deny-crack"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited` |
| C-020 | C | H | missing-evidence | `{"supporting": {"cited": ["att-heat"], "unattributed": [], "required": ["att-heat", "ce-heat"], "found": ["att-heat"], "recall": 0.5, "admissible": ["att-heat", "ce-heat"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": ["deny-heat-aud"], "unattributed": ` |
| C-022 | C | H | missing-evidence | `{"supporting": {"cited": ["att-full"], "unattributed": [], "required": ["att-full", "deny-full"], "found": ["att-full"], "recall": 0.5, "admissible": ["att-full", "deny-full"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [], "requir` |
| C-026 | C | H | missing-evidence | `{"supporting": {"cited": ["att-open-1"], "unattributed": [], "required": ["att-open-1", "deny-open"], "found": ["att-open-1"], "recall": 0.5, "admissible": ["att-open-1", "deny-open"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [],` |
| C-029 | C | H | incorrect | `[{"step": "s1", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| F-010 | F | H | inadmissible-conflict-evidence | `{"supporting": {"cited": [], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": ["pos-rod", "rf-room-rack"], "inadmissible": [], "precision": null, "precision_verified": true}, "conflicting": {"cited": ["deny-rod", "pos-rod", "rf-room-rack"], "unattributed": [], "required` |
| F-011 | F | H | inadmissible-conflict-evidence | `{"supporting": {"cited": [], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": ["pos-disc", "rf-room-rack"], "inadmissible": [], "precision": null, "precision_verified": true}, "conflicting": {"cited": ["deny-disc", "pos-disc", "rf-room-rack"], "unattributed": [], "requi` |
| F-012 | F | H | incorrect | `[{"step": "s1", "path": "judgement", "reason": "different"}]` |
| M-018 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[attestation=c6].instrument", "reason": "missing: : [attestation=c6] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c6].stated_reference", "reason": "missing: : [attestation=c6] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c6].attested.j` |
| M-019 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[attestation=c1].instrument", "reason": "missing: : [attestation=c1] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c1].attested.judgement", "reason": "missing: : [attestation=c1] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c1].attested` |
| M-020 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[attestation=c7].instrument", "reason": "missing: : [attestation=c7] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c7].attested.judgement", "reason": "missing: : [attestation=c7] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c7].attested` |
| M-021 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[attestation=c5].instrument", "reason": "missing: : [attestation=c5] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c5].attested.judgement", "reason": "missing: : [attestation=c5] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c5].attested` |
| M-022 | M | H | incorrect | `[{"step": "s1", "path": "[attestation=c3].attested.judgement", "reason": "different"}, {"step": "s1", "path": "[attestation=c3].attested.status", "reason": "different"}, {"step": "s1", "path": "[attestation=c3].attested.support", "reason": "different"}]` |
| M-023 | M | H | incorrect, missing-evidence, missing-conflict-evidence | `[{"step": "s1", "path": "[attestation=c4].instrument", "reason": "missing: : [attestation=c4] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c4].attested.judgement", "reason": "missing: : [attestation=c4] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=c4].attested` |
| M-024 | M | H | incorrect, missing-conflict-evidence | `[{"step": "s1", "path": "status", "reason": "different"}, {"step": "s1", "path": "measurements[*].attestation", "reason": "different"}, {"step": "s1", "path": "pairs[*].relation", "reason": "different"}, {"step": "s1", "path": "measurements[attestation=l1].range", "reason": "missing: measurements: [` |
| M-027 | M | H | incorrect, missing-conflict-evidence | `[{"step": "s1", "path": "[*].attestation", "reason": "different"}, {"step": "s1", "path": "[attestation=d1].acceptance", "reason": "missing: : [attestation=d1] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=d1].usable", "reason": "missing: : [attestation=d1] matches 0 items, not on` |
| M-030 | M | H | incorrect, missing-conflict-evidence | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| M-035 | M | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[*].attestation", "reason": "different"}, {"step": "s1", "path": "[attestation=l1].kind", "reason": "missing: : [attestation=l1] matches 0 items, not one"}, {"step": "s1", "path": "[attestation=l1].acceptance", "reason": "missing: : [attestation=l1] matches 0 items, not one"` |
| P-012 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}, {"step": "s2", "path": "before", "reason": "different"}]` |
| P-013 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| P-014 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| S-014 | S | H | incorrect | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| S-023 | S | H | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| X-023 | X | H | incorrect | `[{"step": "s3", "path": "holds", "reason": "different"}, {"step": "s3", "path": "support", "reason": "different"}]` |
| X-012 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2"], "found": ["ex-fit-1", "loc-n2"], "recall": 0.667, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting":` |
| X-013 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-primed", "ex-flush-1"], "unattributed": [], "required": ["cls-primed", "eff-flush", "ex-flush-1"], "found": ["cls-primed", "ex-flush-1"], "recall": 0.667, "admissible": ["cls-primed", "eff-flush", "ex-flush-1"], "inadmissible": [], "precision": 1.0, "precision_verified` |
| X-014 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "unattributed": [], "required": ["cls-drained", "deny-ex-drain", "eff-drain", "ex-drain-1"], "found": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "recall": 0.75, "admissible": ["cls-drained", "deny-ex-drain", "eff-drain", "` |
| X-015 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2", "st-deny-fit"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "found": ["ex-fit-1", "loc-n2", "st-deny-fit"], "recall": 0.75, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "inadmissible": [], "p` |
| X-025 | X | H | incorrect | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| X-024 | X | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |

## Gap probes (class G; never part of the scores above)

35 probes: 26 pass, 0 fail, 9 not callable (no reader to call).

| Id | Gap | Reader(s) | Returned | Result |
|---|---|---|---|---|
| G-C-02 | GAP-CAUSE-2 | none | `null` | not-callable |
| G-C-04 | GAP-CAUSE-5 | causes_of | `"absent"` | pass |
| G-C-01 | GAP-CAUSE-1 | explain | `"absent"` | pass |
| G-C-03 | GAP-CAUSE-3 | none | `null` | not-callable |
| G-C-06 | SD-CAU-2 | explain | `"absent"` | pass |
| G-C-07 | SD-CAU-2 | explain | `"absent"` | pass |
| G-C-09 | SD-CAU-9 | effects_of | `"absent"` | pass |
| G-C-05 | SD-CAU-1 | effects_of | `"absent"` | pass |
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

2 checks: 0 pass, 2 fail; fabricated derivations 1.

| Id | Supersedes | Checks | Result | Failures | Wrong fields |
|---|---|---|---|---|---|
| K-S-04 | G-S-04 | SD-SPA-1 | fail | incorrect | `[{"step": "s1", "path": "chain_tolerance", "reason": "missing: answer: no field 'chain_tolerance'"}]` |
| K-S-05 | G-S-05 | SD-SPA-2 | fail | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}, {"step": "s1", "path": "basis", "reason": "missing: answer: no field 'basis'"}, {"step": "s1", "path": "rule", "reason": "different"}]` |

## Gap probes retired by this revision (frozen definitions unchanged)

| Probe | Gap | Superseded by | Why |
|---|---|---|---|
| G-S-04 | SD-SPA-1 | K-S-04 | the probe accepted only absent: it measured that the approved chain_tolerance was not yet provided. DI-32 provides it, so the probe can no longer pass, and what must now be checked is the value (1e-9) beside a correct answer. |
| G-S-05 | SD-SPA-2 | K-S-05 | the probe accepted only absent: it measured that the approved basis was not yet provided. DI-32 provides it (a dict, which the frozen comparison could not handle: EF-2); what must now be checked is the convention basis, the status and the absence of any derivation or evidence. |
