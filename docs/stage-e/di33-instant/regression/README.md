# DI-33 regression results (LABS-1.073)

Outputs of the regression runs, stored apart from the frozen baselines. Local paths are replaced by `<scratch>`,
`<repo>` and `<worktree>`. The pre-DI-33 baselines they are compared with are LABS-1.072's (`a816f7d`).

| Folder | What |
|---|---|
| `a32e586/` | the first DI-33 push: attribution, views, dx, E1, and the defect probe before (`96e643a`) and after (`a32e586`). `attribution/attr-fresh.json` was recomputed with the fresh-build rules added in `74e9483` (the run itself produced 10 then-unexplained fields, all explained by those rules) |
| `74e9483/` | the rerun after the M-028 fix: the same steps, plus the full-suite summary (1 failure per configuration, fixed in `72b865f`) |
| `72b865f/` | the final revision: the full-suite summary (1,289 passed in each of the four configurations) and the run's status log |
| `e2/<revision>/` | the frozen evaluator e2-r1 on the final (`e2`) and supplemental (`e2s`) corpora, with the freeze checks in `status.txt` |
| `candidate-baseline-copy-mp-u-migrated.json.gz` | the 106,752 reference answers of a migrated exact copy of `wm-probe-pre-e-mp-u` at `74e9483`: a **candidate** migrated baseline, not a replacement for the frozen one |
| `scripts/` | the run scripts (`regress-di33.sh`, then `regress2-di33.sh` at `74e9483`, `final-di33.sh` at `72b865f`, `e2-runs-di33.sh`) |

Retained databases were only read. Migrations ran on `wm-copy-*` copies (exact export and import), dropped afterwards.
