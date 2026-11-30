# E2 clarified execution (LABS-1.067)

The single execution of the **clarified** E2 corpus (clarified freeze commit `510ea1b`, corpus hash
`a364f7157b7c3de5e9707d7a85ef46f0b3438457a0ff380ebf44f4ae71df543f`) against the unchanged production implementation
(executable baseline `d06316c`). **This is a repaired measurement of the same implementation, not an improvement of
the model**: for every question executed in both runs, the readers' answers are identical to the original run
(`comparison.json`, `answers_identical_to_original`: 136 of 136). The original results
([../baseline-1da2020/](../baseline-1da2020/), 84/192) remain the record of the original baseline.

Nothing here was retried, replaced or rescored. The review is
[docs/stage-e/stage-e2-labs-1067-review.md](../../../../docs/stage-e/stage-e2-labs-1067-review.md).

| File | What |
|---|---|
| `results.json`, `report.md` | the harness's own output and report |
| `raw.jsonl` | every question's raw selective and full-load outputs, teed before scoring (`scripts/e2_execute.py`) |
| `names.json` | per scenario, the fixture-level name map and recorded attestation ids the harness scored with (for offline attribution) |
| `analysis.json` | `scripts/e2_baseline_analysis.py` (states, E2-D6 per family, competency vs targeted, evidence, derivations, probes, coverage) |
| `comparison.json` | `scripts/e2_clarified_compare.py`: original vs clarified per question, answer identity, and counterfactual attribution of every change |
| `adjudication.jsonl` | adjudication of every newly exposed failure, the two probe failures and three targeted notes |
| `environment.json`, `stdout.txt` | environment and the run's summary line (run directory replaced by `<run dir>`) |

SHA-256 at commit time: `results.json` 5b82abaa17a4ba0a3a1e3473f459b656ee32829ceb1b93b3e8d1e493a28bb697;
`raw.jsonl` 2c716b57621327df26002aa4e1cf369468c2cf57324476ee3a754c401917085e;
`report.md` 6196bd05e89a043b785d16b2121a8562a74ec3eec9273a4b77511d1cfd4f6ffa;
`names.json` bc97c182a0a6439e8cb11aa0b89eb5a9fb02803016d0bf303a58d30310d3c452.

## Reproducing

```bash
git worktree add --detach ../wm-e2c-wt 510ea1b
```

```bash
cd ../wm-e2c-wt && uv venv --python 3.13 && uv sync --offline && python3 -I scripts/e2_freeze_verify.py . benchmark/e2/FREEZE-clarified.json
```

```bash
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2/questions/S.jsonl benchmark/e2/questions/F.jsonl benchmark/e2/questions/M.jsonl benchmark/e2/questions/C.jsonl benchmark/e2/questions/P.jsonl benchmark/e2/questions/X.jsonl benchmark/e2/questions/XI.jsonl --fixtures benchmark/e2/fixtures --out <run dir> --gold-commit 510ea1b
```

```bash
python3 -I scripts/e2_baseline_analysis.py <run dir> .
```

```bash
uv run --offline python -I scripts/e2_clarified_compare.py benchmark/e2/results/baseline-1da2020 <run dir> <checkout of 1da2020> .
```
