# SU-F-02 calculation sheet

Reader: `poses` (ranges are reported as stated, PO-5; no conversion, no derivation).

Formula: a `position` step coordinate given as an exact number v is the range [v, v] (fixture-format `position`:
"each a number, exact, or [lower, upper]"; poses output table: lower = upper for exact).

| step | frame | x | y | z | range x | range y | range z |
|---|---|---|---|---|---|---|---|
| pos-pallet | f-hall | 7.5 | 3.0 | 0.0 | [7.50000000000, 7.50000000000] | [3.00000000000, 3.00000000000] | [0.00000000000, 0.00000000000] |

The denial den-pallet states the same six parameters (x-min = x-max = 7.5, y-min = y-max = 3.0, z-min = z-max = 0.0),
so it addresses the same content (SD-CORE-1).

Tolerance: 1e-12 m absolute (values are stated exactly; no arithmetic is applied).
