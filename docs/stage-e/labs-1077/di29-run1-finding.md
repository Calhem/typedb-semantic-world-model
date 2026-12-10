# DI-29 chain finding: 29-D was not additive (found by the four-configuration suite)

- Run 1 (feature/di29-provenance, bb11314): the gates for 29-D to 29-G passed (focused tests, E2, e2s, sweeps), but the
  full suite failed 7 tests in all four configurations, from 29-D onward:
  tests/test_g_a2_traversal.py (6) and tests/test_g_a2_verification.py (1), all `KeyError: 'sides'` at
  physical.py `_describe`.
- Cause: 29-D read `e["sides"]` on frame edges. Production edges always carry sides, but the resolver's established
  input (parent, child, transform, support, disputed: the LABS-1.008 synthetic graphs) does not. The change made a new key
  required, so it was not additive. 29-F added two more such reads (`edges[i]["sides"]`).
- Fix: `.get("sides")` at the three sites, folded into 29-D and 29-F; the existing tests are unchanged. The 7 tests pass at the
  corrected 29-D (23 passed in the two files).
- History: force-pushing over the published branch was refused, so the corrected commits are on
  feature/di29-provenance-r2 (7249684). feature/di29-provenance (bb11314) is left as the record of run 1.
  A-C are identical in both (c7813c4, 2a4475c, 265c882). r2: 29-D dfdbd81, 29-E 59c36c4, 29-F 20c583f, 29-G 7249684;
  each differs from its run-1 commit only by the fix.
- Why the gate missed it: the defect check runs only the part's new tests, and the focused set holds only the DI-29/DI-39 files;
  the suite is the check that covers existing tests, and it caught it.
- Run 1 had no sleep events during the chain (first sleep 6 s after CHAIN-DONE).
