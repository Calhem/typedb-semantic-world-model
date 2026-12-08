# LABS-1.076 review: semantic corrections DI-31, DI-27, DI-26, DI-24, DI-34 and DI-30

**Status: for review. Nothing is merged. DI-29, DI-39 and e2-r2 are planned, not implemented.**
- **Branch:** `feature/di24-di26-di27-di30-di31-di34-semantic-corrections`, from main `46457c8` (the INFRA-1 merge,
  production code equal to DI-36 at `dbd126e`).
- **Revision tested at the boundary:** `61a12ef`. Its production code is `b8bb5ed` (DI-30 30-a), the last production
  commit; every later commit changes only `docs/`.
- **Retained databases:** only read. Every database written was disposable (`wm-test-*`, `wm-eval-*`, `wm-copy-*`,
  `wm-probe-l1076-fresh`) and was dropped afterwards.
- **Records:** [labs-1076/](labs-1076/): decisions, the regression record of every part and of the boundary, and the
  E2 closure plans.

**What it does.** Six deferred issues, corrected in the approved order (decision 12), one attributable commit per part:

| Order | Part | Commit | Correction | Contract note |
|---|---|---|---|---|
| 1 | DI-31 31-A | `8465082` | `holds` addresses exact content: an omitted optional role is no longer a wildcard; several holding records of one parameterised content are combined, not picked in load order (D-HO-1, D-HO-2) | CC-16 |
| 2 | DI-31 31-B | `c252a40` | a `holds` question without a mandatory role is refused (`IncompleteContentError`, SD-CORE-1) | CC-17 |
| 3 | DI-27 27-A/C | `d1ea711` | `value_at` refuses a half-specified role pair and roles that form no declared slot (`SlotQuestionError`, SD-CORE-2) | CC-18 |
| 4 | DI-27 27-B | `de38352` | additive `value_sides`: each listed value's `for` and `against` ids, apart from `support` | CC-19 |
| 5 | DI-26 | `d2a4656`, `938bf1c` | accepted denials of measured content are judged (DISPUTED); `measurements(t)` keeps every attestation in force at t; additive `polarity`, `disputed_by`, `denials` | CC-20 |
| 6 | DI-24 | `69eabbb` | `poses`, `where`, `measurements`, `compare_measurements` select the subject with its identity class (ID-8) | CC-21 |
| 7 | DI-34 | `1ec13ce` | calibration is judged throughout an uncertain activity start window, never at one bound (SD-MEA-6); additive `window` | CC-22 |
| 8 | DI-30 30-b | `4003d0b` | the calibration reference check works when the activity has no accepted time (`time`: "unknown") | CC-23 |
| 9 | DI-30 30-a | `b8bb5ed` | every measurement range is reported in the dimension's SI unit, the stated range kept in additive `stated` (D-ME-10) | CC-24 |

No reader docstring or signature changed (after the correction in §6.1); `benchmark/e2/spec/` is identical to
`05f1002`. Behaviour changes are described in code comments and in
[compatibility-notes.md](../readers/compatibility-notes.md) CC-16 to CC-24.

**Results in brief:**
- **Defect tests:** every part's defect tests fail at the preceding revision and pass at the part, on both query paths
  (§2).
- **E2 (frozen e2-r1): 188/192**, up from 185 (DI-36), 178 (DI-28) and 156 (pre-correction). 3 gained, 0 lost.
- **Supplemental corpus (e2s): 29/29**, up from 24. 5 gained, 0 lost.
- **Targeted questions:** 8 of 11 previously failing targeted questions are now correct; the other 3 (M-027, X-024,
  X-025) are explained individually in §3.2 and none is a production defect left open.
- **Forbidden evidence:** 1 → 0 in E2 (X-024 no longer cites `ap-hale`), 0 in e2s. 0 new forbidden citations, 0
  fabricated derivations at every part.
- **E1:** 267/272 and 272/272 at every part, unchanged.
- **Boundary (§4):** the suite passes in all four configurations (1,666 each). On four databases, 14,294 of
  106,752 answers changed against the programme start: 14,256 only by the new additive fields and 38 by DI-31 31-A,
  each checked; 0 unexplained. The 398 occurrence views are identical.
- **EF-1 to EF-5** are kept as evaluator limitations (§5); no semantics were weakened for the evaluator.

**For the owner (§9):**
1. Approval to merge the six corrections.
2. M-027's frozen gold contradicts its own justification (§3.2): reported, not changed.
3. The closure plans: DI-39 before DI-29 (recommended), the DI-29 parts, and e2-r2 with one new item found at this
   boundary (M-020, §5).

## 1. Order and method

- Order as approved: DI-31, DI-27, DI-26, DI-24, DI-34, DI-30. DI-31 and DI-27 were split into parts where a refusal
  and a reported field are separable; DI-30's two parts were done 30-b then 30-a, each independently testable as the
  register states.
- **One part, one gate.** Each part was committed alone and gated at its own revision
  ([regression/README.md](labs-1076/regression/README.md)): the focused tests on both query paths, the causal and
  temporal sweeps on both paths, the full suite, the 106,752-answer snapshot of `wm-probe-stage-e` compared with the
  preceding part, E1 (original and revised), the E2 contract diagnostics, and E2 and e2s under e2-r1 with all three
  freezes verified before and after. Every database-using run was alone under `scripts/wm_exclusive.py`.
- **Dependency-based sweeps.** DI-24 also ran the spatial and identity sweeps (16,680 and 2,225 answers): 0 changed.
  The other parts reach no spatial or identity reader.
- **No semantic contract conflict** stopped the programme. Two inconsistencies were found in frozen benchmark material
  and reported (§3.2 M-027; §3.2 SU-M-07 was found consistent); neither involves a contract.

## 2. Validation per part

| Part | Defect tests at the preceding revision → at the part | Full suite | Focused (each path) | Sweeps (semantic changes) | `wm-probe-stage-e` changes |
|---|---|---|---|---|---|
| 31-A | 9 fail at `46457c8` → all pass | in the boundary suites | 207 | 0 / 0 | 38, all `holds` on parameterised content (D-HO-2), attributed |
| 31-B | missing-role questions answered at `8465082` → refused | 1,569 | 217 | 0 / 0 | 0 |
| 27-A/C | 4 fail at `c252a40` → pass | 1,592 | 186 | 0 / 0 | 0 |
| 27-B | 6 fail at `d1ea711` → pass | 1,598 | 192 | 0 / 0 | 14,175, all additive `value_sides` |
| 26 | 24 fail at `de38352` → 26 pass | 1,623 (+1, §6.1) | 192 | 0 / 0 | 119, all additive (`polarity`, `disputed_by`, `denials`) |
| 24 | 10 fail at `938bf1c` → 14 pass | 1,638 | 234 | 0 / 0; spatial 0, identity 0 | 0 (no same-as in the database) |
| 34 | 8 fail at `8e58de3` → 12 pass | 1,650 | 200 | 0 / 0 | 0 (every start certain) |
| 30-b | 2 fail at `0975954` → 8 pass | 1,658 | 168 | 0 / 0 | 0 (rows without an instrument) |
| 30-a | 6 fail at `21337d7` → 8 pass | 1,666 | 204 | 0 / 0 | 30: `u-kg` → `kg` with `stated`, range unchanged |

The causal sweep's 310 differences at each part are `build-id` only (attestation ids a fixture does not name are
random per build). Path agreement on the sweeps was 5,388/5,388 and 8,659/8,659 at every part.

**Coverage gaps in the reference data**, covered by the defect tests and the corpora instead: `wm-probe-stage-e` holds
no same-as attestation (DI-24), no measurement denial (DI-26), no uncertain calibration start (DI-34) and no
unreviewed measurement with an instrument (DI-30 30-b). For each, the zero change was checked to be for that reason
(read-only counts in the records), not assumed.

## 3. Benchmark results

### 3.1 Against the historical baselines

| Corpus | pre-correction (`f183dde`) | DI-28 (`3826195`) | DI-36 (`dbd126e`, programme start) | **LABS-1.076 (`b8bb5ed`)** |
|---|---|---|---|---|
| E2 final (e2-r1) | 156/192 | 178/192 | 185/192 | **188/192** |
| supplemental (e2s, r1) | 17/29 | 19/29 | 24/29 | **29/29** |
| E1 original, revised | – | 267/272, 272/272 | same | **same** |

By part:

| After | E2 | e2s | Gained |
|---|---|---|---|
| programme start | 185 | 24 | |
| 31-A | 186 | 24 | X-023 |
| 31-B | 186 | 24 | (X-024 refused: execution error under r1, §3.2) |
| 27-A/C | 186 | 24 | (X-025 refused: execution error under r1, §3.2) |
| 27-B | 186 | 24 | |
| 26 | 187 | 24 | M-030 |
| 24 | 187 | 25 | SU-M-08 |
| 34 | 188 | 27 | M-022, SU-M-06, SU-M-07 |
| 30-b | 188 | 28 | SU-M-05 |
| 30-a | 188 | 29 | SU-M-04 |

Lost at any part: none.

### 3.2 Every targeted question, correctness and evidence separately

Programme start (`dbd126e`) → boundary (`b8bb5ed`). "Evidence" is the supporting / conflicting recall and precision.

| Question | Target | Correct | Evidence at the boundary | Note |
|---|---|---|---|---|
| X-023 | DI-31 | no → **yes** (31-A) | clean (recall 1.0, precision 1.0) | |
| X-024 | DI-31 | no → no: `incorrect` + forbidden + inadmissible → `execution-error` | precision 0.5 → 1.0; forbidden `ap-hale` 1 → 0 | answered at the start (citing the forbidden `ap-hale`); now refused with `IncompleteContentError` as SD-CORE-1 requires. r1's `holds` template lists only the unknown-role refusal: EF-4 |
| X-025 | DI-27 | no → no: `incorrect` → `execution-error` | unchanged, clean | step s2 is now refused (`SlotQuestionError`), as SD-CORE-2 requires; r1's `value_at` template lists only UNKNOWN_ROLE and NO_SINGLE_SLOT: EF-4 |
| X-031 | DI-27 | yes → yes | clean | |
| M-030 | DI-26 | no → **yes** (26) | `missing-conflict-evidence` (d1), unchanged | DISPUTED as D-CM-6 requires. r1's `ev_compare_measurements` reads conflicts only from incompatible pairs, not from `denials` (e2-r2 "measurement denials") |
| M-027 | DI-26 | no → no: `incorrect`, `missing-conflict-evidence` | conflicting recall 0.0 | d1 is now listed (26-B), so `[*].attestation` matches. The one wrong field is `[attestation=d1].usable`: the gold expects `true`, while its own justification says the denial is "listed but not usable" (ME §2), and the library reports `false`. The gold also requires d1 as conflicting evidence while the justification says it is "not required in any role". Both inconsistencies are in the frozen gold; reported, not changed |
| F-002, M-014 | DI-24 | yes → yes | clean | |
| SU-F-04, SU-X-01, SU-X-02 | DI-24 | yes → yes | clean | |
| SU-M-08 | DI-24 | no → **yes** (24) | `missing-evidence` → clean (`meas-f3`) | |
| M-022 | DI-34 | no → **yes** (34) | clean; `cal-g3` no longer cited (no longer support) | |
| X-006 | DI-34 | yes → yes | clean | |
| SU-M-06 | DI-34 | no → **yes** (34) | clean; `cal-m5a` no longer cited (admissible, not required) | |
| SU-M-07 | DI-34 | no → **yes** (34) | precision 0.5 → 1.0 | the gold is consistent: `cal-m6` is admissible only as conflicting evidence (P-CS-1). Before DI-34 the reader judged the calibration established at T10 and put `cal-m6` in `support`, which r1 cites as supporting: that was the inadmissible citation. DI-34 removed it |
| M-003 | DI-30 | yes → yes | clean | |
| SU-M-05 | DI-30 | no → **yes** (30-b) | none required or cited | |
| SU-M-04 | DI-30 | no → **yes** (30-a) | clean | |

### 3.3 Untargeted changes

- **M-015** (DI-24, untargeted): still correct. Its cited evidence gains `mm1`, the mass recorded against ingot-n4's
  alias, now selected by ID-8. The gold lists `mm1` as admissible ("whether it is listed is not fixed"); recall and
  precision stay 1.0.
- No other question changed verdict or evidence at any part.

### 3.4 E2-D6 criteria at the boundary

| Criterion | Threshold | Programme start | **E2 boundary** | **e2s boundary** |
|---|---|---|---|---|
| correctness S | ≥ 0.95 | pass | 1.0 pass | – |
| correctness F | ≥ 0.95 | pass | 1.0 pass | 1.0 pass |
| correctness M | ≥ 0.95 | 0.9143 **fail** | 0.9714 pass | 1.0 pass |
| correctness C | ≥ 0.95 | pass | 0.9667 pass | 1.0 pass |
| correctness P | ≥ 0.95 | pass | 1.0 pass | 1.0 pass |
| correctness X | ≥ 0.95 | 0.9286 **fail** | 0.9524 pass | 1.0 pass |
| supporting recall S, F, M, P, X | ≥ 0.90 | pass (S, F, M, P, X) | 1.0, 1.0, 0.9744, 1.0, 0.9699 pass | F 0.8 **fail**; M 1.0, X 1.0 pass |
| supporting recall C | ≥ 0.90 | 0.7719 **fail** | 0.7719 **fail** | 0.6667 **fail** |
| supporting evidence precision | = 1.0 | 0.9976 **fail** | 1.0 pass | 1.0 pass |
| inadmissible conflicting evidence | = 0 | 4 **fail** | 4 **fail** | 1 **fail** |
| conflicting precision (reported) | – | | 0.9579 | 0.875 |
| unattributed evidence | = 0 | pass | 0 pass | 0 pass |
| alternatives presented as support | = 0 | pass | 0 pass | 0 pass |
| forbidden evidence cited | = 0 | 1 **fail** | 0 pass | 0 pass |
| selective p95 latency | < 1000 ms | pass | 318.1 ms pass | 113.0 ms pass |
| over the 5 s hard budget | = 0 | pass | 0 pass | 0 pass |
| path agreement | all agree | 191/192 (1 consistent failure) | 189/192 (0 disagree, 3 consistent failures) | 29/29 pass |
| fabricated derivations (with conformance checks) | = 0 | pass | 0 pass | 0 pass |

Every remaining failure is an evidence or evaluator item, none a correctness threshold:
- **Supporting recall C** (both corpora) and **F** (e2s): DI-29 provenance (29-A, 29-B, 29-C) and EF-3; every question
  is listed with its side in [e2-closure-plans.md §1.2](labs-1076/e2-closure-plans.md).
- **Inadmissible conflicting evidence** (F-010, F-011: 2 each; SU-F-02: 1): EF-1, needing 29-D.
- **Path agreement 189/192**: C-029, X-024 and X-025 are refused identically on both paths, the approved refusals
  SD-CAU-8, SD-CORE-1 and SD-CORE-2; r1 scores each as an execution error (EF-4). There is no disagreement between the
  paths. Under decision 8 the official r1 figure was 191/192; the two new consistent failures are this programme's
  approved refusals.

## 4. Programme boundary

Run at `61a12ef` under `caffeinate -ims`, alone under `scripts/wm_exclusive.py`; no sleep (power log). Programme-start
code: `46457c8`. Record: [boundary-61a12ef/](labs-1076/regression/boundary-61a12ef/).

**Suite, four configurations:** 1,666 passed in each (selective and full paths, with and without profiles); 0 failed.
At the programme start (LABS-1.075) the suite had 1,541 tests.

**Reference regression.** Each database was snapshotted (106,752 answers) with the programme-start code and with the
boundary code, and every difference attributed by [attr_1076.py](labs-1076/regression/scripts/attr_1076.py): after
build-id normalisation, a programme field is removed only where it is new at that place, and a converted unit and range
count as explained only if `stated` records exactly the old ones. Anything left is residual and checked individually.

| Database | Changed | Additive only | Residual | Unexplained | Views (398) |
|---|---|---|---|---|---|
| `wm-probe-stage-e` (retained, read only) | 14,294 | 14,256 | 38 | 0 | identical |
| `wm-probe-pre-e-mp-u` (retained, read only) | 14,294 | 14,256 | 38 | 0 | identical |
| fresh build `wm-probe-l1076-fresh` (dropped) | 14,294 | 14,256 | 38 | 0 | identical |
| migrated copy `wm-copy-pre-e-mp-u-migrated` (dropped) | 14,294 | 14,256 | 38 | 0 | identical |

The counts are the same on all four databases:
- **14,137 `value_sides`** (27-B): 9,912 `holds`, 3,575 `exists`, 365 `value_of`, 220 `occurrence_status`, 65
  `effects_of`. With the 38 residual `holds` answers, which also gain it, this is 27-B's 14,175.
- **119 DI-26** (`polarity`, `disputed_by`, `denials`): 39 `measurements`, 80 `compare_measurements`, as at the DI-26
  gate. 30 of them also carry 30-a's conversion of `u-kg` to `kg` with `stated`, as at the 30-a gate.
- **38 residual, all DI-31 31-A (D-HO-2):** the same 38 questions on every database (36 `has-quality`, 1
  `frame-transform`, 1 `positioned-in`, `holds` on parameterised content asked without parameters). 36 now cite every
  holding record (support only grows); 2 go from False to True at the instant a transform and a position were
  replaced. On `wm-probe-stage-e` each equals the 31-A gate's answer apart from `value_sides`
  ([residual-check.txt](labs-1076/regression/boundary-61a12ef/residual-check.txt)).
- 31-B, 27-A/C, DI-24, DI-34 and 30-b change no reference answer, as at their gates (§2).

No status changed on any database; `holds` changed only on the two 31-A answers, and no support was removed anywhere. The 398 occurrence views have
no judgement or existing-field change on any database; their 8 role-presentation differences are the baseline's own.

**Targeted sweeps** at the boundary revision's production code (the 30-a gate, `b8bb5ed`): causal 5,388 and temporal
8,659 answers, 0 semantic changes against the preceding part and full path agreement; the spatial and identity sweeps
(16,680 and 2,225) were run at DI-24, the only part reaching their readers, with 0 changes.

**Totals for the programme:** 0 unexplained changes, 0 new forbidden evidence, 0 fabricated derivations.

## 5. Evaluator limitations kept (EF-1 to EF-5)

Unchanged by this programme, and not worked around:
- **EF-1** (dispute sides): F-010, F-011, SU-F-02. Needs 29-D, then r2.
- **EF-2** (list-valued `returned in accept`): fixed in r1; no question affected.
- **EF-3** (`lifted_via` link attestations): C-002, C-003, SU-C-03, SU-C-06; the answers already carry them.
- **EF-4** (documented refusals): C-029, X-024, X-025. This programme added X-024 and X-025: both questions are now
  refused exactly as the approved decisions require, and the frozen templates do not list those refusals.
- **EF-5** (conformance probes): G-C-05, G-C-06, G-C-07, G-C-09, G-P-06 unchanged.
- **New at this boundary:** M-020 misses `cal-g7b` although the answer carries it, because the frozen `_calibration`
  extractor tests the overall judgement instead of each certificate's own. Added to the e2-r2 plan as "per-certificate
  judgement" ([e2-closure-plans.md §3.2](labs-1076/e2-closure-plans.md)). Not a production defect.

## 6. Incidents

### 6.1 Reader docstrings and the frozen spec (DI-26)
DI-26 first changed the docstrings of `measurements` and `compare_measurements` and regenerated
`benchmark/e2/spec/reader-docs.md` (commit `d2a4656`). That broke two standing constraints: reader docstrings must
not change, and `benchmark/e2/spec/` must stay identical to `05f1002`
(`test_zz_e2r1.py::test_the_four_freezes_are_unchanged_and_r1_files_are_outside_them`). Only the harness tests were
rerun at `d2a4656`, so it was not seen until the DI-24 gate's full suite. The follow-up `938bf1c` restored both
docstrings and the spec file exactly, with no behaviour change; DI-26's behaviour is described in code comments and
CC-20. Every later gate verified the spec with `git diff --quiet 05f1002 -- benchmark/e2/spec`. Records:
[regression/README.md, DI-26](labs-1076/regression/README.md).

### 6.2 Invalid gates (sleep)
Two DI-24 gates are invalid and not used: one at `1aa6e4d` (the Mac slept; that revision was also replaced by
`938bf1c`) and the first at `69eabbb` (maintenance sleep from 21:47:48 to 22:04:16 UTC, during the suite). Every later
run used `caffeinate -ims`, and each record carries a `VALIDITY.txt` from the power log.

### 6.3 Superseded 31-A gate
The first 31-A commit (`6af726c`, never pushed) turned 3 `frame-transform` answers in a hypothetical world from
STIPULATED to DISPUTED: its combination rule counted a record overridden through the slot as a contradiction. The rule
was refined (only a denial or an end on the same content contradicts a holding record) and the commit amended; the
gate is kept as found in [31a-6af726c-superseded/](labs-1076/regression/31a-6af726c-superseded/).

### 6.4 Benchmark material
- **M-027** gold inconsistencies (§3.2): reported, not changed.
- **SU-M-07** was investigated as a possible gold inconsistency and found consistent (§3.2).

## 7. Closure plans (items 99–108)

In [labs-1076/e2-closure-plans.md](labs-1076/e2-closure-plans.md). Nothing there is implemented.
- **DI-29:** parts 29-A to 29-H, additive. 29-D is narrowed to one `{for, against}` shape now that `assertions`,
  `denials` (DI-1) and `value_sides` (27-B) exist; 29-H (measurement denial sides) is already in production through
  DI-26, so only the evaluator must read it. The evidence-only failures are listed per question with the side that
  must change (§1.2).
- **DI-39: recommended before DI-29.** 39-B is a semantic defect (an answer depends on identifier order) and 29-G
  must report the links readers actually consider, which 39-A changes. Owner decision needed on 39-A's listing rule.
- **e2-r2:** a new frozen revision beside e2 and r1, no change to questions, gold or thresholds, isolated review before
  freezing, retrospective runs on every reported revision; now including the per-certificate judgement item.

## 8. Commits

| Commit | Content |
|---|---|
| `8465082`, `cf09a71` | 31-A and its record |
| `c252a40`, `5bc94d9` | 31-B and its record |
| `d1ea711`, `5518d17` | 27-A/C and its record |
| `de38352`, `2d860ec` | 27-B and its record |
| `d2a4656`, `4f25e59` | DI-26 and its record |
| `938bf1c` | DI-26 follow-up: frozen docstrings and spec restored |
| `69eabbb`, `8e58de3` | DI-24 and its record (with the DI-26 correction) |
| `1ec13ce`, `0975954` | DI-34 and its record |
| `4003d0b`, `21337d7` | 30-b and its record |
| `b8bb5ed`, `61a12ef` | 30-a and its record |

| this commit | the boundary record, closure plans, register update and this review |

## 9. For the owner

1. **Merge approval** for the branch into main (`--no-ff`, history kept). Not done.
2. **M-027:** the frozen gold expects `usable` true for a denial its own justification calls "not usable", and
   requires d1 as conflicting evidence while saying it is "not required in any role". Leave it as frozen (it stays
   failing under r1 and r2), or correct it in a future corpus revision?
3. **DI-39 39-A:** listing rule (a) ESTABLISHED links only, or (b) every link with its judgement (recommended).
4. **Order of closure:** DI-39, then DI-29, then e2-r2 (recommended).
