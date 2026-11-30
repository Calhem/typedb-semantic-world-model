# SU-M-04 calculation sheet

Conventions: SI = value x si_factor + si_offset (fixture-format `define_unit`); measurement range [v - k u, v + k u]
converted to SI (fixture-format `measure`); `has-quality` content reported in the SI unit (contracts §0.12; ME §2).

Units: gram si_factor 0.001, si_offset 0; kilogram si_factor 1, si_offset 0.

## stmt-c12 (statement, attest of has-quality in grams)
- lower = 1480.0 g -> 1480.0 x 0.001 = 1.48000000000000 kg
- upper = 1520.0 g -> 1520.0 x 0.001 = 1.52000000000000 kg
- range = [1.48000000000000, 1.52000000000000]

## meas-c12 (measurement)
- v = 1.512 kg, u = 0.004 kg, k = 2; k u = 0.008
- lower = 1.512 - 0.008 = 1.50400000000000 kg; upper = 1.512 + 0.008 = 1.52000000000000 kg (factor 1)
- range = [1.50400000000000, 1.52000000000000]

Tolerance: 1e-9 kg absolute (floating-point conversion only).
