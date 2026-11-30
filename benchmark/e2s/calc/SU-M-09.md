# SU-M-09 calculation sheet

Conventions: range [v - k u, v + k u] converted to SI by SI = value x si_factor + si_offset; `convert(value, unit, to)`
gives the value expressed in `to`: SI = value x f_unit + o_unit, result = (SI - o_to) / f_to.

Units: degree-celsius (f 1, o 273.15); kelvin (f 1, o 0: the SI temperature unit); degree-fahrenheit
(f = 0.5555555555555556 = 5/9, o = 255.3722222222222 = 459.67 x 5/9).

## s1 measurements(oven-o2, temperature)
| step | v (degC) | u | k | range degC | range SI (K) |
|---|---|---|---|---|---|
| meas-o2a | 180.0 | 0.5 | 2 | [179.0, 181.0] | [452.150000000000, 454.150000000000] |
| meas-o2b | 182.0 | 0.5 | 2 | [181.0, 183.0] | [454.150000000000, 456.150000000000] |

## s2 convert(range[1] of meas-o2b, kelvin, degree-fahrenheit)
- input value = 456.150000000000 (kelvin)
- SI = 456.15 x 1 + 0 = 456.150000000000
- result = (456.15 - 255.3722222222222) / 0.5555555555555556 = 200.777777777778 / 0.555555555555556 = 361.400000000000
- check: 183 degC x 9/5 + 32 = 361.400000000000 degF

Tolerance: 1e-9 (absolute) for the ranges and the converted value.
