# Allocation: assignment A (spatial, measurement and alias-aware readers)

| # | Question | Group | Boundary covered | Family | Reader(s) | Fixture |
|---|---|---|---|---|---|---|
| A1 | SU-F-01 | competency | `poses`: position statements in two different frames at t; both reported | F | poses | e2s-a-spatial |
| A2 | SU-F-02 | competency | `poses`: position disputed by an accepted denial from another attester | F | poses | e2s-a-spatial |
| A3 | SU-F-03 | competency | `poses` over time: a position ended before t beside one holding at t | F | poses | e2s-a-spatial |
| A4 | SU-M-01 | competency | `calibration_status`: certificate in force at t | M | calibration_status | e2s-a-calib |
| A5 | SU-M-02 | competency | `calibration_status`: accepted certificate not yet effective at t | M | calibration_status | e2s-a-calib |
| A6 | SU-M-03 | competency | `calibration_status`: certificate denied by an accepted denial | M | calibration_status | e2s-a-calib |
| A7 | SU-M-04 | targeted B-DI-30a | generic stated value (attest of has-quality, no record) in a non-SI unit, listed by `measurements` in the SI unit | M | measurements | e2s-a-meas |
| A8 | SU-M-05 | targeted B-DI-30b | calibration reference check of a measurement whose activity has no accepted time | M | measurement_calibration | e2s-a-meascal |
| A9 | SU-M-06 | targeted B-DI-34 | `measurement_calibration`: uncertain start window crosses a gap between two certificates | M | measurement_calibration | e2s-a-meascal |
| A10 | SU-M-07 | targeted B-DI-34 | as A9, window crosses the start of an accepted denial | M | measurement_calibration | e2s-a-meascal |
| A11 | SU-M-08 | targeted B-DI-24 | `measurements` asked by an alias under an established same-as link | M | measurements | e2s-a-meas |
| A12 | SU-F-04 | targeted B-DI-24 | `poses` asked by the alias, position stated under the canonical name | F | poses | e2s-a-spatial |
| A13 | SU-X-01 | targeted B-DI-24 | `holds` asked by an alias, content stated under the other name | X | holds, holds | e2s-a-alias |
| A14 | SU-X-02 | targeted B-DI-24 | ID-5: the alias's own link is in a component with an accepted denial; nothing merged | X | holds, holds | e2s-a-alias |
| A15 | SU-M-09 | competency | two-step plan: `measurements` then `convert` of a selected measurement's range (selector by step name) | M | measurements, convert | e2s-a-meas |
