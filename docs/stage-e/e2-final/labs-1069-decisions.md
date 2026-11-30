# Decisions recorded at LABS-1.069 (evaluation integration)

LABS-1.068 was approved. Evaluation preparation is closed. Recorded before the evaluation branch was merged into
`main`:

| Item | Decision |
|---|---|
| L3 | **Approved, subject to component-specific evidence relevance.** A position-less `where` candidate's position statement is not cited where it is not relevant to that component's answer; evidence relevance is judged per component (contracts §0.4 "Components"). The frozen contract text (`benchmark/e2/spec/reader-contracts.md`, final freeze `f183dde`) is not edited: it would invalidate the freeze; this record carries the qualification. |
| H-F | **Deferred to DI-29.** The `poses` role extraction is corrected with DI-29's `poses` provenance work (D-PO-2), measured separately from production improvements. |
| DI-28 / DI-29 | **DI-28 owns the provenance of the describes links used in causal lifting.** DI-29 keeps the remaining provenance items. |
| DI-33 | **The investigation may proceed in parallel with the first three production increments.** The explicit `instant` end basis is approved in principle; its implementation and migration are not yet authorised. |

From this point, the final (`f183dde`, 156/192) and supplemental (`f9aee19`, 17/29) freezes are the fixed
pre-correction evaluation references. Further evaluation defects are registered and assessed for materiality; any
authorised evaluator change is measured separately from production improvements.
