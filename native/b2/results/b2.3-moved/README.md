# B2.3 with the decisions moved into TypeDB, first form (2026-12-22)

Results of the readers after dispute counting, rank selection and the names of judgements moved into TypeDB, on the
canonical build, against production run live. The code is commit cc4028f plus `as-compared.patch` (kept as a file because
its `judgement` query was replaced before it was committed: see the incident below).

| Reader | Questions | Different | State |
|---|---|---|---|
| `value_at`, `value_of`, `facts_about`, `history` (`b23-*`) | 8,105 | 0 | **complete**: 76 worlds, 13 batches of 6, mains power, no sleep |
| `judgement` (`b22-*`) | 6,039 | 0 | **incomplete**: 6 of 10 batches (48 worlds). Batch 7 was stopped by the memory watchdog at 80%; its questions are not counted |

`*-batches.jsonl` holds memory per batch; the last line of the judgement file is the stopped batch. From 14:45:47 UTC the
machine was on battery, so times in `judgement` batch 6 (its last minute) do not count.

Record: `docs/stage-e/labs-1085/incident-2026-12-22-judgement-memory.md`.
