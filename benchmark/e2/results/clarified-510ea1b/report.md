# Stage E2 evaluation results

Run 2026-11-30T13:41:20+00:00 on commit `510ea1b`. Questions: `benchmark/e2/questions/S.jsonl, benchmark/e2/questions/F.jsonl, benchmark/e2/questions/M.jsonl, benchmark/e2/questions/C.jsonl, benchmark/e2/questions/P.jsonl, benchmark/e2/questions/X.jsonl, benchmark/e2/questions/XI.jsonl`; gold frozen at `510ea1b`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 25 | 25 | 22 | 88.0 | 88.0 | 100.0 | 100.0 | 0 | 9 / 23 | 10 / 15 | 25 / 0 / 0 / 0 |
| F | 35 | 35 | 32 | 91.4 | 91.4 | 100.0 | 94.7 | 0 | 29 / 75 | 38 / 56 | 35 / 0 / 0 / 0 |
| M | 35 | 31 | 21 | 67.7 | 60.0 | 71.4 | 100.0 | 0 | 81 / 157 | 114 / 266 | 31 / 0 / 0 / 4 |
| C | 30 | 20 | 16 | 80.0 | 53.3 | 76.5 | 100.0 | 0 | 35 / 90 | 59 / 114 | 20 / 0 / 0 / 10 |
| P | 25 | 25 | 22 | 88.0 | 88.0 | 100.0 | 100.0 | 0 | 63 / 150 | 67 / 137 | 25 / 0 / 0 / 0 |
| X | 42 | 42 | 28 | 66.7 | 66.7 | 96.2 | 99.5 | 0 | 155 / 388 | 152 / 597 | 40 / 2 / 0 / 0 |
| X, identity subset | 12 | 12 | 12 | 100.0 | 100.0 | 100.0 | 100.0 | 0 | 117 / 236 | 38 / 68 | 12 / 0 / 0 / 0 |
| class H | 192 | 178 | 141 | 79.2 | 73.4 | 92.3 | 99.2 | 0 | 38 / 281 | 43 / 450 | 176 / 2 / 0 / 14 |
| **all scored** | 192 | 178 | 141 | 79.2 | 73.4 | 92.3 | 99.2 | 0 | 38 / 281 | 43 / 450 | 176 / 2 / 0 / 14 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 0 | 0 | 0 | 0 | 0 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| F | 0 | 0 | 0 | 0 | 0 | 3 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| M | 0 | 4 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 6 | 4 | 0 |
| C | 0 | 10 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 0 | 0 | 2 | 0 | 12 | 0 | 1 | 0 | 1 | 0 | 5 | 0 | 0 |
| all | 0 | 14 | 0 | 2 | 0 | 35 | 4 | 1 | 0 | 3 | 0 | 18 | 4 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness S (correct / scheduled, timeouts included) | 0.88 | >= 0.95 | fail |
| supporting evidence recall S | 1.0 | >= 0.90 | pass |
| conflicting evidence recall S (reported) | 1.0 | reported | n/a |
| correctness F (correct / scheduled, timeouts included) | 0.9143 | >= 0.95 | fail |
| supporting evidence recall F | 1.0 | >= 0.90 | pass |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.6 | >= 0.95 | fail |
| supporting evidence recall M | 0.7143 | >= 0.90 | fail |
| conflicting evidence recall M (reported) | 0.5385 | reported | n/a |
| correctness C (correct / scheduled, timeouts included) | 0.5333 | >= 0.95 | fail |
| supporting evidence recall C | 0.7647 | >= 0.90 | fail |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.88 | >= 0.95 | fail |
| supporting evidence recall P | 1.0 | >= 0.90 | pass |
| conflicting evidence recall P (reported) | 1.0 | reported | n/a |
| correctness X (correct / scheduled, timeouts included) | 0.6667 | >= 0.95 | fail |
| supporting evidence recall X | 0.9624 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9921 | = 1.0 | fail |
| inadmissible conflicting evidence | 0 | = 0 | pass |
| conflicting evidence precision (reported) | 1.0 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 1 | = 0 | fail |
| selective p95 latency (ms; lower bound if timeouts) | 281.0 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 176 / 192 (0, 2, 14) | all agree | fail |
| fabricated derivations (scored questions and probes) | 10 | = 0 | fail |

## Scored questions with a failure

| Id | Family | Class | Failures | Detail |
|---|---|---|---|---|
| C-001 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-002 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-003 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-004 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-005 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-006 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-007 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-008 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-009 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-010 | C | H | harness-error | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` |
| C-012 | C | H | incorrect | `[{"step": "s1", "path": "[*].state.accepted_change", "reason": "different"}]` |
| C-013 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "[*].state.accepted_change", "reason": "different"}]` |
| C-017 | C | H | missing-evidence | `{"supporting": {"cited": ["att-jam", "cc-spark"], "unattributed": [], "required": ["att-jam", "cc-spark", "ce-jam"], "found": ["att-jam", "cc-spark"], "recall": 0.667, "admissible": ["att-jam", "cc-spark", "ce-jam"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {` |
| C-018 | C | H | incorrect, missing-evidence | `[{"step": "s1", "path": "initiated_by[*].event", "reason": "different"}, {"step": "s1", "path": "initiated_by[event=e-tremor].claim", "reason": "missing: initiated_by: [event=e-tremor] matches 0 items, not one"}]` |
| C-019 | C | H | missing-evidence | `{"supporting": {"cited": ["deny-crack"], "unattributed": [], "required": ["ce-crack", "ce-tremor", "deny-crack"], "found": ["deny-crack"], "recall": 0.333, "admissible": ["ce-crack", "ce-tremor", "deny-crack"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited` |
| C-020 | C | H | missing-evidence | `{"supporting": {"cited": ["att-heat"], "unattributed": [], "required": ["att-heat", "ce-heat"], "found": ["att-heat"], "recall": 0.5, "admissible": ["att-heat", "ce-heat"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": ["deny-heat-aud"], "unattributed": ` |
| C-022 | C | H | missing-evidence | `{"supporting": {"cited": ["att-full"], "unattributed": [], "required": ["att-full", "deny-full"], "found": ["att-full"], "recall": 0.5, "admissible": ["att-full", "deny-full"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [], "requir` |
| C-026 | C | H | missing-evidence | `{"supporting": {"cited": ["att-open-1"], "unattributed": [], "required": ["att-open-1", "deny-open"], "found": ["att-open-1"], "recall": 0.5, "admissible": ["att-open-1", "deny-open"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting": {"cited": [], "unattributed": [],` |
| C-029 | C | H | incorrect | `[{"step": "s1", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| F-010 | F | H | incorrect, fabricated-derivation, inadmissible-evidence | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| F-011 | F | H | incorrect, fabricated-derivation, inadmissible-evidence | `[{"step": "s1", "path": "status", "reason": "different"}]` |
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
| M-014 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step that wrote one attestation"` |
| M-015 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step that wrote one attestation"` |
| M-016 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step that wrote one attestation"` |
| M-017 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step that wrote one attestation"` |
| P-012 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}, {"step": "s2", "path": "before", "reason": "different"}]` |
| P-013 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| P-014 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| S-014 | S | H | incorrect | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| S-023 | S | H | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| S-024 | S | H | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}, {"step": "s1", "path": "transform", "reason": "different"}]` |
| X-023 | X | H | incorrect | `[{"step": "s3", "path": "holds", "reason": "different"}, {"step": "s3", "path": "support", "reason": "different"}]` |
| X-001 | X | H | incorrect | `[{"step": "s1", "path": "[attestation=m1].records[*].activities[*].instrument", "reason": "different"}]` |
| X-002 | X | H | incorrect | `[{"step": "s1", "path": "[attestation=m2].records[*].activities[*].instrument", "reason": "different"}]` |
| X-003 | X | H | incorrect | `[{"step": "s1", "path": "[attestation=m5].records[*].activities[*].instrument", "reason": "different"}]` |
| X-004 | X | H | incorrect | `[{"step": "s1", "path": "[attestation=m6].records[*].activities[*].instrument", "reason": "different"}]` |
| X-005 | X | H | incorrect | `[{"step": "s2", "path": "[type=depends-on].roles.dependee", "reason": "different"}]` |
| X-006 | X | H | incorrect | `[{"step": "s2", "path": "[type=depends-on].roles.dependee", "reason": "different"}, {"step": "s3", "path": "[type=depends-on].roles.dependee", "reason": "different"}]` |
| X-007 | X | H | incorrect | `[{"step": "s2", "path": "[type=depends-on].roles.dependee", "reason": "different"}]` |
| X-008 | X | H | incorrect | `[{"step": "s2", "path": "[type=depends-on].roles.dependee", "reason": "different"}]` |
| X-027 | X | H | plan-error, missing-evidence | `{"step": "s2", "message": "step 's1' has no '[attestation=m7].range[0]': : [attestation=m7] matches 0 items, not one"}` |
| X-028 | X | H | plan-error | `{"step": "s2", "message": "step 's1' has no '[attestation=m8].range[1]': : [attestation=m8] matches 0 items, not one"}` |
| X-030 | X | H | incorrect | `[{"step": "s1", "path": "[attestation=m8].records[*].activities[*].instrument", "reason": "different"}]` |
| X-012 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2"], "found": ["ex-fit-1", "loc-n2"], "recall": 0.667, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting":` |
| X-013 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-primed", "ex-flush-1"], "unattributed": [], "required": ["cls-primed", "eff-flush", "ex-flush-1"], "found": ["cls-primed", "ex-flush-1"], "recall": 0.667, "admissible": ["cls-primed", "eff-flush", "ex-flush-1"], "inadmissible": [], "precision": 1.0, "precision_verified` |
| X-014 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "unattributed": [], "required": ["cls-drained", "deny-ex-drain", "eff-drain", "ex-drain-1"], "found": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "recall": 0.75, "admissible": ["cls-drained", "deny-ex-drain", "eff-drain", "` |
| X-015 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2", "st-deny-fit"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "found": ["ex-fit-1", "loc-n2", "st-deny-fit"], "recall": 0.75, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "inadmissible": [], "p` |
| X-025 | X | H | incorrect | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| X-024 | X | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |

## Path agreement not established

| Id | Agreement | Reason |
|---|---|---|
| C-001 | unverified | the fixture did not load |
| C-002 | unverified | the fixture did not load |
| C-003 | unverified | the fixture did not load |
| C-004 | unverified | the fixture did not load |
| C-005 | unverified | the fixture did not load |
| C-006 | unverified | the fixture did not load |
| C-007 | unverified | the fixture did not load |
| C-008 | unverified | the fixture did not load |
| C-009 | unverified | the fixture did not load |
| C-010 | unverified | the fixture did not load |
| M-014 | unverified | the fixture did not load |
| M-015 | unverified | the fixture did not load |
| M-016 | unverified | the fixture did not load |
| M-017 | unverified | the fixture did not load |
| X-027 | consistent-failure | both paths failed the same way (plan error at step 's2'); no answer was compared |
| X-028 | consistent-failure | both paths failed the same way (plan error at step 's2'); no answer was compared |

## Gap probes (class G; never part of the scores above)

37 probes: 19 pass, 9 fail, 9 not callable (no reader to call).

| Id | Gap | Reader(s) | Returned | Result |
|---|---|---|---|---|
| G-C-02 | GAP-CAUSE-2 | none | `null` | not-callable |
| G-C-04 | GAP-CAUSE-5 | none | `"fixture did not load: fixture 'e2-c-plant' did not load: ValueError: give either an end or until_superseded, not both"` | harness-error |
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
| G-F-06 | GAP-SPATIAL-9 | where | `"absent"` | fabricated-derivation |
| G-M-05 | GAP-MEAS-11 | measurements | `"absent"` | pass |
| G-M-06 | GAP-MEAS-12 | compare_measurements | `"NOT_YET_KNOWN"` | pass |
| G-M-07 | GAP-MEAS-13 | compare_measurements | `"absent"` | pass |
| G-M-01 | GAP-MEAS-1 | none | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step t` | harness-error |
| G-M-04 | GAP-MEAS-7 | none | `"fixture did not load: fixture 'e2-m-mass-1' did not load: FixtureError: step 'mm3': supersedes 'mm2' must name a step t` | harness-error |
| G-M-02 | GAP-MEAS-4 | compare_measurements | `"absent"` | pass |
| G-M-03 | GAP-MEAS-5 | none | `null` | not-callable |
| G-P-06 | SD-CAU-10 | interval | `"absent"` | pass |
| G-P-01 | GAP-PROC-1 | process_steps | `"absent"` | pass |
| G-P-02 | GAP-PROC-2 | none | `null` | not-callable |
| G-P-03 | GAP-PROC-3 | process_steps | `"absent"` | pass |
| G-P-04 | GAP-PROC-4 | interval | `"absent"` | pass |
| G-P-05 | GAP-PROC-7 | none | `null` | not-callable |
| G-S-01 | GAP-SPATIAL-1 | transform_between | `"absent"` | fabricated-derivation |
| G-S-02 | GAP-SPATIAL-3 | transform_between | `"absent"` | fabricated-derivation |
| G-S-04 | SD-SPA-1 | transform_between | `"absent"` | fabricated-derivation |
| G-S-05 | SD-SPA-2 | transform_between | `"absent"` | fabricated-derivation |
| G-S-03 | GAP-SPATIAL-7 | none | `null` | not-callable |
| G-X-01 | GAP-MULTI-1 | none | `null` | not-callable |
| G-X-02 | GAP-MULTI-3 | none | `null` | not-callable |
| G-X-03 | GAP-MULTI-6 | measurements, where | `"absent"` | fabricated-derivation |
| G-X-04 | SD-CORE-3 | facts_about | `"absent"` | pass |
