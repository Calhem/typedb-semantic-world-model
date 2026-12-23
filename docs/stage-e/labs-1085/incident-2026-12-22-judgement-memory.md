# Incident 2026-12-22: `judgement` recheck stopped by the memory watchdog, and first reported as finished

**Status: the comparison is complete, in batches of four worlds. The extra memory remains.** Nothing retained was
affected.

## What happened (UTC)
| Time | Event |
|---|---|
| 14:00:27 | The final comparison starts on the disposable server `wm-b2-mem` (2.5 GiB): value, facts and history readers, then `judgement`, then the shared build, then a `holds` regression. |
| 14:27:54 | The first part ends: 8,105 questions, 0 different. `judgement` starts, in batches of 8 worlds. |
| 14:45:47 | The Mac changes to battery power. |
| 14:51:56 | Batch 7 of 10 reaches 2,149 MB; the soft limit is 80% of 2,684 MB (2,147 MB). The watchdog stops the comparison (exit 143). The server is not killed and keeps running. |
| 14:52 | The next stage (memory and recovery checks) has been started by mistake. It is stopped before it measures anything. |

The shared-build comparison and the `holds` regression never ran.

## Memory, against B2.2 (same worlds, same batches, fresh server each)
| Batch | B2.2, MB | This run, MB | Change |
|---|---|---|---|
| 1 | 1,443 | 1,678 | +16% |
| 2 | 1,633 | 1,985 | +22% |
| 3 | 1,475 | 1,420 | -4% |
| 4 | 1,369 | 1,509 | +10% |
| 5 | 1,190 | 1,382 | +16% |
| 6 | 1,565 | 1,742 | +11% |
| 7 | 1,888 | 2,149 | +14%, stopped |

- **Established:** the changed query uses more memory than the B2.2 query on the same work.
- **Controlled comparison (2026-12-23, 16 worlds, `native/b2/results/b2.3-final/`):** mean peak 1,095 MB for B2.2, 1,345 MB
  for the stopped query, 1,296 MB for the simplified one. The increase is confirmed and simplifying removed little of it.
- **Suspected:** the parts added to the query. Which of them holds the memory is not established.

## Why it was reported as finished
- `batch.sh` stopped correctly and returned a failure. The script around it also returned a failure.
- The command that started that script ended with a second command (`tail`, to show the last lines), and a shell reports
  the exit status of the last command. The run was therefore announced as "completed (exit code 0)".
- Two harnesses had the same weakness: `stress.py` and `memcompare.py` returned success whatever they had recorded, and
  the gate script passed their output through a pipe, which hides the exit status.

**Correction:** `native/b2/harness/campaign.py`. A run is complete only when every planned step has been checked against
its own result file; anything else, including a run that was killed, reads as incomplete. See `b2.3.md`.

## What was not affected
- `wm-typedb`: running, not killed for memory, start time unchanged (2026-12-18 16:23:36).
- The 14,144 answers completed before the stop: all equal to production. They are in `native/b2/results/b2.3-moved/`.
