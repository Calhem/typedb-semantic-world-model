# Decisions recorded at LABS-1.076 (items 1–14)

The owner approved LABS-1.075 ([stage-e2-labs-1075-review.md](../stage-e2-labs-1075-review.md) §11) at LABS-1.076.
This file records the integration and the decisions as given. No earlier record or result is changed.

## Integration (items 1–6)

| Item | Record |
|---|---|
| DI-35/DI-36 branch | `feature/di35-di36-causal-temporal-reasoning` at `a249f00`; tested production revision `dbd126e`. The commits after `dbd126e` change only `docs/` (`git diff --name-only dbd126e a249f00 -- . ':(exclude)docs'` is empty) |
| main before | `4c4143f` (the DI-28 merge) |
| freezes | all five verified at their own revisions before the merge, rc 0: `FREEZE.json` at `1da2020` (with the current verifier, which did not exist at that revision) and `FREEZE-clarified.json` at `510ea1b`, each from a `git archive` of its revision; `FREEZE-final.json`, `benchmark/e2s/FREEZE.json` and `FREEZE-r1.json` at `a249f00`. Neither superseded freeze file has changed since the commit that added it |
| merge | **`88f7451`** (`--no-ff`, the DI-35/DI-36 history kept), pushed and confirmed with `git ls-remote`. Its tree is identical to `a249f00` |
| executable baseline | **`88f7451`**: its production code equals `dbd126e`'s, so DI-36's results at `dbd126e` ([di36-boundary-dbd126e](../di35-di36/regression/di36-boundary-dbd126e/)) are the baseline for every comparison here: E2 185/192, e2s 24/29, E1 267/272 and 272/272, path agreement 191/192 |
| history | every earlier result, invalidated run (with its `INVALID.txt`) and regression record is kept where it is |

## Decisions (items 7–14)

| Item | Decision | Consequence |
|---|---|---|
| 7 | **EF-4 accepted as an evaluator limitation** | the approved refusal of an inverted `changes` window (C-029) is kept; e2-r1 scores it as an execution error |
| 8 | **The official r1 path agreement stays 191/192** | reported as one consistent refusal on both paths, not a semantic disagreement between the paths |
| 9 | **e2-r2 approved in principle** | implemented after the production provenance corrections (DI-29), under a separate instruction; planned here only (§13) |
| 10 | **The 3,390 historical ordering losses are confirmed** as an intended consequence of D-33-D | no follow-up |
| 11 | **No retained record is migrated, reinterpreted or repaired** | retained databases stay read-only |
| 12 | **The remaining correction order is approved**: DI-31, DI-27, DI-26, DI-24, DI-34, DI-30 | [remaining-programme-plan.md](../di35-di36/remaining-programme-plan.md) |
| 13 | **DI-39 must be resolved before Stage E2 closes** | planned here; not implemented in this increment |
| 14 | **Public compatibility contracts are preserved** unless an explicitly approved correction requires otherwise | every contract change is recorded in [compatibility-notes.md](../../readers/compatibility-notes.md) |
