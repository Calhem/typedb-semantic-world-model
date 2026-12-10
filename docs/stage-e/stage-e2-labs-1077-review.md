# LABS-1.077 review: DI-39 merged, DI-29 implemented, e2-r2 specified

**Status: for architectural review. DI-29 is not merged. e2-r2 is specified only. E2 is not closed.**
- **main:** `c772d43`. It holds LABS-1.076 (merged `7ade247`) and DI-39 (merged `c772d43` under item 34).
- **DI-29:** branch `feature/di29-provenance-r2`, tip `7249684` (records `e51568d`, `77e31bf`), from `c772d43`. Not merged
  (item D).
- **DI-29 run 1:** branch `feature/di29-provenance`, `bb11314`, kept unchanged as the record of the run that found a
  defect in 29-D (§3.3).
- **This review and the LABS-1.077 documents:** branch `feature/labs-1077-review`, from `c772d43`.
- **Retained databases:** only read. Every database written was disposable and was dropped afterwards.

## 1. Summary

| Item | Outcome |
|---|---|
| A. Merge LABS-1.076 | merged `--no-ff` as `7ade247`, tree identical to the reviewed `d59101e` |
| B. Owner decisions | recorded in [decisions-labs-1077.md](labs-1077/decisions-labs-1077.md); M-027's gold preserved; CR-1 and CR-2 registered in [corpus-revision-register.md](labs-1077/corpus-revision-register.md) |
| C. DI-39 | 39-A and 39-B, every gate passed, 0 unexplained changes, no new semantic decision; **merged** (`c772d43`) under item 34. Real latency cost reported (§2.3) |
| D. DI-29 | 29-A to 29-G implemented additively, one commit and one gate per part; 29-H verified. Run 1 found 29-D not additive; corrected and every part re-gated (§3). **Not merged** |
| E. Validation | every part: defect check at the preceding revision, four-configuration suite, both query paths, sweeps, E1, E2-r1 and e2s with freezes verified. DI-29 boundary on four databases (§3.5). 0 unexplained changes |
| F. e2-r2 | [specification](labs-1077/e2-r2-specification.md), reviewer brief and retrospective plan; field mapping checked against the DI-29 answers (spec §2.2). Not implemented, frozen or run |
| G. Stage E3 | registered: [stage-e3-programme.md](labs-1077/stage-e3-programme.md). Nothing started |
| H. This review | pushed; stop for architectural review |

**Benchmarks:** E2 (frozen e2-r1) **188/192** and e2s **29/29** at every revision in this programme, the same as the
LABS-1.076 boundary: 0 gained, 0 lost, 0 newly forbidden, 0 fabricated derivations. E1 unchanged. DI-29 cannot move
a frozen score: the frozen evaluators do not read its fields. That is e2-r2's job.

## 2. DI-39 (merged)

Full record: [labs-1077/di39-review.md](labs-1077/di39-review.md) (on main).

### 2.1 What changed
- **39-A (`c28c1dc`, test fix `d6e1ccb`):** listing readers list every context-visible describes link with its
  canonical judgement (decision (b)). A profile reader concludes from a link only when it is ESTABLISHED.
- **39-B (`f42c87d`):** profile occurrence timing is judged across every admissible account (reusing DI-36's
  SD-CAU-10), certain only when all accounts agree; additive `usable_accounts`, `by_start`.

### 2.2 Validation
Both parts: defect tests fail at the preceding revision and pass at the part; suite passes in four configurations; E2
188/192 and e2s 29/29 unchanged. Boundary on four databases: 175 answers changed on each, all additive or newly
listed links with no conclusion drawn (status None), 0 residual; the 398 occurrence views identical.

### 2.3 Latency
Measured A/B (three alternating rounds, per-question median): E2 selective p95 **317 → 427 ms**, max 816 → 999 ms,
concentrated in M (250 → 389), P (174 → 248) and X (454 → 629), the readers DI-39 extended. A real cost of judging
every listed link, and within the 1000 ms criterion. Recorded, not optimised (E3 candidate).

## 3. DI-29 (implemented, not merged)

### 3.1 Parts

| Part | Commit (r2) | Change (all additive) | Readers changed (attributed) |
|---|---|---|---|
| 29-A | `c7813c4` | `explain`: `attestations` on both lists, `claim_support` on `initiated_by` | explain |
| 29-B | `2a4475c` | `changes`: state `sides` {for, against}; explanations gain `attestations`, `claim_support` | changes |
| 29-C | `265c882` | `effects_of` transitions gain `support` and `sides`; `changes` began/ended gain `sides` | changes, effects_of |
| 29-D | `dfdbd81` | physical: `sides` on poses, `where` `position_sides` and chain steps, `frame_info`; anchors `support`; `positions` | poses, where, transform_between, frame_info |
| 29-E | `59c36c4` | `facts_about` gains `constraint_support` (SD-CORE-3 (a)) | facts_about |
| 29-F | `20c583f` | `transform_between`: `search.disputed` with `on_chain`; `alternatives` lists unreviewed transforms | transform_between |
| 29-G | `7249684` | `links_considered` on causal answers: every describes link judged, with its DI-28 state | causes_of, effects_of, changes, explain |
| 29-H | (none) | measurement denial sides: already in production through DI-26; verified, not changed | – |

64 new tests across three files, each run on both query paths. No reader docstring or signature changed;
`benchmark/e2/spec/` equals `05f1002`.

### 3.2 Gates (r2)

| Part | Defect check at preceding revision | Gate (16 steps) | Suite (×4 configurations) | Sweep / tsweep / snapshot changed, residual | E2 / e2s |
|---|---|---|---|---|---|
| 29-A | fails (8) at `c772d43` | 16/16 | 1,748 each | 310 / 444 / 0, 0 residual | 188/192, 29/29 |
| 29-B | fails (6) at `c7813c4` | 16/16 | 1,756 each | 310 / 108 / 404, 0 | unchanged |
| 29-C | fails (4) at `2a4475c` | 16/16 | 1,762 each | 310 / 91 / 426, 0 | unchanged |
| 29-D | fails (8) at `265c882` | 16/16 | 1,770 each | 310 / 0 / 530, 0 | unchanged |
| 29-E | fails (10) at `dfdbd81` | 16/16 | 1,782 each | 310 / 0 / 5,878, 0 | unchanged |
| 29-F | fails (8) at `59c36c4` | 16/16 | 1,792 each | 310 / 0 / 150, 0 | unchanged |
| 29-G | fails (10) at `20c583f` | 16/16 | 1,802 each | 1,226 / 268 / 202, 0 | unchanged |

The constant 310 in the causal sweep is build-id renaming only (new attestation ids per build, normalised away); 29-G's
1,226 includes those 310 plus 916 answers gaining `links_considered`. Each part is attributed against the part
before it (29-A against DI-39's 39-B gate). Every change is a new DI-29 field on the readers the part names.
Records: `docs/stage-e/labs-1077/regression/29*` on `feature/di29-provenance-r2`. No sleep during any gate (power log).

### 3.3 Finding: 29-D was not additive (run 1)

Run 1 (`feature/di29-provenance`, `bb11314`) passed every focused gate, but the four-configuration suite failed 7
existing tests in every configuration from 29-D on (`test_g_a2_traversal.py` ×6, `test_g_a2_verification.py` ×1,
`KeyError: 'sides'`). 29-D read `e["sides"]` on frame edges: edges built from the database always carry it, but the
resolver's established input, the LABS-1.008 synthetic graphs, does not. 29-F added two more such reads.

Correction: `.get("sides")` at the three sites, folded into 29-D and 29-F; no test changed. Overwriting the published
branch was refused, so the corrected history is the new branch `feature/di29-provenance-r2`; A–C are the same
commits, D–G differ from run 1 only by the correction, and D–G were re-gated in full. Record:
[di29-run1-finding.md](https://github.com/Calhem/typedb-semantic-world-model/blob/feature/di29-provenance-r2/docs/stage-e/labs-1077/di29-run1-finding.md).

Why the gate missed it: the per-part defect check runs only the part's new tests and the focused set holds only the
DI-29/DI-39 files. The four-configuration suite is the check for existing behaviour, and it caught it, as intended.
Classification: an implementation defect in unmerged work, found by the process; not a production defect.

### 3.4 29-H
DI-26 (merged in LABS-1.076) already gives `measurements` `polarity`, `disputed_by` and `denials`, so a measurement
denial's sides are already in production. M-030's `d1` is at `compare_measurements .denials[0]` and
`.measurements[0].disputed_by[0]`. No code change; the evaluator rule is e2-r2 R-7.

### 3.5 Boundary on four databases

Run at `7249684` against the programme-start code `c772d43` (main), under `caffeinate -ims`, alone under
`wm_exclusive`; no sleep during the run. Suite: the 29-G four-configuration run at the same revision (1,802 each).
Record: `regression/di29-boundary-7249684/` on `feature/di29-provenance-r2` (`77e31bf`).

| Database | Answers | Changed | Additive (DI-29 fields) | Residual | Views (398) |
|---|---|---|---|---|---|
| `wm-probe-stage-e` (retained, read only) | 106,752 | 7,066 | 7,066 | 0 | identical |
| `wm-probe-pre-e-mp-u` (retained, read only) | 106,752 | 7,066 | 7,066 | 0 | identical |
| fresh build `wm-probe-l1077-fresh` (dropped) | 106,752 | 7,066 | 7,066 | 0 | identical |
| migrated copy `wm-copy-pre-e-mp-u-migrated` (dropped) | 106,752 | 7,066 | 7,066 | 0 | identical |

The same 7,066 on every database: 5,878 `facts_about` (`constraint_support`, 29-E); 404 `changes` (`sides`, with
`attestations`, `claim_support` and `links_considered` on 32); 354 `poses` (`sides`); 150 `transform_between`
(`alternatives`, `disputed`, with `sides` on 66); 110 `frame_info` (`positions`, with `sides` and `support` on 72);
90 `causes_of` and 80 `effects_of` (`links_considered`, with `sides` and `support` on 24 `effects_of`). No status,
judgement, support or existing field changed anywhere; the occurrence views show no judgement or role-presentation
difference.

### 3.6 Latency

Alternating A/B, three E2 rounds each (A = main `c772d43`, B = DI-29 tip `7249684`), per-question median, then
over the 192 scored questions. Record: `regression/di29-latency-ab/`.

| | p50 | p95 | max | M p95 | C p95 | P p95 | X p95 |
|---|---|---|---|---|---|---|---|
| A (main) | 64.7 ms | 396.3 ms | 976 ms | 279 | 235 | 223 | 594 |
| B (DI-29) | 64.5 ms | 410.4 ms | 1,024 ms | 275 | 233 | 232 | 578 |

DI-29's cost is small: p95 +14 ms, p50 unchanged, no family beyond run-to-run noise. The maximum is X-007 both times
(976 → 1,024 ms; it was 999 ms on the same code in the DI-39 A/B), well inside the 5 s budget. Single-run gate p95s
ranged 390–612 ms across the parts with no trend, which is why the A/B is the figure to use. The A/B percentile is
linear interpolation; applied to the DI-39 data it gives 322 ms where the DI-39 record says 316.5, so compare only
within one A/B.

## 4. Open items in four kinds (item 12)

**Semantic correctness defects: none open in E2.** DI-39 was the last (merged). The 29-D finding (§3.3) never reached
main.

**Production provenance deficiencies:**
- **DI-29**, implemented and validated, awaiting review. It carries every id the E2 evidence failures below need,
  in the field the e2-r2 specification names (spec §2.2, checked on the DI-29 answers): C-013, C-017 to C-020,
  SU-C-08, X-012 to X-015, C-022, C-026, F-010, F-011, SU-F-02.
- Outside E2's closure set, unchanged: DI-7 (formal derivation provenance), DI-14 (variant listings), DI-18 (export
  completeness).

**Evaluator deficiencies** (frozen e2 and e2-r1; addressed only by e2-r2, specified not built):
- EF-1 dispute sides: F-010, F-011, SU-F-02 (r2 R-2; needs DI-29 29-D).
- EF-3 lifted links: C-002, C-003, SU-C-03, SU-C-06 (R-1; answers already carry them).
- EF-4 documented refusals: C-029, X-024, X-025 (R-8); the cause of path agreement 189/192.
- EF-5 conformance probes: G-C-05, G-C-06, G-C-07, G-C-09, G-P-06 (R-9).
- New DI-29 fields not read: the DI-29 rows above (R-3, R-4, R-5).
- Per-certificate calibration: M-020 (R-6). Measurement denials: M-030 (R-7).

**Corpus defects:** CR-1 and CR-2 (M-027), registered; gold preserved under r1 and r2 (decision 8).

Not among the four kinds: DI-3, DI-4 (registered limitations), DI-10 (maintenance), DI-17 (evaluation-only), DI-20 to
DI-23 (performance and engine).

## 5. E2-D6 criteria (E2 is not closed, item 13)

Identical at main (`c772d43`) and at the DI-29 tip (`7249684`) under the frozen e2-r1:

| Criterion | Threshold | E2 | e2s | Kind of cause |
|---|---|---|---|---|
| supporting recall C | ≥ 0.90 | 0.7719 **fail** | 0.6667 **fail** | evaluator (EF-3, R-3 to R-5), with DI-29 |
| supporting recall F | ≥ 0.90 | 1.0 pass | 0.8 **fail** | evaluator (EF-1, R-2), with 29-D |
| inadmissible conflicting evidence | = 0 | 4 **fail** | 1 **fail** | evaluator (EF-1), with 29-D |
| path agreement | all agree | 189/192 **fail** (0 disagree, 3 consistent) | 29/29 pass | evaluator (EF-4) |
| every other criterion | | pass | pass | |

No outstanding criterion is a correctness threshold, and none is a production semantic defect. Each needs e2-r2 (and,
for the provenance rows, DI-29 merged). E2 stays open until they are resolved or explicitly adjudicated.

## 6. Other changes on this branch
- [deferred-issues.md](../core-0.4/deferred-issues.md): the status table was stale (it showed merged items as
  "awaiting review" or "not implemented"). Status cells now cite each merge commit on main; rows added for DI-37,
  DI-38 and DI-39; DI-29 marked implemented, awaiting review. Issue texts unchanged.
- e2-r2 specification §2.2 added: the DI-29 field check and N-1's second location (`links_considered`).

## 7. For the owner
1. **DI-29:** approve merging `feature/di29-provenance-r2` (and leave `feature/di29-provenance` as the run-1 record)?
2. **e2-r2:** approve the specification for implementation, isolated review, freeze and retrospective runs (spec §§4–7)?
3. **Latency:** DI-39's real cost (p95 317 → 427 ms) and DI-29's small one (396 → 410 ms): accept, or schedule as
   E3 candidates?
4. **This branch:** merge the LABS-1.077 documents and the register correction into main?
