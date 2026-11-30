# Assignment B: allocation

| Question | Boundary (assignment row) | Group | Family | Fixture | Reader(s) |
|---|---|---|---|---|---|
| SU-C-01 | B1 `causes_of`: accepted causal claim between two occurrences, each described by an accepted account (accounts do not establish existence: occurrences `not established`, `applies` true) | competency | C | e2s-pumphall-causes | causes_of |
| SU-C-02 | B2 `causes_of`: claim by one attester (accepted) and an accepted denial by another: `disputed` | competency | C | e2s-pumphall-causes | causes_of |
| SU-C-03 | B3 `causes_of`: claim stated about event descriptions, asked about the occurrence they describe (lifted) | competency | C | e2s-substation-lifting | causes_of |
| SU-C-04 | B4 claim about a description with no describes link, asked about an occurrence: not lifted | B-DI-28 | C | e2s-pumphall-causes | causes_of |
| SU-C-05 | B5 claim whose describes link is disputed by an accepted denial: does not lift (empty answer) | B-DI-28 | C | e2s-substation-lifting | causes_of |
| SU-C-06 | B6 evidence of a lifted claim: exactly the accepted describes links of its two descriptions | B-DI-28 | C | e2s-substation-lifting | causes_of |
| SU-P-01 | B7 `before`, two usable accounts disagree; the certainty-giving account's step id sorts first: null | B-DI-36 | P | e2s-cip-line | before |
| SU-P-02 | B8 mirror of B7 (certainty-giving account's id sorts last): null | B-DI-36 | P | e2s-cip-line | before |
| SU-P-03 | B9 `before` between two instantaneous events whose windows touch: null both ways | B-DI-36 | P | e2s-cip-line | before |
| SU-C-07 | B10 `explain`: initiating claim unreviewed although the event's account is the system's own: `initiated_by` empty | B-DI-35 | C | e2s-tank-farm | explain |
| SU-C-08 | B11 `explain`: accepted initiating claim whose event has no accepted account: kept (only event, claim, claim_status expected) | B-DI-35 | C | e2s-tank-farm | explain |
| SU-C-09 | B12 `effects_of`: outcome UNKNOWN -> held with an accepted effect claim: `accepted_change` false | B-DI-35 | C | e2s-tank-farm | effects_of |
| SU-C-10 | B13 `changes`: one accepted (world-state) transition and one UNKNOWN (judgement) transition | competency | C | e2s-tank-farm | changes |
| SG-X-01 | G1 membership answered from a claim under a directly linked alias in a conflicted component (safe: NOT_YET_KNOWN) | B-ID5-desirability (probe) | X | e2s-identity-yard | holds |
| SG-X-02 | G2 occurrence existence answered from an alias's existence in a conflicted component (safe: `answer.status` NOT_YET_KNOWN) | B-ID5-desirability (probe) | X | e2s-identity-yard | occurrence_status |
| SU-X-03 | G3 (converted to scored, class H): two names of a conflicted component as different players of a single-valued role: DISPUTED, values bay-n1 and bay-n3, never one value | identity (ID-5, scored) | X | e2s-identity-yard | value_at |

No question has a numeric expected value with a tolerance, so there are no calculation sheets.
