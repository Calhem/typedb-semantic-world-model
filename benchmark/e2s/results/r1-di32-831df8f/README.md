# E2 supplemental corpus under evaluator revision e2-r1, production `831df8f` (DI-32/DI-38) (LABS-1.072)

**What ran:**
- evaluator revision **e2-r1** ([FREEZE-r1.json](../../../../benchmark/e2/FREEZE-r1.json), evaluator commit `e490835`; derived from the final freeze `f183dde`), run directly (`python -m evaluation.e2r1.run`), **with no wrapper**;
- in a clean detached checkout of the production revision with only the r1 files added (new paths; no existing file changed);
- the supplemental freeze `f9aee19` ([FREEZE.json](../../../../benchmark/e2s/FREEZE.json)), gold commit `f9aee19`, unchanged.

The final, supplemental and r1 freezes were verified before and after the run. Environment, timings and sleep check: [environment.json](environment.json).

**Result:** 17/29 scored correct, 2 probes, 0/0 conformance checks pass ([stdout.txt](stdout.txt), [report.md](report.md), [results.json](results.json)).

These are **e2-r1 results**, separately identified. They do not replace the frozen-evaluator results in [di32-831df8f](../di32-831df8f/).

## Compared with [di32-831df8f](../di32-831df8f/) ([comparison-di32-831df8f.json](comparison-di32-831df8f.json))

- **No overlay:** as for DI-25.
- **Results:** every scored and probe result and every raw output is identical to the historical run (31 of 31 records).
- **Summary:** only the r1 additions and latency differ.

**How the comparison was made:** with [r1_compare.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_compare.py) and [r1_raw_attribution.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_raw_attribution.py). Attestation ids are compared through each run's fixture name map (names.json), and timings are ignored.
