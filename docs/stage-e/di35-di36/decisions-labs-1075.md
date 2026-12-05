# Decisions recorded at LABS-1.075 (items 1–23)

The owner approved LABS-1.074 ([stage-e2-labs-1074-review.md](../stage-e2-labs-1074-review.md) §11) at LABS-1.075.
This file records the integration and the decisions as given. No earlier record or result is changed.

## Integration (items 1–6)

| Item | Record |
|---|---|
| DI-28 branch | `feature/di28-causal-applicability` at `1665a39`; tested production revision `3826195`. The commits after `3826195` change only `docs/` (`git diff --name-only 3826195 1665a39 -- . ':(exclude)docs'` is empty) |
| main before | `a74f71f` (the DI-33 merge) |
| freezes | all five verified at their own revisions before the merge, rc 0: `FREEZE.json` at `1da2020` (with the current verifier, which did not exist at that revision), `FREEZE-clarified.json` at `510ea1b`, and `FREEZE-final.json`, `benchmark/e2s/FREEZE.json` and `FREEZE-r1.json` at `1665a39`. Neither superseded freeze file has changed since the commit that added it |
| merge | **`4c4143f`** (`--no-ff`, the DI-28 history kept), pushed and confirmed with `git ls-remote`. Its tree is identical to `1665a39` |
| executable baseline | **`4c4143f`**: its production code equals `3826195`'s. `feature/di35-di36-causal-temporal-reasoning` starts there |

## Decisions (items 7–23)

| Item | Id | Decision | Consequence |
|---|---|---|---|
| 7–9 | **D-OS-3 approved** | describes links are judged at the reader's applicable valid time; knowledge time, perspective, world and supersession still apply | DI-28 as implemented. Link applicability stays **distinct from the timeless judgement of causal claims** (35-A changes claims only) |
| 10–11 | **`links_considered` omitted** | accepted; `describes_link` is the on-demand diagnostic | aggregate link provenance is revisited with DI-29 |
| 12 | **EF-3 confirmed** | an evaluator limitation: e2-r1 does not extract the describes-link attestations cited in `lifted_via` | the frozen evaluator, questions, gold and historical results are kept as they are |
| 13 | **DI-39 registered** | non-causal listings that admit a disputed describes link are a separate semantic issue | registered in [deferred-issues.md](../../core-0.4/deferred-issues.md) with its reader and profile inventory; not corrected here |
| 14 | **`lifted_via` contract change** | recorded as an intentional output contract change | [compatibility-notes.md](../../readers/compatibility-notes.md), CC-1 |
| 15–16 | **OD-2 approved** | D-33-D applies uniformly to every explicitly empty interval, historical records included | no retained record is migrated or reinterpreted (36-C) |
| 17–18 | **OD-3, option B** | `record_event` without an end writes an instant for new writes; `move` follows | explicit equal endpoints stay empty intervals; existing records unchanged (36-C) |
| 19–20 | **OD-4 approved** | the bounded `alternatives` field of `explain` lands with 35-C | attributable separately from the rest of DI-29 |
| 21–23 | **OD-5 approved, conditionally** | every admissible account is reported through an additive `accounts` field where the return contract allows it without changing an existing field's type; otherwise that part stops and a separate reader is proposed | the representative account may stay for compatibility but has **no privileged role** in temporal certainty (36-B) |
