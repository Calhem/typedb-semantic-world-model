# Incident: the retained server was killed for memory (2026-12-17), restart and verification (2026-12-18)

Status: **closed.** The owner approved the restart. The retained server `wm-typedb` (TypeDB CE 3.14.1, 127.0.0.1:1735) is
running again with its configuration unchanged: no memory limit, restart policy `no`, the same image and data volume.
Nothing was repaired, migrated or modified.

## 1. What happened

| Time (UTC, 2026-12-17) | Event | Source |
|---|---|---|
| 13:47:00 | test server `wm-e3-dev` (1.5 GB limit) killed for memory | container record at the time (`oom=true`, exit 137); Docker VM log |
| **14:36:43-44** | **retained server `wm-typedb` (no limit) killed for memory** | its container record: `OOMKilled=true`, exit 137, finished 14:36:44; VM log out-of-memory event 14:36:43 |
| 14:44:23 | an out-of-memory kill in the VM | VM log; the process is not named |
| 14:59:42 | a test server killed for memory during a B1 run | container record at the time (`oom=true`) |
| 21:21:56 | an out-of-memory kill in the VM, in the window of R-1 (§3) | VM log; the process is not named |

From 13:01 to 14:59 I ran B1 stability and out-of-memory tests on four test servers (`wm-e3-dev` 1.5 GB, `wm-e3-heap`
2.5 GB, `wm-e3-crash` 2 GB, `wm-e3-typedb` 2.5 GB). Their memory limits added up to 8.5 GB, more than the 7.75 GB of
Docker's virtual machine (VM), which every project on this Mac shares. The retained server had no limit of its own.

**Established.** The retained server was killed for memory at 14:36:44 while my experiments were running. My statement in
the B1 report that it "was never touched" was wrong in effect.

**Established by reasoning.** A container without a limit can only be killed for memory when the VM as a whole runs out,
and the kernel then picks a process to kill. The experiments' limits allowed them to use more memory than the VM had.

**Probable, not established.** The VM ran out because of the test servers I was loading at that moment. The VM log
records that a kill happened, not how much memory each container used at the time.

**Not known.** The Docker event history that would name the container of each kill no longer goes back to 2026-12-17.

## 2. Evidence preserved before the restart
Outside every repository, in a private folder (`<home>/Desktop/TypeDB/wm-private/incident-2026-12-17-oom/`):
- the retained server's container record (`docker inspect`) and its complete server log, 184 lines (no panic, no error);
- the container records of the four test servers;
- Docker Desktop's VM and backend logs for 2026-12-17, and the 34 out-of-memory events extracted from them;
- the Mac's sleep and wake record for 2026-12-17; Docker's memory and container state on 2026-12-18;
- **a complete copy of the data volume** in a new Docker volume, `wm-typedb-data-backup-20261218-pre-restart`, with
  SHA-256 checksums of all 1,175 files before the restart. The copy is identical to the original.

## 3. Reconciliation with the unexplained server stop (R-1)
R-1 is the B1 test server (`wm-e3-typedb`, 2.5 GB limit) that stopped on 2026-12-17 after the eight-client test had taken
it to 2,491 of 2,560 MB. It is a different server, a different time and a different kind of kill from this incident.

| | This incident (I-1) | R-1 |
|---|---|---|
| Server | retained `wm-typedb`, no limit | test server `wm-e3-typedb`, 2.5 GB limit |
| Time | 14:36:44 | between 21:19:39 and 21:28:21 |
| Out-of-memory kill recorded in the VM | 14:36:43 | **21:21:56 (newly found)** |
| Container record | `OOMKilled=true`, exit 137 | lost: I restarted the server at 21:28:21 before reading it |
| Engine panic in the log | none | none |
| Classification | **established** out-of-memory kill | **probable** out-of-memory kill at its own limit; not established |

So the new evidence makes memory the probable cause of R-1, but the process killed at 21:21:56 is not named, so it stays
unconfirmed in the register. Neither event is evidence of an engine defect. Both are recorded as such in
`docs/stage-e/labs-1084/typedb-findings-register.md` (R-1 updated, I-1 added).

## 4. Restart and recovery
- Started 2026-12-18 16:23:38 UTC (`docker start wm-typedb`). Ready in about 2 seconds. The log has 31 lines: the normal
  start banner only. No warning other than the usual TLS notice, no error and no recovery messages.
- **Files after the restart and all the checks below** (`retained-verification/data-files-before-after.json`): the same
  1,175 files, none added or removed. 80 changed, and every one is a storage engine text log named `LOG` (one per
  storage partition, rewritten on opening). **No data, write-ahead log or checkpoint file changed.**

## 5. Read-only verification of the databases
Every check used read transactions only: no definitions, no `with fun` queries, nothing written. The scripts and
outputs are in [retained-verification/](retained-verification/).

**Which databases.** The server holds 15 databases, the set described as "the 15 retained databases" in the LABS-1.079
review: 14 reference, probe and evaluation databases, plus the test database `wm-test-r243412f6f3e6-a2a5030464`, which
earlier runs left behind and do not delete.

| Check | Baseline | Result |
|---|---|---|
| Production compatibility check (`worldmodel.compatibility.assess`): module records, types, and the stored schema against the schema the library defines for those modules | the library's own expected schema | **15 of 15 compatible; 0 schema differences in any database** |
| Module versions, functions, attestation counts, time and migration records per database (SQ-4 script) | `labs-1080/decisions/sq4_retained_generations.out` (2026-12-16) | **identical for all 15**. One baseline line has no database: see below |
| Every proposition's identifier recomputed from its key (D-5 script): 2,257 propositions in 14 databases | `labs-1080/decisions/d5_identifiers.out` (2026-12-16) | **identical**: none missing, none different |
| Every equal-ended attestation, field by field (DI-33 script): 60 records in 12 databases | `di33-compatibility-prerequisites/equal-ended-all-retained.out.json` | **identical** |
| Raw TypeQL queries recorded with their rows in the reference-world documents (`docs/core-0.4/*-output.md`) | the rows printed in those documents | 21 identical. 4 different, all on `wm-reference-gearbox`, whose documents (2026-11-10) are older than the database (rebuilt 2026-11-11): the differences are re-minted record ids and content added in the rebuild. Every document written after its database's last build matches row for row. 11 are for databases that no longer exist under the recorded names |
| Instance census (instances per type, 27,240 in all) and SHA-256 of each schema text | none before; recorded now as the new baseline | recorded |

**One database in a baseline record does not exist: `wm-eval-e2-sup-a-meas-90f39aa9`.** The SQ-4 record of 2026-12-16
lists it, with 22 attestations, but it is not on the server and its files are not in the data volume (checked before
the restart).
- **Established.** It is not one of the retained databases. The D-5 and D-2 records from the same day list the 14
  without it, and the LABS-1.079 count of 15 is matched by the 15 present.
- **Established.** `wm-eval-*` databases are made by the evaluation loader with a random suffix for a single run, and
  dropped when that run ends (`evaluation/loader.py`).
- **Probable, not established.** SQ-4 listed the server while an evaluation run was in progress, so it caught that run's
  temporary database. When it was dropped is not known. The data volume's top folder was last changed at 22:28:42 UTC on
  2026-12-16, the second my B1 test-suite run on this server finished. A test run creates and deletes databases, so
  that time does not show what was deleted.
- No copy of it exists, and none was needed for any record.

**No stored answer snapshot.** The earlier regressions compared 106,752 reader answers against the retained databases,
but kept only the comparison results, not the answers themselves. So the reader-level answers were not compared. The
comparisons above are at the level of records, identifiers, schemas and recorded raw queries.

## 6. Memory budget for every later experiment
Docker's VM has **7.75 GB** and is shared by 12 running containers. None of them has a memory limit: the retained server,
plus 11 containers of other projects using 0.9 GB in all on 2026-12-18. The Mac has 16 GB.

| Part | GB |
|---|---|
| System and Docker | 0.75 |
| Other projects' containers (measured 0.87) | 2.00 |
| The retained server (measured 0.13 idle after the restart) | 1.00 |
| **Experiments: the sum of the limits of all running experiment containers** | **4.00** |

Rules:
1. Every experiment container has a memory limit. Before one starts, `python3 -I native/b2/membudget.py --add <GB>`
   must pass. It sums the limits of the running experiment containers and checks both reserves against measured use.
2. **One memory-intensive run at a time** (load, soak, concurrency, kill or out-of-memory tests), and none of them on
   the retained server. Experiments run on `wm-e3-dev` (1.5 GB) or `wm-e3-typedb` (2.5 GB). Both together use the whole
   4 GB, so a memory-intensive run on one means the other is stopped.
3. Before and after each memory-intensive run, record each experiment container's exit status and `OOMKilled` flag, and
   the retained server's. Any kill stops the work for review.
4. The retained server stays read-only for experiments and keeps its configuration. Giving it a memory limit would
   change it, so that is left to the owner.
