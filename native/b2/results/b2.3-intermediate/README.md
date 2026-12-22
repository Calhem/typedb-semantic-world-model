# B2.3 intermediate baseline (2026-12-22)

Results of the four B2.3 readers **before** dispute counting and rank selection moved into TypeDB. Kept as the point
of comparison for the final implementation; the code is the commit that adds this folder.

| Build | Questions | Different from production | Timing |
|---|---|---|---|
| canonical (`b23-b2.3-canonical-*`) | 8,105 | 0 | valid: mains power, no sleep |
| shared (`b23-b2.3-shared-*`) | 8,105 | 0 | batches 1-9 valid; the 12 files ending `-battery` (batches 10-13, 22 worlds) ran partly on battery, so only their answers count |

`questions/` holds the 76 worlds' questions. `*-batches.jsonl` holds memory per batch.
