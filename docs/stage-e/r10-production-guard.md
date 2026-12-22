# R-10: the production read guard (prepared, not merged)

Branch `feature/r10-production-guard`, from `main` (de8ea98). Prepared at the owner's request of 2026-12-21 (third
decision, point 7). **Not merged; the E3 baseline is unchanged.** The native readers have had the same guard since d9fb957.

## The defect
typedb-driver 3.14.0 (Python) can end a result stream early **without an error** when the driver is closed during the
read. The transaction still reports itself open, so code reading through it cannot tell. Register R-10, high priority.
The engineering handover keeps a standalone reproduction (`repro/R-10/`).

Production was exposed: through `WorldModel._reading`, 9 of 20 reads interrupted by closing the driver returned part of
the answer silently (LABS-1.085 guard probe). Closing the transaction or a transaction timeout never did.

## The correction
`WorldModel._reading` (every reader's read transaction) and `WorldModel.compatibility` check the driver when the read
transaction ends. If the driver has closed, what was read is refused with the new exception `ReadInterrupted`, and the
caches are emptied, so nothing filled by a cut-short read can answer a later question.

- **Cost:** one local call per read transaction (`Driver.is_open()`); no extra request to the server.
- **A lost answer, never a wrong one:** a read that finished just before the close is refused too.
- **Cannot be skipped:** a driver object that cannot say whether it is open (a wrapper without `is_open`) is refused
  with `TypeError` on its first read, never trusted.
- **Every read path is covered.** Every read transaction in `src/worldmodel` ends with the check:
  - `WorldModel._reading` (all readers) and `WorldModel.compatibility`;
  - the migration readers (`status`, `migrate`, `verify`, `representation_history`), through the new
    `typeql.reading(driver, database)`, which checks as the block ends, also on an early return;
  - the schema export (`snapshot`, the round-trip check, the module attribution), through `typeql.read_complete`.
  A static test fails if any function in the package opens a read transaction without the check. Write transactions
  (operations, profile installs, migration steps) need none: if the driver closes, their commit fails and nothing is
  written.

## Checks
| Check | Result |
|---|---|
| `tests/test_r10_read_interrupted.py`: refusal and cache reset, a wrapper without `is_open` refused, every read path guarded (static), uninterrupted reads, 20 interrupted reads | passes; in 15 repeated runs (300 interrupted reads) no partial answer was accepted |
| The same interrupted-read test without the correction | fails: 30,785 of 40,000 rows returned without an error |
| `scripts/r10_compare.py`: unchanged against corrected production, uninterrupted, on 5 stress worlds (holds and judgement for every recorded question) | 1,630 answers, **0 different** (2 refusals, the same on both sides); `r10/compare-uninterrupted.json` |
| Full test suite on a disposable 3.14.1 server | **1,989 passed**, 0 failed (two new guard tests included) |

## Why the first full run had 2 failures
`test_compatibility_gate.py::test_the_refusal_comes_before_any_domain_read` and
`test_j_d0_profiles.py::test_a_failure_at_commit_installs_nothing` replace the driver with small stand-ins (to record
queries, or to make a commit fail). The stand-ins offered only `transaction` and `databases`, so the guard's call to
`is_open()` raised `AttributeError` instead of the error each test expects. The guard itself was right.

A first remedy skipped the check for such wrappers. That would let a wrapper bypass the guard silently in production,
so it was withdrawn. The guard is now mandatory, and the test stand-ins pass `is_open()` through to the real driver.
A third stand-in (`test_i_c1b_provenance.py`) gets the same line; it passed only because its reads happen inside a
write operation. No production code, evaluation or benchmark was changed for this; only those three test stand-ins.

## Integration plan (prepared 2026-12-22; merging needs the owner's approval)
The correction is a production fix, independent of E3. It is integrated on its own, into `main` only.

**State.**
- The branch is `main` (de8ea98) plus its own commits, and `main` has not moved since. It contains nothing from E3.
- A trial merge into `main` has no conflicts.
- Nothing under `benchmark/`, `evaluation/`, `schema/` or `native/` is changed.

**The E3 comparison baseline stays as it is.** Native readers are compared with production as of `5938b81`, and every E3
gate checks that `src`, `schema`, `benchmark`, `tests` and `evaluation` on `feature/e3-b2-native` are identical to it.
Merging this correction into `main` does not touch that branch. Therefore:
- do **not** merge `main` or this branch into `feature/e3-b2-native` while B2 is measured against `5938b81`. The merge
  would be free of conflicts, so git would not warn; the frozen check is what would fail;
- when E3 is integrated, take the corrected production in as a separate step, with its own comparison: native readers
  against corrected production, expecting 0 different, since an uninterrupted read gives the same answer.

**Steps, once approved.**
1. Confirm `main` is still de8ea98. If it has moved, merge it into this branch and repeat the checks above.
2. Merge with a merge commit (`--no-ff`), so that one revert undoes the whole correction.
3. On the merged commit: the full test suite on a disposable 3.14.1 server, and `sh scripts/e2_freeze_verify_all.sh`
   (10 checks).
4. Push, and confirm the remote commit.

**What callers will notice.**
- `ReadInterrupted` (exported by `worldmodel`) where a cut-short read used to return part of an answer. Asking again on
  an open connection is safe: reads change nothing.
- A `TypeError` for a driver wrapper without `is_open()`. In this repository only three test stand-ins were affected.

**To undo:** revert the merge commit. No data or schema changes are involved.

**Not covered.** Only the Python driver 3.14.0 was tested. If TypeDB changes the driver to raise by itself, the check is
harmless and can stay.
