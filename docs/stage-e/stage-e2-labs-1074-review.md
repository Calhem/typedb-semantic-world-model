# LABS-1.074 review: Production Correction 5, DI-28 causal applicability

**Status: for review. DI-28 is not merged. DI-35 and DI-36 are planned, not implemented.**
- **Branch:** `feature/di28-causal-applicability`, from main `a74f71f` (the DI-33 merge).
- **Revision tested:** `3826195`. Every later commit changes only documents.
- **Retained databases:** only read. Every database written was disposable (`wm-test-*`, `wm-eval-*`, `wm-copy-*`,
  `wm-probe-di28-fresh`) and was dropped afterwards.

**What it does:**
- **DI-33 merged** (`a74f71f`), and its decisions recorded (§1, §2).
- **Lifting needs established links.** A causal claim stated between descriptions is lifted to another description or
  occurrence only through describes links that are **established** in the reader's context, on both sides (§3).
- **Every link used is cited.** Each one has its state, judgement and attestations (`lifted_via`, now a list).
- **`effects_of` entries and `changes` explanations** carry `occurrence_status` and `applies` (SD-CAU-9).
- **A combined DI-35/DI-36 plan** (§10).

**Results in brief:**
- **Suite:** 1,344 passed in all four configurations (DI-33's 1,289 plus 55 new tests), 0 failed.
- **Defect tests:**
  - All 16 defect tests fail at the DI-33 baseline on their assertions: the old code lifts through missing, denied,
    disputed, unreviewed and not-yet-recorded links.
  - All 16 pass at DI-28, on both query paths.
- **Reference answers:** 106,752 answers on four databases (two retained, a fresh build, a migrated copy):
  - 187 changed on each, every one attributed: 120 link citations and 275 added fields;
  - 0 unexpected changes;
  - no legitimate lift withdrawn;
  - the 398 views are identical.
- **Focused causal sweep:** 5,388 answers, 790 changed, all attributed, 0 unexpected. Both query paths agree on all
  5,388.
- **E1:** 267/272 and 272/272, identical per question to DI-33.
- **E2 (frozen e2-r1):** **178/192**, up from 175. C-001, C-002 and C-003 are gained, nothing is lost.
- **Supplemental corpus:** **19/29**, up from 17. SU-C-04 and SU-C-05 are gained.
- **Forbidden evidence:**
  - E2: 7 → **1**; the one left is X-024, which belongs to DI-31.
  - Supplemental: 2 → **0**.
  - 0 new forbidden citations and 0 fabricated derivations.
- **Not done:** DI-28 is not merged; DI-35 and DI-36 are not implemented.

**For the owner (§11):**
1. D-OS-3: a link's valid time is the reader's t (as implemented), not the account start (as the plan said).
2. `links_considered` is not added.
3. A frozen-evaluator limitation is registered as EF-3: link attestations cited in `lifted_via` are not extracted.
4. Five DI-35/DI-36 decisions (OD-2 to OD-5, with OD-1 = D-OS-3).
5. Approval to merge DI-28.

## 1. DI-33 integration (items 1–6)

| Item | Record |
|---|---|
| verification | DI-33 at `1240972`: the five freezes verified at their own revisions; the branch is clean |
| merge | **`a74f71f`** (`--no-ff`) into main, pushed and confirmed with `git ls-remote`. Its tree is identical to `1240972` |
| baseline | `a74f71f` is the DI-28 executable baseline. Its readers equal `74e9483`'s, so DI-33's stored reference answers (LABS-1.073 §8) are the comparison baseline |
| branch | `feature/di28-causal-applicability` from `a74f71f` |

Details: [decisions-labs-1074.md](di28-causal/decisions-labs-1074.md) "Integration".

## 2. Recorded architectural decisions (items 7–18)

Recorded in [decisions-labs-1074.md](di28-causal/decisions-labs-1074.md) (commit `c9a6153`), as given:
- **D-33-D deferred to DI-36.** Its acceptance criterion ("empty intervals establish no ordering") is outstanding,
  and it is registered in [deferred-issues.md](../core-0.4/deferred-issues.md) under DI-36.
- **The instant module** is in the default module sets.
- **`record_event`'s no-end default** is temporarily accepted and registered under DI-36 for explicit resolution.
- **No migration.** The 44 records are unchanged, and the classification evidence and migration plans are kept.
- **Migration records** are described as "auditable and tamper-evident against independently retained digests".
- **The frozen E2 reader docs** are kept exactly as frozen. Current reader docs are kept apart, in
  [docs/readers/](../readers/README.md).
- **The compatibility boundary** is registered as public documentation requirement **PD-1**
  ([public-documentation-requirements.md](../public-documentation-requirements.md)).

## 3. DI-28 production changes and reader inventory (items 19–36)

### 3.1 Inventory first
[reader-inventory.md](di28-causal/reader-inventory.md) (commit `33495a4`, before any code) lists every reader that
reads `describes` links, and marks whether it performs causal lifting. Only the lifting readers change:
- `causes_of`;
- `explain`, through `causes_of` and the initiator's occurrences;
- `changes` explanations;
- `effects_of` (SD-CAU-9 fields only).

`occurrence_status` and `occurrence` already use the canonical judgement. `occurrences_of`, `descriptions`,
`process_steps`, `actions_of`, `before` and `interval` do not lift and are unchanged.

### 3.2 The change (commit `c33c904`, `src/worldmodel/dynamics.py`)
- **One judgement path.**
  - `_links` reads the canonical records of the `describes` contents naming a subject, at the reader's t.
  - `link_state` maps a record to one of: established, missing, denied, disputed, unreviewed, not accepted,
    not in effect, not established.
  - `link_report` gives the state with the judgement, status, support and attestations.
  - `_established_occurrences` gives the occurrences a description has an established link to.
  - No new judgement rule: a link is judged like any other content (item 34: no new ontology).
- **`causes_of`.**
  - A claim about another description is lifted only if the bridge link (queried id ↔ the claim's effect) is
    established, and, when the cause is a description, the cause has an established link (D-CO-1, D-CO-3).
  - Otherwise the claim gives **no entry** for this question. It is not a negative conclusion (item 25), and the
    claim is still listed, unchanged, when the question is about its own effect description.
  - `lifted_via` cites every link used, effect side first, with its attestations (D-CO-2), and never the claim's own
    attestations.
  - `cause_occurrences`, `occurrences` and `applies` count established links only.
- **Mixed answers.** A question can get direct claims and lifted claims together. Direct claims are never removed
  (the attribution treats a removed direct entry as unexpected, and found none). A direct claim whose cause
  description has no established link stays, with empty `cause_occurrences`.
- **`effects_of` and `changes` (SD-CAU-9).** `occurrence_status` and `applies` are added to each `effects_of` entry
  (at t) and each `changes` explanation (at t2). They are additive; inclusion, timing and claim judgement are
  unchanged (DI-35).
- **`describes_link(world, description, occurrence, t, as_of, perspective)`** is a public reader that answers "why
  was this not lifted?" for any pair.
- **Frozen reader docs.** The docstrings and signatures are unchanged, because they render the frozen E2 reader docs.
  The behaviour is documented in [docs/readers/causal.md](../readers/causal.md) and in code comments.

### 3.3 Deviations from the DI-28 plan
- **A link's valid time is the reader's t**, not the account start that
  [di28-plan.md](di33-instant/di28-plan.md) §2 proposed. The reasons are in the inventory ("Valid time of a link"):
  - the approved `causes_of` contract fixes t as the time of judgement;
  - `occurrence_status` already judges links at t;
  - the account start is undefined without an accepted account.

  This is open item **D-OS-3** (§11).
- **`links_considered` is not added.** The plan proposed listing non-lifting links in each answer. The list
  contract of `causes_of` has nowhere to put links that lift no claim: they belong to no entry. Adding a wrapper
  would break the frozen answer shape. `describes_link` answers the same question on demand. This is for the owner
  (§11).

### 3.4 Boundaries kept
- No DI-35 change (inclusion, B-time, claim time), DI-29 change (other provenance) or DI-36 change (ordering).
- DI-33 representations are respected: an instant link holds only at its instant; an explicitly empty link is not
  treated as an instant.
- Links outside the knowledge-time, world or perspective context show as "missing", by design, so nothing leaks
  across contexts.

## 4. Focused validation and pre-correction defect reproduction (items 37–51)

`tests/test_zz_di28_causal.py`: 55 tests, each on both query paths.

| Area | Tests |
|---|---|
| established links on both sides lift and are cited with their own attestations | yes |
| an occurrence cause needs only the effect-side link | yes |
| each link state (missing, denied, disputed, unreviewed, not in effect, not established) is reported distinctly and does not lift | 6 states × 2 paths |
| an effect description whose link is disputed does not lift | yes |
| competing descriptions of one occurrence lift only through the established one | yes |
| an unliftable accepted claim stays at the description level; no negative conclusion is drawn | yes |
| no unestablished link is cited as support | yes |
| knowledge time: a link rejected and denied after review lifts before the review and not after; a link recorded after review lifts only from then | yes |
| perspectives with different acceptance lift differently | yes |
| hypothetical worlds inherit or override the links (`branch_at`) | yes |
| DI-33: an instant account lifts through its established link; an instant link holds only at its instant; an explicitly empty link is not an instant | yes |
| SD-CAU-9 fields in `effects_of` and `changes` | yes |

**At the DI-33 baseline (`a74f71f`):**
- 51 of the 55 tests fail.
- **All 16 `test_defect_*` tests fail on their assertions.** The old code lifts through a missing, denied, disputed,
  unreviewed, not-yet-in-effect or empty link (12), through a disputed effect-side link (2), and through a link
  before and after it is rejected (2).
- The other 35 failures check the new form or the new reader (`lifted_via` as a list, `describes_link`, the
  SD-CAU-9 fields).
- The 4 that pass at the baseline are preservation tests: an unliftable claim stays at the description level, and an
  instant account lifts through its link. They are meant to pass on both versions.

Two existing tests asserted the old `lifted_via` form and were updated to the D-CO-2 form:
`test_h_b2_causality.py` and `test_h_b4_consolidation.py`. The DX-9 check in `probes/e2_contract_diagnostics.py`
reads the list form.

**Adjacent files.** The causal-adjacent test files give 261 passed on each path.

## 5. Full regression (items 52–60)

Results: [di28-causal/regression/](di28-causal/regression/README.md). Script: `scripts/regress-di28.sh`, one step at
a time; no two database-using runs overlapped.

| Check | Result |
|---|---|
| full suite, selective path | **1,344 passed** (14 min), and **1,344 passed** with `WM_PROFILES=1` (17 min) |
| full suite, full path | **1,344 passed** (14 min), and **1,344 passed** with `WM_PROFILES=1` (15 min) |
| E1 original / revised | **267/272**, **272/272**: identical to DI-33 per question, timings aside |
| contract diagnostics (dx) | DX-8, DX-9 and DX-10 (D-CO-1, D-CO-2, D-CO-3) were reproduced and **are no longer reproduced**. The other 11 are unchanged; both paths agree on every diagnostic |
| views (398) | identical on all four databases |

**Spatial and identity sweeps not rerun** (item 60). DI-28 changes only `dynamics.py`'s causal readers, and the
inventory shows that no spatial or identity reader calls them. The 106,752 reference answers include every spatial
and identity reader, unchanged on all four databases, which confirms it.

**Cost.**
- The causal sweep took 521 s with DI-28 against 339 s at the baseline (both paths together).
- Individual calls: `causes_of` is slightly slower on the selective path and about 2.5 times slower on the full path,
  for example 401 ms against 152 ms for `causes_of(o-trip)` on the full path.
- The extra work is the canonical judgement of each link. Every call stays within the 1 s budget.

## 6. Reference-change attribution

`probes/di28_attribute.py` (commit `3826195`) attributes every changed answer, field by field, to a rule of the
approved correction (D-CO-1, D-CO-2, D-CO-3, SD-CAU-9). Anything else is UNEXPECTED. Link states are read with the
DI-28 code (reading only).

| Database | Answers | Changed | D-CO-2 citation | SD-CAU-9 fields | Lifts withdrawn | Unexpected |
|---|---|---|---|---|---|---|
| `wm-probe-stage-e` (retained, read only) | 106,752 | 187 | 120 | 275 | 0 | **0** |
| `wm-probe-pre-e-mp-u` (retained, read only) | 106,752 | 187 | 120 | 275 | 0 | **0** |
| fresh build, both code versions on one database | 106,752 | 187 | 120 | 275 | 0 | **0** |
| migrated copy of `-mp-u` (disposable) | 106,752 | 187 | 120 | 275 | 0 | **0** |

**What the 187 answers are:**
- 75 `causes_of` answers. These hold the corpus's 120 lifted entries, all through established links, so they now
  cite their links.
- 80 `effects_of` answers.
- 32 `changes` answers.

The corpus has no unestablished link to remove a lift through. That is why the focused sweep exists.

**Focused causal sweep** (`probes/di28_causal_sweep.py`). It covers:
- every E2 and supplemental fixture with causal steps, and the DX-8/9/10 fixtures;
- × every world, up to six valid times, every knowledge-time mark and up to four perspectives;
- `causes_of` on every occurrence and description, and `effects_of` on every description;
- both paths.

| Category | Fields |
|---|---|
| D-CO-1: lift withdrawn, the cause description has no established link | 46 |
| D-CO-3: lift withdrawn, the bridge link is disputed | 4 |
| D-CO-3: `cause_occurrences` loses an unestablished occurrence | 6 |
| D-CO-3: `occurrences` loses an unestablished occurrence | 10 |
| D-CO-2: citation | 46 |
| SD-CAU-9: fields added | 720 |
| **unexpected** | **0** |

5,388 answers, 790 changed. The two paths agree on all 5,388 at both revisions.

## 7. Frozen E2 and supplemental results (items 61–74)

The frozen evaluator e2-r1, unchanged, ran in a clean detached worktree at `3826195` (Python 3.13), each question on
both paths. `FREEZE-final`, the supplemental `FREEZE` and `FREEZE-r1` were verified **before and after** (rc 0).
Results: [regression/e2/3826195/](di28-causal/regression/e2/3826195/).

| Corpus | historical (`f183dde`) | DI-32/DI-38 (`a816f7d`) | DI-33 (`72b865f`) | **DI-28 (`3826195`)** |
|---|---|---|---|---|
| E2 final, scored correct | 156/192 | 168/192 | 175/192 | **178/192** |
| supplemental | 17/29 | 17/29 | 17/29 | **19/29** |
| conformance K-S-04, K-S-05 | — | pass | pass | **pass** |

**Per question against DI-33: 5 gained, 0 lost.** Only the DI-28 targets change, in verdict or in evidence.

### 7.1 The DI-28 targets

| Question | Correct | Failures before → after | Supporting evidence (precision; recall) | Forbidden citations |
|---|---|---|---|---|
| **C-001** | no → **yes** | incorrect, forbidden, inadmissible → **none** | 0.5 → **1.0**; 1.0 | cc-gossip, cc-rumour, cc-spike-trip → **none** |
| **C-002** | no → **yes** | incorrect, forbidden, inadmissible, missing → **missing-evidence** | 0.75 → **1.0**; 0.6 | cc-gossip → **none** |
| **C-003** | no → **yes** | incorrect, forbidden, inadmissible, missing → **missing-evidence** | 0.6 → **1.0**; 0.5 | cc-gossip, cc-rumour → **none** |
| **SU-C-04** | no → **yes** | incorrect, forbidden, inadmissible → **none** | 0.5 → **1.0**; 1.0 | c4d → **none** |
| **SU-C-05** | no → **yes** | incorrect, forbidden, inadmissible → **none** | 0.0 → none cited (the answer is empty, as the gold requires) | c5 → **none** |
| **SU-C-06** | yes → yes | missing-evidence → **missing-evidence** | 1.0; 0.333 | none |

**Correctness and evidence correctness, separately:**
- All six targets are now correct.
- C-001, SU-C-04 and SU-C-05 are also evidence-clean.
- C-002, C-003 and SU-C-06 are correct but still `missing-evidence`. The missing items are the describes-link
  attestations:
  - C-002: dl-surge, dl-trip;
  - C-003: dl-spike, dl-surge, dl-trip;
  - SU-C-06: lk-blackout, lk-breaker.

  **The answers cite every one of them**, in `lifted_via` (checked in the raw answers).
- The frozen extractor (`evaluation/e2/evidence.py::_causal_claim`) reads only each claim's `attestations` and
  `applies`, not `lifted_via`. So **SU-C-06's evidence-only deficiency is an evaluator limitation, not a production
  defect**.
- The same holds for untargeted SU-C-03 (lk-overfill, lk-spill), which is unchanged.
- It is registered as **EF-3** (§11). The evaluator is frozen and is not changed.

**Every change in causal applicability, status, evidence and provenance:**
- **C-001 and SU-C-04:** the lifts through links that are not established are gone (cc-gossip, cc-rumour and
  cc-spike-trip; c4d). The legitimate lift remains and cites both links.
- **C-002:** the gossip lift is gone. a-surge remains, citing dl-trip and dl-surge.
- **C-003:** the lifts of cc-gossip and cc-rumour are gone. a-spike and a-surge remain, citing their links.
- **SU-C-05:** the lift through a disputed link is gone, and the answer is now empty, as the gold requires.
- Nothing else changes in any of the 229 + 31 questions: no other answer, status or evidence.

### 7.2 Forbidden-evidence reconciliation (items 67–69)

| Corpus | DI-33 | Removed by DI-28 | Remaining | Remaining belongs to |
|---|---|---|---|---|
| E2 | 7: C-001 (cc-gossip, cc-rumour, cc-spike-trip), C-002 (cc-gossip), C-003 (cc-gossip, cc-rumour), X-024 (ap-hale) | **6** (C-001 ×3, C-002 ×1, C-003 ×2) | **1**: X-024 ap-hale | DI-31 (X-024's target) |
| supplemental | 2: SU-C-04 (c4d), SU-C-05 (c5) | **2** | **0** | — |

**Newly introduced forbidden citations: 0. Fabricated derivations: 0**, in scored questions and probes, on both
corpora.

### 7.3 E2-D6 criteria, path agreement, latency, conformance

| Criterion (E2 final) | DI-33 | DI-28 | Verdict |
|---|---|---|---|
| correctness C | 0.733 | **0.833** | fail (≥ 0.95) |
| correctness S, F / M / P / X | 1.0, 1.0 / 0.914 / 0.88 / 0.929 | unchanged | S, F pass; M, P, X fail |
| supporting recall C | 0.754 | 0.754 | fail (EF-3 accounts for the link attestations) |
| supporting precision (all) | 0.9832 | **0.9976** | fail (= 1.0 required; X-024) |
| forbidden evidence cited | 7 | **1** | fail (= 0; X-024, DI-31) |
| inadmissible conflicting evidence | 4 | 4 | fail (EF-1: F-010, F-011) |
| alternatives as support / unattributed evidence | 0 / 0 | 0 / 0 | pass |
| fabricated derivations | 0 | 0 | pass |
| path agreement | 192/192 | **192/192** | pass |
| selective p95 latency | 299 ms | **351 ms** | pass (< 1000) |
| over the 5 s budget | 0 | 0 | pass |

**Supplemental corpus:**
- correctness C goes from 0.5 to **0.7**;
- precision from 0.8966 to **0.963**;
- forbidden citations from 2 to **0** (pass);
- path agreement stays 29/29;
- selective p95 is 105 ms (was 87).

**Latency.**
- Family C's selective p95 rises from 164 to 344 ms, consistent with the per-call cost in §5.
- The families DI-28 does not touch rose 10–25% in this run (S from 38 to 47 ms, F from 79 to 96), so part of every
  difference is run-to-run variation.

**EF-1 is preserved** (F-010 and F-011, inadmissible conflicting evidence, unchanged until DI-29). The evaluator and
freezes are unchanged. **The results are stored under the revision `3826195`**, apart from the frozen results and
DI-33's.

## 8. Remaining implementation and provenance defects

**Still failing, each with its registered owner, all unchanged from DI-33:**

| Owner | Questions |
|---|---|
| DI-35 | C-007, C-012, C-013, SU-C-07, SU-C-08, SU-C-09 |
| DI-36 | P-013, P-014, SU-P-01, SU-P-03 |
| DI-34 | M-022, SU-M-06, SU-M-07 |
| DI-26 | M-027, M-030 |
| DI-31 | X-023, X-024 |
| DI-27 | X-025 |
| DI-30 | SU-M-04, SU-M-05 |
| DI-24 | SU-M-08 |
| untargeted | C-018, C-029, P-012 |

**Evidence-only (correct answers):**
- EF-3: C-002, C-003, SU-C-03, SU-C-06;
- EF-1: F-010, F-011;
- other missing evidence, unchanged and outside DI-28: C-017, C-019, C-020, C-022, C-026, M-020, X-012 to X-015,
  SU-F-02.

**Remaining contract diagnostics** (unchanged, outside DI-28): DX-2 (D-WH-5, D-PO-3), DX-3 (D-ME-5), DX-4 (D-CM-6),
DX-6 (D-VA-3), DX-7 (D-FA-1), DX-11 (D-EX-1, D-EX-4), DX-12 (D-EX-3), DX-13 (D-CH-1), DX-14 (D-EF-1).

**Observations, recorded and not changed:**
- `occurrences_of` and `descriptions` (public, non-lifting) still admit a disputed link. This is the D-CO-3 pattern
  outside causal lifting, used by `actions_of`, `process_steps` and the profile readers. A later decision is needed
  on whether non-causal listings should also use the canonical judgement.
- An explicitly empty describes link [s, s) is judged UNKNOWN with reason end_unknown after s, not "ended". This is
  pre-existing judgement-layer behaviour; noted for DI-36.
- `certainly_before` orders an interval with an unknown or until-superseded end as if it ended at its start. This is
  an inspection finding, not yet reproduced, and is the first test of 36-A in the plan.
- `record_event` without an end writes [s, s), and so does `move`, which calls it. Every movement event is therefore
  an empty interval. This couples the `record_event` decision to D-33-D (plan §6).

## 9. DI-35/DI-36 implementation plan

[di35-di36/combined-plan.md](di35-di36/combined-plan.md) (commit `122f84c`, not implemented). In brief:
- **Six parts, each independently attributable,** each with its own commit, tests failing at the previous part, and
  its own attribution rules:
  - **35-A:** claim time (SD-CAU-7) and the `changes(t1 > t2)` refusal;
  - **35-B:** `effects_of` change semantics through `changes()` (SD-CAU-1, SD-CAU-6);
  - **35-C:** `explain` inclusion under B-time, with `timing`;
  - **36-A:** strict precedence, shared possible instants and open ends;
  - **36-B:** certainty across every admissible account;
  - **36-C:** D-33-D.
- **Item 77.** Every listed case has a current behaviour, a target and tests:
  - claim time and occurrence time;
  - untimed and unreviewed initiators, kept apart from unreviewed claims;
  - UNKNOWN-to-established transitions;
  - multiple accounts;
  - certain and uncertain instants;
  - strict precedence, with a single rule reproducing every row of SD-CAU-5;
  - empty intervals;
  - unknown and until-superseded ends.
- **D-33-D impact (item 79).**
  - **Frozen E2 and supplemental fixtures:** no step writes an equal-ended interval; the loader's [s, s) path
    (`_op_account_again` without an end) is not used by any frozen step; and neither `record_event` nor `move` is
    used. D-33-D is therefore expected to change no frozen fixture load, to be confirmed by the 36-C runs.
  - **Retained databases:** every unmigrated equal-ended record would lose its ordering. The plan recommends applying
    D-33-D uniformly and reporting the losses, with no exemption that would infer intent (item 80).
- **`record_event` (item 78):** option B (an instant, for new writes only) is recommended, and D (refuse without an
  explicit choice) is the alternative. It is coupled to `move`.
- **Endpoint comparison and ordering (item 81)** become two separately named functions, with a test that no ordering
  reader calls the endpoint comparison.

## 10. Commits

| Commit | What |
|---|---|
| `a74f71f` | main: the DI-33 merge |
| `c9a6153` | docs(di33): the LABS-1.074 decisions, PD-1, current reader docs, DI-36 registrations |
| `33495a4` | docs(di28): the reader inventory |
| `c33c904` | fix(causal): DI-28, with tests, the updated tests and the DX-9 check |
| `3826195` | test(regression): the attribution and causal sweep probes (the revision tested) |
| `122f84c` | docs(di35-di36): the combined plan |
| this commit | docs: this review and the regression results |

Each was pushed and confirmed with `git ls-remote`.

## 11. Outstanding architectural decisions

| Id | Decision | Recommendation |
|---|---|---|
| **merge** | approve merging `feature/di28-causal-applicability` into main | DI-28 meets its criteria: 0 unexpected changes, all targets correct, forbidden citations removed with no new ones |
| **D-OS-3** (OD-1) | the valid time of a describes link: the reader's t (as implemented), the account start (the plan), or timeless | keep t: it matches `occurrence_status` and the `causes_of` contract; decide before 35-A |
| **links_considered** | accept its omission (`describes_link` answers "why not lifted"), or add a carrier, which changes the frozen list shape | accept the omission; revisit with DI-29 provenance |
| **EF-3** | materiality of the frozen extractor not reading `lifted_via` (affects only the evidence of C-002, C-003, SU-C-03, SU-C-06) | record it, as EF-1 was; any evaluator change is a new evaluator revision, never an edit to e2-r1 |
| **non-causal link listings** | whether `occurrences_of` / `descriptions` should also use the canonical link judgement | a separate, inventoried increment after DI-35/36 |
| **OD-2** | D-33-D on unmigrated equal-ended records | uniform application, losses reported (plan §3) |
| **OD-3** | the `record_event` no-end default (and so `move`) | B: an instant for new writes (plan §6) |
| **OD-4** | DI-29's `alternatives` landing with 35-C | yes, to avoid hiding unaccepted initiators |
| **OD-5** | how every account is reported without changing the frozen `interval()` | an added field (plan §2.5) |

**Stopped here for review.** DI-28 is not merged, and DI-35 and DI-36 are not implemented.
