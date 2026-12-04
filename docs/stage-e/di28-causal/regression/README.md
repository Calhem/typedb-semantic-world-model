# DI-28 regression results (LABS-1.074 §5–§6)

Outputs of the DI-28 regression, kept apart from the frozen baselines and from DI-33's results.
- **Revision tested:** `3826195`, on `feature/di28-causal-applicability`. Every later commit on the branch changes only
  documents.
- **Baseline:** DI-33 (`a74f71f`, whose tree equals `1240972`). The baseline's reference answers are DI-33's, because
  DI-33's final readers equal `74e9483`'s; see [../../di33-instant/regression/](../../di33-instant/regression/README.md).
- **Paths:** local paths are replaced by `<scratch>`, `<repo>` and `<worktree-…>`.

| Folder or file | What |
|---|---|
| `3826195/suite-summary.txt` | the full suite in the four configurations (selective / full query path, with and without `WM_PROFILES=1`) |
| `3826195/regress-status.txt` | the run log of `scripts/regress-di28.sh`, step by step, with exit codes |
| `3826195/attribution/` | `probes/di28_attribute.py` on the 106,752 reference answers (two retained databases, a fresh build, a migrated copy) and on the causal sweep. Every file has `unexpected_total: 0` |
| `3826195/views/` | the 398 occurrence views against the frozen baseline (`probes/pre_e_d_impact.py`): identical everywhere |
| `3826195/sweep/` | the focused causal sweep (`probes/di28_causal_sweep.py`), 5,388 answers on both query paths, at the baseline (`a74f71f`) and at DI-28 (`3826195`), gzipped |
| `3826195/dx.json`, `dx.log` | the E2 contract diagnostics: DX-8, DX-9 and DX-10 (D-CO-1, D-CO-2, D-CO-3) are no longer reproduced; the others are unchanged |
| `3826195/e1/` | E1, original (267/272) and revised (272/272): identical to DI-33's per question, timings aside |
| `e2/3826195/` | the frozen evaluator e2-r1 on the final (`e2`) and supplemental (`e2s`) corpora, with the freeze checks in `status.txt` |
| `scripts/` | `regress-di28.sh` (the whole run), `e2-runs-di28.sh` (the frozen runs), `compare_e2.py` (the per-question comparison with DI-33) |

**Database handling.**
- Retained databases (`wm-probe-stage-e`, `wm-probe-pre-e-mp-u`) were only read.
- The fresh build (`wm-probe-di28-fresh`) and the migrated copy (`wm-copy-pre-e-mp-u-migrated`, made by exact export
  and import) were disposable, and were dropped afterwards.
- The fresh build was snapshotted by both code versions on the same database, so random ids cannot cause differences.

**Reference answers, in brief.** The four databases give the same result: 187 of 106,752 answers change, all
attributed.

| Reader | Changed answers | Fields changed |
|---|---|---|
| `causes_of` | 75 | 120 `lifted_via` items: D-CO-2, the effect-side link and, for a description cause, its links, each with attestations |
| `effects_of` | 80 | `occurrence_status` and `applies` added (SD-CAU-9) |
| `changes` | 32 | `occurrence_status` and `applies` added on each explanation (SD-CAU-9) |

No lifted claim is withdrawn, because every lift in the reference corpus goes through established links. The causal
sweep covers the link states the corpus lacks: 790 of 5,388 answers change, all attributed (see the review, §6).
