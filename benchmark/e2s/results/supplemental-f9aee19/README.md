# Supplemental E2 execution (LABS-1.068)

The single execution of the **supplemental** corpus (freeze commit `f9aee19`, `benchmark/e2s/FREEZE.json`, corpus
`117932e1132474fe3bed86670682e1ba0923e6f81e40df2d5a8b2ef356ff7eb3`) against the unchanged production implementation
(`d06316c`) with the final E2 harness: **17/29 scored correct** within budget, both probes safe. **Reported
separately: never pooled into the 192-question E2 denominator.** All 12 competency questions are correct; the 12
failing targeted questions each show their targeted defect, and SU-C-03 and SU-F-02 are evidence-only failures of
known defects (`adjudication.jsonl`). Review: [docs/stage-e/stage-e2-labs-1068-review.md](../../../../docs/stage-e/stage-e2-labs-1068-review.md).

Files as in the E2 result directories (`results.json`, `raw.jsonl`, `names.json`, `report.md`, `analysis.json`,
`adjudication.jsonl`, `environment.json`, `stdout.txt`).

```bash
git worktree add --detach ../wm-e2s-wt f9aee19
```

```bash
cd ../wm-e2s-wt && uv venv --python 3.13 && uv sync --offline && python3 -I scripts/e2_freeze_verify.py . benchmark/e2s/FREEZE.json
```

```bash
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out <run dir> --gold-commit f9aee19
```
