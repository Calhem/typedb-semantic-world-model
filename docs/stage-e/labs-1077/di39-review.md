# DI-39 review record (LABS-1.077 items 25-34)

**Status:** every item-34 condition holds; integrated into main (merge commit recorded in the LABS-1.077 review).

Branch `feature/di39-listings-and-account-timing`, from main 7ade247 (the LABS-1.076 merge). Three commits:

| Commit | Kind | Part | What |
|---|---|---|---|
| c28c1dc | fix (production) | 39-A | profile readers list every describes link visible in the context, each with DI-28's link report (`link`); the occurrence's status is given only through a link judged ESTABLISHED. Core listings keep their frozen membership and gain additive judgements (`occurrence_links`, `description_links`) |
| d6e1ccb | test only | 39-A | three earlier tests compared whole `occurrences` entries; they now compare the frozen fields `{occurrence, status}` and assert the link is established. No production change |
| f42c87d | fix (production) | 39-B | the profile readers and `measurement_calibration` judge at every admissible account's start (DI-36's `_admissible_accounts`, SD-CAU-10). A judgement is given only when it is the same at every start; otherwise it is None, with each start's judgement in `by_start`. `usable_accounts` lists the accounts judged |

## Semantic basis (no new decision)

- 39-A applies the owner's decision (b) (LABS-1.077 item 16): list every link with its judgement; a profile reader draws
  a conclusion only through an ESTABLISHED link. The judgement is DI-28's `describe_link`; no new judgement mechanism.
- 39-B reuses DI-36's rule ("certain only under every admissible account", SD-CAU-10). Before, the answer depended on
  which account had the lowest identifier (LABS-1.075-A A6): a semantic correctness defect.
- No reader docstring changed. `benchmark/e2/spec/` equals 05f1002.

## Gates

| Gate | Defect check at the preceding revision | Focused (both paths) | Full suite | Sweeps (path agreement) | Snapshot (106,752) | E1 orig / rev | E2 / e2s | Freezes |
|---|---|---|---|---|---|---|---|---|
| 39-A c28c1dc | new tests fail at 7ade247 | 149 pass | 3 failed, 1699 passed: whole-entry comparisons, fixed test-only in d6e1ccb | 5388/5388, 8659/8659 | 141 changed, 0 residual | 267/272, 272/272 | 188/192, 29/29 | before and after |
| 39-B f42c87d | 34 failed, 2 passed at d6e1ccb (the 2 are presentation tests that hold by design) | 242 pass | 1738 passed in each of the four configurations | 5388/5388, 8659/8659 | 116 changed vs 39-A, 0 residual | 267/272, 272/272 | 188/192, 29/29 | before and after |

All runs used `caffeinate -ims` and `scripts/wm_exclusive.py`. The power log shows no sleep or wake event during any of them.
The records are in `regression/39a-c28c1dc/` and `regression/39b-f42c87d/`.

## Attribution (every changed answer)

- **Causal sweep:** 310 changed against 30a-b8bb5ed and against 39-A, all build ids only. **Temporal sweep:** 0 changed.
- **Snapshot of wm-probe-stage-e at 39-A, against the boundary 61a12ef:** 141 changed, all from the 39-A additive fields (`link`, `occurrence_links`, `description_links`) or listed links. 0 residual.
- **Snapshot at 39-B, against 39-A:** 116 changed, all from the additive `usable_accounts` (check_action 74, official_act 2, provenance 20, replacement 20). 0 residual.
- **Snapshot at 39-B, against the boundary:** 175 changed, 0 residual.
- **No status changed** on wm-probe-stage-e. No answer in the corpus has admissible accounts that disagree, so `by_start` never appears there. The 39-B behaviour is exercised only by `tests/test_zz_di39_account_timing.py`.
- **E2 and e2s:** no per-question verdict or evidence change at either part.

## Boundary regression (f42c87d against 7ade247, four databases)

Each database was snapshotted with the programme-start code (7ade247) and the boundary code (f42c87d), 106,752 answers
each, and attributed by the same rules. Run 14:23-19:03 UTC; no sleep or wake event. The four-configuration suite at
f42c87d is the 39-B gate's (same revision). Record: `regression/di39-boundary-f42c87d/`.

| Database | Changed | Additive only | Residual | Unexplained | Views (398) |
|---|---|---|---|---|---|
| wm-probe-stage-e (retained, read only) | 175 | 175 | 0 | 0 | identical; 0 judgements different |
| wm-probe-pre-e-mp-u (retained, read only) | 175 | 175 | 0 | 0 | identical |
| fresh build (dropped after) | 175 | 175 | 0 | 0 | identical |
| migrated disposable copy of mp-u (dropped after) | 175 | 175 | 0 | 0 | identical |

The 175 changes are: 39-A `link` with 39-B `usable_accounts` (check_action, official_act, provenance, replacement),
39-A `description_links` (process_steps 23), 39-A `occurrence_links` (measurements 18, compare_measurements 18) and 34
check_action answers gaining only `usable_accounts`. No existing entry's status, no judgement and no support changed
on any database. The 18 "listed link" answers carry 13 newly listed entries (o-bearing-replacement 12, o-split-c 1),
each a describes link visible in the context but with no link report at the start judged (not in effect then), so
`link` and `status` are None: listed, no conclusion drawn, as decision (b) requires.

## Latency (a cost, explained; the criterion passes)

The gates showed E2 p95 at 421-442 ms, against 318 ms at the LABS-1.076 gate 30a. To separate the code from the machine,
E2 was run three times at each of 7ade247 and f42c87d, alternating, on an otherwise idle machine
(`regression/di39-latency-ab/`):

| | p50 | p95 | max | M p95 | P p95 | X p95 | S, F, C |
|---|---|---|---|---|---|---|---|
| 7ade247 | 63 ms | 317 ms | 816 ms | 250 | 174 | 454 | unchanged |
| f42c87d | 65 ms | 427 ms | 999 ms | 389 | 248 | 629 | unchanged |

The increase is real and falls on the readers DI-39 changed: the profile readers now compute a link report for every
visible describes link (39-A) and judge at every admissible account's start (39-B), and `measurement_calibration` judges
across every account's window. The E2 latency criterion (p95 < 1000 ms) and the per-question budget pass. No
optimisation is attempted here (demonstrator priority); it is recorded for the LABS-1.077 review as a cost of DI-39.

## Item 34: integration conditions

| Condition | Holds | Evidence |
|---|---|---|
| every established gate passes | yes | both gates; four-configuration suite 1738 passed x4; boundary on four databases; E1, E2, e2s unchanged; freezes before and after; latency criterion passes |
| nothing unexplained | yes | 0 residual in every attribution (sweeps, snapshots, four boundary databases); 398 views identical; the latency increase is attributed above |
| no new semantic decision needed | yes | 39-A applies decision (b); 39-B reuses SD-CAU-10 (DI-36); no docstring change; spec equals 05f1002 |

One test-only follow-up (d6e1ccb) corrected three earlier tests that compared whole entries; it changes no production
code and is recorded in `regression/39a-c28c1dc/VALIDITY.txt`.
