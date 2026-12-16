# TL-P-8 (proposed): server panic at `executor/read/immediate_executor.rs:318:51` (TypeDB 3.14.1)

## Verbatim log line (crash server wm-e3-crash, 2026-12-16)

```
2026-12-16T10:18:03.197684Z ERROR ThreadId(82) common/logger/log_panic.rs:101: A panic occurred panic.payload="index out of bounds: the len is 0 but the index is 0" panic.location="executor/read/immediate_executor.rs:318:51"
thread 'tokio-rt-worker' (1152) panicked at executor/read/immediate_executor.rs:318:51:
index out of bounds: the len is 0 but the index is 0
```

- The server process exits with code 1. It is not an OOM (OOMKilled=false).
- The full excerpt is in `panic-excerpt.log`.
- This is not TL-P-1 (`checker.rs:485/493`). The location does not appear in the TypeDB handover.

## What triggers it

- Every failing query evaluates `in_conflict1` (in `full/schema.tql`; the original is in `../variants/tally.tql`).
  The panicking forms are:
  - the probe `match … $x isa physical-object; let $b = in_conflict1($x, $w, $p, K); reduce $n = count;`;
  - `same_class1`, which calls it;
  - the D-bounded identity query.
- Shape of `in_conflict1`:
  - it takes the closure `component1` (a recursive stream function over `linked1`, which judges each same-as link
    through `tally` → `deciding` → `is_usable` / `verdict_at`, with negations);
  - it finds a same-as link `$c` from a member `$u` to a `$v` that is not `$u`, whose judgement is "bad"
    (`link_bad1`);
  - it evaluates `component1` a **second time** and joins it with `$v2 is $v`.

## Sizes, seeds and pass/fail (all on the crash server)

| names (links, attestations) | seed | perspective | `in_conflict1` probe | `same_class1` |
|---|---|---|---|---|
| 5 (4-5, 20) | 1, 2, 3 | system | pass (×3) | pass |
| 5 | 1, 2, 3 | bob | pass | pass |
| 10 (12-13, 40) | 1, 2, 3 | system / bob | pass | pass |
| 20 (24-27, 80) | 1 | system / bob | pass / pass | pass / pass |
| 20 | **2** | system / **bob** | pass / **PANIC** | pass / **PANIC** |
| 20 | **3** | **system** / bob | **PANIC** / pass | **PANIC** / pass |
| 40 (53-55, 160) | 1, 2, 3 | **system** | **PANIC** (×3) | **PANIC** (seed 1) |
| 40 | 1 | bob | pass | pass |

Sources:
- the timed identity run (`../data/identity.log`, 10:05-10:26Z, six panics);
- the dedicated extraction run (`results-original.jsonl`, 11:15-11:20Z), which gave the same outcome for every
  (size, seed, perspective).

**Determinism.**
- In the harness, the outcome was the same for every (size, seed, perspective) in both runs: every failing case
  failed both times, and every passing case passed.
- In the standalone full-form repro, the failing case died in 5 of 8 runs: the first run after loading sometimes
  answers.
- The outcome depends on the data (the judged link graph) and the perspective, not on size alone.
- The surrounding query also matters. The M-material query calls `in_conflict1` identically inside a disjunction
  (followed by `reach_m` instead of `reachd`), and it answered on the failing databases, while the D-bounded query
  died there.

## Reduction

1. **Stored judgements do not reproduce it** (`schema.tql`, `make_data.py`, `reduction/`, `reduce.sh`).
   - Setup: the same link graphs, with each link's judgement stored as booleans (`good`, `bad`) instead of computed
     from attestations. `in_conflict` has exactly the same shape (two `component` calls joined with `is`, `not`,
     `link_bad`).
   - Data:
     - all extracted graphs, including both failing ones (20/2 bob, 20/3 system) and 40/1 system;
     - three synthetic graphs.
   - Variants:
     - original;
     - fresh database each run;
     - inline query;
     - pairs only;
     - one call (no second `component`, no `is`);
     - no `not`;
     - `bad` matched directly;
     - second call to `reach`;
     - stream return.
   - Result: 99 configurations × 5 runs = 495 runs, **all answered** (`reduction.log`, `results-reduction.jsonl`).
   - So the panic needs the **computed** link judgement (the `tally`/`deciding` chain inside the recursion), not
     only the self-join shape.
2. **Full form without USWM code** (`full/`). `full/schema.tql` contains:
   - only the 14 attribute, 4 entity and 6 relation types used;
   - the audit's epistemic functions;
   - the identity functions.
   `full/data-20-2.tql` is the failing database (names 20, seed 2), dumped as one TypeQL insert with the handover's
   `dump_typeql.py`. `full/query.tql` is the bob probe. Reductions are `full/schema-f*.tql`.
   Data: 20 physical objects, 2 social objects, 1 world, 24 same-as, 80 attestations, 20 acceptances, 6 supersessions
(153 inserts, 27 KB).

**Results** (`full/runs.log`, `full/results.jsonl`; crash server, 11:47-11:48Z):

| schema / query | runs | died | note |
|---|---|---|---|
| `schema.tql` + `query.tql` (bob) | 5 | **4** | run 1 answered; runs 2-5 died, each just after a restart |
| same, `--fresh-each-run` | 3 | **1** | run 2 died |
| `schema.tql` + `query-system.tql` | 3 | 0 | same data, other perspective |
| f1-one-call: no second `component1` call (no `is` join) | 3 | 0 | **the second evaluation is needed** |
| f2-no-not: without `not { $u is $v; }` | 3 | **3** | the negation is not needed |
| f3-reach-second: second call is `reach1` instead of `component1` | 3 | 0 | needs the same function twice (or `component1`'s `is` branch) |
| f4-holds-not-bad: `link_holds1` instead of `link_bad1` | 3 | **3** | not specific to the "bad" judgement |

Minimal known trigger:
- two evaluations of the stream function `component1` in one conjunction, joined with `is`;
- the link judgement **computed** by the `tally` → `deciding` chain (stored judgements: 0 of 495);
- data that is not small: 20 names fail in some seeds and perspectives; 5 and 10 names never failed.

Not yet reduced: which part of `deciding` is needed, and whether the recursion in `reach1` is needed.

## Run

Crash server only, under the timing lock. Use the handover tools (`docs/typedb-engineering/handover/tools/` on
feature/typedb-handover, or the scratch copy).

```
python3 -I <tools>/run_repro.py --url http://127.0.0.1:8008 --database tlp8 \
  --schema full/schema.tql --data full/data-20-2.tql --query full/query.tql --runs 5 \
  --restart-cmd "docker start wm-e3-crash" --log-cmd "docker logs --tail 4 wm-e3-crash"
```

- Expected: `died` in most runs (4 of 5 here; run 1 may answer). The query for the system perspective
  (`full/query-system.tql`) answers on this database.
- To regenerate the files, use `zsh native/perf/run_all.sh tlp8 tlp8b` (needs WM_MAIN and HANDOVER_TOOLS):
  - `extract.py` builds the USWM fixture with the exp2 generator (USWM code is used only to create the data);
  - `make_data.py` writes the stored-judgement data;
  - `run_tlp8b.py` dumps the failing database and runs the reductions.
