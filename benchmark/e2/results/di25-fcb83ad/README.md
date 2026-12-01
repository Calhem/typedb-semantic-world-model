# E2 final corpus against DI-25 (LABS-1.070)

**Production revision `fcb83ad`** (`feature/di25-spatial-epistemic-correctness`: DI-25 on the DI-25 executable
baseline `4c1277b`, which is `main` with DI-37). Executed with the **unchanged final freeze** (commit `f183dde`,
`benchmark/e2/FREEZE-final.json`, corpus `c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`,
verified in the execution checkout before and after the run). Gold commit `f183dde`.

**165/192** scored correct within budget:
- **DI-25 increment:** +3 against DI-37's 162/192 ([../di37-db3b21f/](../di37-db3b21f/)), namely F-010, F-011 and
  S-024.
- **Cumulative production improvement:** +9 against the pre-correction 156/192 ([../final-f183dde/](../final-f183dde/)).
- **No other answer changed.**

The earlier results are fixed references and are not changed. Review:
[docs/stage-e/stage-e2-labs-1070-review.md](../../../../docs/stage-e/stage-e2-labs-1070-review.md).

| File | What |
|---|---|
| `results.json`, `raw.jsonl`, `names.json`, `report.md`, `stdout.txt` | the harness's outputs (`scripts/e2_execute.py`) |
| `analysis.json` | `scripts/e2_baseline_analysis.py` |
| `comparison-di37.json` | `scripts/e2_correction_compare.py ../di37-db3b21f .` (the DI-25 increment) |
| `comparison-pre-correction.json` | `scripts/e2_correction_compare.py ../final-f183dde .` (cumulative) |
| `environment.json` | versions, configuration, run times and the sleep check |

SHA-256 at commit time:
- results.json 60dc72f482f2d2b4c748d73ba0c7994cd8b14151f21d0258e500af31e28b935c
- raw.jsonl 9ded08114f86166c4f8c839efc41284d57d6c82699c6ad4cb501f15ac0fd9918
- report.md 02fba17a8ed1c34d05705715f89575926724a9da0d96ffc3518c5e7f453df501
- names.json 09e85527ed838b4d5bf1e203b9095707adbda72d73feba96bf704b9d283c09cf

Reproduce as in [../di37-db3b21f/README.md](../di37-db3b21f/README.md), with `fcb83ad` in place of `db3b21f`.
