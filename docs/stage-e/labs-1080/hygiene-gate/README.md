# LABS-1.080 F: hygiene regression gate

`gate.sh` ran the hygiene branch (commit e4fc36d) against unchanged main (9b77344), under the INFRA-1 exclusive
lock and caffeinate, on 2026-12-15 17:11-18:28 UTC (no system sleep in the window):

| Check | main 9b77344 | hygiene e4fc36d |
|---|---|---|
| Freezes (all 10, before and after) | — | ok |
| E1 original | 267/272 | 267/272 |
| E1 revised | 272/272 | 272/272 |
| E2 under e2-r2 | 191/192, 0 unattributed | 191/192, 0 unattributed |
| e2s under e2-r2 | 29/29 | 29/29 |
| Test suite, 4 configurations | — | 1,983 passed in each |

**Zero observable semantic differences** (`compare.py`, output `compare.txt`): every one of the 229 E2 and 31 e2s
result records is identical on everything except timing (correctness, failures, wrong fields, evidence scores,
agreement, r1 view, attribution, concealment, and the ids cited per evidence role), with one normalisation: ids of
unnamed attestations are minted afresh on every load, so they are compared by role and count, not by value. E1
results are identical on all non-timing fields.
