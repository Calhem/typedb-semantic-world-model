# Incident 2026-12-21: experimental test server killed for memory while loading fixtures

**Status: work stopped for review**, under the standing rule that any out-of-memory kill stops the work. Nothing
retained was affected.

## What happened (UTC)
| Time | Event |
|---|---|
| 10:14 | The approved 60-minute endurance run for native `holds` starts on `wm-b2-mem` (2.5 GiB limit). |
| 10:17:00 | I start `wm-e3-dev` (1.5 GiB) in the same command as the budget check, which **refuses** it: 2.5 + 1.5 GiB exceeds the 3.998 GiB budget by 0.002 GiB. I stop it within the same minute; it ran idle, had no load and was not killed. **The check must pass before a server starts; here the start was not conditional on it.** |
| 10:17:10 | I start a smaller test server, `wm-b2-dev` (1 GiB, port 1742), after the check passes: 2.5 + 1.0 = 3.5 GiB. I load two fixture worlds (`nx-constraints`, `e2-f-disputes`) and test the draft native `judgement` on them: 351 questions, 0 different from production after fixes (not committed). |
| about 10:22 | A batch script starts loading six more worlds: `org-offices`, `org-authority`, `nx-lineage`, `x-identity`, `world-nested`, `e2-x-slot-1`. |
| 10:22:27.9 | `wm-b2-dev` passes its 1 GiB limit and is **killed for memory** (exit 137, `OOMKilled` true). Docker's VM log records an out-of-memory kill at 10:22:27.8. |
| 10:22-10:44 | The comparison waits to connect to the dead server. I noticed at 10:44 and stopped my processes. |

## What was not affected
- **`wm-typedb`:** running, not killed for memory, start time unchanged (2026-12-18 16:23:36).
- **`wm-b2-mem`, the endurance run's server:** running and not killed. Its memory limit is its own.
- **Other projects' containers:** none were touched.
- **Docker as a whole:** it did not run out of memory. The kill came from the container's own limit.

## Cause
- **Established:** the 1 GiB limit was too small for eight fixture databases on one server. Loading six of them at
  once pushed it over within seconds. On 2026-12-18 thirteen databases needed about 965 MB, so eight on 1 GiB left
  too little margin for loading.
- **Suspected, not measured:** memory per open database, plus the loader's own validation queries. I took no memory
  samples during this load.

## Effects on results
- **The endurance run** overlapped with light single-client tests on the other server between 10:17 and 10:22. It
  shared the machine's processors with them, so its latency for those five minutes may be slightly higher. Its memory
  and correctness are its own container's.
- **The native `judgement` draft** is not committed. It is saved outside the repository, so that only validated work
  goes into the branch.
- **The fixture mapping** (`native/b1/results/databases.json`, not tracked) was restored to the endurance server's
  databases.

## Evidence
`native/b2/results/incidents/2026-12-21-b2dev-oom/`: container state and the server log. The server log has no
panic; it ends at "Ready" and its hardware line.

## Proposed rule changes (for the owner)
1. Start a test container only when the budget check passes, in one conditional step. A start in the same command as
   the check is not enough.
2. When loading fixtures for tests, use at least 1.5 GiB, and load at most 4 worlds per batch on servers under 2 GiB.
   Record the container's memory after loading.
