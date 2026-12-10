# LABS-1.077: owner decisions recorded

Recorded from the LABS-1.077 instruction (items 1-13, 16-24, 34-35, 84, 96, 102). Each row says where it is applied.

| Item | Decision | Applied |
|---|---|---|
| 1-7 | LABS-1.076 merge approved at `d59101e` | merged `--no-ff` as `7ade247` (tree identical to `d59101e`; freezes verified before merging; remote verified). The feature branch, its records, the invalid DI-24 runs and the superseded DI-31 31-A gate stay as they are |
| 8 | M-027's frozen gold is preserved unchanged under e2-r1 and e2-r2 | no change to `benchmark/e2/questions/M.jsonl` or any frozen file; e2-r2 (specification only) changes no gold |
| 9 | Both M-027 contradictions are registered for a future, separately reviewed corpus revision | [corpus-revision-register.md](corpus-revision-register.md), CR-1 and CR-2 |
| 10 | Production semantics are not changed to satisfy contradictory gold | `measurements` keeps `usable` false for a denial (ME §2) |
| 11 | Order: DI-39, then DI-29, then e2-r2 | followed |
| 12 | Reporting distinguishes semantic correctness defects, production provenance deficiencies, evaluator deficiencies and corpus defects | the LABS-1.077 review classifies every open item by these four kinds |
| 13 | E2 is not described as closed until the outstanding D6 criteria are resolved or explicitly adjudicated | the review reports the D6 criteria still outstanding |
| 16 | DI-39 39-A: context-visible links are listed with their explicit canonical judgements | `link` on profile `occurrences` entries; additive link fields on the core listings |
| 20 | A profile reader that draws a conclusion from a describes link requires its canonical ESTABLISHED judgement | an occurrence's status is given only through an established link |
| 24-27 | 39-B reuses DI-36's admissible accounts; certainty only across every admissible account; the representative stays presentation | `admissible_starts`, `agreed`, `by_start` |
| 34 | DI-39 may be integrated without a further review only if every established gate passes, nothing is unexplained and no new semantic decision is needed | see the DI-39 review record |
| 84, 96 | e2-r2 and Stage E3: specify and register only | no implementation |
