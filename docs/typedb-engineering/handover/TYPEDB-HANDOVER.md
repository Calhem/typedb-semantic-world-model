# TypeDB 3.14.1: engineering handover from the USWM native-semantics work

Revision 7, 2026-12-21 (LABS-1.085). New in this revision: R-10 is raised to a **high-priority driver correctness
defect**, with a standalone regression test that fails on 3.14.0 (12 of 20 interrupted reads returned partial answers
without an error), and controls showing that closing a transaction, a transaction timeout, and stopping or killing the
server raise instead (§3.13).

Revision 6, 2026-12-21 (LABS-1.085). New in this revision: concurrent memory of a complete native reader compared with
the Python reader under the same workload, with live and allocator-kept memory separated (§3.12), and a driver item:
closing the Python driver during a read ends the result early without an error (§3.13).

Revision 5, 2026-12-17 (LABS-1.083). New in this revision: multi-stage function bodies are documented with a generic,
runnable example (§3.11), and the cost of relying on plain function calls alone is measured on real questions, where first-run times of the same question varied by up to 180 times (§3.11).

Revision 4, 2026-12-16 (LABS-1.082), for the TypeDB core team. New in this revision: how the problem of §3.8 was avoided
in a complete function library, and one planner observation (§3.10). Everything else is as in revision 3.

Revision 3, 2026-12-16 (LABS-1.081). It replaces v1 (2026-12-15, TL-P-1 only) and v2
(2026-12-16). New in this revision: the memory findings TL-P-5 and TL-P-6 are explained and re-classified (§3.4, §3.5),
repeated function evaluation is documented as an optimisation opportunity with a generic reproduction (§3.8, TL-P-9),
and some suspected causes from v2 are withdrawn (§3.7).

**About USWM.**
- USWM is a bitemporal, multi-perspective world-model ontology: attestations with acceptance, supersession,
  uncertain validity intervals, perspectives, branching worlds and identity (same-as) closure.
- It aims to run its semantics as TypeDB functions, not as client code.
- This handover lists what blocked or slowed that on TypeDB CE 3.14.1. Every item has a self-contained reproduction
  that needs only Python 3.9+ (standard library, HTTP API) and a **disposable** TypeDB server.
- Optionally, the official `typedb-driver` can be used to import the binary exports.

## 0. Summary
1. **TL-P-1, a server panic (CONFIRMED engine defect, critical).**
   - **Panic:** `internal error: entered unreachable code` at `executor/instruction/checker.rs:485:83`, and in a second
     form at `:493:83`.
   - **Effect:** a read query terminates the server process.
   - **Minimal reproduction:** a 10-line schema (one entity, one attribute, one function with a disjunction
     containing a negation), one instance, and a query that consumes the function and negates the same function.
   - **Rate:** 40% of first executions on a fresh database; 0% once the query has answered in that server process.
   - **Supported avoidance:** count instead of negation, or write the negated pattern out (0/800 per rule).
   - **Corrections to earlier reports:** `with fun` and has-constraints are not needed to trigger it.
2. **Repeated function evaluation (TL-P-9, new): a potential TypeDB optimisation opportunity.**
   - Ordinary (non-recursive) function calls are evaluated again at every call site and for every row, even with equal
     arguments. With nested functions, time and memory grow as calls-per-function to the power of the depth.
   - **Generic reproduction, three items in the database:** functions nested 9 deep, each calling the previous one in
     three places, need 0.9 s and 1.3 GB; 10 deep kills a 2.5 GB server.
   - **The engine already has the remedy for recursive functions.** Adding one redundant self-recursive branch to each
     function leaves the answers unchanged (64 of 64) and brings depth 9 down to 7 ms and 15 MB resident in total.
   - This explains most of TL-P-4 and TL-P-5, and the memory peaks behind TL-P-6.
2b. **Memory (TL-P-5, TL-P-6): re-classified.** The memory that "stays" after a query is **allocator retention** of
   that peak: the program has freed it, glibc has not returned it to the system. The plan cache is bounded, we found
   no unbounded growth in sequential use, and **we found no memory leak**. The real problem is the size of the peak.
   Concurrent queries need it at the same time: 8 parallel clients OOM-killed a 2.5 GB server. First executions are
   also slower than later ones (TL-P-7).
3. **Performance of composed functions (TL-P-4 and the exp2/exp3 measurements).**
   - Native answers are correct (0 differences in about 6,900 comparisons) but often slower than the Python reader:
     - a question context: 1.84 s against 0.6 s;
     - nested negation: 1.16 s against 0.14 s;
     - identity closure: a 4.3 s median, with a 25 s p95.
   - The composed function costs about 10× the sum of its parts. The cause is now identified: see item 2 and §3.8.
4. **Language items TL-1 to TL-9, TL-P-2 and TL-P-3.** All were re-verified on 3.14.1.
   - Most are limitations or questions of intent: lists, cycle-safe value recursion, composite keys, struct literals,
     error messages.
   - Two earlier claims are corrected (TL-3): string `+` and `^ 0.5` exist.
5. **TL-P-8, a second server panic (CONFIRMED engine defect, high).** `immediate_executor.rs:318:51`, index out
   of bounds, when a recursive function is evaluated twice in one conjunction and joined with `is` (§2b, added
   2026-12-16).
6b. **Concurrent memory of a complete native reader (§3.12, new).** The same 400 questions at 1-8 clients: the
   Python reader's server stays near 100 MB. The native reader's grows with the number of clients, to 1.35 GB at 4
   and over 2.15 GB at 8. Most of that is freed memory that glibc keeps: 3-8 times the live heap, returned by
   `malloc_trim`. Why the native reader's live memory (200-600 MB) is larger is **not** established. We do not
   attribute it to TL-P-9 without a demonstration.
7. **Driver item R-10 (§3.13): high-priority correctness defect, confirmed.** typedb-driver 3.14.0 for Python:
   closing the driver while a result is read can end the read early **without an error**, with the ordinary
   `with driver.transaction(...)` pattern. Regression test: 12 of 20 interrupted reads returned between 6,945 and
   39,901 of 40,000 rows as if complete. Closing the transaction, a transaction timeout, and stopping or killing the
   server raised an error instead, every time the read was cut short. A wrong answer can follow.
8. **Positive.** The whole USWM judgement semantics is expressible in TypeQL 3.14.1 functions and gives the same
   answers as the reference implementation. Several operations are 2-4× faster natively, with 1-3 round trips
   instead of 8-128.

The classification table is §6. Package contents are in `README.md`.

## 1. Environment
- **Server.**
  - TypeDB CE 3.14.1 (`GET /v1/version` → `{"distribution":"TypeDB CE","version":"3.14.1"}`).
  - Image `typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`.
  - Default configuration (entrypoint `typedb server --storage.data-directory=/var/lib/typedb/data`, no environment
    overrides, restart policy `no`).
  - Two containers: a "lab" server and a "crash" server, the latter with a 2 GB memory cap
    (`mem_limit`/`memswap_limit`).
- **Host.**
  - macOS on arm64 (`uname -m` = arm64).
  - Docker Desktop 4.96.3, Engine 29.9.2 (linux/arm64), 10 CPUs and 7 GB for the Docker VM.
- **Clients.**
  - TypeDB HTTP API (`POST /v1/query`, one transaction per request) from Python's standard library.
  - Python driver 3.14.0 used only to build and export fixtures.
- **Throwaway server for the reproductions:**
  ```
  docker run -d --name tlp1 -p 127.0.0.1:1729:1729 -p 127.0.0.1:8000:8000 \
    typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680
  ```
  - Credentials are the local defaults `admin` / `password`.
  - After a panic, `docker start tlp1` restarts the same container.
  - For the memory items, add `--memory 2g --memory-swap 2g`.

## 2. TL-P-1: server panic on read queries (`checker.rs:485:83` and `:493:83`). CONFIRMED engine defect

### 2.1 Minimal standalone reproduction (`repro-minimal/`)
```
define
attribute valid-from-latest, value datetime-tz;
entity attestation, owns valid-from-latest;

fun deciding($t: datetime-tz) -> { attestation, boolean }:
  match
    $a isa attestation;
    { not { $a has valid-from-latest $x0; }; } or { $a has valid-from-latest $x1; $x1 <= $t; };
    let $v = true;
  return { $a, $v };
```
```
insert $a1 isa attestation, has valid-from-latest 2026-11-03T09:00:00Z;
```
```
match let $a, $v in deciding(2026-11-10T09:00:00Z);
  not { let $a2, $v2 in deciding(2026-11-10T09:00:00Z); $v2 != $v; };
select $a, $v;
```
- **Shape.** One entity type, one attribute, one schema function (a single disjunction with a negation branch) and
  one instance. There is no `with fun`, no relation and no recursion.
- **Logically**, the `not { }` can never match, because every `$v` is `true`.
- **Correct answer:** 1 row (`$v = true`). Every answered run returned it.
- **Rate.** On the first query after `create database` + schema commit + data commit it panicked in **40 of 100**
  runs (95% CI about 30-50%).
  - Two slightly larger intermediate forms: L8 42 / 100 and L6 45 / 100.
- **Verbatim server log (every panic in this work has this form):**
```
ERROR ThreadId(102) common/logger/log_panic.rs:101: A panic occurred panic.payload="internal error: entered unreachable code" panic.location="executor/instruction/checker.rs:485:83"

thread 'tokio-rt-worker' (1547) panicked at executor/instruction/checker.rs:485:83:
internal error: entered unreachable code
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```
- **Exit and backtrace.** The process exits with code 1; the container is not OOM-killed. No backtrace was captured,
  because the image does not set `RUST_BACKTRACE` and we did not change the container configuration. A backtrace
  from a server started with `RUST_BACKTRACE=1` is the first thing we would ask you to collect.
- **Panic counts.**
  - Crash server after the 03:13 recreate: **156** panics at `:485:83` and **35** at `:493:83` (the latter only from
    the value_at form, §2.6).
    Log: `results/crash-server-log-after-recreate-0316.log`.
  - First session: 77 panics, all at `:485:83` (`repro/TL-P-1/results/crash-server-full.log`).
  - The earlier audit logged 37, and the lab server crashed once (2026-12-15T17:25:55Z) from a schema-functions-only
    form run by another agent.

Run it:
```
python3 -I repro-minimal/run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
  --schema repro-minimal/schema.tql --data repro-minimal/data.tql --query repro-minimal/query.tql \
  --runs 30 --fresh-each-run --restart-cmd "docker start tlp1"
```

### 2.2 The original (full) reproduction (`repro/TL-P-1/`)
- **Data and schema.** The project's fixture `e2-x-core-1`: synthetic data with 32 entities and 4 relations, exported
  with `Database.export_to_file` and also dumped as one TypeQL insert. The full schema has 18 functions.
- **Trigger:** `queries/e3-basis.tql`, a `with fun` over the pilot library `wm_*`, with negation and disjunction over
  it.
- **Rates for e3-basis:**
  - fresh database each run: 24 / 30;
  - one database after the query had answered once: 0 / 100;
  - fresh after a driver `import_from_file`: 2 / 3.
- **Original pilot queries (`.q1` files), fresh databases:**
  - 10 of 12 panicked 5 / 5: PI-02a, 02b, 02d, 03a, 03b, 04a, 04b, 05b, 06a, 06b;
  - PI-02c.q1 and PI-05a.q1 answered 5 / 5;
  - PI-02a.q1 control in the avoidance session: **30 / 30**.

### 2.3 Reduction steps: one element changed at a time, panics / runs on fresh databases
Bisect runs before 17:27 (2026-12-15) were exploratory and run without the lock. The L-series ran under the
machine-wide lock. Files are in `repro-minimal/reduction-early/` and `repro-minimal/reduction/`; logs are in
`repro-minimal/results-*.jsonl`.

| Step | Change from the previous form | Panics / runs |
|---|---|---|
| a0 | e3-basis (full fixture, `with fun`, negation + disjunction, two has after) | 18/30 |
| a1 | drop the has-constraints after the disjunction | 19/30 |
| a2 | keep only `not { f(); $v2 != $v }` (no disjunction, no join branch) | 15/30 |
| a3 | only the positive join `let ... in f(); $v3 != $v` (no negation) | 0/30 |
| a4 | a single call of the function, with has | 0/30 |
| a5 | a single call, nothing else | 0/30 |
| b1 / b2 / b4 | from b0 (= a2 without has, 5/15): drop `wm_members` / `wm_usable` / `not { $c links ... }` | 7/15, 5/15, 3/15 |
| c0 | the function body reduced to `$a isa attestation; let $v in wm_verdict($a,$t)` | 6/15 |
| c1 | `wm_verdict` replaced by its callee `wm_inside` | 6/15 |
| c2 | the function returns a stored attribute instead of a function value | 0/15 |
| c3 | no wrapper: `let $v in wm_verdict($a, t)` in the main query, with the negation over `wm_verdict($a2, t)` | 0/15 |
| m1 | a new 17-line standalone schema (`wm_inside` copied), 2 instances | 11/15 |
| f1 / f2 / f3 | drop the instant branch / the existence branch / both | 7/15, 7/15, 5/15 |
| f4 | drop the `{ not {...} } or {...}` "from" disjunction | 0/15 |
| L0 | m1 with the wrapper as a **schema** function (no `with fun`) | 11/20 |
| L1 | L0 with one instance | 8/20 |
| L2 | flat types, minimal `wm_inside` (two disjunctions, each with a negation branch) | 11/20 |
| L3 | L2 with only the "from" disjunction | 7/20 |
| L4 | L2 with only the "to" disjunction | 0/20 |
| L5 | L2 with an instance that has no attributes | 0/20 |
| L6 | L2 with `attestation` as an entity (no relations) | **45/100** |
| L7 | L6 with the wrapper returning `{ boolean }` only (no concept) | 0/20 |
| L8 | L6 with `wm_inside` inlined into `deciding` (one function) | 11/20, then 42/100 |
| L10 | L6 with the query `$v == true; not { ...; $v2 == false; }` | 6/20 |
| L11 | L8 with only the "from" disjunction | 9/20 |
| L12 | L8 with only the "to" disjunction | 0/20 |
| L13 | L8 without the parameter (constants inlined) | 0/20 |
| **L14** | L11 without the unused second attribute = **the minimal form** | **40/100** |

**Reading.** A panic needs all of the following. In each case removing the element gave 0 panics in 15-30 runs;
that is strong evidence, not proof.
- A function whose body has a **disjunction with a negation branch** (removing it in f4 gave 0/15).
  - Not every such disjunction triggers. The "to" disjunction, whose two branches each assign `$v`, did not (L4 and
    L12, 0/20 each).
  - Nor did the trigger function with its parameter `$t` replaced by constants (L13, 0/20).
- A function that returns a **concept together with a value** (L7: a boolean-only stream did not panic; c2: a stored
  attribute did not).
- The main query consumes that function once positively and once **inside `not { }`** (a3, a4 and a5 did not
  panic).
- Data that makes the non-negated branch match (L5).
- The first execution on that database or server (§2.4).

The following are **not required**: `with fun` (L0, L6 and L8 are schema functions), recursion, relations, nested
function calls (L8), has-constraints after the disjunction (a1), and the outer disjunction (a2). The audit's
earlier reading ("has-constraints after the disjunction") came from single runs on warm databases. It is withdrawn.

### 2.4 Nondeterminism: when it panics
All on L6, crash server. Logs are in `repro-minimal/results-batch-output.txt`.

| Condition | Panics / runs |
|---|---|
| fresh database, first execution of the query | 45/100 |
| the same database, after the query has answered once (100 repeats) | **0/100** (also e3-basis 0/100) |
| fresh database, with a different query over the same function run first (`let $a,$v in deciding(t)`, no negation) | 13/30 (no protection) |
| fresh database, wait 20 s after the data commit | 4/10 (no effect) |
| database on which the query has answered; server restarted (by crashing it with another database); first run | 1/8 |
| the same, second run after the restart | 0/10 |

**Observed.**
- The outcome is decided per first compilation or execution of a query shape, in a server process, for a database.
- Once a run has answered, repeats in the same process never panicked (200 runs).
- After a restart, the risk returns at a lower rate (1/8).
- Waiting does not help, and neither does warming the function with a different query.

**Suspected, not shown.**
- Plan selection is nondeterministic between processes and between fresh databases (for example, iteration order of
  randomly seeded hash maps in the planner), and only some plans reach the `unreachable!()` in the checker.
- The answered plan is then cached, so repeats in the same process are safe.
- We cannot see plans through the HTTP API, so this is a hypothesis for the engineers.

### 2.5 Avoidance: supported rules versus non-reproduction
Each candidate is semantically equivalent (same answer signature) and was run on fresh databases. "No panic in N
runs" bounds the per-run panic rate below about 3/N (95%, rule of three).

| Form | Control (original) | Candidate | Panics / runs | 95% upper bound |
|---|---|---|---|---|
| **Count instead of negation**: `let $n = n_other(t, $v); $n == 0;` with `fun n_other(...) -> integer: match let $a2,$v2 in deciding($t); $v2 != $v; return count;` | L6 45/100 | L6agg | **0/200** | 1.5% |
| the same | PI-02a.q1 30/30 | pi02a-agg (two `with fun`) | **0/200** | 1.5% |
| the same | L8 42/100 | L8agg | **0/200** | 1.5% |
| the same | L14 40/100 | L14agg | **0/200** | 1.5% |
| **No function stream under `not`**: write the negated pattern out (call the inner functions with bound inputs, or inline them) | L6 45/100 | L6inline | **0/200** | 1.5% |
| the same | PI-02a.q1 30/30 | pi02a-inline (no wrapper; `wm_members`/`wm_usable`/`wm_verdict` called inside `not`) | **0/200** | 1.5% |
| the same | L8 42/100 | L8inline | **0/200** | 1.5% |
| the same | L14 40/100 | L14inline | **0/200** | 1.5% |
| a schema function instead of `with fun` | e3 form | L0 / schema-fn | 11/20, 2/4 | **not an avoidance** |
| has-constraints moved into the function ("workaround" in the pilot) | | PI-02a.q1 | 30/30 | **not an avoidance** |
| removing the disjunction | | a2 | 15/30 | **not an avoidance** |
| a warm-up query first | | | 13/30 | **not an avoidance** |

**Verdict.** There is one supported avoidance rule (in two variants), shown on the minimal forms and the full form:
- **Do not consume, inside `not { }`, the concept-returning stream of a function whose body has a negation inside a
  disjunction.** Use a count-returning helper compared with 0, or write the negated pattern out.
- Each rule was tested 0 of 200 on each of four forms (L6, L8, L14 and the full PI-02a), so 0/800 per rule. Pooled,
  the 95% upper bound is about 0.4% per first execution, against controls of 40-45% and 100%.
- This is an empirical rule. The mechanism is unknown, so it is not a guarantee. The project's native library now
  uses count/min helpers.
- Everything else in the table only reduces or moves the rate.

### 2.6 A second location, `checker.rs:493:83` (value_at template)
- **Query:** `repro/TL-P-1-493/query-part0.tql`, on fixture `e2-x-plant-1` with the project's later library
  (schema exported in the same directory).
- **Shape:** a disjunction branch with a negation over `wm_judged` and a comparison with a scalar function
  `wm_depth`:
  `{ $j == "holds"; let $d = wm_depth(...); not { $q isa located-at (...); let $jq in wm_judged($q, ...); $jq == "holds"; let $dq = wm_depth($q, ...); $dq < $d; }; } or { $j == "disputed"; };`
- **Fresh databases:**
  - part 0: **20 / 20** panics, all `panic.location="executor/instruction/checker.rs:493:83"`, same payload;
  - part 1 (the same branch twice): 15 / 20.
- We take it to be the same defect family, reaching a neighbouring `unreachable!()`.

### 2.7 Impact on USWM, classification
- **Impact.** Any read query can terminate the server process, taking every database and client on it down. There is
  no restart policy by default. USWM's judgement layer is "holds unless a deciding attestation disagrees", and it
  needs exactly the "consume a function, then negate the same function" form.
- **Severity: critical** for a native architecture: a process crash that needs only small data and is
  nondeterministic.
- **Classification:** engine defect, CONFIRMED (two panic sites, standalone reproduction).

## 2b. TL-P-8: a second server panic (`immediate_executor.rs:318:51`). CONFIRMED engine defect
Added 2026-12-16 after the final version; found by the native performance harness. Files: `repro/TL-P-8/`
(`NOTE.md` has the full record, reduction tables and run commands).

- **Panic (verbatim):** `panic.payload="index out of bounds: the len is 0 but the index is 0"
  panic.location="executor/read/immediate_executor.rs:318:51"`. The server process exits with code 1 (not an OOM).
  This is a different site from TL-P-1.
- **Reproduction without USWM code:** `repro/TL-P-8/full/` holds the schema (14 attribute, 4 entity and 6 relation
  types and the epistemic and identity functions), the failing database as one TypeQL insert (`data-20-2.tql`, 153
  inserts, 27 KB) and the query:
  ```
  python3 -I tools/run_repro.py --url http://127.0.0.1:8000 --database tlp8 \
    --schema repro/TL-P-8/full/schema.tql --data repro/TL-P-8/full/data-20-2.tql --query repro/TL-P-8/full/query.tql \
    --runs 5 --restart-cmd "docker start tlp1"
  ```
  Observed: 4 of 5 and 1 of 3 (fresh database each run) in the finding run; rechecked independently on 2026-12-16:
  **5 of 5** died.
- **Minimal known trigger (observed):**
  - two evaluations of the same recursive stream function (`component1`) in one conjunction, joined with `is`;
    one evaluation does not panic (0/3), nor does a different second function (0/3);
  - the link judgement inside the recursion must be **computed** by the function chain (with negations); the same
    shape over stored judgements answered in all 495 runs;
  - the `not { $u is $v; }` is not needed (3/3 without it);
  - data dependence: 5 and 10 names never failed; 20 names failed for some seeds and perspectives; 40 names failed
    for all seeds in one perspective. The outcome per (data, perspective) was the same in two harness runs.
- **Not yet reduced:** which part of `deciding` and whether the recursion are needed. **Suspected (unconfirmed):** an
  empty intermediate batch or row indexed at position 0 when a recursive function's result is joined to a second
  evaluation of the same function.
- **Avoidance used by USWM:** evaluate the closure once and bind both sides from it (row-returning queries), which
  is also much faster (see §3.2).
- **Impact:** identity closure in-database. Classification: engine defect, **CONFIRMED**, high.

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
- **Explained in revision 3.** This is execution memory, not plan memory: a cached run needs the same amount as the
  first (§3.5), and it follows the number of nested function calls (§3.8). The second run above adds nothing because
  it reuses memory the allocator kept.
- **Classification:** performance and resource problem. Severity: high. 1.3 GB for a query over about 20
  attestations is out of proportion to the data. NEEDS CLARIFICATION on two points:
  - Can the memory of finished sub-evaluations be released or reused while the query is still running?
  - Does `transactionTimeoutMillis` bound query compilation and execution?

### 3.5 TL-P-6: memory kept after a query (F-2). Allocator retention, not a leak
- **What v2 reported.** After one composed-function query, resident memory stayed at 0.5-1.4 GB: not released by
  idling, by a schema commit or by deleting the database. v2 suspected an unbounded plan cache. That was wrong.
- **New method.** Resident memory alone cannot tell these cases apart, so a small `LD_PRELOAD` probe
  (`repro/TL-P-6/heap/heapprobe.c`) reads glibc's own figures in a throwaway container: live heap, freed-but-kept
  heap, and the effect of `malloc_trim(0)`, which returns free memory to the system.

**The four possibilities, separated:**

| Question | Answer | Evidence (`repro/TL-P-6/heap/results/`) |
|---|---|---|
| **Allocator retention?** | **Confirmed.** This is what was observed. | After the query: 769 MB resident, only 26.8 MB live. After `malloc_trim`: 13-29 MB resident. |
| **Compilation caching?** | **Present, small and bounded.** | About 0.9 MB live per distinct plan. 400 distinct plans: growth of 0.9 MB per plan up to 100, about 0.1 up to 200, then 6 MB in total over the last 200. This fits the cache sizes in the 3.14.1 source (executable plans 100, parse 200, translation 200; counted in entries, not bytes). Very large plans could make a 100-entry cache large. |
| **Unbounded growth?** | **Not found in sequential use.** | 25 schema commits with recompilation: live 24-25 MB, resident level at about 874 MB. 500 cached runs: no growth. 25 create/load/query/delete cycles: live 6.2 → 6.8 MB, resident 749 → 835 MB, 23 MB after a trim. |
| **A memory leak?** | **None confirmed.** | After 400 plans, deleting the database leaves 5.9 MB live (5.5 MB on an empty server). The 0.6 MB rise over 25 database cycles is too small to call. |

- **The peak is needed on every run, not only when compiling** (`split.jsonl`, trimmed between runs): first run
  757 MB, second (plan cached) 763 MB, third 769 MB. v2's statement that "repeats add nothing" was true only because
  repeats reuse the memory the allocator kept.
- **Concurrency multiplies it.** 8 clients running 8 variants at once OOM-killed a fresh 2.5 GB server, twice out of
  two. This is the practical risk for a service.
- **Allocator settings did not help.** `MALLOC_ARENA_MAX=2` with `MALLOC_TRIM_THRESHOLD_=128 MB` gave the same resident
  level (849 MB) and the same parallel OOM. Only an explicit `malloc_trim(0)` returned the memory.
- **Not explained:** v2's step from 872 to 1,404 MB after one schema commit (below) did not recur in 25 repetitions.
- **Classification:** resource problem. The retention itself is normal allocator behaviour and low severity; the peak
  (TL-P-5, TL-P-9) is high. Possible improvements: reduce the peak (§3.8); a per-query memory limit that fails the
  query and not the server; returning free memory when idle.
- **Probe limits.** glibc's `mallinfo2` covers the whole process but not RocksDB's own allocations if they bypass
  malloc. The container ran with the probe loaded; timings with and without it were not compared.

**Original v2 measurements (resident memory only), kept for reference**
- **Reproduction:** `tools/memory_retention.py` with `repro/TL-P-6/steps*.json`, the same data and library as TL-P-5,
  with the BR-01 queries (`wm_holds_answer` and others).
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

### 3.6 TL-P-7: first-execution cost
- **Observed.** The first execution of a function-heavy query on a fresh database is often far slower than later
  runs:

  | Query | First | Warm |
  |---|---|---|
  | `same_class` | up to 291 s | 6-37 s |
  | PI-10 q1 | 21.8 s | 1.16 s |
  | BR-01 part 0 | 1.2-1.4 s | 0.16-0.24 s |

- **Not the same thing as the memory** (correction to v2). First and cached runs need the same memory (§3.5).
- **Cause not established.** v2 suspected that each function body is planned per call site and binding mode. The
  3.14.1 source does not support that: functions are compiled once per compilation pass and shared by their call
  sites. They are compiled again for each new query shape (`compiler/executable/function/mod.rs` carries the comment
  "TODO: Cache compiled schema functions?"). Part of the gap may also be memory being obtained from the system for the
  first time.
- **Classification:** performance problem. Severity: medium-high. A native service would need warm-up after every
  start and schema change. NEEDS CLARIFICATION.

### 3.7 What is known and what is suspected about the cost
**Known (measured).**
- Cost grows with the composition of functions under negation, not with data: the datasets have 13-60 entities.
- Removing one negation level (PI-10 q2) or the pairwise join cuts the cost about 10×.
- In exp2 the composed `same_class` costs about 10× the sum of its parts.
- First executions are 5-120× slower than warm ones. The 0.4-1.3 GB peak is needed by every execution (§3.5).
- Every warm answer is identical across passes.

**The v2 suspicions, revisited.**

| v2 suspicion | Now |
|---|---|
| A function called in several places with the same arguments is evaluated each time | **Supported** by experiment and by the source (§3.8) |
| `reach` re-derives link states at every recursion step | consistent with the above; not isolated |
| A negation over a function stream is evaluated per outer row | supported by the source (`nested_pattern_executor.rs`) |
| Compilation per call site drives first-execution cost and memory | **withdrawn** (§3.5, §3.6) |

### 3.8 TL-P-9: repeated evaluation of non-recursive functions. Potential optimisation opportunity
**Observation.** Each call of an ordinary function is executed where it stands, for every input row. Two calls with
equal arguments do the work twice. In nested functions this multiplies at every level.

**Generic reproduction** (`repro/TL-P-6/heap/`, no application content). Three `item`s, two `link`s. Function `f<k>`
calls `f<k-1>` in three places, one of them inside `not`. Memory is the resident peak of one cached run:

| Depth | Ordinary functions | One call per function (control) | Same functions plus a redundant recursive branch |
|---|---|---|---|
| 5 | 18 ms, 29 MB | 4 ms, 11 MB | 6 ms, 13 MB |
| 7 | 113 ms, 159 MB | 4 ms, 11 MB | 8 ms, 14 MB |
| 8 | 270 ms, 449 MB | - | 4 ms, 14 MB |
| 9 | 926 ms, 1,288 MB | 4 ms, 11 MB | 7 ms, 15 MB |
| 10 | **OOM kill at 2.5 GB** | - | 5 ms, 15 MB |
| 12 / 20 | - | 4 ms, 11-12 MB | 7 ms, 16 MB (depth 12) |

- Time and memory grow about 3× per level: the number of calls per function. The data does not grow.
- The control shows that depth itself is cheap. The cost is the number of calls.
- The redundant branch is `or { let $y in f<k>($x); }`. It adds no answers: both forms gave the same answers as a
  direct evaluation in Python (64 of 64, on a graph with a cycle).

**What the 3.14.1 source says** (read on GitHub at the release tag, not stepped through in a debugger).
- `executor/read/tabled_functions.rs` memoises calls by function and arguments, for functions marked `Tabled`.
- `executor/read/nested_pattern_executor.rs` runs other calls per input row, with no memoisation.
- That only recursive functions are marked `Tabled` is our inference. The experiment above agrees with it.

**Effect on a real query** (the same question, data and answer; TL-P-5 data, 57-function library):

| Form | Warm time | Resident memory after one run (about 25-50 MB before it) |
|---|---|---|
| nested functions as written | 349-521 ms (145 ms in another session) | 491-794 MB |
| the same functions, 7 of them made recursive mechanically (`wrap.py`) | 58-67 ms | 91 MB |
| rewritten as query stages that evaluate each record once (`staged.tql`) | 9 ms | 49 MB |

**So the cost is shared between engine and formulation.** A different formulation avoids it, which shows that the
formulation matters. But the same formulation is cheap when the engine shares calls, which shows that the missing
sharing is an engine characteristic. Neither explanation is sufficient alone.

**Why it matters.** Functions are the natural way to build reusable semantics in TypeQL. Today a user pays
exponentially for composing them, and the remedies are to flatten the query or to add a branch that looks like a
mistake.

**Possible directions, for the engine team to judge.**
1. Table a non-recursive function when it has several call sites or is called from a nested pattern.
2. An annotation that asks for tabling on a function.
3. Share equal calls within one query (common subexpression elimination).
4. Release the memory of finished sub-evaluations while the query runs.

**Classification:** performance, potential optimisation opportunity. Not claimed as a defect: the answers are correct.
Severity for a native-semantics architecture: high. **Caution:** the recursive branch is a workaround that depends on
current engine behaviour. Please tell us whether it is safe to rely on; TL-P-8 is a panic involving recursive functions.

**Effect across a whole workload.** 60 world-model questions, each checked against the reference implementation, on a
1.5 GB server:

| | Functions as written | 17 stream functions made recursive mechanically |
|---|---|---|
| correct | 56 of 60 | 60 of 60 (2 of the 4 were gaps in our own library, fixed at the same time; the other 2 were a timeout and an OOM kill) |
| slowest question | 238 s | 3.2 s (it varied from 1.1 to 7.6 s between builds of the library) |
| median speed-up per question | - | 6×; best 739×; one question became slower |
| all 60 in one server process | not possible (OOM; a restart per group was needed) | 8 loops, 480 of 480 correct, resident memory level at 313-324 MB, no panic |

The workload itself is not in this package; the single query above is.

### 3.9 TL-P-10: a function's body narrows its declared argument type, and the caller silently loses rows
- **Minimal TypeQL** (`repro/TL-P-10/`): `fact` is abstract with subtypes `loc` and `cls`, one instance of each.
  ```
  fun n_loc($c: fact) -> integer: match $c isa loc; return count($c);
  match $c isa fact; $c has n $n; let $q = n_loc($c); select $n, $q;
  ```
- **Expected:** two rows, with `$q` = 1 for the `loc` and 0 for the `cls`. The parameter is declared as `fact`, and
  `count` over nothing is 0.
- **Actual:** one row. The `cls` disappears, without an error. With `$c isa cls` in the caller, the query is rejected
  (`[INF11]`).
- **Reading:** the argument type inferred from the body (`loc`) is applied to the caller's variable.
- **Workaround:** give the body a branch for the other types: `{ $c isa loc; ... } or { not { $c isa loc; }; ... }`.
- **Impact:** medium. Answers can be silently incomplete. It also bears on the TL-P-1 avoidance of counting in place of
  negation: the count helper must accept every type the caller passes.
- **Classification:** suspected defect or documentation gap. NEEDS CLARIFICATION: is narrowing intended for a declared
  parameter type?

### 3.10 Building a whole function library on 3.14.1: what worked, and one planner observation
A complete judgement library (77 functions in seven layers) was then built on 3.14.1. It gives the same answers as
the Python reference in 8,477 of 8,477 judgements over 78 databases. These points from that work bear on §3.8.

**1. Function bodies can be pipelines, and that removes most of the repeated work.**
- A body of several stages (`match ... select ... reduce ... groupby ... sort ... limit ... match ... return`) lets a
  function evaluate each record once and pass the result on. No redundant recursion is needed inside such a function.
- We did not find this in the documentation, and tried it only because the grammar allowed it. NEEDS CLARIFICATION:
  is it supported and stable? If so it deserves a prominent example, since it changes how functions should be written.
- Two things to know: every argument needed later must be carried through `select` or `groupby`, otherwise REP44; and
  a value variable assigned from functions in two branches must be copied per branch (CEX7, TL-P-3).

**2. The static size of the call tree predicts the cost.** Count every call site below a query, following calls into
bodies, and count a recursive function once. On this library, a first execution costs about 11 ms and 25 MB per 1,000
call sites, before any data is considered.

| Version of the library | Largest call tree | Result |
|---|---|---|
| first, written naturally | about 25,000 | a 1.5 GB server was OOM-killed on the first question |
| membership and reachability written as natural recursions | 1,183 | correct; ordinary question 65 ms (median) |
| one costly call per stage, decided values handed on | 950 | correct; 25 ms |
| four functions given the redundant recursive branch of §3.8 | 136 | correct; 12 ms |

The last step is the workaround of §3.8, now limited to four marked functions: an identity link's judgement, the
members of an identity group, the attestations a decision considers, and a slot's contents. **Question for the team:**
is it safe to rely on until the engine shares non-recursive calls?

**3. Planner observation: where a function call is placed can change the time by a factor of 13.**
- The query binds two entities by key, then calls a function with them. With the call in the same `match` stage as the
  two lookups it took 604 ms; with the call in a stage of its own after them, 46 ms. Same answer, same database.
- The same happened inside a function: three calls in one stage took 14 ms, one call per stage 5 ms.
- **Reading, not verified:** the plan evaluates the call before the key lookups have narrowed its arguments.
- **Limits:** we have no standalone reproduction. A small generic test did not show it, and there staging was slower
  for a query that filters two function results against each other (188 ms against 86 ms). So this is an observation
  about cost estimates for function calls, not a rule. We cannot see plans over HTTP, which makes it hard to say more.

**4. Stability of that version of the library** (TypeDB capped at 2.5 GB; §3.11 describes a later version). 748 first executions over 100 fresh databases, 25
schema changes, 25 database recreations, 10 kills during queries, and 1, 4 and 8 parallel clients: no panic, no wrong
answer. Peak memory 387, 649 and 1,028 MB for 1, 4 and 8 clients. The TL-P-1 avoidance (count, never negate a
function's stream) held throughout.

### 3.11 Function bodies as multi-stage pipelines: the most useful thing we found
**In one sentence:** a function body can be a whole pipeline, so a rule with several steps fits in one function that
judges each record once, instead of many small functions that keep asking each other the same question.

**Runnable example:** `repro/pipelines/pipelines.py` (standard library, generic data, checked against a direct
evaluation in Python). The rule: the nearest valid reports about a thing decide, and they may disagree.
```
fun decided_pipeline($t: thing) -> { string }:
  match $r isa report (about: $t), has distance $d, has says $x;
  match let $v = valid($r); $v == true;                                   # 1. judge each report once
  match { $x == true; let $y = 1; let $n = 0; } or { $x == false; let $y = 0; let $n = 1; };
  reduce $yes = sum($y), $no = sum($n) groupby $d;                        # 2. count both sides per distance
  sort $d asc; limit 1;                                                   # 3. keep the nearest
  match { $yes > 0; $no == 0; let $a = "yes"; } or { $yes == 0; $no > 0; let $a = "no"; }
     or { $yes > 0; $no > 0; let $a = "disputed"; };
  return { $a };                                                          # 4. name the result
```

| Question, 40 things with 30 reports each, 3.14.1, fresh server | Small functions composed | One pipeline body |
|---|---|---|
| all things, median of the runs | 99.7 ms | **28.6 ms** |
| one thing | 3.3 ms | **1.9 ms** |

Both forms return the same answers, and both agree with the direct evaluation in Python (`result-3.14.1.json`).

**What it changes for someone writing functions**
| Need | Written as small functions | Written as a pipeline |
|---|---|---|
| "nearest level that says anything" | a `min` function, then a second pass with the minimum | `sort ... asc; limit 1;` |
| "for and against" | two counting functions over the same records | one `reduce` with two sums |
| one costly test per record | repeated wherever the fact is needed | once, in a stage of its own |
| "unless the same function returns something" | `not { let $x in f(...); }`, which can hit the TL-P-1 panic | count in a stage, test the number in the next |

**Limits**
- Stages help inside one function. A costly function that is called from several *different* functions is still evaluated
  again each time (§3.8). On our library that remains the largest cost:

| Question (same data, same answers) | Plain functions | With the redundant recursive branch of §3.8 on 5 functions |
|---|---|---|
| ordinary fact, median of 37 questions | 64 ms | 14 ms |
| ordinary slot, median of 38 questions | 100 ms | 25 ms |
| causes of an event (PI-08), first run | 10.9 s, 18.0 s, over 60 s | 0.86 s to 21.8 s |
| cause of a symptom (CA-01), first run | 16.1 s, 23.3 s, over 60 s | 0.57 s to 40.4 s |
| cause of a symptom (CA-02), first run | 34.1 s, 49.5 s, over 60 s | 0.49 s to 87.8 s |

- The causal rows are three runs each, each on a freshly restarted server with nothing else running, and every answer that
  came back was correct. **The same question on the same data varied by up to 180 times between runs.** We did not find why.
  Our guess, not checked: the plan chosen when a query is compiled differs between runs. TL-P-1 and the index in the private
  crash report also vary from run to run. NEEDS CLARIFICATION: is plan choice expected to vary between compilations?
- The static call tree of one answer is about 6,200 calls in plain functions and 150 with the branch.
- This is why we consider sharing the results of non-recursive calls the most valuable engine improvement for function
  libraries.
- One more sighting of TL-P-1: the same judgement function, called inline in a disjunction, stopped the server
  (`checker.rs:493:83`). Behind a helper function of its own the identical condition ran.

**Where a stage ends matters a great deal (measured in our library, no minimal case)**
- Two functions held a call and the records it selects in one stage:
  ```
  match let $c2 in wm_class_of($c, ...); $b isa attestation (content: $c2), has valid-from-earliest $se, ...;
  ```
- Over a database of 2,400 attestations, judging one statement with two or three attestations took 1,950 ms. With the
  second part in a stage of its own it took 50 ms. The constraint check above it went from 9.2 s to 124 ms. Applying the
  same split everywhere brought these to 6 ms and 12 ms. All answers were unchanged.
  Three causal questions on plain functions went from 126-142 s to about 4 s in one run (see the variation above).
- The time of the one-stage form grew with the whole database, not with the statement. **Suspected, not verified:** the
  plan scans every record of the type before the call has narrowed it.
- **Reproduce:** repository `typedb-semantic-world-model`, branch `feature/e3-b1-core`. `5-decision.tql` at commit
  `e1e056e` has the one-stage form and its successor the split form; the fixture is `native/fixtures/nx-size-2400.json`.
- **Not reproduced generically.** Two small schemas with the same shape (a plain and a recursive helper, up to 6,400
  relations) showed no difference, so something else in the library is needed as well. This extends §3.10 point 3.

**Questions for the team**
1. Are multi-stage function bodies supported and stable? We found them by trying what the grammar allows.
2. If so, could the documentation show one? They change how functions should be written.
3. Will the planner keep stage boundaries, or may it merge them? Our timings rely on one costly call per stage.

### 3.12 Concurrent memory of a complete native reader, compared with the Python reader (LABS-1.085)
- **What was compared.** Three ways of answering the same 400 USWM questions ("does this hold?"):
  - the Python reader, which sends small queries and decides in Python;
  - the native reader, canonical build: one function library, all judgement in TypeQL functions;
  - the native reader, shared build: the same library with the TL-P-9 workaround of §3.8, one redundant
    self-recursive branch per function.
- **How.** One disposable 3.14.1 server: 2.5 GiB memory limit, no swap, the heap probe of §3.5 loaded. It was
  restarted before each level, so each level started fresh. 1, 2, 4 and 8 client threads, one driver each, shared
  the same 400 calls in the same order. Every answer was checked against the Python reader's.
- **A harness safeguard.** Above 80% of the limit the clients stopped and closed their connections. That is why the
  canonical build has no 8-client result: it reached 2.15 GB within 4-10 s, twice.
- **Data:** world-model repository, branch `feature/e3-b2-native`, `native/b2/results/memcompare-b2.2-holds*.json`
  (harness `native/b2/harness/memcompare.py`).

| Peak resident MB at 1 / 2 / 4 / 8 clients | Python reader | Native, canonical | Native, shared |
|---|---|---|---|
| peak | 99 / 99 / 96 / 110 | 630 / 786 / 1,347 / >2,147 (stopped) | 425 / 425 / 551 / 978 |
| live heap at the end of the level | 71-77 | 326 / 283 / 256 / 221-241 | 330 / 288 / 260 / 328 |
| freed but kept by glibc | 15-25 | 297 / 492 / 1,083 / 1,705-1,983 | 90 / 129 / 282 / 621 |
| resident after `malloc_trim(0)` | 83-88 | 346 / 302 / 283 / 249-271 | 343 / 302 / 273 / 366 |
| calls per second | 30 / 56 / 69 / 56 | 7.1 / 12.5 / 18.0 / - | 22.6 / 37.6 / 61.3 / 91.2 |

- **Observed.**
  - The growth with the number of clients is almost entirely freed memory that the allocator keeps.
  - Resident memory does not fall after 60 s idle; it falls only on `malloc_trim`.
  - The largest live-heap reading during a canonical run was 619 MB, sampled every 5 s.
- **Control with fewer arenas** (`MALLOC_ARENA_MAX=2`, canonical build):
  - 8 clients finished at 1,693 MB, but at 2.9 calls per second against 18 at 4 clients with the default.
  - 1.35 GB was still kept free.
  - So the arena count explains part of the growth only, and costs a great deal of speed.
- **Not established.** Why the native reader's live working memory is 3-8 times the Python reader's. TL-P-9 (§3.8)
  is a candidate. This comparison does not show it, and we do not attribute it.
- **Question for TypeDB.** Can a server return freed memory after large queries, or bound per-query memory, so that
  concurrent function-heavy reads fail one query and not the server (as §3.5)?

### 3.13 R-10: closing the Python driver during a read ends the result early, without an error (driver 3.14.0)
**Classification: confirmed driver correctness defect, high priority.** A caller cannot tell a short result from a
complete one, so a partial answer is taken as the answer.

- **Regression test:** `repro/R-10/regression_test.py`. It is generic and needs only `typedb-driver` 3.14.0 and a
  disposable server. One entity type, 200 instances, a 40,000-row cross product, each read with the ordinary pattern
  `with driver.transaction(db, READ) as tx: ... as_concept_rows()`. Another thread interrupts at a random point
  within the uninterrupted read time (226 ms). It **exits 1 while the defect is present** and 0 once every
  interrupted read either completes or raises. Verbatim result: `result-regression-3.14.0.txt`.

  | Interruption | Completed | Raised | **Partial, no error** |
  |---|---|---|---|
  | `Driver.close()` | 8 | 0 | **12** (6,945 to 39,901 of 40,000 rows) |
  | `Transaction.close()` (control) | 6 | 14 | 0 |
  | transaction timeout (control) | 3 | 17 | 0 |

- **Server stop and kill (controls).** Also tested in a wider probe of 20 interruptions per case: stopping or killing
  the server mid-read always raised an error, or the read had already finished. The earlier minimal reproduction,
  `repro/R-10/stream_close.py` (close: `result-close-3.14.0.txt`; kill: `result-kill-3.14.0.txt`), shows the same.
- **Why it matters.** A reader that reads to the end and then decides cannot know the answer was cut. In USWM's native
  reader this produced wrong answers ("not yet known" where the full result decided the question) in 3 of 200 calls
  interrupted this way. USWM's production read path uses the same pattern and, in the same probe, returned a partial
  answer as complete in 9 of 20 reads interrupted by `Driver.close()`.
- **When it happens.** It needs a driver closed while another thread reads: an application shutting down, a
  supervisor or connection pool closing connections, or a test harness. A single-threaded program that closes the
  driver only after its reads is not exposed.
- **Our workaround.** After each read, the client checks `driver.is_open()` and refuses the answer if the driver has
  closed. Closing is final, so a read cut short by a close is always refused (a complete read whose driver closed
  just afterwards is refused too: a lost answer, never a wrong one). In 100 interrupted reads with the workaround,
  0 partial answers were accepted.
- **Request.** The iterator should raise when the driver is closed under it, as it already does when the transaction
  is closed or the server goes away. Until then, `is_open()` after each read is a usable check.

## 4. Language and engine items TL-1 to TL-9 and TL-P-2, TL-P-3 (re-verified on 3.14.1)

**How these were checked.**
- Every item was re-run on 2026-12-15 against the lab server, TypeDB CE 3.14.1 with the same image digest, over HTTP.
- Each item has a self-contained probe: `repro/<id>/probe.tqlx`, a small schema, data and queries.
- Each probe's verbatim output is in `repro/<id>/result-3.14.1.txt`.
- Run any probe with `python3 -I tools/probe.py --url http://127.0.0.1:8000 repro/<id>/probe.tqlx`. It creates a
  database, runs the steps and deletes the database.

**Classification terms.**
- Classes: *engine defect*, *language limitation*, *performance problem*, *query-formulation issue*,
  *documentation gap*.
- Status: CONFIRMED defect, or NEEDS ENGINEERING CLARIFICATION (by design? planned?).

**USWM.** USWM is the project: a bitemporal, multi-perspective world-model ontology. It aims to run its semantics
(acceptance, supersession, validity intervals, identity closure, functional slots, frames, measurement) as TypeDB
functions.

### TL-1 `min`/`max` built-ins reject `datetime-tz`
- **Minimal TypeQL:** `match $w isa window, has from-t $s, has to-t $e; let $m = min($s, $e);`, where `from-t` and
  `to-t` are `datetime-tz`.
- **Expected:** the earlier of the two instants. Datetimes are totally ordered, `<` works on them, and
  `reduce $m = min($x)` over a stream of datetimes works.
- **Actual:**
  `[CEX12] Built-in function 'std::math::min' cannot be applied to arguments of type 'datetime-tz'. [QUA3] Error inferring correct expression types.`
  - Controls: `min(1.0, 2.0)` gives `1.0` and `min(1, 2)` gives `1`.
- **Workarounds, both verified:**
  - `{ $s < $e; let $m = $s; } or { $s >= $e; let $m = $e; };`
  - `reduce $m = min($x);` over a stream.
- **USWM impact:** low. Knowledge limits along a world lineage need the tightest bound; the disjunction costs one
  extra branch per use.
- **Classification:** language limitation (an inconsistency between the scalar built-in and the reducer).
  Severity: low.
- **Status:** NEEDS CLARIFICATION. Is the scalar `min`/`max` meant to be numeric only?

### TL-2 A type variable cannot be bound from a string value
- **Minimal TypeQL:**
  - `match let $n = "located-at"; $t label $n;`
  - `match $t label located-at; $s isa slot-decl, has slot-predicate $p; $p == $t;`
- **Expected:** USWM stores declarations as data (`slot-predicate "located-at"`). It would like a generic function
  to reach the type those strings name.
- **Actual:**
  - First query: `[TQL03] ... parsing error: expected identifier Near 1:38`.
  - Second query: `[REP1] The variable 't' cannot be declared as both a 'AttributeOrValue' and as a 'Type'.`
- **The opposite direction works.** `let $l = label($t); $p == $l;` matches, and role labels come back scoped
  (`located-at:located`).
- **Workaround:** compare with `label($t)`, store scoped role labels, or generate one function per declaration.
- **USWM impact:** medium. Generic data-driven slot functions work only through `label()`.
- **Classification:** language limitation, probably by design (types are bound statically). Severity: low.
- **Status:** NEEDS CLARIFICATION. Confirm that string-to-type lookup is intentionally unsupported, and that
  `label()` comparison is the supported idiom (documentation).

### TL-3 Missing math built-ins (`sqrt`, `erf`, `atan2`); string concatenation EXISTS (correction)
- **Minimal TypeQL:** `match let $x = sqrt(2.0);`, and likewise `erf(1.0)`, `atan2(1.0, 1.0)` and `concat("a", "b")`.
- **Actual:** `[REP4] Could not resolve function with name 'sqrt'.`, and the same error for `erf`, `atan2` and
  `concat`.
- **Corrections to the audit.**
  - `"a" + "b"` returns `"ab"`, so string concatenation exists as `+`.
  - `2.0 ^ 0.5` returns `1.4142135623730951`, so the power operator gives `sqrt`.
  - `abs`, `round`, `floor` and `ceil` work.
  - What is really missing is `erf` and the trigonometric functions (`atan2` and others). The audit's "no concat" and
    "no sqrt" are withdrawn: the first is a documentation gap, the second is covered by `^`.
- **Workaround:** compute coverage levels (erf) at write time; compare angles algebraically; use `+` and `^`.
- **USWM impact:** low (only reporting).
- **Classification:** language limitation (erf, trigonometry) plus a documentation gap (`+` on strings, `^ 0.5`).
  Severity: low.
- **Status:** NEEDS CLARIFICATION (roadmap for math built-ins).

### TL-4 Value-carrying recursion over a cyclic graph does not terminate
- **Minimal TypeQL:** frames `f0..f3` joined by `link (child, parent)` relations that own `dx`. The recursive function:
  ```
  fun offset_to($f: frame, $to: frame) -> { double }:
    match { $l isa link (child: $f, parent: $to), has dx $d; let $o = $d; } or
          { $l isa link (child: $f, parent: $g), has dx $d; let $r in offset_to($g, $to); let $o = $d + $r; };
    return { $o };
  ```
- **Expected and actual, by graph shape:**
  - Acyclic chain: one answer, `7.0`. This is correct.
  - After a closing edge `f3 -> f0`: `offset_to(f0, f3) ... limit 20` returns `7, 22, 37, 52, ...`, one new value per
    trip round the cycle. Without `limit` it would not terminate; the unlimited query was deliberately not run.
  - Control: entity-only recursion (`reach`) on the same cycle terminates with 4 frames (set semantics).
- **Workaround:**
  - Pass a hop budget (`$n > 0; let $n2 = $n - 1;`).
  - Simple-path enumeration still needs a visited set, which needs list values (TL-5, TL-P-2).
- **USWM impact:** high for native frame-chain resolution (`transform_between` over arbitrary frame graphs). Chain
  agreement across cycles stays in the client.
- **Classification:** language limitation, by design. The fixpoint is a set of distinct answers, and every value is
  new. Severity: medium.
- **Status:** NEEDS CLARIFICATION. Is there, or will there be, a bounded or cycle-safe recursion idiom? Is
  non-termination without an error intended (no depth or row guard)?

### TL-5 No list values in expressions or function returns
- **Minimal TypeQL:**
  - `match let $l = [1, 2];`
  - `fun pair() -> integer[]: ... return first [$x, $x];`
- **Actual:**
  - `[REP1] The variable 'l' cannot be declared as both a 'ValueList' and as a 'Value'. [CEX20] Error building expression reprentation.`
  - `[TQL03] ... parsing error: expected var Near 4:15`.
- **Expected:** USWM wants to return a path or route (an ordered list of frames or hops) from a function.
- **Workaround:** return one row per hop (hop index, edge) and assemble the path in the client.
- **USWM impact:** medium (paths, provenance routes, `changes` segments).
- **Classification:** language limitation. Severity: medium.
- **Status:** NEEDS CLARIFICATION. Are list values planned? (The grammar mentions `ValueList` and `list_index`.)

### TL-6 No composite keys and no uniqueness of role players
- **Minimal TypeQL:**
  - `define relation pair-test, relates l, relates r, owns name @key(l, r);`
  - `define relation pair-test2, relates l @unique;`
  - Two identical `located-at (located: $x, place: $p)` inserts.
- **Actual:**
  - First define: `[TQL03] ... expected annotation Near 1:63`.
  - Second define: `[ANN5] Annotation '@unique' is not supported for relates.`
  - Both inserts commit, and `count` = 2.
  - `put $r isa located-at (located: $x);` matched the two existing relations, which also have a `place`, and inserted
    nothing. So `put` is not exact-content identity either.
- **Workaround:** a client-computed canonical key string held as `@key`.
- **USWM impact:** medium. Exact content identity (SD-CORE-1) depends on client-side keys.
- **Classification:** language limitation, by design. Severity: medium.
- **Status:** NEEDS CLARIFICATION (roadmap for composite or role-player uniqueness).

### TL-7 `@card` counts stored instances only
- **Minimal TypeQL:** `entity item, plays located-at:located @card(0..1);`, and one item located at two places with
  different `valid-from`.
- **Actual (at commit):**
  `[CNT5] Constraint '@card(0..1)' has been violated: found 2 instances. [DVL12] Instance [...] of type 'item' violated constraint for playing role type 'located-at:located'.`
- **Assessment:** this is correct, by design. Cardinality is a storage constraint, while USWM's functional slots are
  judgement-time constraints (per world, perspective and valid time).
- **Workaround:** conflict functions (`slot_conflicts`).
- **USWM impact:** low.
- **Classification:** none: this is a design fact, and no defect is claimed. Severity: informational.
- **Status:** CONFIRMED as by-design behaviour (no action needed).

### TL-8 Struct values: definable, but no insert literal found
- **Minimal TypeQL:**
  - The define is accepted:
    `struct window: earliest value datetime-tz, latest value datetime-tz?; attribute probe-window, value window;`
  - Three insert forms all fail to parse:
    - `has probe-window window { earliest: ... }` → `[TQL03] ... expected PLUS, MINUS, TIMES, DIVIDE, POWER, MODULO, or NAMESPACE_SEP`
    - `has probe-window { earliest: ..., latest: ... }` → `[TQL03] ... expected comparator, expression_base, or var`
    - `let $w = window { ... }` → `[TQL03]` (same message as the first form)
- **USWM impact:** low. Scalar attributes are used instead.
- **Classification:** documentation gap, or not implemented. Severity: low.
- **Status:** NEEDS CLARIFICATION. Is there a struct literal syntax in 3.14, or are struct writes not yet supported?

### TL-9 Variable scoping across disjunction branches (REP44) and stage assignment (CEX18)
- **TL-9c (recursive function reusing a non-output variable across branches):**
  ```
  fun reach2($f: node) -> { node }:
    match { $c isa link2 (a: $f, b: $g); } or { $c isa link2 (b: $f, a: $g); } or
          { $c isa link2 (a: $f, b: $m); let $g in reach2($m); } or { $c isa link2 (b: $f, a: $m); let $g in reach2($m); };
    return { $g };
  ```
  - Result: `[REP44] The variable 'm' must be bound to a value before it's used. [FRP4] Function pattern contains an error.`
  - The caret points at branch 1, which does not mention `$m`.
- **TL-9d (a name bound in one branch and inside a nested negation in another):**
  - Pattern: `{ ... $a has valid-from-earliest $se; $se == $t; ... } or { $eb != "instant"; { not { $a has valid-from-latest $se; }; } or { $a has valid-from-latest $se; $se <= $t; }; ... }`
  - Result: `[REP44] The variable 'se' must be bound to a value before it's used.`
- **Not reproduced.** Plain reuse of a name across two branches without a negation or recursive call was accepted
  (`inside_a`, `inside_c` in the probe).
- **TL-9b, function output in one branch and an expression in another:**
  - Value-typed function: `[CEX18] The variable 'v' cannot be assigned to, as it was already assigned in a previous stage.`
    (in `repro/TL-P-3`).
  - Attribute-typed function: `[REP1] ... declared as both a 'Thing' and as a 'Value'`. That is a legitimate type
    error.
- **Expected:** branch-local variables are independent across `or` branches, so both REP44 forms are logically
  well-formed.
- **Workaround:** distinct names per branch; bind function outputs to a fresh name, then copy.
- **USWM impact:** low (a rewrite cost). The error message points at the wrong branch and misnames a concept variable
  as a "value".
- **Classification:** engine defect (scoping) or documentation gap. Severity: low.
- **Status:** NEEDS CLARIFICATION. Are branch-local names meant to be shared across branches? The error message at
  least is misleading.

### TL-P-2 Function parameters cannot be lists
- **Minimal TypeQL:** `fun visit($f: frame, $seen: string[]) -> { frame }: match ...; not { $id in $seen; }; ...`
- **Actual:** `[TQL03] ... parsing error: expected type_constraint_base, thing_constraint, relation, comparator, list_index, IS, PLUS, MINUS, TIMES, DIVIDE, POWER, or MODULO Near 3:62`.
  The control, with a scalar `string` parameter, is accepted.
- **USWM impact:** medium. A recursive path search cannot carry a visited set, so it cannot report cycles or
  completeness (see TL-4).
- **Classification:** language limitation, the same family as TL-5. Severity: medium.
- **Status:** NEEDS CLARIFICATION.

### TL-P-3 One variable cannot be assigned from function calls in two disjunction branches
- **Minimal TypeQL:** `{ $c has polarity true; let $r = pos_ok($c); } or { $c has polarity false; let $r = neg_ok($c); };`
- **Actual:** `[CEX7] Variable 'r' cannot be assigned to multiple times in the same branch.`
- **Controls:**
  - The same disjunction assigning literals (`let $r = true;` / `let $r = false;`) is accepted and answers 2 rows.
  - Mixing `let $v = $s` and `let $v in scores($c)` gives `[CEX18] The variable 'v' cannot be assigned to, as it was already assigned in a previous stage.`
- **Expected:** the branches are alternatives, so `$r` is assigned once per answer, and the message ("same branch")
  is wrong about where the conflict is.
- **Workaround:** bind a concept per branch and call both functions once after the disjunction (verified).
- **USWM impact:** low-medium (rewrites in judgement functions).
- **Classification:** engine defect (an inconsistency between literal and function assignment) or language
  limitation. Severity: low.
- **Status:** NEEDS CLARIFICATION. The literal case is accepted, so we suspect a defect in the function-call path.

## 5. What works well (positive findings)

These are summarised from the earlier audit. The figures are cited from its evidence and were not re-measured here.
- Evidence: `<repo>/docs/stage-e/labs-1079/audit/nat-experiments/*.out`, `py-independent-matrix.md` §2-3 and
  `http-results.json`.
- The function libraries are reproduced in the exported schemas in `perf/data/*/schema.tql`:
  - `exp2-*`: the epistemic library (`is_accepted`, `is_superseded`, `is_usable`, `inside`, `verdict_at`,
    `deciding`, `judged`) plus identity;
  - `exp3-*`: the epistemic library plus production functions;
  - `e2-*`: the pilot library `wm_*`.
- The pilot queries are in `perf/positive/`.

### Differential correctness: native TypeQL functions against the reference Python semantics
Random graphs, several seeds, 0 differences in every experiment.

| Experiment | What was compared | Comparisons | Differences |
|---|---|---|---|
| exp1 holds-at-time | judgement of every content (acceptance, supersession, polarity, uncertain and half-open validity, knowledge time, 2 perspectives) | 3,240 judgements (108 cases × 30 contents) | 0 |
| exp1b lineage | visibility and judgement through branching worlds (4 worlds) | 1,088 contents | 0 |
| exp2 identity | same-as classes, with conflicts blocking merges (recursive closure) | 24 cases × 10 names | 0 |
| exp3 production | `parts`, `value_at` (functional slots), `holds` with support and conflicts, against the production library | 2,320 comparisons (240 + 160 + 640 + 640 + 640) | 0 |
| pilot (py-independent) | 19 of 20 benchmark questions answered by TypeQL alone over HTTP | 19 questions | 0 |

So the semantics USWM needs (bitemporal judgement, perspectives, acceptance and supersession, identity closure,
functional-slot conflicts, ordering, causal lifting) are **expressible** in TypeDB 3.14.1 functions and give the
same answers.

### Where native execution is faster
The pilot measured HTTP medians, a single client and small data (`py-independent-matrix.md` §2).
- **Temporal ordering** (`wm_before`, PI-07a-d): 3.5-7.3 ms in 1 round trip, against 13.7-15.2 ms and 10 driver
  queries in Python (**2-4×**).
- **Identity check** (PI-05a, same-as judged timelessly): 15.4 ms and 3 round trips, against 30.5 ms and 33 queries
  (**2×**).
- **Causal lifting** (PI-08, DI-28): 73.0 ms in 1 round trip, against 146.7 ms, 128 queries and 40 transactions
  (**2×**).
- **Round trips** fall from 8-128 driver queries (1-40 transactions) per question to **1-3 HTTP queries**.

Section 3 covers where native execution is slower.

## 6. Classification summary, ranked by impact on a native (functions-in-the-database) architecture

| Rank | Id | Item | Class | Status | Severity |
|---|---|---|---|---|---|
| 1 | TL-P-1 | read query panics the server (`checker.rs:485:83`, `:493:83`), nondeterministic on first execution | engine defect | **CONFIRMED defect** (standalone reproduction, 40/100) | critical |
| 1b | TL-P-8 | read query panics the server (`immediate_executor.rs:318:51`, index out of bounds) when a recursive function is evaluated twice and joined with `is` | engine defect | **CONFIRMED defect** (standalone reproduction, 5/5 on recheck) | high |
| 2 | TL-P-9 | non-recursive function calls with equal arguments are evaluated every time; cost and memory grow exponentially with nesting | performance, **optimisation opportunity** | reproduced on a generic schema; mechanism supported by the source | high |
| 2b | TL-P-6 | memory kept after a query: allocator retention of the execution peak. Plan cache bounded; no leak found | resource problem | **explained** (revision 3) | low by itself; high for concurrent peaks |
| 2c | TL-P-10 | a function body narrows its declared argument type; the caller silently loses rows | suspected defect / documentation | reproduced; NEEDS CLARIFICATION | medium (silently incomplete answers) |
| 3 | TL-P-5 | one query over composed negations allocates about 1.3 GB on about 20 attestations; a consequence of TL-P-9; OOM kills, above all with concurrent queries; transaction timeout reported not to stop it (unverified here) | resource / performance problem | reproduced (memory); NEEDS CLARIFICATION | high |
| 4 | TL-P-7 | first execution 5-120× slower than warm (up to 291 s) | performance problem | reproduced; NEEDS CLARIFICATION | medium-high |
| 5 | TL-P-4 + exp2/exp3 | composed functions: nested negation 10×, identity closure about 10× the sum of its parts, a question context 3× the Python reader | performance problem | measured; explained by TL-P-9 | medium-high |
| 6 | TL-4 | value-carrying recursion over cycles never terminates (no error, no guard) | language limitation | NEEDS CLARIFICATION (by design?) | medium |
| 7 | TL-5, TL-P-2 | no list values and no list parameters (no paths, no visited sets) | language limitation | NEEDS CLARIFICATION (planned?) | medium |
| 8 | TL-6 | no composite keys and no uniqueness of role players | language limitation | NEEDS CLARIFICATION (roadmap) | medium |
| 9 | TL-P-3 | CEX7 when two branches assign one variable from function calls (literals accepted) | suspected engine defect / limitation | NEEDS CLARIFICATION | low-medium |
| 10 | TL-9 | REP44 for branch-local names reused with recursion or nested negation; misleading message | suspected defect / documentation | NEEDS CLARIFICATION | low |
| 11 | TL-8 | struct-valued attributes definable; no insert literal found | documentation gap / not implemented | NEEDS CLARIFICATION | low |
| 12 | TL-1 | scalar `min`/`max` reject datetime-tz (`reduce min` accepts) | language limitation | NEEDS CLARIFICATION | low |
| 13 | TL-3 | no `erf`, `atan2` or trigonometry (string `+` and `^` exist: corrected) | language limitation / documentation gap | NEEDS CLARIFICATION | low |
| 14 | TL-2 | a type cannot be bound from a string (use `label()`) | language limitation (probably by design) | NEEDS CLARIFICATION | low |
| 15 | TL-7 | `@card` counts stored instances | by design | CONFIRMED as intended; no action | informational |

**Questions for the engineers, in priority order.**
1. Are TL-P-1 and TL-P-8 known? A backtrace with `RUST_BACKTRACE=1` on `repro-minimal/` would locate the plan variant.
2. Could non-recursive function calls be shared or tabled, automatically or by annotation (TL-P-9)? Is making a function
   recursive a safe way to get that today?
3. Can one query's memory be limited, so that it fails and not the server (TL-P-5)?
4. Is it intended that a function body narrows the caller's variable (TL-P-10)?
5. What is the intended idiom for "holds unless a deciding fact disagrees"? We currently use count helpers.

## 7. Files and reproduction index
- `README.md`: the package contents.
- `repro-minimal/`: TL-P-1 minimal form (`schema.tql`, `data.tql`, `query.tql`) and its runner (`run_repro.py`,
  `tdbhttp.py`). Also in this directory:
  - the reduction steps (`reduction-early/`, `reduction/`);
  - the avoidance candidates (`avoidance/`);
  - every run log (`results-*.jsonl`, `results-batch-output.txt`).
- `repro/TL-P-1/`: the full fixture reproduction, with the original pilot queries and the server logs.
- `repro/TL-P-1-493/`: the second panic site.
- `repro/TL-P-5/`, `repro/TL-P-6/`: the memory reproductions and measurements. `repro/TL-P-6/heap/` holds the generic
  reproduction of TL-P-9 and the heap study of TL-P-6, with its own README.
- `repro/pipelines/`: function bodies as pipelines, compared with small functions (§3.11).
- `repro/TL-P-10/`: silent narrowing of a function argument.
- `repro/TL-1` … `repro/TL-9`, `repro/TL-P-2`, `repro/TL-P-3`: probes (`probe.tqlx`) with verbatim results
  (`result-3.14.1.txt`).
- `perf/`: datasets (`data/<set>/schema.tql`, `data.tql`, `counts.json`), timing plans (`plans/`), the plan
  generator (`make_plans.py`), results (`results/`) and the positive-finding queries (`positive/`).
- `tools/`: the runners (standard library only): `run_repro.py`, `rate.sh`, `probe.py`, `perf_run.py`,
  `memory_retention.py`, `restart_test.py`, `dump_typeql.py`; and `import_driver.py` (typedb-driver).
- `provenance/`: how the datasets were made from the USWM repository. Not needed to run anything.

**Data.**
- All data is synthetic benchmark or generator data: invented people, places and devices, with no real records.
- No database contents were retained from any non-disposable server.
- The only credentials anywhere are the local defaults `admin` / `password`.
