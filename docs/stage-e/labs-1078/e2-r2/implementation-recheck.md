# Re-check of the e2-r2 implementation review fixes (D-1 to D-10)

Checkout: `<worktree>` (r2 files untracked on HEAD `ca50d6b`). Same isolation as the review: no results,
reports, raw files, regression records or scores were opened. Nothing in the repository was edited.

Executed:
- `pytest tests/test_zz_e2r2.py -k "not e2e"`: 180 passed.
- My three earlier probes (`probe1.py`, `probe2.py`, `probe3.py`, in this folder), re-run unchanged.
- `scripts/e2r2_freeze.py build` to a scratch manifest, then `verify`: ok, 18 files.
- `git` checks of the new commit labels.

## Verdict

**Approve.** All ten findings are fixed. The fixes introduced no defect that changes a score or hides a failure. Two
minor points are below (N-1, N-2); neither blocks the freeze.

## Per finding

| # | Status | Evidence |
|---|---|---|
| D-1 r1 view keeps a stale `plan_error` | **Fixed** | `score.py:55-58` drops `plan_error` when a refusal is converted. Probe2 B now gives r1 `[execution-error]`. The difference is reported (`+failures='plan-error'`, `-failures='execution-error'`) and attributed to R-8. Control: `test_d1_*`. |
| D-2 multi-rule facts unattributed | **Fixed** | `score.py:98-117`. Every fact with zero or several single-rule reproducers goes to one combination: the rules attributed elsewhere plus the rules in its `who` list. It is labelled only if `combined(rules) == now`, else `unattributed`. This is sound: a combination label requires an exact reproduction. Probe2 A now gives `'-supporting.recall=0.0': 'R-1+R-5'`. The test asserts that nothing is unattributed. |
| D-3 R-2 can drop a cited id | **Fixed** | `_accounts` (`evidence.py:120-123`). For `where`, `position_support` must equal `for ∪ against`, and each undisputed step's `support` must equal its `for ∪ against`; that step's `against`, if any, is now cited conflicting. For `poses`, `support` must equal `for ∪ against`. Otherwise r1. R-2 can no longer remove an id. Probe3 now gives identical r1 and r2 failures, with FORB and FORB2 still reported. The specification's R-2 text states the same rule. A blocking `concealed` criterion was added (`score.concealed`, `report.py:39-47`). |
| D-4 malformed nested ids raise | **Fixed** | `_s` keeps string ids only, on R-1, R-4, R-5 and R-6. R-5 alternatives keep string ids only. R-7 reads `disputed_by` and `denies` only when they are lists. Every probe1 case that raised now matches the frozen behaviour; the two cases that still raise also raise in the frozen extractor. Nested-junk controls per rule: `test_d4_*`. |
| D-5 P8 not applied | **Fixed** | Rule registry `PREREQUISITES` (`evidence.py:21-22`) and refusal registry (`readers.py:22`), both gated by `is_ancestor`. `inverted-window` now needs e435d5b. `active_rules()` is passed to scoring and recorded in `meta.rules_applied` (`run.py:43, 53, 105`). Controls cover all, none and partial sets, commit × class for refusals, and `is_ancestor` on a throwaway repository. |
| D-6 freeze does not fix its verifiers | **Fixed** | The `verifiers` group adds `scripts/e2r2_freeze.py`, `scripts/e2r1_freeze.py` and `scripts/e2_freeze_verify.py`. Globs are now recursive (`**/*.py`, `**/*`), and `scripts/e2r2_compare.py` is hashed. There is one inherent limit: a verifier hashing itself is only meaningful when it is run from a trusted copy. That is normal for a freeze, not a defect. |
| D-7 test commits named as implementing | **Fixed** | G-C-05 and SD-CAU-1 now use `d932e16`, and R-1 uses `c33c904`, in the code, the registry and the specification. Both are ancestors of the earlier labels. No §3 revision lies between them (d932e16 follows 6e0986e), so no schedule changes. |
| D-8 historical comparison missing | **Fixed** | `scripts/e2r2_compare.py` compares, question by question, the r1 view in each r2 record with the historical r1 result. It marks questions present on one side only, and says when a transition explains them. It also lists unattributed and concealed questions and both runs' criteria. I read the code only; it reads results, so I did not run it. |
| D-9 missing controls | **Fixed** | Added: stale plan error, combination, support not accounted for by sides, a forbidden id in `support` only, concealment, nested junk per reader, rules and refusals by ancestry, `is_ancestor`, partial transition schedule and its checker, file lines. |
| D-10 minor | **Fixed** | `_line_of` gives each conformance row its real file line. The references are corrected. The specification's R-3 now requires `status` to be present, matching the code. |

## New points from the fixes (minor, non-blocking)

**N-1. The in-run `cited` uses every rule.** The worker's templates (`readers.py:70`) call `extract` with the default
all-rule set. So the steps written to `raw.jsonl` carry evidence extracted with all rules, including rules that P8
deactivates on that revision. The scored record is unaffected: `score_as` → `path_as` re-extracts every step with the
active rules. Only the raw file differs. Suggested fix: pass `active_rules()` into `_template`, or document that raw
`cited` is not the scored extraction.

**N-2. R-8 in `active_rules` ignores the `implemented` argument.** `active_rules(implemented=...)` decides R-8 from
`available_refusals()`, which was computed at import with the real `is_ancestor`. The tests work around this with
`- {"R-8"}`. Runs are unaffected, because both use the real ancestry. It is a test-isolation wrinkle only.

Unchanged observations (not defects): `readers.py` calls git when it is imported, so the evaluator needs a git
checkout; that is the protocol. A `concealed` entry for "incorrect made correct by extraction" cannot occur under the
frozen scorer, so it is a defensive check.

No point needs a new semantic decision.
