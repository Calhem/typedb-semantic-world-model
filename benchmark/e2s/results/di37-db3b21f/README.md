# Supplemental corpus against DI-37 (LABS-1.069)

**Production revision `db3b21f`** (DI-37 on the pre-correction baseline `a391763`), executed with the unchanged
supplemental freeze (commit `f9aee19`, `benchmark/e2s/FREEZE.json`, corpus
`117932e1132474fe3bed86670682e1ba0923e6f81e40df2d5a8b2ef356ff7eb3`, verified before and after). Gold commit `f9aee19`.
**17/29** scored correct, both probes safe: the same as the pre-correction run
([../supplemental-f9aee19/](../supplemental-f9aee19/), the fixed reference, unchanged). Every answer is the same:
30 identical, 1 (SU-M-09) identical up to the order of generated ids. Reported separately, never pooled into the
192-question denominator. Review: [docs/stage-e/stage-e2-labs-1069-review.md](../../../../docs/stage-e/stage-e2-labs-1069-review.md).

Files as in [../../../e2/results/di37-db3b21f/](../../../e2/results/di37-db3b21f/README.md). SHA-256 at commit time:
- results.json 169a4f7ee10eaa89c64dc591448a6da843ec26cace46d7fb6aa9fa836fd03cd8
- raw.jsonl 6b6012bab24b5e3012002dae5183e1720c085dbd58f496bdcc8cf805b23c9523
- report.md 676062dfb427929967c396265b97b6b3b32f0f8dc9af443833bc519c71c3a9e1
- names.json a9ead37c3723c7f9468c49d625c89eba283ec3b0594fdd6f81416081431cb0b7

Reproduce as for the final corpus, with `benchmark/e2s/FREEZE.json` and:

```bash
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out <run dir> --gold-commit f9aee19
```
