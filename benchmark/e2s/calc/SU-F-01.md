# SU-F-01 calculation sheet

Reader: `poses` (ranges are reported as stated, PO-5; no conversion, no derivation).

Formula: a `position` step coordinate given as an exact number v is the range [v, v] (fixture-format `position`:
"each a number, exact, or [lower, upper]"; poses output table: lower = upper for exact).

| step | frame | x | y | z | range x | range y | range z |
|---|---|---|---|---|---|---|---|
| pos-arm-hall | f-hall | 4.0 | 2.0 | 0.0 | [4.00000000000, 4.00000000000] | [2.00000000000, 2.00000000000] | [0.00000000000, 0.00000000000] |
| pos-arm-cell | f-cell | 0.5 | 0.25 | 0.0 | [0.500000000000, 0.500000000000] | [0.250000000000, 0.250000000000] | [0.00000000000, 0.00000000000] |

Tolerance: 1e-12 m absolute (values are stated exactly; no arithmetic is applied).
