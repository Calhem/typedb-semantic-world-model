# E2 final corpus under evaluator revision e2-r1, production `fcb83ad` (DI-25) (LABS-1.072)

**What ran:**
- evaluator revision **e2-r1** ([FREEZE-r1.json](../../../../benchmark/e2/FREEZE-r1.json), evaluator commit `e490835`; derived from the final freeze `f183dde`), run directly (`python -m evaluation.e2r1.run`), **with no wrapper**;
- in a clean detached checkout of the production revision with only the r1 files added (new paths; no existing file changed);
- the final freeze `f183dde` ([FREEZE-final.json](../../../../benchmark/e2/FREEZE-final.json)), gold commit `f183dde`, unchanged.

The final, supplemental and r1 freezes were verified before and after the run. Environment, timings and sleep check: [environment.json](environment.json).

**Result:** 165/192 scored correct, 35 probes, 0/2 conformance checks pass ([stdout.txt](stdout.txt), [report.md](report.md), [results.json](results.json)).

These are **e2-r1 results**, separately identified. They do not replace the frozen-evaluator results in [di25-fcb83ad](../di25-fcb83ad/).

## Compared with [di25-fcb83ad](../di25-fcb83ad/) ([comparison-di25-fcb83ad.json](comparison-di25-fcb83ad.json))

- **Scored questions:** every A and H result is identical to the historical DI-25 run (165/192), including evidence, derivations and failures.
- **Probes:** the 35 remaining gap probes give the same result as before. G-S-04 (historically `pass`, as `absent`) and G-S-05 (historically `fabricated-derivation`) are retired in r1. Their historical results are not carried over or counted as equivalent.
- **Conformance:** K-S-04 and K-S-05 both **fail**, as they should. DI-25 has no frame-identity convention (SD-SPA-2), and K-S-05 records the fabricated identity derivation that G-S-05 caught.
- **Criteria:** the frozen row "fabricated derivations (scored questions and probes)" goes from 2 to 1 because G-S-05 is retired. The r1 row "conformance checks included" reports 2, so nothing is lost. Selective p95 latency differs; it is timing only.
- **Raw outputs:** 31 questions differ in raw form. All 31 hold the same items in another order: lists ordered by generated attestation ids, or an unordered pair reported the other way round. Nothing else differs.

**How the comparison was made:** with [r1_compare.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_compare.py) and [r1_raw_attribution.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_raw_attribution.py). Attestation ids are compared through each run's fixture name map (names.json), and timings are ignored.
