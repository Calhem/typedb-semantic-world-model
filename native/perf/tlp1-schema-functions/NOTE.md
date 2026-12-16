# TL-P-1 with schema functions only (LABS-1.080 D, tag perf)

- **Event.** The lab server wm-e3-typedb panicked at 2026-12-15T17:25:55Z
  (`panic.location="executor/instruction/checker.rs:485:83"`, "internal error: entered unreachable code", exit 1).
  At that moment `native/perf/rc_negation.py` (an untimed smoke run, `--history 3 12 --reps 1`) was reading rows in database `b0-perf-neg`.
  Another agent was also using the lab server at the time, so attributing the panic to this run is likely but not proven.
- **Schema.** `<repo>/src` production schema, created by `WorldModel.create`. On top of it, `schema.tql` (the audit
  library `variants/audit.tql`, `variants/tally.tql` and `deciding_nr`) was defined in schema transactions.
  No query-local `with fun` was used.
- **Data.** `gen.build(drv, "b0-perf-neg", things=10, history=3, conflict=0.5, perspectives=0, idchain=0, parts=0)`
  (`native/perf/gen.py`, seed 1, production writers only).
- **Queries.** These are in `query.tql`, in run order. The run had no per-query log, so which query panicked is
  unknown. The prime suspect is `neg-function`: a positive call `let $a, $v in deciding(...)` and a negation over the
  same function, `not { let $a2, $v2 in deciding(...); $v2 == false; }`, with has-constraints in the main
  conjunction. This is the audit's TL-P-1 shape without `with fun`.
- **Status (2026-12-16, crash server, per-query log `data/negation.log`).** Confirmed: `neg-function` panicked at
  `checker.rs:485:83` on H = 3, x1, run 0 (11:05:11Z, the first query after the schema definition) and run 1
  (11:06:16Z, the first query after the restart). The same text then answered in all 34 later runs (H = 3, 12, 48;
  x1, x5). This is nondeterministic and is consistent with handover §2.4. The audit's PI-02d and PI-04b part 0
  (query-local `with fun deciding`) also panicked there at 11:02:49Z and 11:02:58Z (`data/measure-run1.log`).
  Per the rules, nothing was retried on the lab server.
- **Reproduce (crash server only).** `B0_PERF_SERVER=crash uv run --offline python -I native/perf/rc_negation.py --history 3 --reps 1`
  (it now logs each query before running it).
