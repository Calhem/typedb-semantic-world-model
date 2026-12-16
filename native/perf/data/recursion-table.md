| nodes (depth) | run | production | parts_at (audit) | parts_at1 | **parts_at2** | parts_atd | rows + client |
|---|---|---|---|---|---|---|---|
| 3 (2) | overnight (load 3-4) | 8 / 11 | 38 / 42 (first 244) | 7 / 11 (first 28) | 5 / 8 (first 24) | 8 / 8 (first 25) | 3 / 10 (first 30) |
| 3 (2) | rerun (load 5-6.5) | 8 / 8 | 44 / 71 (first 280) | 8 / 18 (first 28) | 6 / 11 (first 27) | 7 / 13 (first 31) | 11 / 13 (first 29) |
| 7 (3) | overnight (load 3-4) | 9 / 10 | 110 / 131 (first 793) | 17 / 25 (first 43) | 11 / 16 (first 31) | 11 / 28 (first 30) | 6 / 11 (first 26) |
| 7 (3) | rerun (load 5-6.5) | 12 / 16 | 120 / 155 (first 675) | 18 / 21 (first 44) | 11 / 15 (first 32) | 11 / 21 (first 33) | 6 / 10 (first 28) |
| 15 (4) | overnight (load 3-4) | 11 / 11 | 301 / 388 (first 2122) +99 MiB | 42 / 50 (first 80) | 32 / 47 (first 45) | 22 / 36 (first 45) | 11 / 15 (first 39) |
| 15 (4) | rerun (load 5-6.5) | 10 / 11 | 294 / 305 (first 1527) | 47 / 61 (first 75) | 23 / 32 (first 47) | 24 / 42 (first 56) | 10 / 19 (first 40) |
| 31 (5) | overnight (load 3-4) | 24 / 28 | 2447 / 3410 (first 6371) +810 MiB | 109 / 118 (first 183) | 47 / 60 (first 74) | 49 / 68 (first 76) | 21 / 30 (first 44) |
| 31 (5) | rerun (load 5-6.5) | 25 / 47 | 2038 / 2212 (first 2670) +103 MiB | 103 / 126 (first 197) | 47 / 56 (first 72) | 52 / 65 (first 84) | 20 / 27 (first 41) |
| 63 (6) | overnight (load 3-4) | 40 / 41 | **OOM at 2 GB** | 255 / 354 (first 979) | 107 / 153 (first 140) | 107 / 138 (first 141) | 41 / 51 (first 60) |
| 63 (6) | rerun (load 5-6.5) | 37 / 57 | **OOM at 2 GB** | 261 / 318 (first 821) | 105 / 134 (first 124) | 107 / 131 (first 135) | 53 / 66 (first 59) |
