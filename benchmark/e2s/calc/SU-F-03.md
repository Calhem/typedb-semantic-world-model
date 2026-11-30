# SU-F-03 calculation sheet

Reader: `poses` (ranges are reported as stated, PO-5; no conversion, no derivation).

Formula: a `position` step coordinate given as an exact number v is the range [v, v] (fixture-format `position`:
"each a number, exact, or [lower, upper]"; poses output table: lower = upper for exact).

| step | frame | interval | x | y | z | holds at T8? |
|---|---|---|---|---|---|---|
| pos-cart-1 | f-hall | [T2, T6) | 1.0 | 1.0 | 0.0 | no (half-open, ended at T6) |
| pos-cart-2 | f-hall | [T6, until superseded) | 9.0 | 1.0 | 0.0 | yes |

Result: one entry, x [9.00000000000, 9.00000000000], y [1.00000000000, 1.00000000000], z [0.00000000000, 0.00000000000].

Tolerance: 1e-12 m absolute (values are stated exactly; no arithmetic is applied).
