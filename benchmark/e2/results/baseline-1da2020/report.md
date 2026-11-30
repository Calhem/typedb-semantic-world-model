# Stage E2 evaluation results

Run 2026-11-29T20:02:18+00:00 on commit `1da2020`. Questions: `benchmark/e2/questions/S.jsonl, benchmark/e2/questions/F.jsonl, benchmark/e2/questions/M.jsonl, benchmark/e2/questions/C.jsonl, benchmark/e2/questions/P.jsonl, benchmark/e2/questions/X.jsonl, benchmark/e2/questions/XI.jsonl`; gold frozen at `1da2020`. Hard budget 5.0 s (selective path); reference limit 60.0 s (full-load path).

| Group | Scheduled | Completed | Correct | % of completed | % within budget (all scheduled) | Recall % | Precision % | Timeouts | Sel. p50 / p95 ms | Full p50 / p95 ms | Agree / consistent failure / disagree / unverified |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 25 | 25 | 22 | 88.0 | 88.0 | 100.0 | 86.4 | 0 | 11 / 40 | 12 / 28 | 25 / 0 / 0 / 0 |
| F | 35 | 15 | 12 | 80.0 | 34.3 | 100.0 | 90.5 | 0 | 38 / 1309 | 42 / 96 | 15 / 0 / 0 / 20 |
| M | 35 | 0 | 0 | – | 0.0 | – | – | 0 | – / – | – / – | 0 / 0 / 0 / 35 |
| C | 30 | 20 | 16 | 80.0 | 53.3 | 76.5 | 100.0 | 0 | 43 / 146 | 77 / 221 | 20 / 0 / 0 / 10 |
| P | 25 | 25 | 19 | 76.0 | 76.0 | 100.0 | 100.0 | 0 | 81 / 158 | 78 / 184 | 25 / 0 / 0 / 0 |
| X | 42 | 25 | 15 | 60.0 | 35.7 | 95.3 | 99.0 | 0 | 143 / 326 | 86 / 295 | 25 / 0 / 0 / 17 |
| X, identity subset | 12 | 7 | 7 | 100.0 | 58.3 | 100.0 | 100.0 | 0 | 143 / 326 | 60 / 102 | 7 / 0 / 0 / 5 |
| class H | 192 | 110 | 84 | 76.4 | 43.8 | 94.0 | 97.4 | 0 | 43 / 270 | 50 / 252 | 110 / 0 / 0 / 82 |
| **all scored** | 192 | 110 | 84 | 76.4 | 43.8 | 94.0 | 97.4 | 0 | 43 / 270 | 50 / 252 | 110 / 0 / 0 / 82 |

`+`: a lower bound (a stopped question counts at the budget).

## Failures by kind

| Group | timeout | harness-error | execution-error | plan-error | unexpected-refusal | incorrect | fabricated-derivation | forbidden-evidence | alternative-as-support | inadmissible-evidence | inadmissible-conflict-evidence | missing-evidence | missing-conflict-evidence | unattributed-evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 0 | 0 | 0 | 0 | 0 | 3 | 2 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| F | 0 | 20 | 0 | 0 | 0 | 3 | 3 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| M | 0 | 35 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| C | 0 | 10 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 |
| P | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| X | 0 | 17 | 0 | 0 | 0 | 10 | 0 | 1 | 0 | 1 | 0 | 4 | 0 | 0 |
| all | 0 | 82 | 0 | 0 | 0 | 26 | 5 | 1 | 0 | 6 | 1 | 11 | 0 | 0 |

## Acceptance criteria (E2-D6 as amended)

| Criterion | Value | Threshold | Verdict |
|---|---|---|---|
| correctness S (correct / scheduled, timeouts included) | 0.88 | >= 0.95 | fail |
| supporting evidence recall S | 1.0 | >= 0.90 | pass |
| conflicting evidence recall S (reported) | 1.0 | reported | n/a |
| correctness F (correct / scheduled, timeouts included) | 0.3429 | >= 0.95 | fail |
| supporting evidence recall F | 1.0 | >= 0.90 | pass |
| conflicting evidence recall F (reported) | 1.0 | reported | n/a |
| correctness M (correct / scheduled, timeouts included) | 0.0 | >= 0.95 | fail |
| correctness C (correct / scheduled, timeouts included) | 0.5333 | >= 0.95 | fail |
| supporting evidence recall C | 0.7647 | >= 0.90 | fail |
| conflicting evidence recall C (reported) | 1.0 | reported | n/a |
| correctness P (correct / scheduled, timeouts included) | 0.76 | >= 0.95 | fail |
| supporting evidence recall P | 1.0 | >= 0.90 | pass |
| conflicting evidence recall P (reported) | 1.0 | reported | n/a |
| correctness X (correct / scheduled, timeouts included) | 0.3571 | >= 0.95 | fail |
| supporting evidence recall X | 0.9529 | >= 0.90 | pass |
| conflicting evidence recall X (reported) | 1.0 | reported | n/a |
| evidence precision (supporting evidence) | 0.9738 | = 1.0 | fail |
| inadmissible conflicting evidence | 1 | = 0 | fail |
| conflicting evidence precision (reported) | 0.9848 | reported | n/a |
| unattributed evidence (blocks a verified precision pass) | 0 | = 0 | pass |
| alternatives presented as support | 0 | = 0 | pass |
| forbidden evidence cited | 1 | = 0 | fail |
| selective p95 latency (ms; lower bound if timeouts) | 269.5 | < 1000 | pass |
| questions over the 5 s hard budget | 0 | = 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | 110 / 192 (0, 0, 82) | all agree | unverified |
| fabricated derivations (scored questions and probes) | 9 | = 0 | fail |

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
| F-012 | F | H | incorrect, fabricated-derivation, inadmissible-conflict-evidence | `[{"step": "s1", "path": "judgement", "reason": "different"}]` |
| F-001 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-002 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-003 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-004 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-005 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-006 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-007 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-008 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-009 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-013 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-017 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-020 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-021 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-022 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-023 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-028 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-030 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-031 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-034 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| F-035 | F | H | harness-error | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestation takes no start or end; record a period of co-reference with a profile type instead"` |
| M-018 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-019 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-020 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-021 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-022 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-023 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-calib-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-024 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-025 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-026 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-027 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-028 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-029 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-030 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-031 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-032 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-033 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-034 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-035 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-014 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-015 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-016 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-017 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-001 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-002 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-003 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-004 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-005 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-006 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-007 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-008 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-009 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-010 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-011 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-012 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| M-013 | M | H | harness-error | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| P-024 | P | H | incorrect | `[{"step": "s1", "path": "attestation", "reason": "different"}]` |
| P-011 | P | H | incorrect | `[{"step": "s1", "path": "attestation", "reason": "different"}, {"step": "s2", "path": "attestation", "reason": "different"}]` |
| P-012 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}, {"step": "s2", "path": "before", "reason": "different"}]` |
| P-013 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| P-014 | P | H | incorrect | `[{"step": "s1", "path": "before", "reason": "different"}]` |
| P-020 | P | H | incorrect | `[{"step": "s1", "path": "attestation", "reason": "different"}]` |
| S-014 | S | H | incorrect | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| S-023 | S | H | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}]` |
| S-024 | S | H | incorrect, fabricated-derivation | `[{"step": "s1", "path": "status", "reason": "different"}, {"step": "s1", "path": "transform", "reason": "different"}]` |
| S-010 | S | H | inadmissible-evidence | `{"supporting": {"cited": ["yk"], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": [], "inadmissible": ["yk"], "precision": 0.0, "precision_verified": true}, "conflicting": {"cited": ["qk"], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": [` |
| S-011 | S | H | inadmissible-evidence | `{"supporting": {"cited": ["j13"], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": [], "inadmissible": ["j13"], "precision": 0.0, "precision_verified": true}, "conflicting": {"cited": ["j12"], "unattributed": [], "required": [], "found": [], "recall": null, "admissible"` |
| S-013 | S | H | inadmissible-evidence | `{"supporting": {"cited": ["uv"], "unattributed": [], "required": [], "found": [], "recall": null, "admissible": [], "inadmissible": ["uv"], "precision": 0.0, "precision_verified": true}, "conflicting": {"cited": ["ru", "ru-r"], "unattributed": [], "required": ["ru", "ru-r"], "found": ["ru", "ru-r"],` |
| X-023 | X | H | incorrect | `[{"step": "s3", "path": "holds", "reason": "different"}, {"step": "s3", "path": "support", "reason": "different"}]` |
| X-001 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-002 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-003 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-004 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-005 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-006 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-007 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-008 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-027 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-028 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-029 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-030 | X | H | harness-error | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event description or proposition with id ['measurement']"` |
| X-009 | X | H | incorrect | `[{"step": "s1", "path": "roles.patient.resolved.judgement", "reason": "missing: roles: no field 'patient'"}, {"step": "s1", "path": "roles.patient.resolved.players", "reason": "missing: roles: no field 'patient'"}, {"step": "s1", "path": "roles.actor.resolved.players", "reason": "missing: roles: no ` |
| X-010 | X | H | incorrect | `[{"step": "s1", "path": "roles.patient.resolved.players", "reason": "missing: roles: no field 'patient'"}]` |
| X-011 | X | H | incorrect | `[{"step": "s1", "path": "roles.patient.resolved.judgement", "reason": "missing: roles: no field 'patient'"}, {"step": "s1", "path": "roles.patient.resolved.players", "reason": "missing: roles: no field 'patient'"}]` |
| X-012 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2"], "found": ["ex-fit-1", "loc-n2"], "recall": 0.667, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2"], "inadmissible": [], "precision": 1.0, "precision_verified": true}, "conflicting":` |
| X-013 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-primed", "ex-flush-1"], "unattributed": [], "required": ["cls-primed", "eff-flush", "ex-flush-1"], "found": ["cls-primed", "ex-flush-1"], "recall": 0.667, "admissible": ["cls-primed", "eff-flush", "ex-flush-1"], "inadmissible": [], "precision": 1.0, "precision_verified` |
| X-014 | X | H | missing-evidence | `{"supporting": {"cited": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "unattributed": [], "required": ["cls-drained", "deny-ex-drain", "eff-drain", "ex-drain-1"], "found": ["cls-drained", "deny-ex-drain", "ex-drain-1"], "recall": 0.75, "admissible": ["cls-drained", "deny-ex-drain", "eff-drain", "` |
| X-015 | X | H | missing-evidence | `{"supporting": {"cited": ["ex-fit-1", "loc-n2", "st-deny-fit"], "unattributed": [], "required": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "found": ["ex-fit-1", "loc-n2", "st-deny-fit"], "recall": 0.75, "admissible": ["eff-fit-1", "ex-fit-1", "loc-n2", "st-deny-fit"], "inadmissible": [], "p` |
| X-025 | X | H | incorrect | `[{"step": "s1", "path": "roles.patient.resolved.players", "reason": "missing: roles: no field 'patient'"}, {"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| X-019 | X | H | incorrect | `[{"step": "s2", "path": "roles.official.resolved.players", "reason": "missing: roles: no field 'official'"}]` |
| X-020 | X | H | incorrect | `[{"step": "s2", "path": "roles.official.resolved.players", "reason": "missing: roles: no field 'official'"}]` |
| X-022 | X | H | incorrect | `[{"step": "s2", "path": "roles.official.resolved.players", "reason": "missing: roles: no field 'official'"}]` |
| X-024 | X | H | incorrect, forbidden-evidence, inadmissible-evidence | `[{"step": "s1", "path": "roles.official.resolved.players", "reason": "missing: roles: no field 'official'"}, {"step": "s2", "path": "refused", "reason": "missing: answer: no field 'refused'"}]` |
| X-026 | X | H | incorrect | `[{"step": "s1", "path": "roles.official.resolved.players", "reason": "missing: roles: no field 'official'"}]` |
| X-101 | X | H | harness-error | `"fixture did not load: fixture 'e2-xi-chain-1' did not load: ValueError: attestation 's12' or holder 'fleet-desk' not found"` |
| X-102 | X | H | harness-error | `"fixture did not load: fixture 'e2-xi-chain-1' did not load: ValueError: attestation 's12' or holder 'fleet-desk' not found"` |
| X-103 | X | H | harness-error | `"fixture did not load: fixture 'e2-xi-chain-1' did not load: ValueError: attestation 's12' or holder 'fleet-desk' not found"` |
| X-104 | X | H | harness-error | `"fixture did not load: fixture 'e2-xi-chain-1' did not load: ValueError: attestation 's12' or holder 'fleet-desk' not found"` |
| X-113 | X | H | harness-error | `"fixture did not load: fixture 'e2-xi-chain-1' did not load: ValueError: attestation 's12' or holder 'fleet-desk' not found"` |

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
| F-001 | unverified | the fixture did not load |
| F-002 | unverified | the fixture did not load |
| F-003 | unverified | the fixture did not load |
| F-004 | unverified | the fixture did not load |
| F-005 | unverified | the fixture did not load |
| F-006 | unverified | the fixture did not load |
| F-007 | unverified | the fixture did not load |
| F-008 | unverified | the fixture did not load |
| F-009 | unverified | the fixture did not load |
| F-013 | unverified | the fixture did not load |
| F-017 | unverified | the fixture did not load |
| F-020 | unverified | the fixture did not load |
| F-021 | unverified | the fixture did not load |
| F-022 | unverified | the fixture did not load |
| F-023 | unverified | the fixture did not load |
| F-028 | unverified | the fixture did not load |
| F-030 | unverified | the fixture did not load |
| F-031 | unverified | the fixture did not load |
| F-034 | unverified | the fixture did not load |
| F-035 | unverified | the fixture did not load |
| M-018 | unverified | the fixture did not load |
| M-019 | unverified | the fixture did not load |
| M-020 | unverified | the fixture did not load |
| M-021 | unverified | the fixture did not load |
| M-022 | unverified | the fixture did not load |
| M-023 | unverified | the fixture did not load |
| M-024 | unverified | the fixture did not load |
| M-025 | unverified | the fixture did not load |
| M-026 | unverified | the fixture did not load |
| M-027 | unverified | the fixture did not load |
| M-028 | unverified | the fixture did not load |
| M-029 | unverified | the fixture did not load |
| M-030 | unverified | the fixture did not load |
| M-031 | unverified | the fixture did not load |
| M-032 | unverified | the fixture did not load |
| M-033 | unverified | the fixture did not load |
| M-034 | unverified | the fixture did not load |
| M-035 | unverified | the fixture did not load |
| M-014 | unverified | the fixture did not load |
| M-015 | unverified | the fixture did not load |
| M-016 | unverified | the fixture did not load |
| M-017 | unverified | the fixture did not load |
| M-001 | unverified | the fixture did not load |
| M-002 | unverified | the fixture did not load |
| M-003 | unverified | the fixture did not load |
| M-004 | unverified | the fixture did not load |
| M-005 | unverified | the fixture did not load |
| M-006 | unverified | the fixture did not load |
| M-007 | unverified | the fixture did not load |
| M-008 | unverified | the fixture did not load |
| M-009 | unverified | the fixture did not load |
| M-010 | unverified | the fixture did not load |
| M-011 | unverified | the fixture did not load |
| M-012 | unverified | the fixture did not load |
| M-013 | unverified | the fixture did not load |
| X-001 | unverified | the fixture did not load |
| X-002 | unverified | the fixture did not load |
| X-003 | unverified | the fixture did not load |
| X-004 | unverified | the fixture did not load |
| X-005 | unverified | the fixture did not load |
| X-006 | unverified | the fixture did not load |
| X-007 | unverified | the fixture did not load |
| X-008 | unverified | the fixture did not load |
| X-027 | unverified | the fixture did not load |
| X-028 | unverified | the fixture did not load |
| X-029 | unverified | the fixture did not load |
| X-030 | unverified | the fixture did not load |
| X-101 | unverified | the fixture did not load |
| X-102 | unverified | the fixture did not load |
| X-103 | unverified | the fixture did not load |
| X-104 | unverified | the fixture did not load |
| X-113 | unverified | the fixture did not load |

## Gap probes (class G; never part of the scores above)

37 probes: 13 pass, 15 fail, 9 not callable (no reader to call).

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
| G-F-02 | GAP-FRAME-3 | none | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestat` | harness-error |
| G-F-03 | GAP-FRAME-4 | none | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestat` | harness-error |
| G-F-05 | GAP-SPATIAL-8 | none | `null` | not-callable |
| G-F-06 | GAP-SPATIAL-9 | none | `"fixture did not load: fixture 'e2-f-workshop' did not load: ValueError: identity is timeless (ID-3): a same-as attestat` | harness-error |
| G-M-05 | GAP-MEAS-11 | none | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event` | harness-error |
| G-M-06 | GAP-MEAS-12 | none | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event` | harness-error |
| G-M-07 | GAP-MEAS-13 | none | `"fixture did not load: fixture 'e2-m-length-1' did not load: ValueError: no particular, concept, reference system, event` | harness-error |
| G-M-01 | GAP-MEAS-1 | none | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event d` | harness-error |
| G-M-04 | GAP-MEAS-7 | none | `"fixture did not load: fixture 'e2-m-mass-1' did not load: ValueError: no particular, concept, reference system, event d` | harness-error |
| G-M-02 | GAP-MEAS-4 | none | `"fixture did not load: fixture 'e2-m-thermal-1' did not load: ValueError: no particular, concept, reference system, even` | harness-error |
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
| G-X-03 | GAP-MULTI-6 | none | `"fixture did not load: fixture 'e2-x-lab-1' did not load: ValueError: no particular, concept, reference system, event de` | harness-error |
| G-X-04 | SD-CORE-3 | facts_about | `"absent"` | pass |
