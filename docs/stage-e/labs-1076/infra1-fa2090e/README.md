# INFRA-1 validation at `fa2090e` (LABS-1.076 items 15-29)

The correction is in [deferred-issues.md](../../../core-0.4/deferred-issues.md) (INFRA-1, "Correction").

| Check | Result |
|---|---|
| production code | unchanged: `git diff main fa2090e -- src evaluation benchmark probes` is empty (item 27) |
| infrastructure tests | `tests/test_zz_infra1_isolation.py`, 11 tests, in every configuration below: the ownership rule; two overlapping child test executions against the live server, finishing in either order; one killed while the other runs (the survivor keeps its databases and never deletes the killed run's); a stale run cleaned up while another runs; a live run refused for cleanup; uncertain ownership reported, never deleted; cleanup failures recorded with the rest still tried; an unreachable server; shared and exclusive locks, a killed exclusive holder releasing its lock, and a test session refused beside an exclusive run except one it started |
| full suite, four configurations | 1,552 passed in each (1,541 at `dbd126e` plus the 11 new tests): [suite-summary.txt](suite-summary.txt), [status-as-run.txt](status-as-run.txt) |
| how it ran | at `fa2090e` in a clean detached worktree, under `scripts/wm_exclusive.py` (the exclusive server lock; the four pytest sessions ran inside it through the inherited token), one run at a time; the Mac did not sleep (`pmset -g log` shows no sleep or wake between 10:03 and 11:07 UTC) |
| leftovers | none: after the run, `scripts/wm_test_runs.py list` shows no run ledger and no `wm-test-*` database. The two `wm-eval-*` databases left by invalidated LABS-1.075 runs are listed as other databases and were not touched (item 24) |

Sequential execution is kept for benchmarks and performance validation (item 25): every later gate in LABS-1.076 runs
under `scripts/wm_exclusive.py`.
