# B2.3 final comparison (2026-12-23)

Native readers against production run live, on the code committed with this folder. 76 worlds, four per batch, fresh
data each batch, mains power. Steps interrupted by battery power were discarded and repeated (`invalid` in the campaign
records). Records: `../campaign-b2.3-{compare,canonical,shared}.json`, all complete.

| Reader | Questions | Different, canonical | Different, shared |
|---|---|---|---|
| `value_at`, `value_of`, `facts_about`, `history` (`b23-*`) | 8,105 | 0 | 0 |
| `judgement` (`b22-*judgement*`) | 8,974 | 0 | 0 |
| `holds` (`b22-*holds*`), smaller recheck | 1,427 | 0 | not run |
| `visible`, `identity` (`b21-*`), smaller recheck | 384 | 0 | not run |

`../b23-edges.json`: 558 questions on edge worlds written for this step, 2 different, both the registered production
discrepancy PD-1.

## `judgement`: three versions, same 16 worlds (`b22-b2.3-compare-*`)
Order rotated per batch, 2,555 questions each, 0 different in all three. Canonical build.

| Version | Median | Slowest 5% | Total time | Peak memory per batch, MB | Mean peak |
|---|---|---|---|---|---|
| A: B2.2 | 111 ms | 455 ms | 405 s | 1,048 / 1,223 / 1,093 / 1,016 | 1,095 |
| B: stopped on 2026-12-22 | 112 ms | 507 ms | 426 s | 1,302 / 1,342 / 1,272 / 1,463 | 1,345 |
| C: this commit | 86 ms | 386 ms | 329 s | 1,279 / 1,309 / 1,418 / 1,179 | 1,296 |

C is faster than both. It does **not** return memory to the B2.2 level: its mean peak is 18% above A and 4% below B, and
in batch 3 it is above B.
