# E2 final corpus against DI-32/DI-38 (LABS-1.071)

**Production revision `831df8f`** (`feature/di32-di38-spatial-conventions`: DI-32/DI-38 on the executable baseline
`354fade`, which is `main` with DI-25). Final freeze unchanged (commit `f183dde`, `benchmark/e2/FREEZE-final.json`,
corpus `c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`). It was verified in the execution
checkout before and after both executions. Gold commit `f183dde`.

## The frozen harness did not complete: evaluator limitation EF-2

**What happened:** the unchanged harness (`scripts/e2_execute.py`) **aborted at the gap probe G-S-05** with
`TypeError: unhashable type: 'dict'`, after writing 170 of 229 records.

**Cause:**
- The probe selects `basis` and tests `returned in accept`.
- DI-32 reports the identity's basis as `{"convention": "frame-identity"}`, an authorised additive field (D-32-1,
  SD-SPA-2).
- A dict cannot be tested with `in` against a list.

Record: [docs/stage-e/di32-di38-spatial-conventions/ef2/](../../../../docs/stage-e/di32-di38-spatial-conventions/ef2/).
The frozen files are unchanged.

## The results here: the EF-2 measurement wrapper, separately identified

**What the wrapper is:** the files here come from
[`ef2_execute.py`](../../../../docs/stage-e/di32-di38-spatial-conventions/ef2/ef2_execute.py). It runs the frozen
harness exactly as `e2_execute.py` does, with one change: inside gap probes only, a dict or list value is compared
as its canonical JSON text.

**Why it changes nothing else:**
- Every value the frozen code can already compare is passed through unchanged.
- So every question the frozen harness scores without raising is scored identically.
- Measured: the wrapper's first 170 records are identical to the aborted frozen run's, with generated ids and
  timings masked.

**168/192** scored correct within budget:

| | Score | Change |
|---|---|---|
| **DI-32/DI-38 increment** | 168/192 | **+3** against DI-25's 165/192 ([../di25-fcb83ad/](../di25-fcb83ad/)): S-014, S-023 and F-012 |
| **cumulative production improvement** | 168/192 | **+12** against the pre-correction 156/192 ([../final-f183dde/](../final-f183dde/)) |

**Fabricated derivations: 0** (DI-25: 2, S-023 and G-S-05). Verified per presentation in `analysis.json`
(`derivations`).

**Probes:** G-S-04 and G-S-05 now score `fabricated-answer` because they accept only `absent`. Nothing is
fabricated: they report the approved fields `chain_tolerance` and `basis` (EF-2).

**All 75 answers that differ from DI-25 are attributed** (`attribution-di25.json`):
- 71 differ only by the additive fields;
- 4 are the intended corrections: S-023 and G-S-05 (K1/K2/K6), S-014 (K4) and F-012 (K7).
- No other answer changed.

The earlier results are fixed references and are not changed. Review:
[docs/stage-e/stage-e2-labs-1071-review.md](../../../../docs/stage-e/stage-e2-labs-1071-review.md).

| File | What |
|---|---|
| `results.json`, `raw.jsonl`, `names.json`, `report.md`, `stdout.txt` | the harness's outputs, via the EF-2 wrapper |
| `analysis.json` | `scripts/e2_baseline_analysis.py` |
| `comparison-di25.json` | `scripts/e2_correction_compare.py ../di25-fcb83ad .` (the DI-32/DI-38 increment) |
| `comparison-pre-correction.json` | `scripts/e2_correction_compare.py ../final-f183dde .` (cumulative) |
| `attribution-di25.json` | every changed answer, with the additive fields removed and generated ids and order masked: additive only, or the fields that changed |
| `environment.json` | versions, configuration, run times and the sleep check |

SHA-256 at commit time:
- results.json 12eaea03e284b9f20fac81f2bdd3cd60d201a511a91a28b50d9df6e27351722b
- raw.jsonl caa41ac5635574b0eb163adea6a3847c759aabc72fae7877ac805169fcfc15ae
- report.md 7fcf04a03ffad4d9b06460e61594428a1ac3fd5b068dba73db98976d9f713ff7
- names.json dcc13c2076f9c8b6452d6bbab3f22cb9844b68120953d486ca58b18b845fc9d3

**To reproduce:**
1. Set up the checkout as in [../di37-db3b21f/README.md](../di37-db3b21f/README.md), with `831df8f`.
2. Run `uv run --offline python -I <ef2_execute.py> --root .` with the same harness arguments.
3. `scripts/e2_execute.py` in place of the wrapper reproduces the abort.
