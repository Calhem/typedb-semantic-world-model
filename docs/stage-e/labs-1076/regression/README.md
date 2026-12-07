# LABS-1.076 regression records

Each semantic part is gated at its own revision (items 76-81): the focused tests on both query paths, the causal and
temporal sweeps (both paths), the retained-database snapshot of `wm-probe-stage-e` (106,752 answers) where the part
reaches its readers, E1 (original and revised), the E2 contract diagnostics, and the frozen E2 and e2s corpora under
evaluator revision e2-r1 with all three current freezes verified before and after. Every gate ran alone under
`scripts/wm_exclusive.py` (INFRA-1). Baseline: DI-36 at `dbd126e` (production code equal to main `46457c8`), from the
LABS-1.075 records. Scripts: [scripts/](scripts/) (paths scrubbed).

Sweep comparisons normalise attestation ids that fixtures do not name (random per build): a difference only in such
ids is `build-id`, not a semantic change.

## DI-31 31-A: exact content addressing (`8465082`)

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di31_exact_addressing.py`: 9 fail at `46457c8` (omitted optional role, partial set, `judgement`, load order), all pass at `8465082` |
| focused tests | 207 passed on each path |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 0 semantic changes (310 `build-id`) |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 0 changes |
| `wm-probe-stage-e` | 38 of 106,752 changed, all `holds` on parameterised content asked without parameters (GAP-SPATIAL-8), D-HO-2: 36 `has-quality` answers now cite every holding content (they cited the first in load order); one `frame-transform` and one `positioned-in` answer at the instant a transform and a position were replaced go from False (the ended record, first in load order) to True (the record that holds). [snapshot-stage-e-changes.txt](31a-8465082/snapshot-stage-e-changes.txt) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 186/192: X-023 gained, none lost; X-024 no longer cites `ap-hale` (forbidden evidence 1 → 0) but still fails, since it expects the 31-B refusal |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |
| superseded | the first gate, at `6af726c` (never pushed), found 3 `frame-transform` answers in a hypothetical world going STIPULATED → DISPUTED: the first combination rule counted a record overridden through the slot as a contradiction. The rule was refined and the commit amended; that gate is kept as found in [31a-6af726c-superseded/](31a-6af726c-superseded/) and is not acceptance evidence |
