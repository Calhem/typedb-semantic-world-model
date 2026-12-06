# Output and writer contract changes (compatibility notes)

Intentional changes to what a reader returns or what a writer stores, for anyone who reads the library's answers or
data from an earlier revision. Additive fields are listed too, because a strict consumer may notice them. Each entry
names the decision that approved it.

| Id | Since | Reader or writer | Change | Kind | Approved |
|---|---|---|---|---|---|
| **CC-1** | DI-28 (merged `4c4143f`) | `causes_of` | `lifted_via` was `{description, occurrence}` (effect side only) or null. It is now a **list** of link reports, effect side first, each `{side, description, occurrence, state, judgement, status, support, attestations}`, or null for a direct claim. A consumer that reads `lifted_via["description"]` must read `lifted_via[0]["description"]` | **type change** | LABS-1.074 (D-CO-2), recorded at LABS-1.075 item 14 |
| CC-2 | DI-28 | `effects_of` entries; `changes` explanations | `occurrence_status` and `applies` added | additive | SD-CAU-9 |
| CC-3 | DI-35 35-A | causal claims in `causes_of`, `effects_of`, `explain`, `changes` | a claim's `judgement` / `claim` no longer depends on t falling inside its attestation interval ("not yet effective" and an expired claim's "denied" no longer occur for that reason) | semantic correction | SD-CAU-7 |
| CC-4 | DI-35 35-A | `changes` | t1 > t2 raises `ValueError`; t1 = t2 returns no transitions | refusal added | SD-CAU-8 |
| CC-5 | DI-35 35-B | `effects_of`; `mechanical.replacement` (its `effects[].accepted_change`) | `state.accepted_change` is computed from `changes` world-state transitions (a no-information-to-held change is no longer counted; a delayed effect is); `transitions` added. Two earlier tests that expected the old rule were updated (`test_h_b1_events`, `test_k_d1_mechanical`: fitting bearing-3, UNKNOWN to held) | semantic correction; additive | SD-CAU-1, SD-CAU-6 |
| CC-6 | DI-35 35-C | `explain` | `initiated_by` lists accepted claims only, under B-time (an event running at t, or with an uncertain or unavailable time, is now kept; an unaccepted claim is no longer listed); `timing` added to each entry | semantic correction; additive | SD-CAU-2 (c) |
| CC-7 | DI-35 35-C | `explain` | `alternatives` added: unaccepted initiates claims with their judgement and status, never explanations | additive | SD-CAU-2 (c), OD-4 |
| CC-8 | DI-35 35-B | `effects_of` | `attribution` added on each entry (unique, ambiguous or null), the field name SD-CAU-1 reserved | additive | SD-CAU-1 |
| CC-9 | DI-36 36-A | `before`; `WorldModel.certainly_before` | ordered by temporal kind (SD-CAU-5): an open account precedes nothing (it was ordered by its start); an instant precedes only what certainly starts after it (an instant at s was before an interval starting at s, and simultaneous instants were ordered) | semantic correction | SD-CAU-5 |
| CC-10 | DI-36 36-A | `worldmodel.semantics` | `certainly_before` retired (raises `NotImplementedError`); `occurrence_precedes`, `endpoint_before`, `b_time` added | API change | LABS-1.075 items 60-61 |

Later entries are added by the increment that makes the change.
