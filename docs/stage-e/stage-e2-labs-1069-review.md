# LABS-1.069 review: Production Correction 1 (DI-37)

**Status: for review. DI-37 is not merged.** Branch `feature/di37-explicit-end` (production revision `db3b21f`, plus
this review's results commit). Nothing of DI-25, DI-33 or any other production correction is implemented.

## 1. Integration (pre-correction baseline)

| Check | Result |
|---|---|
| evaluation branch `feature/stage-e2-final-evaluation` at `5729ba0`, `main` at `d06316c` | verified; `main` is an ancestor of the branch |
| the four freezes and their results (original 84/192, clarified 141/192, final 156/192, supplemental 17/29) | all verify; the recorded corpus hashes and the README hashes match |
| production changes on the evaluation branch | none: `src/`, schema and ontology identical to `d06316c` |
| decisions recorded before the merge | [e2-final/labs-1069-decisions.md](e2-final/labs-1069-decisions.md): L3 approved subject to component-specific evidence relevance; H-F deferred to DI-29; DI-28 owns the describes-link provenance in causal lifting; DI-33 investigation in parallel. The frozen contract text is not edited (it would break the final freeze) |
| merge | `a391763`, a merge commit (history preserved), pushed and confirmed with `git ls-remote` |
| freezes after the merge | final and supplemental verify on `main` |

**`a391763` is the pre-correction baseline.** The final (`f183dde`, 156/192) and supplemental (`f9aee19`, 17/29)
results are the fixed pre-correction evaluation references and are not changed by anything here.

## 2. The DI-37 diff

`src/worldmodel/dynamics.py`, three writers, the same three-line change in each (`describe_occurrence`,
`claim_effect`, `claim_cause`):

```python
if attest.get("end") is None:                  # DI-37: an explicit end is kept (no until-superseded default)
    attest.setdefault("until_superseded", True)
```

| Requirement | How it is met |
|---|---|
| bounded to the three writers | no other file in `src/`, schema, ontology or export changes (`git diff a391763 db3b21f -- src schema ontology`) |
| the until-superseded default applies only when no end is given | the guard above; an explicit `end=None` counts as no end, so it keeps today's default |
| caller arguments preserved | `setdefault` never overrides `until_superseded` the caller gave |
| contradictory arguments not overridden | an end with `until_superseded=True` reaches `attest` unchanged and is refused there, as before |
| calls without an end preserved | unchanged path; the 34 calls of the three writers outside the tests pass no end |
| interval validation, equal ends, readers | untouched: an equal-ended interval is still a stated, empty `[s, s)` |

## 3. Tests

[tests/test_dynamics_explicit_end.py](../../tests/test_dynamics_explicit_end.py): 16 tests, five per writer plus one
cross-writer test.

| Test (per writer) | Pins |
|---|---|
| explicit bounded interval | written with end basis `stated`; half-open verdicts: true at the start and inside, false at and after the end, silent before |
| no end | until-superseded default unchanged for no `end`, `end=None` and no interval at all |
| caller-supplied arguments | an end with `until_superseded=False` gives `stated`; `until_superseded=False` alone gives `unknown` (no invented continuity) |
| contradictory arguments | still refused with the same error |
| equal ends, attester, polarity, supersession | equal ends stay `stated` and empty; id, attester, world and polarity kept; supersession works; a `claim_cause` denial with an end |
| cross-writer (once) | a describes link, an effect claim and a causal claim with explicit ends; `causes_of` and `explain` answer alike on both query paths |

**Before the correction** (`a391763`): the 7 defect-specific tests fail (the bounded-interval and equal-ends tests per
writer, and the cross-writer test) and the 9 guard tests pass (no end, kept arguments, contradictory arguments). **After:** 16 pass.

## 4. Regression and reference comparisons

Full record: [di37-explicit-end/](di37-explicit-end/README.md).

| Check | Result |
|---|---|
| full suite, 4 configurations (`WM_SELECTIVE` × `WM_PROFILES`) | 1056 passed in each |
| E2 and E1 harness suites | 148 + 21 = 169 passed |
| 106,752 reference answers, kept database `wm-probe-pre-e-mp-u` | identical |
| 106,752 reference answers, kept database `wm-probe-stage-e` | identical |
| 106,752 reference answers, fresh builds by each code version | equivalent: they differ only in generated attestation ids, build wall-clock times and, in 6 `compare_measurements` answers, the order of the two sides inside a pair's reason text (which follows the generated ids) |
| 398 occurrence views, both kept databases | 0 changes |
| E1 original | 267/272, item-for-item identical to `a391763` |
| E1 revised | 272/272, item-for-item identical to `a391763` |

The fresh-build check exercises the writers. The reference builders never give these writers an end, so DI-37 leaves
their data unchanged, as expected.

**E1 note (not caused by DI-37).** The committed E1 report (`benchmark/e1/results/report.md`, 20 Nov) lists ORG-011 as
a wrong judgement. Both `a391763` and DI-37 now report an `UnknownRoleError` for it. The score is the same (267/272).
The change came from later reader work before this correction. That committed E1 record is now out of date; it is
noted here and not changed.

## 5. Re-evaluation

**Before execution.** In the execution checkout (a detached worktree at `db3b21f`), both freezes verified (`ok`,
corpus hashes `c441ea4d…` and `117932e1…`). The harness, corpus and gold are byte-identical to the freezes. So this
measures the production correction only; no evaluator change is involved.

**Writer-only fixture load** (`scripts/e2_fixture_load_check.py`):
- **Final:** 24/24 loaded, against 23/24 before. `e2-c-plant` now loads: 64 steps, 41 attestations.
- **Supplemental:** 10/10.
- No implementation-blocked, harness-blocked or unclassified failures.

**Execution.** Both corpora ran on both paths, 18:18–18:19 UTC. No sleep or wake events occurred (checked with
`pmset -g log`), which also covers the validation runs.

Results are stored as a separately identified production revision:
- [benchmark/e2/results/di37-db3b21f/](../../benchmark/e2/results/di37-db3b21f/README.md)
- [benchmark/e2s/results/di37-db3b21f/](../../benchmark/e2s/results/di37-db3b21f/README.md)

Each holds a `comparison-pre-correction.json` from the new `scripts/e2_correction_compare.py`.

| | Pre-correction (`a391763` code; frozen results) | DI-37 (`db3b21f`) |
|---|---|---|
| final corpus, scored correct | 156/192 | **162/192** |
| supplemental corpus, scored correct | 17/29 | 17/29 |
| final: questions completed | 182 (10 not run: fixture did not load) | 192 |
| final: correct and evidence clean | 147 | 153 |
| final: probes | 36 run, 1 not run (G-C-04) | 37 run |

### 5.1 Newly executable questions and probes (all on `e2-c-plant`)

| Question | Class, target | Outcome | Why |
|---|---|---|---|
| C-004 | competency | correct | |
| C-005 | competency | correct | |
| C-006 | competency | correct | |
| C-008 | competency | correct | |
| C-009 | competency | correct | |
| C-010 | competency | correct | |
| C-001 | targeted, DI-28 | incorrect (and forbidden, inadmissible evidence) | `causes_of(o-trip)` lifts the claims from a-gossip and a-rumour (no describes link) and a-spike (its link is denied) as well as a-surge: DI-28, lifting through missing or disputed links |
| C-002 | targeted, DI-28 | incorrect (and forbidden, inadmissible, missing evidence) | step 1 (causes of the description a-trip) is right; step 2 (the occurrence o-trip) lifts a-rumour with no link: DI-28 |
| C-003 | targeted, DI-28 | incorrect (and forbidden, inadmissible, missing evidence) | both knowledge times lift the unlinked claims; "as known now" also lifts a-spike through its denied link; the link's `holds` step is right: DI-28 |
| C-007 | targeted, DI-35 | incorrect (missing evidence) | the claim `cc-sleet` (written with the explicit interval [T20, T22), which DI-37 now accepts) is judged at the reader's `t` = T5 as "not yet effective" and cited as an alternative; SD-CAU-7 requires a claim to be judged independently of valid time: DI-35, component "claims are judged at the reader's t" |
| G-C-04 | probe, GAP-CAUSE-5 | pass: absent output capability | was "execution failure (fixture not loaded)" |

- **Competency:** 6 of 6 correct (155/164 now, against 149/164).
- **Targeted:** 0 of 4 correct, each failing on exactly its targeted registered defect.
- **Causal questions:** they were not assumed to become correct, and the targeted ones did not. DI-37 only made them
  executable.
- **Readers:** `causes_of` is now executed by the corpus; it had never been executed before.

### 5.2 Previously executable questions

| | Final | Supplemental |
|---|---|---|
| answers identical (both paths, generated ids masked) | 194 | 30 |
| identical up to the order of generated ids | 24 | 1 |
| changed | **0** | **0** |
| outcome changed | 0 | 0 |

**Investigated.** The comparison first flagged M-033 and M-034 as changed. Two things differed:
- **List order:** the `measurements` list order differs. The harness compares those lists as sets.
- **Reason text:** the order of the two sides in a pair's reason text differs, for example "(`wind below 2 m/s` vs
  `Wind below 2 m/s`)" against the reverse.

Both orders follow the generated attestation ids, and statuses, relations, values and evidence are identical. The
comparison script now treats the two sides of a reason as unordered, and the order-only count includes them. The
fresh-build reference comparison shows the same effect.

### 5.3 Evidence and derivations

| Final corpus | Pre-correction | DI-37 | Explained by |
|---|---|---|---|
| supporting: required / found / missing | 304 / 282 / 22 | 327 / 299 / 28 | the 10 new questions only |
| supporting: cited / inadmissible / precision | 387 / 3 / 0.992 | 414 / 9 / 0.978 | the 6 new inadmissible citations are C-001 to C-003 (DI-28 lifted claims) |
| conflicting: required / found / missing | 78 / 72 / 6 | 81 / 75 / 6 | the new questions; no new misses |
| competency subset: supporting precision | 1.0 | 1.0 | |
| presented derivations | 30 (2 fabricated: F-010, F-011, DI-25) | identical | |

On the previously executable questions, nothing moved.

### 5.4 Path agreement and latency

- **Agreement:**
  - all 10 newly executable scored questions agree across the two paths;
  - the previously executable questions keep the same agreement counts (final: 182 agree, 36 probes without
    agreement; supplemental: 29 agree, 2 probes).
- **Selective-path latency, previously executable questions:**
  - final: median 59.2 → 38.0 ms, p90 276.2 → 201.2 ms;
  - supplemental: median 60.1 → 43.1 ms.

  These questions run no changed code, so this is **run-to-run variation, not an improvement**. Not a
  performance claim.
- **New questions:** at most 206 ms, all well inside the 5 s budget. The final run took 66.7 s; the supplemental
  11.4 s.

### 5.5 Newly exposed defects

**None.** Every new failure is a registered defect that the question targets (DI-28 ×3, DI-35 ×1), and every
newly executable competency question is correct. Two observations are recorded, neither of them a defect against an
approved contract, and neither fixed:

| # | Observation | Materiality |
|---|---|---|
| O-1 | `compare_measurements` builds a pair's reason text in generated-id order, so the order of its two sides varies between equivalent databases | none for scoring (the reason is not gold); it matters only for answer-identity checks, which now allow for it |
| O-2 | the committed E1 report predates later reader work: ORG-011 is now an `UnknownRoleError`, not a wrong judgement, at the same score | an out-of-date record, not a regression; refresh it with the next E1 publication if wanted |

**After execution.** Both freezes re-verified (`ok`) in the main checkout and in the execution worktree.

## 6. Parallel work (separate from the DI-37 diff)

- **DI-33 architectural review.** [stage-e-di33-architectural-review.md](stage-e-di33-architectural-review.md), on
  `feature/di33-investigation` (`48551ac`), with no production change.
  - **Schema:** the `instant` value is safe on TypeDB 3.14.1 only via a guarded `redefine` shipped as a recorded core
    module.
  - **Intent:** equal-ended records cannot be classified from the data alone.
  - **Policy:** migration policy M1 is recommended.
  - **Export:** format 3 is unchanged.
  - **Decisions:** seven requested.
- **DI-25 plan.** [e2-final/di25-implementation-plan.md](e2-final/di25-implementation-plan.md).
  - **Scope:** C1 (a derived `where` candidate takes the worse of its chain's status and its position premise's
    status, and presents no derivation if the premise is disputed) and C2 (a truncated search with a disputed reached
    chain gives DISPUTED with no transform).
  - **Tests and gates:** 8 tests and the regression gates.
  - **Decision D-25-1:** whether a DISPUTED derived candidate keeps its coordinates; (a) is recommended.
  - **Re-evaluation:** after DI-25, it is compared with these DI-37 results.

## 7. Remaining programme

| Step | DI | State |
|---|---|---|
| 1 | DI-37 | **done on the branch, for review** (merge not done) |
| 2 | DI-25 | plan ready; needs D-25-1 and authorisation |
| 3 | DI-32 + DI-38 | not started |
| 4 | DI-33 | investigation done; needs the seven decisions before implementation |
| 5 | DI-28 | not started; now measurable: C-001 to C-003 run, and the supplemental SU-C-04 to SU-C-06 |
| 6 | DI-35 + DI-36 | not started; C-007 now runs and shows the claim-time component |
| 7 | remaining semantic defects (DI-24, DI-26, DI-27, DI-30, DI-31, DI-34) | not started |
| 8 | DI-29 provenance (including H-F) | last |

Each later correction is measured against the DI-37 results here. The pre-correction freezes and results stay fixed.

## 8. For your review

1. Approve DI-37 for merging into `main`.
2. D-25-1 and authorisation to implement DI-25.
3. The seven DI-33 decisions (they can wait until step 4).
4. Whether O-2 (refreshing the committed E1 report) is wanted.
