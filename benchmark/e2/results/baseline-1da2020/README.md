# E2 baseline execution: original frozen results (LABS-1.066)

The first and only execution of the frozen E2 corpus (freeze commit `1da2020`, corpus hash
`b98c43da95c1538b5fc5d123bf5bc27f717984a229f18c2f3781a7920fa8d4f6`) against the unchanged production implementation
(executable baseline `d06316c`). **These are the original results, before any adjudication or clarification.**
Nothing here was retried, replaced, removed or rescored. The review is
[docs/stage-e/stage-e2-labs-1066-review.md](../../../../docs/stage-e/stage-e2-labs-1066-review.md).

This is a development-tier specification-conformance and reasoning evaluation. It is not externally independent or
sealed.

## Files

| File | What |
|---|---|
| `results.json` | the harness's own output: run metadata, summary, acceptance criteria and one scored record per case (every selective-path step's parameters, answer, cited evidence by role, derivations and reader time; the full-load steps where the paths disagree) |
| `report.md` | the harness's own report |
| `raw.jsonl` | every case's raw selective and full-load path outputs as the worker returned them (both paths, every step, traces and wall-clock time), teed before scoring by `scripts/e2_execute.py` |
| `analysis.json` | `scripts/e2_baseline_analysis.py` over `results.json`: run states, E2-D6 per family, competency vs targeted, multi-step, evidence per role, attribution flags, derivations, probe classes, breakdowns, reader coverage. It changes no score |
| `load-diagnosis.json` | for each fixture that did not load: the step that raised, the error and where it was raised (`scripts/e2_load_diagnosis.py`) |
| `environment.json` | TypeDB, driver, Python, host, Docker and run timing |
| `stdout.txt` | the run's summary line (the run directory replaced by `<run dir>`). Standard error held only third-party `SyntaxWarning`s from the TypeDB driver and is not kept |

SHA-256 at commit time:

| File | SHA-256 |
|---|---|
| `results.json` | `ba65297167aa511e9815463d8d02e54cb752130a4503bd8303540f48edffd4b0` |
| `raw.jsonl` | `effe3cc5ad33d1e6c0330478454923ba352efed5fbc251e2c0e9ba9bc045a8ab` |
| `report.md` | `fb264b3233565f9d23f0cc47dfe06a22ff418bc4d577699701b1cc6d0e20ea69` |
| `load-diagnosis.json` | `07e32740cd88de7e37466801de77c5a5430914ba68e16ea1746f60b15171051a` |

## Reproducing

From a clean checkout of this branch:

```bash
git worktree add --detach ../wm-e2x-wt 1da2020
```

```bash
cd ../wm-e2x-wt && uv venv --python 3.13 && uv sync --offline
```

```bash
python3 -I <repo>/scripts/e2_freeze_verify.py .
```

```bash
uv run --offline python <repo>/scripts/e2_execute.py --root . --questions benchmark/e2/questions/S.jsonl benchmark/e2/questions/F.jsonl benchmark/e2/questions/M.jsonl benchmark/e2/questions/C.jsonl benchmark/e2/questions/P.jsonl benchmark/e2/questions/X.jsonl benchmark/e2/questions/XI.jsonl --fixtures benchmark/e2/fixtures --out <run dir> --gold-commit 1da2020
```

```bash
uv run --offline python <repo>/scripts/e2_load_diagnosis.py e2-c-plant e2-f-workshop e2-m-calib-1 e2-m-length-1 e2-m-mass-1 e2-m-thermal-1 e2-x-lab-1 e2-xi-chain-1
```

```bash
python3 -I <repo>/scripts/e2_baseline_analysis.py <run dir> .
```

`<repo>` is the main checkout (on `feature/stage-e2-baseline`), which holds the four scripts. The freeze checkout does
not contain them, and they change nothing in it. Each run gets fresh databases (`wm-eval-…`), which are dropped
afterwards. Timings vary between runs; answers should not.
