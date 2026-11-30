# E2 final corpus against DI-37 (LABS-1.069)

**Production revision `db3b21f`** (`feature/di37-explicit-end`: DI-37 on top of the pre-correction baseline
`a391763`), executed with the **unchanged final freeze** (commit `f183dde`, `benchmark/e2/FREEZE-final.json`, corpus
`c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`, verified in the execution checkout before and after
the run). Gold commit `f183dde`. **162/192** scored correct within budget, against **156/192** for the pre-correction
run ([../final-f183dde/](../final-f183dde/)), which stays the fixed pre-correction reference and is not changed.

This measures a production correction, not an evaluator change: harness, corpus and gold are byte-identical to the
freeze. Review: [docs/stage-e/stage-e2-labs-1069-review.md](../../../../docs/stage-e/stage-e2-labs-1069-review.md).

| File | What |
|---|---|
| `results.json`, `raw.jsonl`, `names.json`, `report.md`, `stdout.txt` | the harness's outputs (`scripts/e2_execute.py`) |
| `analysis.json` | `scripts/e2_baseline_analysis.py` |
| `comparison-pre-correction.json` | `scripts/e2_correction_compare.py ../final-f183dde .`: outcome per question, newly executable questions, answer identity of previously executable questions (ids masked), agreement and latency |
| `environment.json` | versions, configuration, run times and the sleep check |

SHA-256 at commit time:
- results.json dd10999ac6f24293deedb1d8b992ef8fe78b7cc1bd78425f89b0f0bf0cb1430b
- raw.jsonl 764e96ba7f1c53338205dfc04fd5dd3daea3d5de573f4321a1c30312920c8c48
- report.md ca9b39b28bc1b906cc60e9591c446225ce147743889822981b82190b20a5e876
- names.json 5280b06dde0e168bcad7c287e0de583387572f03b2ee375378e3dbfd492b4af3

Reproduce:

```bash
git worktree add --detach ../wm-di37-wt db3b21f
```

```bash
cd ../wm-di37-wt && uv venv --python 3.13 && uv sync --offline && python3 -I scripts/e2_freeze_verify.py . benchmark/e2/FREEZE-final.json
```

```bash
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2/questions/S.jsonl benchmark/e2/questions/F.jsonl benchmark/e2/questions/M.jsonl benchmark/e2/questions/C.jsonl benchmark/e2/questions/P.jsonl benchmark/e2/questions/X.jsonl benchmark/e2/questions/XI.jsonl --fixtures benchmark/e2/fixtures --out <run dir> --gold-commit f183dde
```
