## 3. Resource and performance items (TL-P-4 to TL-P-7)

### Measurement conditions
- **Server.** The crash server, `wm-e3-crash`: TypeDB 3.14.1, same digest, 2 GB memory cap. It was used because these
  function libraries contain TL-P-1 shapes and may panic on first execution. No panic occurred in any timed or
  warm-up run.
- **Client.** HTTP, Python standard library, one read transaction per request. The times are client wall time
  (transaction open, execution, serialisation).
- **Isolation.** Every timed run held the machine-wide timing lock (exclusive use of the machine's TypeDB servers),
  with `caffeinate`. The perf batch ran from 09:19 to 09:48 UTC and the breakdowns from 09:49 to 09:53. No
  Sleep/Wake event overlapped (`pmset` log, last Wake at 08:58).
- **Load.** Single client, a laptop (10 cores) running Docker Desktop.
- **Datasets.** Each is a fresh database loaded from `perf/data/<set>/schema.tql` + `data.tql`:
  - the generators were the audit's (`provenance/build_perf.py`);
  - the schema export includes the functions;
  - per-set sizes are in `perf/data/<set>/counts.json`.
- **Passes.** One warm-up pass, which is the first execution and is reported separately, then the measured passes.
- **Answers.** Row counts were identical across passes for every group (66 groups checked).
- **Reproduce:** `python3 -I tools/perf_run.py --url ... --schema perf/data/X/schema.tql --data perf/data/X/data.tql --plan perf/plans/P.json`.
- **Python times** are quoted from the audit (`<repo>/docs/stage-e/labs-1079/audit/`); they need the USWM library and
  were not re-measured.

### 3.1 (a) Native question context, exp3: slower than the Python reader
- **Question.** One "question context" (perspective, knowledge time, valid time) answered natively with 6 queries
  over the epistemic library (`judged`, `deciding`, `is_usable`, ...) and the production functions (`parts_at`,
  `slot_values`, `slot_conflicts`, `excluded_by`).
- **Data:** 27 entities, about 178 relations, about 1,040 ownerships (40 located-at and 45 part-of attestations,
  30 acceptances, 8 ends).
- **Plans:** `perf/plans/exp3-context-s11.json`, `-s12.json` (2 seeds × 20 contexts).

| | median | p95 | n |
|---|---|---|---|
| native, seed 11 | 1,382 ms | 2,991 ms | 60 |
| native, seed 12 | 2,071 ms | 3,366 ms | 60 |
| native, both | **1,840 ms** | 3,277 ms | 120 |
| audit (driver, 2026-12-15) | 2,137 ms | | 40 |
| Python reader, same answers (audit) | 605 ms | | 40 |

Per query, for seed 11, system, knowledge time "now", t = 7 (`perf/plans/exp3-breakdown-*.json`, n = 5):

| Query | Median |
|---|---|
| `excluded_by` | **1,986 ms** |
| `parts_at` (recursive) | 815 ms |
| `slot_conflicts` | 350 ms |
| `slot_values` | 114 ms |
| `judged` | 96 ms |
| `deciding` | 17.5 ms |

`excluded_by` has three `not { ... }` over function streams, one of them over `slot_conflicts`.

### 3.2 (b) Identity closure, exp2: TL-P-7 first-execution cost
- **Question.** `same_class` for all 10 names in one query: a recursive `reach` over `linked`, with an
  `in_conflict` check.
- **Data:** 13 entities, about 79 relations, about 345 ownerships (12-14 same-as links, 40 attestations).
- **Plan:** `perf/plans/exp2-identity.json` (6 seeds × 4 perspective/knowledge-time cases).

| | median | p95 | max | n |
|---|---|---|---|---|
| warm, all seeds | **4,305 ms** | 24,893 ms | 37,520 ms | 72 |
| audit (driver) | 7,746 ms | | 31,932 ms | 24 |
| **first execution** (warm-up pass) | | | **291,377 ms** | 24 |

- **First executions.** The first execution of the same query text on a fresh database took 54.8, 56.8, 135.6, 252.0
  and 291.4 s for the slow cases, against 6-37 s warm. Logs: `perf/results/timings.jsonl`, records with
  `"warmup": true`.
- **Breakdown** (seed 3, system, now; n = 3):

  | Query | Median |
  |---|---|
  | `link_state` (all links) | 229 ms |
  | `linked` (all names) | 171 ms |
  | `reach` (all names) | 1,163 ms |
  | `in_conflict` (all names) | 2,400 ms |
  | `same_class` (all names) | **38,120 ms** |

- **The gap.** `same_class` costs about 10× the sum of its parts. Its body calls `in_conflict` in both disjunction
  branches and `component` (which is `reach`) once in each.

### 3.3 (c, d) Measurement comparison PI-10 = TL-P-4: nested negation
- **Question.** Pairwise comparison of the measurements that are in use. The query has two levels of nested
  `not { ... not { ... } }` over condition records, inside a 4-branch disjunction over pairs from a query-local
  function `used()`.
- **Data:** e2-m-length-1, with 59 entities, 182 relations and 954 ownerships.
- **Plans:** `perf/plans/pi10-*.json`; the query is `perf/queries/PI-10-measurement-comparison.tql`.

| | median | p95 | n | first execution |
|---|---|---|---|---|
| q1: pairs + nested negation | **1,157 ms** | 1,192 ms | 15 | 21,781 ms |
| q2: the same function, no pairs | 111 ms | 116 ms | 15 | 173 ms |
| Python reader (audit), whole question | 140 ms | 174 ms | 15 | |

- **Result.** q1 yields 1 row from 2 compared measurements, and costs 10× q2 warm and 126× q2 at first execution.

### 3.4 TL-P-5: memory use of one query over composed negations (resource exhaustion)
- **Query.** `repro/TL-P-5/query.tql`: `wm_judged_neg`, three branches, each consuming `wm_deciding_neg` positively
  and inside `not`, where `wm_deciding_neg` is itself a negation over `wm_kept`.
- **Data:** `nx-lineage`, with 37 entities, 39 relations, about 20 attestations and 3 worlds.
- **Measured** on a fresh process with a 2 GB cap (cgroup `memory.stat` anon; `repro/TL-P-5/result-memory-3.14.1.jsonl`):

  | Step | anon | Time |
  |---|---|---|
  | after load | 123 MB | |
  | first run | **1,424 MB** | 2,154 ms |
  | second run | 1,449 MB | 692 ms |
  | after deleting the database | 1,449 MB | |

  An earlier run on a server that already held memory from other work answered in 10,027 ms.
- **Not reproduced: the OOM kill itself.** The pin agent observed it twice (I-1, I-2): `OOMKilled=true` at a 2.5 GB
  cap, with `transactionTimeoutMillis 15000` not stopping it.
  - At 1.3 GB per first execution plus retained memory (TL-P-6), an OOM is the expected outcome on a server that has
    already compiled other shapes.
  - We did not observe a query that should have hit the 15 s transaction timeout, so "timeout not enforced" is
    **unverified here**.
- **Classification:** performance and resource problem. Severity: high. 1.3 GB for a query over about 20
  attestations is out of proportion to the data. NEEDS CLARIFICATION on two points:
  - Is the memory per compiled plan expected?
  - Does `transactionTimeoutMillis` bound query compilation and execution?

### 3.5 TL-P-6: memory retained after compilation (F-2)
- **Reproduction:** `tools/memory_retention.py` with `repro/TL-P-6/steps*.json`. It measures cgroup v2
  `memory.stat` anon after each step on a freshly recreated crash-server process.
- **Data and queries:** the same data and library as TL-P-5, with the BR-01 queries (`wm_holds_answer` and others).
- **Clean run** (09:48-09:49 UTC, `repro/TL-P-6/result-recreate-3.14.1.jsonl`):

  | Step | anon MB |
  |---|---|
  | fresh process | 80 |
  | database, schema (57 functions) and data committed | 119 |
  | BR-01 part 0, first run (1,224 ms) | **572** (+453) |
  | the same, second run (161 ms) | 580 |
  | database deleted | 583 |
  | 20 s later | 577 (**not released**) |
  | the same database recreated and reloaded | 590 |
  | BR-01 part 0 on it, first run (1,031 ms) | **1,310** (+720) |
  | second run | 1,324 |
  | database deleted | 884 |
  | 20 s later | 884 |

- **Longer run** (`repro/TL-P-6/result-3.14.1.jsonl`): memory values only. The machine slept between steps, so its
  latencies are not reported.

  | Step | anon MB |
  |---|---|
  | part 3 ×3 | 146 / 148 / 146 (stable) |
  | part 2 ×3 | 187 / 188 / 194 |
  | part 0 ×3 | 860 / 780 / 872 |
  | part 0 with another time constant | 877 (no growth) |
  | schema commit of one trivial function | 896 |
  | part 0 again | **1,404** (+508: recompiled, old memory kept) |
  | database deleted | 1,415 |
  | 30 s later | 1,407 |

- **Observed.**
  - The first execution of a query shape costs hundreds of MB, and repeats and new constants add nothing.
  - A schema commit forces recompilation, and the new allocation adds to the old one.
  - Deleting the database releases nothing in one case and part of it (about 440 MB) in another.
  - The memory is not returned within 20-30 s of idling.
  - Sequences like this OOM-killed a 1.5 GB server in the pin agent's runs (I-5..I-7).
- **Classification:** resource problem. It is possibly a cache without eviction, or allocator retention (freed but
  not returned to the OS). Severity: high for a long-running server whose schema functions evolve.
  NEEDS CLARIFICATION: is the plan or function cache bounded, and is it keyed per database and schema version?

### 3.6 TL-P-7: first-execution cost
- **Observed.** The first execution of a function-heavy query on a fresh database is often far slower than later
  runs:

  | Query | First | Warm |
  |---|---|---|
  | `same_class` | up to 291 s | 6-37 s |
  | PI-10 q1 | 21.8 s | 1.16 s |
  | BR-01 part 0 | 1.2-1.4 s | 0.16-0.24 s |

- **Connection to TL-P-6.** The same first executions allocate the retained memory, so the first-run cost and the
  memory growth are probably the same mechanism.
- **Suspected cause, not shown.** Planning or compilation of nested function calls (each function body planned per
  call site and per binding mode), which would also explain why repeats with other constants are cheap.
- **Classification:** performance problem. Severity: medium-high. A native service would need warm-up after every
  start and schema change. NEEDS CLARIFICATION.

### 3.7 What is known and what is suspected about the cost
**Known (measured).**
- Cost grows with the composition of functions under negation, not with data: the datasets have 13-60 entities.
- Removing one negation level (PI-10 q2) or the pairwise join cuts the cost about 10×.
- In exp2 the composed `same_class` costs about 10× the sum of its parts.
- First executions are 5-120× slower than warm ones, and they allocate 0.4-1.3 GB that stays allocated.
- Every warm answer is identical across passes.

**Suspected.**
1. **Repeated evaluation.** A function called in several branches or under `not`, with the same arguments, is
   evaluated per call site and per outer row. We saw no sign of sharing or tabling across call sites, which fits
   `same_class` and `excluded_by`.
2. **Recursion.** `reach` re-derives link states for every step of the recursion (`judged` per link per level).
3. **Negation.** A negation over a function stream is evaluated per outer binding.
4. **Planning.** Compilation per call site and binding mode drives the first-execution cost and the memory (TL-P-6,
   TL-P-7).

All four need engine-side confirmation: the HTTP API does not expose plans or profiles.
