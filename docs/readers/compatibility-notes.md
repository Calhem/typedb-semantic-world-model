# Output and writer contract changes (compatibility notes)

Intentional changes to what a reader returns or what a writer stores, for anyone who reads the library's answers or
data from an earlier revision. Additive fields are listed too, because a strict consumer may notice them. Each entry
names the decision that approved it.

| Id | Since | Reader or writer | Change | Kind | Approved |
|---|---|---|---|---|---|
| **CC-1** | DI-28 (merged `4c4143f`) | `causes_of` | `lifted_via` was `{description, occurrence}` (effect side only) or null. It is now a **list** of link reports, effect side first, each `{side, description, occurrence, state, judgement, status, support, attestations}`, or null for a direct claim. A consumer that reads `lifted_via["description"]` must read `lifted_via[0]["description"]` | **type change** | LABS-1.074 (D-CO-2), recorded at LABS-1.075 item 14 |
| CC-2 | DI-28 | `effects_of` entries; `changes` explanations | `occurrence_status` and `applies` added | additive | SD-CAU-9 |

Later entries are added by the increment that makes the change.
