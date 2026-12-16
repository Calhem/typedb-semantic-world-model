| form | names | cases answered | first p50 (max) ms | warm p50 (median of cases) ms | warm p95 (max) ms | correct | failures |
|---|---|---|---|---|---|---|---|
| A-audit | 5 | 12/12 | 1540 (17654) | 1453 | 15129 | all | - |
| A-audit | 10 | 4/12 | 2735 (7292) | 2565 | 8973 | all | 8 not run (audit measured at n <= 10 only) |
| A-audit | 20 | 0/12 | - | - | - | - | 12 not run (audit measured at n <= 10 only) |
| A-audit | 40 | 0/12 | - | - | - | - | 12 not run (audit measured at n <= 10 only) |
| B-tally | 5 | 12/12 | 51 (181) | 49 | 99 | all | - |
| B-tally | 10 | 12/12 | 185 (329) | 179 | 385 | all | - |
| B-tally | 20 | 6/12 | 235 (472) | 222 | 438 | all | 1 TL-P-8 panic, 5 not run (after a failure at this size) |
| B-tally | 40 | 0/12 | - | - | - | - | 12 not run (after a failure at this size) |
| C-rows | 5 | 12/12 | 13 (46) | 12 | 23 | all | - |
| C-rows | 10 | 12/12 | 25 (85) | 24 | 43 | all | - |
| C-rows | 20 | 12/12 | 40 (71) | 32 | 65 | all | - |
| C-rows | 40 | 12/12 | 64 (143) | 56 | 114 | all | - |
| D-bounded | 5 | 12/12 | 159 (306) | 147 | 610 | all | - |
| D-bounded | 10 | 12/12 | 2070 (4735) | 1703 | 4537 | all | - |
| D-bounded | 20 | 4/12 | 6164 (8158) | 5781 | 8128 | all | 1 OOM, 7 not run (after a failure at this size) |
| D-bounded | 40 | 0/12 | - | - | - | - | 12 not run (after a failure at this size) |
| M-material | 5 | 12/12 | 77 (299) | 76 | 312 | all | - |
| M-material | 10 | 12/12 | 467 (1741) | 461 | 2164 | all | - |
| M-material | 20 | 12/12 | 1120 (5627) | 991 | 5896 | all | - |
| M-material | 40 | 12/12 | 7749 (19227) | 7896 | 19372 | all | - |
