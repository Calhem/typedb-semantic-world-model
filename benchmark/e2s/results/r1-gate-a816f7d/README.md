# E2 supplemental corpus under evaluator revision e2-r1, production `a816f7d` (DI-32/DI-38 plus the compatibility gate) (LABS-1.072)

**What ran:**
- evaluator revision **e2-r1** ([FREEZE-r1.json](../../../../benchmark/e2/FREEZE-r1.json), evaluator commit `e490835`; derived from the final freeze `f183dde`), run directly (`python -m evaluation.e2r1.run`), **with no wrapper**;
- in a clean detached checkout of the production revision with only the r1 files added (new paths; no existing file changed);
- the supplemental freeze `f9aee19` ([FREEZE.json](../../../../benchmark/e2s/FREEZE.json)), gold commit `f9aee19`, unchanged.

The final, supplemental and r1 freezes were verified before and after the run. Environment, timings and sleep check: [environment.json](environment.json).

**Result:** 17/29 scored correct, 2 probes, 0/0 conformance checks pass ([stdout.txt](stdout.txt), [report.md](report.md), [results.json](results.json)).

These are **e2-r1 results**, separately identified. The comparison is with the same evaluator revision at `831df8f`, whose `src`, schema and ontology are those of the gate's parent `05f1002`, so any difference would be the gate's.

## Compared with [r1-di32-831df8f](../r1-di32-831df8f/) ([comparison-r1-di32-831df8f.json](comparison-r1-di32-831df8f.json))

- **Results:** identical to r1 at `831df8f`, every record including raw output (31 of 31). Only latency differs.

**How the comparison was made:** with [r1_compare.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_compare.py) and [r1_raw_attribution.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_raw_attribution.py). Attestation ids are compared through each run's fixture name map (names.json), and timings are ignored.
