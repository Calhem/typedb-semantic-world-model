# Stage E2: LABS-1.078 review (E2 closure, schema export and E3 preparation)

**Status: stopped for owner review (item 129).** Nothing has been merged since the integration in §1. e2-r2 is on
`feature/e2-r2-evaluator`, unmerged. E2 is **not** formally closed. E3 has not started.

## Schema export: where the files are (items 35, 128)

The deliverable is in the repository on main (commit `8bc4543`), under
`docs/stage-e/labs-1078/schema-export/`:

| File | Local path |
|---|---|
| ZIP archive (everything below) | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-schema-export-labs-1078.zip` |
| Core-only TypeQL | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-core-schema.tql` |
| Full TypeQL | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql` |
| Full structured export | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-schema.json` |
| Core-only structured export | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-core-schema.json` |
| Statistics | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-schema-statistics.md` (and `.json`) |
| Functions | `<repo>/docs/stage-e/labs-1078/schema-export/uswm-schema-functions.md` |
| Index, sources, core/full distinction | `<repo>/docs/stage-e/labs-1078/schema-export/README.md` |
| Validation record | `<repo>/docs/stage-e/labs-1078/schema-export/validation/` |

`<repo>` is the local clone of this repository.

## 1. Integration and freeze reconciliation (items 1-13)

- **Freeze reconciliation:** the report that only three of five freezes verified was a verification-procedure issue,
  not a content discrepancy ([labs-1078/freeze-reconciliation.md](labs-1078/freeze-reconciliation.md)):
  - the original (LABS-1.065) and clarified (LABS-1.067) freezes are historical, and each verifies exactly at the
    commit that added it;
  - neither manifest has changed since then;
  - every file that differs today was changed only by the approved clarification commits, and today holds exactly
    what the final freeze records.

  No frozen file or manifest was changed. `scripts/e2_freeze_verify_all.sh` now verifies each freeze by its proper
  procedure.
- **Before merging:** the commits were checked as instructed: main `c772d43`, DI-29 `77e31bf` (production `7249684`),
  and the review branch `f1fd011`.
- **DI-29:** merged with `--no-ff` as `5f2fcab`. The merged `src/` is identical to the tested `7249684`.
  `feature/di29-provenance` is kept at `bb11314` as the record of the 29-D defect.
- **LABS-1.077 review:** merged as `3157457`. The issue register was reconciled with the integration commits in
  `3810813`.
- **Freezes and push:** all freezes verified on main, and main was pushed and confirmed on the remote.

## 2. Schema export (items 14-38)

- **How it was made:** exported from two live TypeDB 3.14.1 databases built by the library at `3810813`, which is the
  integrated production. Nothing was reconstructed from the source fragments.
- **The two configurations:**
  - **Core only:** every core module. 117 types, 60 roles, 2 functions; 456 TypeQL lines.
  - **Full:** the core plus the mechanical 0.3, organisation 0.3 and laboratory 0.2 profiles. 129 types, 80 roles,
    2 functions; 520 lines.
  - All supported modules coexist in one database, so no separate incompatible configuration was needed (item 25).
- **Validation:**
  - each TypeQL export was loaded into a fresh disposable database with no Python supplement, and the loaded schema
    compared equal to its source;
  - both structured exports passed the existing export validation;
  - the full TypeQL is byte-identical to the committed reference export.
- **Limitations disclosed** in the README, including DI-18. No instance data, credentials or retained databases were
  included, and no retained database was modified.

## 3. e2-r2: isolated reviews and freeze (items 39-76)

### 3.1 Specification review
An isolated reviewer, without access to any r2 score, reviewed R-1 to R-9 against the approved contracts
([e2-r2/spec-review.md](labs-1078/e2-r2/spec-review.md)). The verdict was **approve with required changes**. Two
proposals would have needed a new semantic decision, and the reviewer's remedies avoided both, so no hard stop
(item 51) was reached:
- R-7's `measurements` part contradicted the frozen [E] row; it was removed. M-027 stays incorrect (CR-2).
- G-C-09 and G-P-06 stay probes; both are put to the owner (§7).

The no-declared-slot refusal was also removed, because no approved text establishes it. Every other finding was
applied. The corrected specification is [e2-r2/specification.md](labs-1078/e2-r2/specification.md). It adds:
- P8: a rule, refusal or transition applies only where its implementing commit is an ancestor of the evaluated
  revision;
- P9: no result chooses a rule;
- the per-revision applicability table, written before any run.

The LABS-1.077 specification is kept unchanged as the record.

**Rule kinds (item 45):**
- extraction: R-1 to R-7;
- refusal: R-8, for C-029, X-024 and X-025;
- conformance: R-9, five probes.

Each rule's basis is a contract row, a decision or frozen gold, and none depends on a score (item 46). Every
registered evidence-only failure is covered (item 48): C-002, C-003, C-013, C-017 to C-020, C-022, C-026, F-010,
F-011, M-020, M-030, X-012 to X-015, SU-C-03, SU-C-06, SU-C-08 and SU-F-02.

### 3.2 Implementation review
The same isolated reviewer then reviewed the code, still without access to any score
([implementation-review.md](labs-1078/e2-r2/implementation-review.md)). The verdict was **approve with required
changes**, with 10 findings and none needing a semantic decision. The substantive ones:
- **D-3:** R-2 could drop an id cited only in `support`, a forbidden one included. R-2 now applies only when the
  sides account for exactly the cited ids, and a blocking **concealment** criterion was added.
- **D-2:** a change made by two rules together was marked unexplained. It is now attributed to the combination, but
  only if scoring with that combination reproduces it exactly.
- **D-1:** the r1 view of a converted refusal kept a later plan error.
- **D-4:** malformed nested ids raised errors where r1 does not.
- **D-5:** P8 was not applied to the extraction rules or to inverted-window.
- **D-6:** the freeze did not fix its own verifiers.
- **D-8:** the historical comparison was missing.

All 10 were fixed and the re-check approved ([implementation-recheck.md](labs-1078/e2-r2/implementation-recheck.md)).
Its two minor notes were applied before the freeze.

### 3.3 Freeze
- **Commits:** `b7c5566` holds the implementation, `32c3116` the freeze-script fix, and **`3711f8d`** the freeze
  manifest `benchmark/e2/FREEZE-r2.json`. All three were pushed and confirmed on the remote before any scored r2 run.
- **What the freeze fixes:** 20 files, the hashes of the r1 and supplemental manifests, and the three verifiers it
  runs.
- **Verification:** all six freezes (original and clarified at their own revisions; final, e2s, r1 and r2 on the
  checkout) verify, before and after every run.
- **Self-test:** 181 tests, which cover supporting, conflicting, alternative, absent and malformed evidence for every
  rule. They also check that:
  - a wrong answer never becomes correct through extraction;
  - forbidden evidence and fabricated derivations stay reported;
  - refusals are recognised only by their documented class, message and commit;
  - transitions apply only by ancestry.
- **No-rule equivalence:** with every rule off, r2 reads all 13,704 recorded step answers in the 77 result files
  exactly as recorded.

## 4. Retrospective (items 77-95)

**Programme:** r2 was run on every production revision with r1 results (34), plus the integrated main `ca50d6b`.
- **Isolation:** each run used a clean detached checkout of the revision with only the r1 and r2 evaluator files added
  as new paths; no existing file changed on any revision.
- **Inputs:** the same frozen questions, gold commits (`f183dde`, `f9aee19`), fixtures and thresholds, with fresh
  disposable databases.
- **Conditions:** runs were wrapped in `wm_exclusive` (INFRA-1) under `caffeinate -ims`.
- **Checks:** every freeze was verified before and after each run, and historical results were not touched.

**Incident:** the Mac slept from 12:22:05 to 12:55:34 UTC, despite caffeinate, during the 29-A run. That run is kept as
`retrospective/29a-c7813c4-slept` with `INVALID.txt`, and was repeated (13:12-13:14); no other run's window overlaps
the sleep.

**Records:** [labs-1078/e2-r2/retrospective/](labs-1078/e2-r2/retrospective/) holds, for each run:
- the results and report for each corpus;
- the checkout and run window.

It also holds the status as run and `compare-with-r1.json`, the output of `scripts/e2r2_compare.py`.

### 4.1 Integrity of the comparison
- **The r1 results were reproduced.** On every revision and both corpora, the r1 reading of the r2 run's answers
  equals the historical r1 result for every question present in both. That covers the verdict, failures, agreement,
  the cited supporting and conflicting ids, and the conformance or probe result. Questions present on one side only
  are each explained by a transition.
- **Nothing unexplained:** 0 unattributed differences on all 70 corpus runs. Every changed verdict, evidence
  classification, refusal outcome and conformance transition is attributed to one rule (item 82).
- **Nothing concealed:** 0 concealed outcomes on all 70 runs. No wrong answer was made correct by extraction, no
  forbidden id or alternative-as-support was hidden, and no forbidden-evidence or fabricated-derivation failure was
  removed.
- **No transitions applied retrospectively:** on DI-25 (`fcb83ad`, before DI-32), r2 keeps G-S-04 and G-S-05 as
  probes. r1 had applied K-S-04 and K-S-05 to every revision (item 68). Their probe results there (G-S-04 pass,
  G-S-05 fabricated-derivation) are reported, not dropped.

### 4.2 Side by side
"r1 (recorded)" is the historical r1 result; "r1 (same answers)" is r1's reading of this run's answers; "r2" is the r2
result. Rules column: the extraction rules applied by ancestry, with 8 meaning R-8 refusals.

| Version | Commit | Rules applied | E2 r1 (recorded) | E2 r1 (same answers) | E2 r2 | E2 changed | e2s r1 (recorded) | e2s r1 (same answers) | e2s r2 | e2s changed | Unattributed | Concealed | r1 reproduced |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| di25 | fcb83ad | 6 | 165 | 165 | 165/192 | 0 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| di32 | 831df8f | 6 | 168 | 168 | 168/192 | 0 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| r1gate | a816f7d | 6 | 168 | 168 | 168/192 | 0 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| di28 | 3826195 | 1,6 | 178 | 178 | 178/192 | 3 | 19 | 19 | 19/29 | 3 | 0 | 0 | yes/yes |
| di33a | a32e586 | 6 | 174 | 174 | 174/192 | 1 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| di33b | 72b865f | 6 | 175 | 175 | 175/192 | 1 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| di33c | 74e9483 | 6 | 175 | 175 | 175/192 | 1 | 17 | 17 | 17/29 | 1 | 0 | 0 | yes/yes |
| 35a | e435d5b | 1,6,8 | 179 | 179 | 180/192 | 4 | 19 | 19 | 19/29 | 3 | 0 | 0 | yes/yes |
| 35b | bb460a0 | 1,6,8 | 181 | 181 | 182/192 | 4 | 20 | 20 | 20/29 | 3 | 0 | 0 | yes/yes |
| 35c1 | 3aa75d5 | 1,6,8 | 182 | 182 | 183/192 | 4 | 22 | 22 | 22/29 | 3 | 0 | 0 | yes/yes |
| 35c2 | 6e0986e | 1,6,8 | 182 | 182 | 183/192 | 4 | 22 | 22 | 22/29 | 3 | 0 | 0 | yes/yes |
| 35b2 | 442738d | 1,6,8 | 182 | 182 | 183/192 | 4 | 22 | 22 | 22/29 | 3 | 0 | 0 | yes/yes |
| 36a | e9881a5 | 1,6,8 | 185 | 185 | 186/192 | 4 | 23 | 23 | 23/29 | 3 | 0 | 0 | yes/yes |
| 36b | 2681a8f | 1,6,8 | 185 | 185 | 186/192 | 4 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 36c | dbd126e | 1,6,8 | 185 | 185 | 186/192 | 4 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 24 | 69eabbb | 1,6,7,8 | 187 | 187 | 190/192 | 7 | 25 | 25 | 25/29 | 3 | 0 | 0 | yes/yes |
| 26 | ce6d7b5 | 1,6,8 | 187 | 187 | 190/192 | 6 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 27ac | d1ea711 | 1,6,8 | 186 | 186 | 189/192 | 6 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 27b | de38352 | 1,6,8 | 186 | 186 | 189/192 | 6 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 30a | b8bb5ed | 1,6,7,8 | 188 | 188 | 191/192 | 7 | 29 | 29 | 29/29 | 3 | 0 | 0 | yes/yes |
| 30b | 4003d0b | 1,6,7,8 | 188 | 188 | 191/192 | 7 | 28 | 28 | 28/29 | 3 | 0 | 0 | yes/yes |
| 31a-sup | 6af726c | 1,6,8 | 186 | 186 | 187/192 | 4 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 31a | 8465082 | 1,6,8 | 186 | 186 | 187/192 | 4 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 31b | c252a40 | 1,6,8 | 186 | 186 | 188/192 | 5 | 24 | 24 | 24/29 | 3 | 0 | 0 | yes/yes |
| 34 | 1ec13ce | 1,6,7,8 | 188 | 188 | 191/192 | 7 | 27 | 27 | 27/29 | 3 | 0 | 0 | yes/yes |
| 39a | c28c1dc | 1,6,7,8 | 188 | 188 | 191/192 | 7 | 29 | 29 | 29/29 | 3 | 0 | 0 | yes/yes |
| 39b | f42c87d | 1,6,7,8 | 188 | 188 | 191/192 | 7 | 29 | 29 | 29/29 | 3 | 0 | 0 | yes/yes |
| 29a | c7813c4 | 1,5,6,7,8 | 188 | 188 | 191/192 | 17 | 29 | 29 | 29/29 | 5 | 0 | 0 | yes/yes |
| 29b | 2a4475c | 1,3,5,6,7,8 | 188 | 188 | 191/192 | 20 | 29 | 29 | 29/29 | 5 | 0 | 0 | yes/yes |
| 29c | 265c882 | 1,3,4,5,6,7,8 | 188 | 188 | 191/192 | 22 | 29 | 29 | 29/29 | 5 | 0 | 0 | yes/yes |
| 29d | dfdbd81 | 1,2,3,4,5,6,7,8 | 188 | 188 | 191/192 | 24 | 29 | 29 | 29/29 | 6 | 0 | 0 | yes/yes |
| 29e | 59c36c4 | 1,2,3,4,5,6,7,8 | 188 | 188 | 191/192 | 24 | 29 | 29 | 29/29 | 6 | 0 | 0 | yes/yes |
| 29f | 20c583f | 1,2,3,4,5,6,7,8 | 188 | 188 | 191/192 | 24 | 29 | 29 | 29/29 | 6 | 0 | 0 | yes/yes |
| 29g | 7249684 | 1,2,3,4,5,6,7,8 | 188 | 188 | 191/192 | 24 | 29 | 29 | 29/29 | 6 | 0 | 0 | yes/yes |
| main | ca50d6b | 1,2,3,4,5,6,7,8 | - | 188 | 191/192 | 24 | - | 29 | 29/29 | 6 | 0 | 0 | n/a/n/a |

| Version | E2 r1 → r2: inadmissible conflicting | supporting precision | conflicting precision | forbidden | alternatives as support | fabricated | path agreement r1 → r2 | p95 ms (r2 run) | e2s path agreement r1 → r2 | e2s p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| di25 | 4 → 4 | 0.9828 → 0.9828 | 0.956 → 0.956 | 7 → 7 | 0 → 0 | 1 → 2 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 367.5 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 123.5 |
| di32 | 4 → 4 | 0.9828 → 0.9828 | 0.956 → 0.956 | 7 → 7 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 378.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 150.6 |
| r1gate | 4 → 4 | 0.9828 → 0.9828 | 0.956 → 0.956 | 7 → 7 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 378.7 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 104.1 |
| di28 | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 342.7 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 135.3 |
| di33a | 6 → 6 | 0.9831 → 0.9832 | 0.9381 → 0.9381 | 7 → 7 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 323.2 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 102.4 |
| di33b | 4 → 4 | 0.9832 → 0.9833 | 0.9579 → 0.9579 | 7 → 7 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 330.1 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 84.7 |
| di33c | 4 → 4 | 0.9832 → 0.9833 | 0.9579 → 0.9579 | 7 → 7 | 0 → 0 | 0 → 0 | 192 / 192 (0, 0, 0) → 192 / 192 (0, 0, 0) | 317.7 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 119.3 |
| 35a | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 329.6 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 109.0 |
| 35b | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 309.0 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 152.4 |
| 35c1 | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 326.9 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 134.5 |
| 35c2 | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 388.6 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 130.4 |
| 35b2 | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 330.6 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 131.2 |
| 36a | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 341.5 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 128.7 |
| 36b | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 323.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 119.8 |
| 36c | 4 → 4 | 0.9976 → 0.9976 | 0.9579 → 0.9579 | 1 → 1 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 316.1 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 109.0 |
| 24 | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 347.1 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 235.9 |
| 26 | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 428.2 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 137.2 |
| 27ac | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 412.2 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 130.3 |
| 27b | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 335.6 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 107.1 |
| 30a | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 318.1 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 129.1 |
| 30b | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 351.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 156.2 |
| 31a-sup | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 330.9 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 110.9 |
| 31a | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 191 / 192 (0, 1, 0) → 192 / 192 (0, 0, 0) | 326.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 124.0 |
| 31b | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9579 | 0 → 0 | 0 → 0 | 0 → 0 | 190 / 192 (0, 2, 0) → 192 / 192 (0, 0, 0) | 375.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 142.0 |
| 34 | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 364.4 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 156.0 |
| 39a | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 460.8 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 263.2 |
| 39b | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 429.5 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 195.1 |
| 29a | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 414.6 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 151.3 |
| 29b | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 462.3 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 140.0 |
| 29c | 4 → 4 | 1.0 → 1.0 | 0.9579 → 0.9583 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 496.0 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 146.1 |
| 29d | 4 → 0 | 1.0 → 1.0 | 0.9579 → 1.0 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 465.7 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 141.4 |
| 29e | 4 → 0 | 1.0 → 1.0 | 0.9579 → 1.0 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 436.4 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 170.5 |
| 29f | 4 → 0 | 1.0 → 1.0 | 0.9579 → 1.0 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 446.4 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 137.0 |
| 29g | 4 → 0 | 1.0 → 1.0 | 0.9579 → 1.0 | 0 → 0 | 0 → 0 | 0 → 0 | 189 / 192 (0, 3, 0) → 192 / 192 (0, 0, 0) | 437.0 | 29 / 29 (0, 0, 0) → 29 / 29 (0, 0, 0) | 143.4 |
| main | - → 0 | - → 1.0 | - → 1.0 | - → 0 | - → 0 | - → 0 | - → 192 / 192 (0, 0, 0) | 437.3 | - → 29 / 29 (0, 0, 0) | 138.4 |

| Version | Changed questions by rule |
|---|---|
| di25 | e2s R-6: 1 |
| di32 | e2s R-6: 1 |
| r1gate | e2s R-6: 1 |
| di28 | e2 R-1: 2, e2 R-6: 1, e2s R-1: 2, e2s R-6: 1 |
| di33a | e2 R-6: 1, e2s R-6: 1 |
| di33b | e2 R-6: 1, e2s R-6: 1 |
| di33c | e2 R-6: 1, e2s R-6: 1 |
| 35a | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 35b | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 35c1 | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 35c2 | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 35b2 | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 36a | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 36b | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 36c | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 24 | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 26 | e2 R-1: 2, e2 R-6: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 27ac | e2 R-1: 2, e2 R-6: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 27b | e2 R-1: 2, e2 R-6: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 30a | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 30b | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 31a-sup | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 31a | e2 R-1: 2, e2 R-6: 1, e2 R-8: 1, e2s R-1: 2, e2s R-6: 1 |
| 31b | e2 R-1: 2, e2 R-6: 1, e2 R-8: 2, e2s R-1: 2, e2s R-6: 1 |
| 34 | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 39a | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 39b | e2 R-1: 2, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-6: 1 |
| 29a | e2 R-1: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-5: 2, e2s R-6: 1 |
| 29b | e2 R-1: 2, e2 R-3: 3, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-5: 2, e2s R-6: 1 |
| 29c | e2 R-1: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-5: 2, e2s R-6: 1 |
| 29d | e2 R-1: 2, e2 R-2: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-2: 1, e2s R-5: 2, e2s R-6: 1 |
| 29e | e2 R-1: 2, e2 R-2: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-2: 1, e2s R-5: 2, e2s R-6: 1 |
| 29f | e2 R-1: 2, e2 R-2: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-2: 1, e2s R-5: 2, e2s R-6: 1 |
| 29g | e2 R-1: 2, e2 R-2: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-2: 1, e2s R-5: 2, e2s R-6: 1 |
| main | e2 R-1: 2, e2 R-2: 2, e2 R-3: 3, e2 R-4: 2, e2 R-5: 10, e2 R-6: 1, e2 R-7: 1, e2 R-8: 3, e2s R-1: 2, e2s R-2: 1, e2s R-5: 2, e2s R-6: 1 |

### 4.3 What r2 changes on the integrated main
**E2:** 24 questions change.
- 20 evidence-only failures are cleared:
  - R-1: C-002, C-003
  - R-3: C-022, C-026
  - R-4: C-013
  - R-5: C-017, C-018, C-019, C-020, X-012, X-013, X-014, X-015
  - R-2: F-010, F-011 (inadmissible conflicting evidence)
  - R-6: M-020
  - R-7: M-030 (missing conflicting evidence)
- 3 documented refusals are recognised (R-8): C-029, X-024 and X-025 go from an execution error that both paths
  share to correct, with agreement.
- Conformance checks gain evidence roles, with no verdict change: K-C-05, K-C-06, K-C-07, K-C-08.

**e2s:** 6 questions change.
- Failures cleared: SU-C-03 and SU-C-06 (R-1), SU-C-08 (R-5), and SU-F-02 (R-2: missing and inadmissible conflicting
  evidence).
- Extra supporting ids, no verdict change: SU-C-07 (R-5) and SU-M-06 (R-6).

**Path agreement (items 84-85):** the r1 189/192 was 0 disagreements and 3 consistent failures. Those three are the
same documented refusal raised by both paths, so they are identical valid refusals, not query-path disagreements.
Under r2 the result is 192/192 agree (0, 0, 0); e2s is 29/29 under both. Execution success is reported separately:
no timeouts, and no question over the 5 s budget.

### 4.4 E1 and the test suite (items 89-91)
On the freeze commit `3711f8d`, whose `src/` is identical to `7249684`, run under `wm_exclusive` and caffeinate:

| Check | Result | Window (UTC) |
|---|---|---|
| Worktree clean; `src/` vs `7249684` | clean; identical | 13:14 |
| All evaluation freezes, before | all verify (0 not ok) | 13:14 |
| E1 original | 267/272 correct (same as at `7249684`) | 13:15 |
| E1 revised | 272/272 correct | 13:16 |
| Suite, selective on, profiles off | 1,983 passed (1 warning) | 13:17–13:33 |
| Suite, selective on, profiles on | 1,983 passed | 13:33–13:51 |
| Suite, selective off, profiles off | 1,983 passed | 13:51–14:07 |
| Suite, selective off, profiles on | 1,983 passed | 14:07–14:28 |
| All evaluation freezes, after | all verify (0 not ok) | 14:28 |

The Mac did not sleep during this window (power log checked). The suite has 181 more tests than at `7249684` (1,802):
the e2-r2 self-tests.

Record: [labs-1078/e2-r2/retrospective/final-checks/](labs-1078/e2-r2/retrospective/final-checks/).

## 5. E2 closure matrix (items 96-104)

The D6 criteria use the frozen thresholds, unchanged. The values are those **demonstrated** by e2-r2 on the
integrated main (`ca50d6b`, production identical to `7249684`); the r1 values on the same answers are shown for
comparison.

**E2 (192 scored questions)**

| D6 criterion | Threshold | r1 at `7249684` (recorded) | r1 verdict | r2 on integrated main `ca50d6b` | r2 verdict |
|---|---|---|---|---|---|
| correctness S (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall S | >= 0.90 | 1.0 | pass | 1.0 | pass |
| conflicting evidence recall S (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness F (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall F | >= 0.90 | 1.0 | pass | 1.0 | pass |
| conflicting evidence recall F (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness M (correct / scheduled, timeouts included) | >= 0.95 | 0.9714 | pass | 0.9714 | pass |
| supporting evidence recall M | >= 0.90 | 0.9744 | pass | 1.0 | pass |
| conflicting evidence recall M (reported) | reported | 0.8462 | n/a | 0.9231 | n/a |
| correctness C (correct / scheduled, timeouts included) | >= 0.95 | 0.9667 | pass | 1.0 | pass |
| supporting evidence recall C | >= 0.90 | 0.7719 | fail | 1.0 | pass |
| conflicting evidence recall C (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness P (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall P | >= 0.90 | 1.0 | pass | 1.0 | pass |
| conflicting evidence recall P (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness X (correct / scheduled, timeouts included) | >= 0.95 | 0.9524 | pass | 1.0 | pass |
| supporting evidence recall X | >= 0.90 | 0.9699 | pass | 1.0 | pass |
| conflicting evidence recall X (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| evidence precision (supporting evidence) | = 1.0 | 1.0 | pass | 1.0 | pass |
| inadmissible conflicting evidence | = 0 | 4 | fail | 0 | pass |
| conflicting evidence precision (reported) | reported | 0.9579 | n/a | 1.0 | n/a |
| unattributed evidence (blocks a verified precision pass) | = 0 | 0 | pass | 0 | pass |
| alternatives presented as support | = 0 | 0 | pass | 0 | pass |
| forbidden evidence cited | = 0 | 0 | pass | 0 | pass |
| selective p95 latency (ms; lower bound if timeouts) | < 1000 | 473.8 | pass | 437.3 | pass |
| questions over the 5 s hard budget | = 0 | 0 | pass | 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | all agree | 189 / 192 (0, 3, 0) | fail | 192 / 192 (0, 0, 0) | pass |
| fabricated derivations (scored questions and probes) | = 0 | 0 | pass | 0 | pass |
| fabricated derivations, conformance checks included (r1) | = 0 | 0 | pass | 0 | pass |
| every r1/r2 difference attributed to a rule (r2) | = 0 (r2 integrity) | - | - | 0 | pass |
| nothing r1 reports is hidden by r2 (wrong made correct, forbidden or alternative-as-support removed, forbidden or fabricated failure removed) | = 0 (r2 integrity) | - | - | 0 | pass |

**e2s (29 scored questions)**

| D6 criterion | Threshold | r1 at `7249684` (recorded) | r1 verdict | r2 on integrated main `ca50d6b` | r2 verdict |
|---|---|---|---|---|---|
| correctness F (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall F | >= 0.90 | 0.8 | fail | 1.0 | pass |
| conflicting evidence recall F (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness M (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall M | >= 0.90 | 1.0 | pass | 1.0 | pass |
| correctness C (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall C | >= 0.90 | 0.6667 | fail | 1.0 | pass |
| conflicting evidence recall C (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| correctness P (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| correctness X (correct / scheduled, timeouts included) | >= 0.95 | 1.0 | pass | 1.0 | pass |
| supporting evidence recall X | >= 0.90 | 1.0 | pass | 1.0 | pass |
| conflicting evidence recall X (reported) | reported | 1.0 | n/a | 1.0 | n/a |
| evidence precision (supporting evidence) | = 1.0 | 1.0 | pass | 1.0 | pass |
| inadmissible conflicting evidence | = 0 | 1 | fail | 0 | pass |
| conflicting evidence precision (reported) | reported | 0.875 | n/a | 1.0 | n/a |
| unattributed evidence (blocks a verified precision pass) | = 0 | 0 | pass | 0 | pass |
| alternatives presented as support | = 0 | 0 | pass | 0 | pass |
| forbidden evidence cited | = 0 | 0 | pass | 0 | pass |
| selective p95 latency (ms; lower bound if timeouts) | < 1000 | 132.9 | pass | 138.4 | pass |
| questions over the 5 s hard budget | = 0 | 0 | pass | 0 | pass |
| path agreement: agree / scheduled (disagree, consistent failure, unverified) | all agree | 29 / 29 (0, 0, 0) | pass | 29 / 29 (0, 0, 0) | pass |
| fabricated derivations (scored questions and probes) | = 0 | 0 | pass | 0 | pass |
| fabricated derivations, conformance checks included (r1) | = 0 | 0 | pass | 0 | pass |
| every r1/r2 difference attributed to a rule (r2) | = 0 (r2 integrity) | - | - | 0 | pass |
| nothing r1 reports is hidden by r2 (wrong made correct, forbidden or alternative-as-support removed, forbidden or fabricated failure removed) | = 0 (r2 integrity) | - | - | 0 | pass |

- **Recommendation:** every D6 criterion passes on both corpora, with no adjudication needed. **I recommend closing
  E2**, subject to your approval of e2-r2 (§7).
- **M-027 (corpus defect CR-2, contradictory gold):** it stays incorrect under r1 and r2. It is preserved, stays in the
  denominator, and is not excluded: M correctness is 0.9714 (34/35) and E2 correctness 191/192. CR-1 and CR-2 stay
  registered for a separately approved corpus revision.
- **Demonstrated, not expected:** every value in the matrix comes from a scored run of the frozen r2 on the integrated
  production. Nothing in it is projected.

**Limitations outside E2's scope** (unchanged):
- DI-7: formal derivation provenance.
- DI-14: variant listings.
- DI-18: export completeness, also disclosed in the schema export README.
- Probe results on the integrated main: 30 probes; 20 pass, 9 not callable (approved gaps not yet implemented) and 1
  fabricated-answer (G-C-09: the value the reviewer derived needs owner confirmation, §7).

**Nature of the evidence:** this is development-tier evaluation. The corpora and gold were written in this programme,
there is no independent external validation, and nothing here shows that the model is universal.

## 6. Stage E3 preparation (items 105-121; main `ca50d6b`)

Full record: [labs-1078/e3-preparation.md](labs-1078/e3-preparation.md).

**Registered:**
- **Latency accepted for E2:** DI-39 p95 317 → 427 ms; DI-29 396 → 410 ms.
- **E3-INV-1:** DI-39, performance and native execution (priority).
- **E3-INV-2:** DI-29 performance (lower priority).
- **E3-INV-3:** data contracts and type safety, from the 29-D `sides` incident.

**Baseline** (no production change; [e3-baseline.md](labs-1078/e3-baseline.md)):
- Production Python: 28 files, 6,633 code lines, 502 functions.
- Complexity: 92 functions over 10 and 30 over 20 (maxima: `dynamics.changes` 140, `_event_roles` 106,
  `attribution.attribute` 84).
- TypeQL: 198 lines embedded in 110 literals, 238 lines of schema and 2 schema functions.
- Inventory: 57 readers, 45 writers, 30 administration methods.
- No static analyser is configured; the limitations are recorded.

**E3-A reviewer brief:** [e3a-reviewer-brief.md](labs-1078/e3a-reviewer-brief.md).
- Its primary objective: maximise native TypeDB implementation of USWM semantics.
- It requires evidence for any claim that something cannot be native.
- It includes a Python-independent execution test that uses direct TypeQL over HTTP.
- It sets no code-percentage targets.

No E3 refactoring and no Stage F work was done.

## 7. Incidents, deviations and open points

**Incidents:**
1. **The Mac slept during 29-A's retrospective run** (§4). The run is kept as invalid and was repeated.
2. **An isolated-review finding, before the freeze:** R-2 could have hidden cited ids (D-3). It was fixed and
   re-reviewed, and no r2 score had been computed when it was found.
3. **My own error in the D-1 fix:** the first fix dropped later errors even when no refusal was converted. The new
   control test caught it before the freeze.
4. **Deviation from the specification text:** the implementing commits for R-1 and G-C-05 were corrected from test
   commits to `c33c904` and `d932e16`. I checked that this moves no revision in the applicability table.

**For the owner:**
1. **Merge e2-r2?** `feature/e2-r2-evaluator` (`3711f8d`, plus this review's record commit) into main.
2. **Close E2?** Every D6 criterion passes on both corpora under e2-r2, with M-027 kept as a documented corpus defect.
3. **G-C-09:** confirm the derived value (`applies: true`, `occurrence_status: {}`) so it can become a conformance
   check in a later revision, or keep it as a probe.
4. **G-P-06:** add a `temporal_accounts` template in a later revision, or keep it as a probe.
5. **K-C-05 (optional):** the specification reviewer derived that ce-unlock should not support the transition. The
   frozen scorer ignores components and cannot enforce this. Enforcing it would be an evaluator-scope change in a
   later revision.
6. **E3:** approve starting E3-A with the reviewer brief.

## 8. Revisions

| What | Branch / ref | Commit |
|---|---|---|
| main (integration, schema export, E3 preparation) | `main` | `ca50d6b` |
| DI-29, run 1 (defect record) | `feature/di29-provenance` | `bb11314` |
| e2-r2 and this review | `feature/e2-r2-evaluator` | the commit that adds this review |
| e2-r2 freeze | | `3711f8d` |
