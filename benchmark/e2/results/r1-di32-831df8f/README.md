# E2 final corpus under evaluator revision e2-r1, production `831df8f` (DI-32/DI-38) (LABS-1.072)

**What ran:**
- evaluator revision **e2-r1** ([FREEZE-r1.json](../../../../benchmark/e2/FREEZE-r1.json), evaluator commit `e490835`; derived from the final freeze `f183dde`), run directly (`python -m evaluation.e2r1.run`), **with no wrapper**;
- in a clean detached checkout of the production revision with only the r1 files added (new paths; no existing file changed);
- the final freeze `f183dde` ([FREEZE-final.json](../../../../benchmark/e2/FREEZE-final.json)), gold commit `f183dde`, unchanged.

The final, supplemental and r1 freezes were verified before and after the run. Environment, timings and sleep check: [environment.json](environment.json).

**Result:** 168/192 scored correct, 35 probes, 2/2 conformance checks pass ([stdout.txt](stdout.txt), [report.md](report.md), [results.json](results.json)).

These are **e2-r1 results**, separately identified. They do not replace the frozen-evaluator results in [di32-831df8f](../di32-831df8f/).

## Compared with [di32-831df8f](../di32-831df8f/) ([comparison-di32-831df8f.json](comparison-di32-831df8f.json))

- **168/192 is reproduced without the EF-2 wrapper.** Every A and H result is identical to the historical wrapper run, including evidence, derivations and failures.
- **Probes:** the 35 remaining gap probes give the same result as the wrapper run. G-S-04 and G-S-05 (both `fabricated-answer` under the wrapper) are retired. Their historical results are not carried over or counted as equivalent.
- **Conformance:** K-S-04 and K-S-05 both **pass**: the inferred carriage-to-hall transform within 1e-9, and the frame-identity convention with no derivation and no evidence.
- **Criteria:** the frozen rows are the same. The r1 row "conformance checks included" reports 0 fabricated derivations. Selective p95 latency differs; it is timing only.
- **Raw outputs:** 29 questions differ in raw form, all the same items in another order (as for DI-25). Nothing else differs.

**How the comparison was made:** with [r1_compare.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_compare.py) and [r1_raw_attribution.py](../../../../docs/stage-e/di33-compatibility-prerequisites/r1_raw_attribution.py). Attestation ids are compared through each run's fixture name map (names.json), and timings are ignored.
