# EF-2: the frozen evaluator cannot score the approved `chain_tolerance` and `basis` fields (LABS-1.071)

An evaluator limitation exposed by an authorised additive field (D-32-1). It is recorded here rather than silently
fixed, as LABS-1.071 requires. **The frozen evaluator files are unchanged.**

## The limitation

The final freeze's gap probes for the two approved but then unimplemented fields accept only `absent`:

| Probe | Selects | Accepts | DI-25 | DI-32/DI-38 |
|---|---|---|---|---|
| G-S-04 | `chain_tolerance` of a distinct-frame transform | `["absent"]` | `pass` (absent) | `1e-09`, the approved value → **`fabricated-answer`** |
| G-S-05 | `basis` of the frame-identity answer | `["absent"]` | `fabricated-derivation` (the premise-less identity derivation) | `{"convention": "frame-identity"}` → **TypeError in the frozen harness** |

Two defects in one evaluator path (`evaluation/e2/score.py`, `probe`):
1. **Scoring:** a probe written for "approved, unimplemented" has no accepted value for the implemented capability.
   A correct implementation therefore scores `fabricated-answer` although nothing is fabricated.
2. **Robustness:** `ok = returned in accept` raises `TypeError: unhashable type: 'dict'` for a selected object. The
   exception propagates out of the run, so **the whole E2 execution aborts at G-S-05**: 170 of 229 records were
   written, and no results.json or report was produced ([frozen-aborted/stdout.txt](frozen-aborted/stdout.txt)).

The partial raw output had SHA-256 `1cfb6cd240bc52b4c022754256c1c14a77ee54d3fb33c658c75c83cff47d2bc8`. It was
not kept: it is identical to the first 170 records of the stored run, with generated ids and timings masked.

## Measurement used, separately identified

[ef2_execute.py](ef2_execute.py) runs the frozen harness exactly as `scripts/e2_execute.py` does, with one
difference: inside `probe` only, a selected dict or list is compared as its canonical JSON text.

**Why scores cannot change elsewhere:**
- Values the frozen code can compare are passed through unchanged.
- So every question the frozen harness scores without raising keeps its score.
- Verified: the first 170 records are identical to the aborted frozen run.

**What this yields:**
- G-S-05 scores `fabricated-answer` (defect 1 still applies).
- This is the E2 result stored in `benchmark/e2/results/di32-831df8f/`.

`e2-di32.sh` is the execution script (freezes, both corpora, freezes again).

## Not done (for decision)

- The probes are **not** re-scored or reclassified, and `blocked.json` is unchanged.
- Correcting the evaluator is an evaluator change, to be measured separately against the frozen references. Two
  options:
  - **(a)** make the probe comparison total (no exception) and accept the approved value for G-S-04/G-S-05 in a new,
    separately identified evaluator revision;
  - **(b)** retire the two probes as "gap closed", since their gap is now implemented, and score the fields through
    the S questions instead.
- Until then, the two `fabricated-answer` results are evaluator artefacts. They are not production defects: no
  fabricated derivation remains (review §8).
