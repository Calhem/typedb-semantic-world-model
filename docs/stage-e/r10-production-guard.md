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
- **Not covered:**
  - a driver wrapper without `is_open` (two tests use such wrappers) is not checked;
  - reads inside an operation use the operation's own write transaction. If the driver closes there, the commit fails and
    nothing is written.

## Checks
| Check | Result |
|---|---|
| `tests/test_r10_read_interrupted.py`: refusal and cache reset, wrapper without `is_open`, uninterrupted reads, 20 interrupted reads | passes; in 15 repeated runs (300 interrupted reads) no partial answer was accepted |
| The same interrupted-read test without the correction | fails: 30,785 of 40,000 rows returned without an error |
| `scripts/r10_compare.py`: unchanged against corrected production, uninterrupted, on 5 stress worlds (holds and judgement for every recorded question) | 1,630 answers, **0 different** (2 refusals, the same on both sides); `r10/compare-uninterrupted.json` |
| Full test suite on a disposable 3.14.1 server | **1,987 passed**, 0 failed (after the wrapper fix; see below) |

The first full run had 2 failures: two tests wrap the driver in objects without `is_open`. The guard now skips such
wrappers rather than failing them.

## To merge later
This needs the owner's approval. After a merge, the native transport's own guard
(`native/b2/transport.py`) and production's would check the same thing.
