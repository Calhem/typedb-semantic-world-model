# LABS-1.080 D: native performance harness, root causes of the four slow cases, and B1 budgets

Tag `perf`. All paths are relative to `<repo>` (branch feature/e3-b0-native). Native means TypeQL schema functions
evaluated by TypeDB 3.14.1. Production means the frozen worldmodel readers in `<repo>/src`, which are identical to
the validated 7249684. Everything here is an experiment on disposable `b0-perf-*` databases. Nothing in this report
is adopted. The materialised variant is labelled **NEEDS ARCHITECTURAL REVIEW** wherever it appears.

## 1. Summary

- **The native cost is not intrinsic to TypeDB.** It comes from four patterns in how the audit's function library
  was written. Each pattern was isolated by a controlled experiment (section 5):
  1. **Repeated evaluation of the same function.** The audit's `judged` evaluates `deciding` up to six times per
     content. `judged` over all located-at contents costs 115-334 ms; `deciding`, or `judged1` (one evaluation
     reduced to counts), costs 17-19 ms on the same data.
  2. **Self-joins of function streams.** Two calls of the same stream function are joined in one conjunction:
     `component × component` in `in_conflict`, and `used × used` in PI-10. In PI-10 the pair join alone takes the
     cost from 10 ms to 302-705 ms; removing the nested negation (N1) changes nothing (993-1,079 → 1,070 ms).
  3. **Judging the same edge in both branches of a recursive disjunction.** This affects `parts_at`. Judging each
     edge once before the branch (`parts_at2`) makes it 8-52× faster (3 to 31 nodes), and the gap grows with tree size.
  4. **First-execution compilation (TL-P-7).** This is cited from the handover, not re-measured.
- **Nested negation (TL-P-4) is not the main cost of PI-10.** Negation over a function stream also triggers TL-P-1
  panics (section 4.7).
- **Best formulations (all checked equal to production):**
  - F2-rows: one query returns the `deciding` rows, and a 3-line client mapping produces the answer.
  - F3-once: `parts_at2`.
  - F1-tally: `deciding` evaluated once and reduced to counts.
  - N3/N3b for PI-10.
  - Results against production: question context 516-528 → 43-44 ms (12×; the audit form takes 2,341-2,585 ms);
    PI-10 138-140 → 62 ms; single value_at/holds judgements: median p50 11-22 → 4 ms across the DI-9 sweep
    (up to 25 ms at 64 segments per thing).
  - The identity closure in C-rows takes 12-56 ms (5-40 names) where the audit form takes 1.5-2.6 s warm (5-10 names).
- **Scaling.** On the native side, cost is flat in unrelated data: the scaling exponent is about 0 for things,
  worlds and perspectives. Cost grows with the history per content (exponent 0.3-0.7) and with closure size.
  Self-join forms grow super-linearly with closure size.
- **Budgets.** Section 7 proposes p95 budgets per judgement call and per question at stated sizes.
  - F2-rows (with client closure) meets every budget.
  - F3-once meets them up to 31 nodes and fails at 63 (p95 134-153 ms against 75).
  - F1-tally fails the per-call judgement budget at 3 or more segments, the identity class at chain 16 and the
    context; at 20 or more names it fails by TL-P-8.
  - The audit forms meet none.
- **New engine defect, TL-P-8.** `executor/read/immediate_executor.rs:318:51` (index out of bounds) panics the
  crash server at 20 or more names in the identity closure. A self-contained repro is in `tlp-immediate318/`.

## 2. Protocol

- **Servers.**
  - Lab server wm-e3-typedb (127.0.0.1:1736, memory cap 2.5 GB): `overhead`, `anchor`, `compare` (no function
    that can panic).
  - Crash server wm-e3-crash (127.0.0.1:1737, cap 2 GB plus 2 GB swap): every form that can panic or exhaust
    memory, i.e. the audit's unbound exp3 forms, negation over functions, identity, PI files and deep recursion.
  - The retained wm-typedb (1735) was never touched.
- **Timing lock.** Every timed step ran under `scripts/wm_exclusive.py` (MAIN) with `caffeinate -ims` (exit 3: retry
  after 60 s). `run_all.sh` writes `uptime` before and after each step, plus the last `pmset` sleep or wake lines,
  to `data/run.log`.
- **Sleep.** `caffeinate -ims` does **not** prevent clamshell sleep. The overnight identity step overlapped a
  Clamshell Sleep (01:32:47Z), and the context, measure and negation steps failed during a DarkWake (02:22Z). Those
  records are kept in `data/invalid-overnight/` (README) and are not used. The steps were rerun on 2026-12-16 with
  the lid open. The pmset log shows no Sleep between 08:58:22Z and the end of the reruns (`data/run.log`).
- **Load.** The 1-minute load at the start and end of each step is recorded in each record. It was 2.7-4.6 during
  the compare and overnight recursion steps and 3.3-6.5 during the reruns of 2026-12-16 (other agents' work and
  Docker were active).
  - Records whose load exceeded 4 at either end (load columns in `data/tables.md` and `data/run.log`): compare base, things and part of
    history; identity at its start (6.0); context (4.6 at the end).
  - Their medians agree with the neighbouring low-load points within the spread of the repetitions, and no
    conclusion depends on them. Treat them as indicative.
- **Repetitions.**
  - Compare: 8-10 questions per point, each with 1 first run plus 3 warm repetitions, plus 2 HTTP runs.
  - Recursion: 5 repetitions.
  - Identity: 3 repetitions × 4 perspective/knowledge-time cases × 3 seeds.
  - Context: 20 contexts × 2 seeds × 3 repetitions. The audit form uses 4 contexts per seed; its full timing is in
    the handover, section 3.1.
  - PI files: 15 repetitions.
  - Negation: 5 repetitions per form.
  - p50, p95 and max are taken over all warm repetitions of all questions at a point.
- **First execution versus warm.** Every record keeps `first_ms`, the first run of each question text, separately
  from the warm repetitions. The first query after a schema definition is a first execution (TL-P-7).
  - First executions are not re-measured at scale here: the handover measured them (up to 291 s versus 37 s warm,
    plus memory retained after compilation; TYPEDB-HANDOVER.md §3.4-3.6 on feature/typedb-handover).
  - Section 4.1 gives a controlled first-versus-warm sequence for three functions.
- **Server restarts.** The crash server was restarted after each panic or OOM (incidents in `INCIDENTS.md`).
  - From 2026-12-16 10:30Z the harness waits 60 s after a restart before any further timing (`lib.SETTLE_S`).
  - Steps whose timings fell within a minute of a restart were rerun: identity at 20 and 40 names, recursion, and
    measure (section 9). The contaminated first runs are kept and labelled.
- **Correctness.** Every native form is compared with production answers on the same database. The audit forms are
  compared on the PI files, where production answers per sub-step are not exposed. A form with any mismatch is
  reported as WRONG and never as a speedup.

## 3. Harness and workloads

| file | purpose |
|---|---|
| `lib.py` | Servers, safety asserts (never 1735/8006), driver and HTTP clients, a counting proxy for production (transactions, queries, rows), memory sampling (`docker stats`), guarded execution with restart and settle (crash server only). |
| `gen.py` | Generator built on the production writers. Parameters: `things` (records), `history` (located-at segments per thing), `conflict` (density of rival and denial evidence), `perspectives` (agents reviewing 30% of attestations), `worlds` (a chain of hypothetical variants, i.e. branching depth), `idchain` (length of the same-as chain), `parts` (part-of tree size), seed. Deterministic clock. |
| `compare.py` | Runner. On one database: production readers against F0-audit, F1-tally, F3-once and F2-rows for four question kinds (value_at, holds, parts, identity). Records latency, client CPU, transactions, queries, rows, HTTP bytes, first versus warm, and correctness. Appends to `data/compare.jsonl`. |
| `analyse.py` | `data/tables.md`, `data/exponents.json` (log-log slopes), `data/plots/*.svg`. |
| `overhead.py` | Trivial-query baselines (driver and HTTP), first-versus-warm sequences. |
| `probe_anchor.py` | Per-function cost for one bound content as unrelated history grows. |
| `rc_context.py`, `rc_identity.py`, `rc_measure.py`, `rc_negation.py`, `rc_recursion.py` | Root-cause experiments for the four slow cases. |
| `variants/audit.tql` | The audit library, verbatim (exp1 FUNCTIONS + exp3 NATIVE + exp2 IDENTITY). |
| `variants/tally.tql`, `variants/identity_probe.tql` | The alternative formulations. |
| `run_all.sh` | One command for everything (section 10). |

Workloads:
- **(a) E2 fixtures.** `benchmark/e2/fixtures` e2-m-length-1 and e2-c-plant, loaded read-only through the E2 loader
  under the `b0-perf-` prefix, for PI-10, PI-02d and PI-04b.
- **(b) E3 reference worlds.** The exp3 world (`exp3_production.build`, seeds 11 and 12, built with the production
  library) for the question context. The exp2 identity world on the full schema export.
- **(c) DI-9-scale generators.** `gen.py` sweeps:
  - things 10/40/160/640, i.e. 62-2,537 attestations, reaching the DI-9 1× size of 200 objects and 1,000 moves;
  - history 1/4/16/64 segments per thing (52-1,682 attestations);
  - conflict density 0/0.25/0.5/1.0;
  - perspectives 1/4/16;
  - worlds 0/2/8/32 (DI-9 used 11/47/92 worlds);
  - identity chain 2/4/8/16.
  - The identity generator sweeps 5/10/20/40 names. The part-of tree sweeps 3/7/15/31/63 nodes.

## 4. Results

### 4.1 Overhead decomposition (lab server, `data/overhead.json`, 200 repetitions)

| operation | p50 ms | p95 ms |
|---|---|---|
| driver: open and close a read transaction | 1.04 | 1.18 |
| driver: trivial query inside an open transaction | 0.48 | 0.63 |
| driver: trivial query with its own transaction | 1.59 | 1.71 |
| HTTP: trivial query (one-shot transaction) | 1.00 | 1.36 |
| driver: one-row wm-id lookup with its own transaction | 1.61 | 1.82 |
| HTTP: one-row wm-id lookup | 1.14 | 1.33 |

- **Fixed cost per round trip.** It is about 0.5 ms per query plus about 1 ms per transaction on the driver, and
  about 1 ms per one-shot HTTP query.
- **Production cost is mostly round trips.** A production question context makes 370-389 queries in 105
  transactions and returns about 1,575 rows (counting proxy, `data/rc_context.json`). Round trips alone are then
  about 300 of its 516-528 ms, which matches performance-audit.md.
- **No server-side timing.** The HTTP API reports none (its response keys are answerType, answers, query,
  queryType and warning). Engine time is therefore estimated as measured time minus the trivial baseline.
- **HTTP bytes.** The HTTP response repeats the query structure, so one-row answers cost 3-6 KB on the wire. HTTP is
  about 0.5 ms faster than the driver for one-shot queries.

**First versus warm, planning versus execution** (`data/overhead.json`; times in ms).

| function | first run after define | same text again | 10 more | new literals | after an unrelated schema change |
|---|---|---|---|---|---|
| `slot_values1` | 22.1 | 4.5 | 4.1 | 5.2 | 21.6 |
| `parts_at` (audit) | 2,962 | 318 | 265 | 106 | 326 |
| `same_class` (audit) | 230 | 213 | 213 | 216 | 225 |

- **Observed.**
  - The first execution after a schema definition pays a large one-off cost: 5× for `slot_values1`, 10× for
    `parts_at`.
  - Any schema change re-pays it, and new literals do not.
  - The cost is therefore planning or compilation per schema version, not per query text. This is consistent with
    TL-P-7.
  - The warm cost of `same_class` is execution, not planning: its first run is not much slower than its warm runs.

### 4.2 Production versus native over the DI-9 dimensions (`data/compare.jsonl`, `data/tables.md`, `data/plots/`)

Ranges of p50 over all 24 sweep points (8-10 questions × 3 warm repetitions each). Every native form gave 0
mismatches against production at every point (`checked/mismatch` column in `data/tables.md`).

| kind | production p50 (queries) | F0-audit p50 / p95 max | F1-tally p50 / p95 max | F3-once p50 / p95 max | F2-rows p50 / p95 max |
|---|---|---|---|---|---|
| value_at | 10-25 ms (9) | 31-86 / 195 ms | 3.8-94 / 203 ms | - | **3.4-25 / 53 ms** |
| holds (with support and exclusion) | 12-42 ms (10-19) | - | - | - | **3.1-26 / 61 ms** |
| parts (closure) | 12-22 ms (10) | 86-190 / 298 ms | 15-23 / 44 ms | **3.5-9.6 / 27 ms** | 6.3-12 / 19 ms |
| identity (class) | 5.8-22 ms (6-17) | 23-118 / 646 ms | 4.7-15 / 82 ms | - | **4.0-16 / 19 ms** |

- **First runs** (the first question of each kind after a define) are at most 55-100 ms for F2-rows and F3-once,
  and up to 1,836 ms for F0-audit `parts`. All values are in the `first p50` and `first_ms.max` columns.

Scaling exponents (log-log slope of p50 against attestations for things, history and conflict, and against value+1
for the other dimensions; `data/exponents.json`):

| dimension | production | F0-audit | F1-tally | F3-once | F2-rows |
|---|---|---|---|---|---|
| things (unrelated records) | -0.06…-0.25 | 0.01-0.09 | -0.02…-0.11 | -0.15 | -0.04…0.01 |
| history (segments per thing) | 0.03-0.19 | -0.17…0.33 | -0.25…0.74 | -0.10 | -0.11…0.60 |
| conflict density | 0.21-0.24 (identity -0.99) | -2.86…1.11 | -0.95…0.57 | -0.38 | 0.20-0.35 |
| perspectives | -0.36…0.08 | -0.21…0.02 | -0.06…-0.01 | -0.18 | -0.13…-0.02 |
| worlds (branching) | 0.02-0.07 | -0.10…0.01 | -0.03…0.11 | -0.06 | -0.02…0.02 |
| identity chain | -0.16…0.23 | -0.34…0.23 | -0.03…0.18 | 0.15 | -0.08…0.60 |

- **Flat in unrelated data.**
  - Native cost does not grow with the number of unrelated records, perspectives or worlds (exponent |e| ≤ 0.15).
  - The anchoring probe agrees (`data/probe_anchor.json`): for one bound content, `deciding` costs 3.0-3.2 ms and
    `judged1` 3.2-3.5 ms. The audit `judged` costs 8.7-10.8 ms. All are flat as the unrelated history grows from
    60 to 843 attestations.
- **Growth with relevant data.**
  - Native cost grows with the history per content: F2-rows value_at goes from 3.4 ms (1 segment) to 25 ms
    (64 segments per thing, e ≈ 0.55). F1-tally value_at goes from 6.4 to 94 ms (e ≈ 0.74), because each content
    is tallied and the 64 contents of the asked thing are all judged.
  - Identity F2-rows grows with chain length (e ≈ 0.6 from 8 to 16 aliases).
- **Negative exponents** (production identity under conflict, F0 under conflict) come from questions with smaller
  classes at higher conflict, because denied links split the classes. They are not speedups.

### 4.3 Recursion: part-of closure (crash server; `data/rc_recursion.json`, rerun `data/rc_recursion-r2.json`)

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

Setup: a binary part-of tree; the closure of the root; 10 things, history 3, conflict 0.3. Cells are p50 / p95 in ms
over 5 warm repetitions, with the first execution after the schema definition and the server memory growth during
the form. Every form was checked against production: all correct.

Findings:
- **The audit's `parts_at` is super-linear.** It costs ×~8 per doubling of the tree (301 → 2,447 ms from 15 to 31
  nodes) and allocates 99-810 MiB. At 63 nodes it is OOM-killed at the 2 GB cap, in both runs (incident 5 and the
  rerun).
- **It judges each edge in both branches.** Its two disjunction branches (base and recursive) each judge the same
  edge. `parts_at1` (the same shape on the tally library) is already 7-22× faster. `parts_at2` judges the edge
  once before branching and is a further 2-2.5× faster (47 ms at 31 nodes, 105-107 ms at 63).
- **Bounded-depth unrolling adds nothing.** `parts_atd` costs the same as `parts_at2`. **Recursion itself is not
  the cost; repeated judgement is.**
- **Fastest native form.** One query for the judged edges plus a client closure ("rows + client") costs 41-53 ms at
  63 nodes, about the same as production (37-40 ms; 10 queries).
- **Validity.** The rerun (load 5-6.5) reproduces the overnight run (load 3-4) within the spread. The overnight
  63-node row was taken after an OOM restart without a settle period, and the rerun confirms it.

### 4.4 Slow case 1: the native question context (exp3; 2,137 ms in the audit; `data/rc_context.json`)

Same 20 contexts per seed (2 perspectives × 2 knowledge times × 5 valid times). Native answers were checked against
production for all 26 sub-answers of every context: 520 checks per seed and form, 0 mismatches.

| form | queries | seed 11 p50 / p95 ms | seed 12 p50 / p95 ms | first ms |
|---|---|---|---|---|
| production (worldmodel readers) | 370-389 (105 tx, ~1,575 rows) | 528 / 585 | 516 / 591 | - |
| A-audit (exp3 NATIVE, 6 unbound queries) | 6 | 2,341 / 2,515 | 2,585 / 2,856 | 2,500 / 2,816 |
| B-tally (parts_at1, judged1, deciding) | 3 | 102 / 199 | 128 / 220 | 152 / 155 |
| **C-rows** (2 deciding-row queries + client mapping) | 2 | **43 / 67** | **44 / 78** | 44 / 52 |

A-audit per query, as p50 ms for seed 11 / seed 12:

| query | seed 11 | seed 12 |
|---|---|---|
| `excluded_by` | **960** | **1,578** |
| `parts_at` | 706 | 525 |
| `slot_conflicts` | 261 | 238 |
| `slot_values` | 129 | 107 |
| `judged` | 111 | 79 |
| `deciding` | 28 | 27 |

The handover's breakdown (§3.1) has the same order.

Decomposition probes (one query each, p50 ms, seeds 11 / 12):

| probe | seed 11 | seed 12 |
|---|---|---|
| `deciding` over all located-at | 19.0 | 17.2 |
| `tally` | 18.3 | 18.7 |
| `judged1` | 19.3 | 19.6 |
| **`judged` (audit)** | **334** | **115** |
| `is_usable` over all attestations | 15.5 | 15.9 |
| `verdict_at` | 17.6 | 17.9 |
| `located_judged` | 195 | 119 |
| excluded_by candidate pairs (no function) | 4.0 | 3.2 |
| `parts_at` over all things | 306 | 416 |
| `parts_at1` | 46 | 69 |
| `parts_at` over the 6 asked wholes only | 319 | 323 |

Seed 11 started within about a minute of a crash-server restart (the end of the identity step at 10:26:28Z, before
the settle rule existed). Seed 12 is clean and agrees within 2-10%.

### 4.5 Slow case 2: identity closure (exp2; 7,746 ms in the audit; `data/rc_identity.json`, `data/rc_identity-20-40.json`)

Generator `exp2.generate` (names n, links 1.4n, attestations 4n), 3 seeds, 4 perspective/knowledge-time cases. All
names are answered in one query. Times are medians over cases of the per-case warm p50, in ms. "first" is the first
execution of that case's text after the schema definition. Correctness is against `exp2.python_classes`.

| form | names | cases answered | first p50 (max) ms | warm p50 (median of cases) ms | warm p95 (max) ms | correct | failures |
|---|---|---|---|---|---|---|---|
| A-audit | 5 | 12/12 | 1540 (17654) | 1453 | 15129 | all | - |
| A-audit | 10 | 4/12 | 2735 (7292) | 2565 | 8973 | all | 8 not run (audit measured at n <= 10 only) |
| A-audit | 20 | 0/12 | - | - | - | - | 12 not run (audit measured at n <= 10 only) |
| A-audit | 40 | 0/12 | - | - | - | - | 12 not run (audit measured at n <= 10 only) |
| B-tally | 5 | 12/12 | 51 (181) | 49 | 99 | all | - |
| B-tally | 10 | 12/12 | 185 (329) | 179 | 385 | all | - |
| B-tally | 20 | 6/12 | 235 (472) | 222 | 438 | all | 1 TL-P-8 panic, 5 not run (after a failure at this size) |
| B-tally | 40 | 0/12 | - | - | - | - | 12 not run (after a failure at this size) |
| C-rows | 5 | 12/12 | 13 (46) | 12 | 23 | all | - |
| C-rows | 10 | 12/12 | 25 (85) | 24 | 43 | all | - |
| C-rows | 20 | 12/12 | 40 (71) | 32 | 65 | all | - |
| C-rows | 40 | 12/12 | 64 (143) | 56 | 114 | all | - |
| D-bounded | 5 | 12/12 | 159 (306) | 147 | 610 | all | - |
| D-bounded | 10 | 12/12 | 2070 (4735) | 1703 | 4537 | all | - |
| D-bounded | 20 | 4/12 | 6164 (8158) | 5781 | 8128 | all | 1 OOM, 7 not run (after a failure at this size) |
| D-bounded | 40 | 0/12 | - | - | - | - | 12 not run (after a failure at this size) |
| M-material | 5 | 12/12 | 77 (299) | 76 | 312 | all | - |
| M-material | 10 | 12/12 | 467 (1741) | 461 | 2164 | all | - |
| M-material | 20 | 12/12 | 1120 (5627) | 991 | 5896 | all | - |
| M-material | 40 | 12/12 | 7749 (19227) | 7896 | 19372 | all | - |

Forms:
- **A-audit:** `same_class`.
- **B-tally:** `same_class1`.
- **C-rows:** one `deciding`-row query over all same-as links, plus a client union-find with the ID-5 block.
- **D-bounded:** depth-bounded recursion.
- **M-material:** stored established links plus `in_conflict1` (EXPERIMENT, NEEDS ARCHITECTURAL REVIEW).

Notes on the results:
- **TL-P-8.** `in_conflict1` (used by B-tally and D-bounded) **fails with the TL-P-8 panic at 20 or more names**:
  names 20 seed 2 bob, names 20 seed 3 system, and names 40 system for all seeds. This is deterministic per database
  and perspective (`tlp-immediate318/NOTE.md`). After a failure at a size, the harness does not run that form at
  that size again, so B-tally and D-bounded have no timing at 40 names; they are recorded as failing there.
- **OOM.** D-bounded was also OOM-killed once at 20 names (incident 10).
- **First executions.** The audit form's first execution at 5 names reached 17.7 s, and its warm cost was 1.5-2.6 s
  at 5-10 names. For larger sizes and first executions up to 291 s, see handover §3.2. The audit form was not run
  above 10 names.
- **Load.** The 20/40 rerun ended at a load of 6.5, so its last cases (40 names) are load-suspect. The C-rows timings
  at 40 names match those of the first run (53 vs 56 ms p50).

Decomposition (seed 1; n = 5 and 10, p50 ms; `rc_identity.json` → decomposition):

| probe | n = 5 | n = 10 |
|---|---|---|
| link_state over all links (audit) | 314 | 102 |
| tally over all links | 12-13 | 13.5 |
| `linked` (audit) | - | 203 |
| `linked1` | 18-25 | 25 |
| reach0: recursion over stored links only | 2.5-4.1 | 6.8 |
| `reach` (audit) | 550 (untimed smoke) | 390 |
| `reach1` | 38-56 | 62 |
| `component` (audit) | 504 (untimed smoke) | 457 |
| **component × component pairs (the join inside `in_conflict`)** | - | **609** |
| **`in_conflict` (audit)** | 2,224 (untimed smoke) | **2,534** |
| `in_conflict1` | 66-147 | 165 |

### 4.6 Slow case 3: measurement comparison PI-10 (~1.1 s versus 140 ms; `data/rc_measure.json`)

Run on e2-m-length-1 over HTTP, 15 repetitions, values in ms.

- **Rerun (settled), 11:43-11:47Z, load 4.8-5.9.** This is the main value in each cell.
- **Run 1, 11:02-11:05Z, load 3.3-4.6.** Shown in parentheses. Its pieces from `used` to "+ one condition
  negation" were taken within a minute of a TL-P-1 restart.

| form | p50 | p95 | first | correct |
|---|---|---|---|---|
| production (124 queries, 39 tx) | 138 (140) | 144 (150) | - | reference |
| audit PI-10 part 0 (pairs + nested negation) | 993 (1,257) | 1,013 (1,281) | 1,139 (1,452) | reference for the alternatives |
| audit PI-10 part 1 (used) | 120 (116) | 124 (118) | 196 (170) | |
| N1: counts instead of nested negation | 1,070 (1,070) | 1,122 (1,189) | 1,135 | yes |
| N2: N1 + `used` on the tally library | 468 (536) | 480 (549) | 586 | yes |
| N3: one row query, pairs and comparison in the client | 122 (137) | 135 (139) | 180 | yes |
| **N3b: N3 with `used1` (tally library)** | **62 (62)** | **67 (67)** | 115 | yes |

Decomposition of part 0. Every piece answers on 2 measurements and returns 1-2 rows (p50 ms):

| piece | rerun | run 1 |
|---|---|---|
| `wm_members` | 2.3 | 2.3 |
| `used` | 9.9 | 10.2 |
| **pairs of used** | **705** | **302** |
| + attributes and units | 1,045 | 872 |
| + one condition negation | 915 | 1,048 |
| full part 0 (schema `used`) | 1,079 | 1,075 |
| attestations without functions | 1.4 | 1.7 |
| conditions rows | 1.4 | 1.8 |

**PI-02d and PI-04b.**
- Production takes 7.5 and 8.4 ms.
- The audit's part 0 (query-local `with fun deciding`) panicked with TL-P-1:
  - PI-02d in both runs;
  - PI-04b in run 1 only. In the rerun it answered in 6.5 ms (nondeterministic, incident 7).
- `same_class1` gives the same identity members as the production-derived `wm_members` (2-4 ms).
- My PI-04b "deciding rows with same_class1" variant returns 0 rows where the audit's part 0 returns 1. Its members
  part agrees with `wm_members`, so the difference lies in my variant's pattern, not in the function. It is
  **marked WRONG** and used for no claim.

### 4.7 Slow case 4: nested negation over functions (TL-P-4; `data/rc_negation.json`)

Generator worlds: 10 things, conflict 0.5, history H = 3, 12 or 48 segments per thing (52, 212 and 835
attestations). Question: which located-at contents of thing x hold at t (system, now), for x1 and x5. That is 10
warm runs per form and size. All forms except the two lower bounds agree with `judged`. Times are p50 / p95 in ms
(`data/rc_negation.json`).

| form | H = 3 | H = 12 | H = 48 | note |
|---|---|---|---|---|
| pos-only (lower bound: no exclusion, not the answer) | 10 / 46 | 24 / 30 | 71 / 100 | |
| **neg-function** (`deciding` true and `not { deciding … false }`) | 25 / 49 | 27 / 33 | **97 / 114** | correct; **TL-P-1 panic** on 2 of 12 runs at H = 3 |
| judged (audit: 3 branches, each with a negated call) | 33 / 54 | 106 / 132 | **543 / 668** | correct |
| **tally** (one evaluation, counts, no negation) | 13 / 23 | 26 / 29 | **87 / 100** | correct |
| set-diff (two queries, client difference) | 23 / 30 | 47 / 78 | 152 / 179 | correct (2 round trips) |
| no-restart (`deciding` without its restart-rule negation; attribution only) | 9 / 32 | 18 / 22 | 47 / 70 | not the semantics |

- **One negation over a bound function call is cheap.**
  - neg-function costs 1.0-1.4× pos-only at H = 12-48, about the same as tally. It is cheaper than two queries
    with a client set difference, because the second round trip and the second evaluation outweigh the negation.
  - The expensive pattern is the audit's `judged`: the same `deciding` evaluated in three branches with a negation
    in each, i.e. 5.6× tally at H = 48, growing with history.
- **Restart-rule negation.** The restart-rule negation inside `deciding` accounts for about a third of its cost
  (no-restart 47 vs pos-only 71 ms at H = 48).
- **Nested negation.** For nested negation proper (PI-10), see 4.6: removing it (N1) gives no gain.
- **Panics.** neg-function panicked twice with TL-P-1 (`checker.rs:485:83`) at 11:05:11Z and 11:06:16Z: run 0 on
  the freshly defined schema, then run 1, the first query after the restart. All later runs of the same text (34)
  answered. This is nondeterministic and is consistent with handover §2.4. Measurements after each restart waited
  60 s.

## 5. Root causes of the four slow cases (observed versus suspected)

| case | observed cause (controlled experiment) | evidence | suspected (not shown) |
|---|---|---|---|
| **1. Context, 2.1 s** | (a) **repeated evaluation**: `judged` calls `deciding` in three branches, each with a positive and a negated call. `judged` costs 6-18× `deciding`, while `judged1` (one evaluation reduced to counts) costs the same as `deciding`. (b) `excluded_by` (41-61% of the context) applies three `not { … }` over function streams, one of them over `slot_conflicts`, which itself joins `located_judged × located_judged`. Its own candidate pairs cost 3-4 ms. (c) `parts_at` judges every edge in both recursive branches (4.3). **Not** over-computation from unbound queries: `parts_at` over the 6 asked wholes costs the same as over all things (319 vs 306 ms). Intermediate cardinality is small (8-93 rows per probe). | 4.4 probes and per-query table; 4.3 | Negations are evaluated per outer row, with no sharing across call sites (consistent with handover §3.7 items 1 and 3). |
| **2. Identity, 7.7 s** | (a) **self-join of the closure**: `in_conflict` evaluates `component` twice and joins them with `is`. That join costs 609 ms where `component` costs 457 ms, and `in_conflict` costs 2,534 ms. (b) The judgement is repeated per link per recursion step: `reach` costs 390 ms, `reach1` (tally) 62 ms, and the recursion over stored links (`reach0`) 6.8 ms. **Recursion itself is cheap.** Bounded-depth unrolling (D-bounded) is *worse* (1.7 s at n = 10, 6.8 s at n = 20) because it loses set semantics. (c) First execution: handover §3.2 / TL-P-7, up to 291 s (cited, not re-measured). | 4.5 decomposition and form table | `same_class` calls `in_conflict` in both disjunction branches, so the self-join may be evaluated twice per name (handover: "10× the sum of its parts"). |
| **3. PI-10, 1.1 s** | **The pair self-join of a function stream** (`used × used`), not the nested negation. Pairs of `used` take 302-705 ms (`used` alone 10 ms). Joining attributes and units onto the pairs takes it to 872-1,045 ms, and the condition negation adds -130 to +180 ms, i.e. nothing systematic. Replacing the nested negation with counts (N1) gives 1,070 ms against 993-1,079 ms, i.e. **no gain**. Computing `used` once and pairing in the client (N3) gives 122-137 ms; on the tally library (N3b) 62 ms. | 4.6 | The planner re-evaluates the second `used` per row of the first (consistent with the handover's q1/q2 factor of 10). |
| **4. Nested negation, TL-P-4** | Negation over a bound function call is **not** expensive by itself: `neg-function` ≈ `tally` ≈ 1.0-1.4× the positive call alone. The cost attributed to TL-P-4 comes from (a) **repetition**: `judged` re-evaluates `deciding` per branch and under each `not`, 5.6× tally at H = 48, growing with history; and (b) in PI-10, the **pair self-join** (case 3), not the nesting. Negation over function streams is, however, a **correctness and availability risk** (TL-P-1 panics, nondeterministic). | 4.7 | |

Across the four cases there is one common mechanism: **a function result used more than once in one query is
recomputed for each use**. This holds for the same call in several branches, under `not`, joined with itself, and
in both branches of a recursion. The evidence: every reformulation that evaluates each function once per binding
removes 80-98% of the cost, with identical answers. Recursion, unbound queries and data size are not the cause.
First execution (compilation, TL-P-7) is a separate, additive cost per schema version.

## 6. Best alternative formulations (all correct against production)

| formulation | idea | speedup |
|---|---|---|
| **F2-rows / C-rows** | One query returns the `deciding` rows (attestation, verdict) for the contents asked. A client mapping produces the three-valued judgement (holds / does-not-hold / disputed), exclusion as set difference, and closures (parts, identity union-find). | Context: 2,341-2,585 → 43-44 ms (55× vs audit, 12× vs production). value_at, holds and identity: 2-10× faster than production at p50. Identity at 40 names: 56 ms p50, 114 ms p95. |
| **F3-once (`parts_at2`)** | Judge each part-of edge once, then branch on output. | 8-52× vs `parts_at` (audit) from 3 to 31 nodes; faster than production up to 15 nodes, 2-2.8× slower at 31-63 nodes, where "rows + client" matches production (4.3). |
| **F1-tally (`tally`, `judged1`, `holds1`, `same_class1`)** | `deciding` evaluated once and reduced to `sum(pos), sum(neg)`; no negation. | `judged` 115-334 → 19 ms. Context B-tally 102-128 ms (20×). Identity 49-222 ms at 5-20 names. **However**, `in_conflict1` (still a component self-join) triggers TL-P-8 at 20 or more names. |
| **N3b (PI-10)** | One row query over `used1`, pairs in the client. | 993-1,257 → 62 ms (16-20×; 2.2× faster than production). |
| M-material (**EXPERIMENT ONLY, NEEDS ARCHITECTURAL REVIEW**) | Established same-as links written as a relation; closure over stored links. | Closure alone 15-22 ms at 40 names, but the conflict check (`in_conflict1`) still dominates: 7 s at 40 names. Not recommended even as an experiment until the conflict check is reformulated. |
| D-bounded (rejected) | Depth-bounded recursion instead of set recursion. | Slower (no set semantics): 0.15 → 6.8 s from 5 to 20 names. |

## 7. Proposed B1 performance budgets (evidence-based; for review)

Budgets are warm p95 on the lab hardware (Apple silicon, Docker VM, TypeDB 3.14.1), one query per call unless stated.
**First execution after a schema change** is budgeted separately: a service must warm every question text after each
start or schema change (TL-P-7).

| function / question | size at which it is set | budget p95 | scaling budget | F2-rows | F3-once | F1-tally | F0-audit |
|---|---|---|---|---|---|---|---|
| judgement of one content (`deciding` rows / tally) | ≤ 16 history segments per thing, any number of unrelated things (≤ 2,537 attestations measured) | **15 ms** | e ≤ 0.1 in unrelated data; e ≤ 0.7 in history per content | meets (≤ 14) | - | fails at ≥ 3 segments (p95 17-57; meets only at 1 segment) | fails (195) |
| value_at / holds for one thing | as above | **25 ms** | as above | meets (≤ 14) | - | meets up to 4 segments (≤ 24); fails at 16 (57) | fails |
| parts closure of one whole | ≤ 31 nodes / 63 nodes | **60 ms / 75 ms** | ≤ linear in nodes (F2 and F3 measured: ×2 per doubling) | meets (30 / 51-66) | meets at ≤ 31 (56-60), **fails at 63 (134-153)** | fails (118-126 at 31) | fails (3.4 s at 31; OOM at 63) |
| identity class of one name | chain ≤ 16, ≤ 40 names | **25 ms** | ≤ linear in class size | meets (≤ 19) | - | fails (82 at chain 16) | fails (646) |
| whole identity closure (all names) | ≤ 40 names | **150 ms** | ≤ linear in names | meets (C-rows p95 ≤ 65 at 20, ≤ 114 at 40) | - | fails (panics at ≥ 20, TL-P-8) | fails |
| question context (26 sub-answers) | exp3 world | **100 ms** | - | meets (≤ 78) | - | fails (199-220) | fails (2.5-2.9 s) |
| PI-10 | e2-m-length-1 | **100 ms** | - | N3b meets (67) | - | - | fails (1,013-1,281) |
| first execution after a schema change, per question text | any | **≤ 10× warm and ≤ 1 s** | - | meets (≤ 100 ms) | meets | meets | fails (up to 291 s, handover) |

Budget derivation:
- Per-call budgets are about 3× the trivial query cost (1.6 ms) plus the measured F2-rows p95, rounded up.
  Question budgets are set at or below production p50, so that a native path is never slower than today's
  production.
- The scaling budgets are the measured exponents of F2-rows with a margin.
- A function that fails a budget at a stated size is not a B1 candidate in that form.

## 8. Incidents and engine defects

- **Incidents.** `INCIDENTS.md` lists all incidents: OOMs, TL-P-1 panics, and TL-P-8. No query panicked the lab
  server after incident 2. The lab was restarted by hand once (incident 4); the crash server was restarted by the
  harness.
- **TL-P-1** (`checker.rs:485:83`) was reproduced on the crash server:
  - by the audit's PI-02d and PI-04b part 0 (11:02:49Z and 11:02:58Z);
  - by `neg-function` (positive `deciding` plus `not { deciding … false }`) at 11:05:11Z and 11:06:16Z;
  - It is nondeterministic: the same `neg-function` text answered at other times. `tlp1-schema-functions/NOTE.md`
    was updated with these data.
- **TL-P-8, new.** `executor/read/immediate_executor.rs:318:51`, "index out of bounds: the len is 0 but the index
  is 0".
  - Triggered by `in_conflict1` at 20 or more names. Two evaluations of the stream function `component1` are
    joined with `is` in one conjunction.
  - Self-contained repro: `tlp-immediate318/`. It contains `full/schema.tql` (the types used, the audit epistemic functions and the identity
    functions; no USWM code), `full/data-20-2.tql` (153 inserts) and `full/query.tql`.
  - With the handover's `run_repro.py`, the server died in 5 of 8 runs.
  - Reduction:
    - it needs the second evaluation of `component1` (one call: 0 of 3; second call to `reach1`: 0 of 3);
    - it does not need the `not` (3 of 3) or the "bad" judgement (3 of 3);
    - it does not reproduce with stored link judgements (0 of 495 runs over all extracted graphs).
  - It is deterministic per case inside the harness (`tlp-immediate318/NOTE.md`).
  - Impact on budgets: B-tally (`same_class1`) and D-bounded are **failing at 20 or more names**, not merely slow.

## 9. Validity notes and what was rerun

- **Invalid.** The overnight identity, context, measure and negation records (sleep or server down) are in
  `data/invalid-overnight/`.
- **Rerun with the settle rule.** The 10:05-10:26Z identity run (`data/rc_identity.json`) is valid at 5 and 10
  names. At 20 and 40 names some measurements followed a restart within a minute, so those sizes were rerun into
  `data/rc_identity-20-40.json`, which is used in 4.5.
  - The recursion step (63 nodes after an OOM restart) was rerun into `data/rc_recursion-r2.json`.
  - The measure step (PI-02d and PI-04b parts 1-2 and `wm_members`, timed within 6 s of TL-P-1 restarts) was
    rerun. Its first run is kept as `data/rc_measure-run1-postrestart-contaminated.json`.
- **Not re-measured.** First-execution costs at scale and memory retention are cited from the handover
  (TL-P-5..7, §3.4-3.6).
- **Memory of the audit forms** (crash server, `docker stats` sampling):
  - `parts_at` (audit) grows server memory by 99 MiB at 15 nodes and 810 MiB at 31 nodes, and is OOM-killed at the
    2 GB cap at 63 nodes. `parts_at1`, `parts_at2` and `parts_atd` show no measurable growth.
  - On the lab, the unbound exp3 audit set exceeded the 2.5 GB cap (incident 3) on a server already holding other
    plans. On the crash server, after a restart, it ran at about 1.0 GB peak.
  - Identity at 40 names reached the 2 GB cap (peak 2,047 MiB) with the audit form excluded.

## 10. Reproduction (one command)

```
WM_MAIN=<main checkout with scripts/wm_exclusive.py> \
HANDOVER_TOOLS=<handover>/tools \
zsh native/perf/run_all.sh
```

- The default runs every step: overhead, anchor, compare, recursion, identity, context, measure, negation. Add the
  steps `tlp8`, `identity2`, `recursion2` for the TL-P-8 repro and the settle reruns.
- Each step takes the timing lock, runs under caffeinate, and logs load and sleep state to `data/run.log`. Keep the
  lid open.
- Each step creates and deletes its own `b0-perf-*` databases on the lab (1736) or crash (1737) server.
- Then run `python3 -I native/perf/analyse.py` to regenerate `data/tables.md`, `data/exponents.json` and
  `data/plots/`.
- Run time is about 2.5 h, most of it in identity and context.

## 11. Files

- `native/perf/REPORT.md`, `INCIDENTS.md`
- `lib.py`, `gen.py`, `compare.py`, `analyse.py`, `overhead.py`, `probe_anchor.py`, `rc_*.py`, `run_all.sh`
- `variants/`
- `tlp1-schema-functions/`, `tlp-immediate318/`
- `data/`: raw JSON/JSONL, logs, tables, exponents and plots; invalid records in `data/invalid-overnight/`.
