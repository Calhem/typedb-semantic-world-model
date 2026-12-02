# E2 supplemental corpus under evaluator revision e2-r1, production `fcb83ad` (DI-25) (LABS-1.072)

**What ran:**
- evaluator revision **e2-r1** ([FREEZE-r1.json](../../../../benchmark/e2/FREEZE-r1.json), evaluator commit `e490835`; derived from the final freeze `f183dde`), run directly (`python -m evaluation.e2r1.run`), **with no wrapper**;
- in a clean detached checkout of the production revision with only the r1 files added (new paths; no existing file changed);
- the supplemental freeze `f9aee19` ([FREEZE.json](../../../../benchmark/e2s/FREEZE.json)), gold commit `f9aee19`, unchanged.

The final, supplemental and r1 freezes were verified before and after the run. Environment, timings and sleep check: [environment.json](environment.json).

**Result:** 17/29 scored correct, 2 probes, 0/0 conformance checks pass ([stdout.txt](stdout.txt), [report.md](report.md), [results.json](results.json)).

These are **e2-r1 results**, separately identified. They do not replace the frozen-evaluator results in [di25-fcb83ad](../di25-fcb83ad/).

## Compared with [di25-fcb83ad](../di25-fcb83ad/) ([comparison-di25-fcb83ad.json](comparison-di25-fcb83ad.json))

- **No overlay:** this corpus has no retired probes, so r1 schedules exactly what the frozen harness schedules.
- **Results:** every scored and probe result is identical to the historical run.
- **Summary:** the only additions are the r1 fields (revision, empty conformance section, the r1 criteria row: 0). Latency differs; it is timing only.
- **Raw outputs:** 1 question (SU-M-09) differs in raw form, the same items in another order.

**How the comparison was made:** with [r1_compare.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_compare.py) and [r1_raw_attribution.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_raw_attribution.py). Attestation ids are compared through each run's fixture name map (names.json), and timings are ignored.
