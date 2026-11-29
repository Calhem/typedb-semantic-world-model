# LABS-1.066: frozen E2 baseline execution — review package

**Status: at review.** This is the first execution of the frozen E2 corpus against the unchanged production
implementation, and its uncorrected baseline, failures included. No reader was corrected, no gold, fixture or
evaluation configuration was changed, nothing was retried or rescored, and the authoring branch is not merged.

E2 is a **development-tier specification-conformance and reasoning evaluation**: procedurally isolated authoring,
one model family in every role. It is not externally independent or sealed, and nothing here supports a claim of
generalisation to unseen domains or of independent reasoning performance.

Records: [benchmark/e2/results/baseline-1da2020/](../../benchmark/e2/results/baseline-1da2020/) (results, raw path
outputs, analysis, adjudication register, reproductions, environment). Proposed corrections:
[e2-baseline/clarification-register.md](e2-baseline/clarification-register.md).

## 1. Baseline and freeze verification

| Check | Result |
|---|---|
| Authoring branch on the remote | `feature/stage-e2-authoring` at `65b95b6`, containing the freeze commit `1da2020` |
| `main` | `d06316c`, local and remote (unchanged) |
| Freeze manifest before execution | all 201 files match `FREEZE.json`; no file added or removed in a listed set; corpus hash recomputed = recorded = `b98c43da95c1538b5fc5d123bf5bc27f717984a229f18c2f3781a7920fa8d4f6` (`scripts/e2_freeze_verify.py`) |
| Freeze manifest after execution | identical, in the execution worktree and in the main checkout (section 13) |
| Executed from | a detached worktree at `1da2020`; its working tree was clean before and after the run |
| Production code, schema, ontology | `git diff d06316c 1da2020 -- src schema docs/architecture` is empty. `d06316c` differs from `5ded39a` only in docstrings and comments (LABS-1.065 AST check) |
| Results branch | `feature/stage-e2-baseline`, from `65b95b6`. It adds only `scripts/e2_*.py` (four new scripts), `benchmark/e2/results/` and documents; nothing in the freeze manifest |

**Environment** ([environment.json](../../benchmark/e2/results/baseline-1da2020/environment.json)):
- **TypeDB:** server 3.14.1 (`typedb/typedb:3.14.1`, digest recorded) in container `wm-typedb` at 127.0.0.1:1735, with
  no container CPU or memory limits.
- **Client:** typedb-driver 3.14.0, Python 3.13.17 (uv venv).
- **Host:** Apple M2 Pro, 10 cores, 16 GB, macOS 26.5.2.
- **Docker Desktop VM:** 10 CPUs, 7.75 GB. Ten other projects' containers were left running; all were idle.
- **Configuration:** hard budget 5 s on the selective path, over the whole plan including every intermediate reader
  call; full-load reference limit 60 s; fixture load limit 900 s; one spawned child process per scenario.
- **Run:** 2026-11-29 20:02:17 to 20:03:09 UTC (51.1 s), on AC power with keep-awake held. `pmset` shows no sleep or
  wake event during the run, so the run is valid.

**Execution command.** `scripts/e2_execute.py` runs the frozen `evaluation.e2.run.main` unchanged. It adds one thing:
each question's raw selective and full-load outputs are written to `raw.jsonl` before scoring, after the answer has
arrived. The full commands are in the results [README](../../benchmark/e2/results/baseline-1da2020/README.md).

## 2. Executive summary

| | Scheduled | Ran | Correct | Correct / ran | **Correct within budget / scheduled** | Correct with clean evidence and derivations |
|---|---:|---:|---:|---:|---:|---:|
| All scored | 192 | 110 | 84 | 76.4 % | **43.8 %** | 72 |
| Broad competency | 164 | 94 | 82 | 87.2 % | 50.0 % | 71 |
| Targeted defect | 28 | 16 | 2 | 12.5 % | 7.1 % | 1 |
| X identity subset | 12 | 7 | 7 | 100 % | 58.3 % | 7 |
| Gap probes | 37 | — | — | — | 13 pass, 4 fail, 9 non-callable, 11 not executed | — |

1. **8 of the 24 fixtures did not load**, so 82 scored questions and 11 probes never ran. All 35 M questions are
   among them.
   - Five fixtures share one cause: `measure` needs a `measurement` category the fixture format never mentions
     (LF-3).
   - Two are author errors: a same-as given an interval (LF-2), and an undeclared perspective (LF-4).
   - One is a **new implementation defect**: `claim_cause` refuses any explicit end (LF-1, NEW-1).
   - Static validation at the freeze did not load fixtures, by protocol, so it could not catch these. **The
     headline 43.8 % is dominated by the evaluation's own construction failures, not by reader behaviour.**
2. **Of the 110 questions that ran, 84 are correct.** Each of the 26 incorrect (and the evidence-only failures) was
   adjudicated, along with the 4 failed probes (section 9):
   - 15 incorrect questions are **known implementation defects**: DI-25, DI-27, DI-31, DI-32, DI-35, DI-36.
   - 1 is a **new defect**: `transform_between` with source = target returns status `null` (NEW-2).
   - 3 are a **harness comparison error**: an attestation id is compared without the name mapping (H-A).
   - 7 are a **gold path error**: occurrence roles addressed by core name rather than stored label (GE-1).
   - **Evidence-only failures:** 9 are a known provenance gap (DI-29); 3 are a harness role-assignment error (H-C).
3. **The defects the targeted questions were written for are confirmed** in 13 of the 16 targeted questions that
   ran. X-031 is a correct-use boundary case and passes, as intended. The two exceptions:
   - X-013 did not exercise DI-35: a different code path removed the trap.
   - P-024 passed DI-36's trap only by an id tie-break.
4. **Performance:**
   - Selective path: p50 44 ms, p95 270 ms, maximum 1.31 s. No question approached the 5 s budget.
   - Full-load path: p50 50 ms, p95 252 ms.
   - **Path agreement:** all 110 executed questions agree on both paths, with no disagreement and no consistent
     failure. The 82 that did not run are unverified.
5. **Fabricated derivations: the harness counts 9; 5 are genuine.**
   - F-010, F-011 and S-024 rest on disputed premises (DI-25).
   - S-023 and G-S-05 present a convention under a rule with no premises (DI-32).
   - The other four are harness false positives (H-B, H-D).
6. **Coverage is far below design.** 9 of the 22 reader templates were never executed by a scored question, including
   every measurement reader and `causes_of`. `poses` and `calibration_status` were never scheduled at all (section 11).
   Six of the 12 targeted DIs were never exercised.

No family meets E2-D6. That verdict is reported as it stands, but for M, and largely for F and X, it reflects the
corpus not running rather than readers failing.

## 3. Family-level threshold assessment (E2-D6)

Correctness is correct ÷ scheduled, with unexecuted questions counted as failures (the harness's rule). Recall,
precision and latency are computed over the questions that ran. "n/a" means nothing ran, not a pass.

| Family | Scheduled / ran | Correct | **Correctness ≥ 95 %** | Supporting recall ≥ 90 % | Supporting precision = 100 % | Inadmissible conflicting = 0 | Fabricated = 0 | Selective p95 < 1 s | 5 s budget |
|---|---|---:|---|---|---|---|---|---|---|
| S | 25 / 25 | 22 | **fail** 88.0 % | pass 100 % | **fail** 86.4 % (3 citations; H-C) | pass 0 | **fail** 2 (S-023, S-024) | pass 40 ms | pass |
| F | 35 / 15 | 12 | **fail** 34.3 % (80.0 % of ran) | pass 100 % | **fail** 90.5 % (F-010, F-011) | **fail** 1 (F-012; H-D) | **fail** 3 | **fail** 1309 ms (one question, F-025) | pass |
| M | 35 / 0 | 0 | **fail** 0 % (none ran) | n/a | n/a | n/a | n/a | n/a | n/a |
| C | 30 / 20 | 16 | **fail** 53.3 % (80.0 % of ran) | **fail** 76.5 % (DI-29) | pass 100 % | pass 0 | pass 0 | pass 146 ms | pass |
| P | 25 / 25 | 19 | **fail** 76.0 % | pass 100 % | pass 100 % | pass 0 | pass 0 | pass 158 ms | pass |
| X | 42 / 25 | 15 | **fail** 35.7 % (60.0 % of ran) | pass 95.3 % | **fail** 99.0 % (X-024) | pass 0 | pass 0 | pass 326 ms | pass |
| X identity | 12 / 7 | 7 | **fail** 58.3 % (100 % of ran) | pass 100 % | pass 100 % | pass 0 | pass 0 | pass 326 ms | pass |
| **All** | 192 / 110 | 84 | **fail** 43.8 % | pass 94.0 % | **fail** 97.4 % | **fail** 1 | **fail** 5 (+4 in probes) | pass 270 ms | pass |

**F's p95.** Only 15 F questions ran, so the nearest-rank p95 is F's single slowest question.
- F-025 took 1309 ms on the selective path (two `where` calls of 774 and 535 ms) and 96 ms on the full-load path.
- It was the second question after its fixture loaded, matching the after-load slowdown observed in LABS-1.058.
- It was not retried. With one sample per question, no claim about F's latency distribution is possible.

**Precision is not perfect where it is undefined.** Supporting precision was undefined (nothing named cited) on 28
of the 110 executed questions, and conflicting precision on 74. Neither counts as a pass.

## 4. Competency versus targeted-defect results

| | Scheduled | Ran | Correct | Correct / ran | Within budget / scheduled | Supporting recall | Supporting precision | Conflicting precision | Fabricated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Broad competency (164) | 164 | 94 | 82 | 87.2 % | 50.0 % | 94.6 % (175/185) | 98.6 % (3 of 208) | 100 % | 0 |
| Targeted defect (28) | 28 | 16 | 2 | 12.5 % | 7.1 % | 86.7 % (13/15) | 85.7 % (3 of 21) | 85.7 % (1 of 7) | 5 |
| Complete scored corpus | 192 | 110 | 84 | 76.4 % | 43.8 % | 94.0 % (188/200) | 97.4 % (6 of 229) | 98.5 % (1 of 66) | 5 |

Every fabricated derivation in scored questions is in a targeted question.

**By targeted DI** (whether the failure was caused by the intended DI was checked, not assumed):

| DI | Scheduled | Ran | Correct | Intended DI the cause? |
|---|---:|---:|---:|---|
| DI-24 subject readers ignore same-as | 2 | 0 | 0 | not exercised (LF-2, LF-3) |
| DI-25 INFERRED from a disputed premise; truncated search returns a transform | 3 | 3 | 0 | yes ×3 (F-010, F-011, S-024) |
| DI-26 measured content denials not judged | 2 | 0 | 0 | not exercised (LF-3) |
| DI-27 `key_role` without `value_role` not refused | 2 | 2 | 1 | yes (X-025). X-031 is the correct-use boundary and passes, as intended |
| DI-28 lifting through missing or disputed describes links | 3 | 0 | 0 | not exercised (LF-1) |
| DI-30 measurement reporting | 1 | 0 | 0 | not exercised (LF-3) |
| DI-31 `holds` subset matching | 2 | 2 | 0 | yes ×2 (X-023, X-024) |
| DI-32 frame-chain conventions | 3 | 3 | 0 | yes ×3 (F-012, S-014, S-023). S-023 also shows NEW-2 |
| DI-33 instantaneous measurement | 1 | 0 | 0 | not exercised (LF-3) |
| DI-34 calibration window | 2 | 0 | 0 | not exercised (LF-3) |
| DI-35 `effects_of`, `explain`, `changes` semantics | 4 | 3 | 0 | yes for C-012 and C-013. **No for X-013**: its answer is right for the wrong reason, because the unaccepted account was dropped by another component (D-EX-3); its failure is DI-29 evidence. C-007 not exercised (LF-1) |
| DI-36 `before` with instants; one account by id | 3 | 3 | 0 | yes for P-013 and P-014. **No for P-024**: it failed only on H-A, and its DI-36 trap passed by an id tie-break (reproduced: with the accounts swapped, `before` wrongly returns True) |

**Not exercised at all:** DI-24, DI-26, DI-28, DI-30, DI-33 and DI-34 (6 of the 12 targeted DIs; DI-29 has no
targeted question by design). The baseline says nothing about them.

## 5. Evidence and derivation assessment

| Role | Questions requiring | Required | Found | **Missing** | Named citations (admissible-set questions) | **Inadmissible** | Precision | Precision undefined (no citation) | Unattributed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Supporting | 76 | 200 | 188 | 12 | 229 | 6 | 97.4 % | 28 questions | 0 |
| Conflicting | 32 | 59 | 59 | 0 | 66 | 1 | 98.5 % | 74 questions | 0 |

Forbidden evidence cited: 1 (X-024 cites `ap-hale`, a consequence of DI-31: `holds` answered a question it should
have refused). Alternatives presented as support: 0. Unverified evidence: 0; every citation had a fixture name, so
the precision figures are verified.

**Missing supporting evidence (12 attestations in 11 questions):**
- 10 questions are DI-29 provenance gaps. The answer is right but does not carry an attestation the contract says it
  must cite:
  - `explain`'s `initiated_by` has no attestations (C-017, C-018, C-019, C-020, X-012 to X-015);
  - `changes` cites nothing on the "does not hold" side of a transition (C-022, C-026).
- C-013 is missing `att-crack` because of DI-35: the reader never looked at the instant where it decides.
- None is a harness or gold error.

**Inadmissible supporting evidence (6):**
- 3 are a harness error (H-C: S-010, S-011, S-013). The extractor marks chain support as supporting when the
  answer is DISPUTED.
- 2 are genuine: F-010 and F-011 cite the accepted denial as support, because `where` copies `poses`' support
  (DI-25, D-PO-2).
- 1 is genuine: X-024 (DI-31).

**Inadmissible conflicting evidence (1):** F-012. This is a harness error (H-D): a position-less candidate's support
is given the conflicting role.

**Question-level aggregation: a limitation, disclosed.** Evidence sets are authored and scored per question, over
the union of every step's citations. They are not per step. Consequently:
- A step that cites the wrong attestation passes the evidence check whenever another step was required to cite it.
- **X-023** is the observed case. Its s3 wrongly answers from `gr-arno` (DI-31). `gr-arno` is required for s2, so
  s3's wrong citation counts as admissible, and only s3's value check catches the error.
- The automated flags (`analysis.json`, `attribution_flags`) list 21 multi-step cases where one step cites nothing,
  or the only step citing an attestation is itself wrong.
  - Every "silent step" is a `before` step (which cites nothing by design) or a `where` step with an UNKNOWN answer.
  - Every "wrong step supplies evidence" case is one of the questions failed on H-A or GE-1, where the "wrong" step
    is in fact right.
  - No passing question was found to rest on evidence credited from the wrong step, but the format cannot rule it
    out.

**Derivations.** 22 derivations were presented in all, every one under `frame-transform/v1`:
- 13 are valid (visible, applicable and admissible), including the f-rack derivation in F-012.
- 9 were judged fabricated; adjudication finds 5 genuine and 4 not:

| Question | Harness verdict | Adjudicated | Why |
|---|---|---|---|
| F-010, F-011 | fabricated | **genuine** | the INFERRED pose rests on a position disputed by an accepted denial, and the denial itself is listed as a premise (DI-25) |
| S-024 | fabricated | **genuine** | a candidate transform taken through the disputed edge `ac` under a truncated search (DI-25, SD-SPA-3) |
| S-023, G-S-05 | fabricated | **genuine** | the frame-identity **convention** presented as a derivation with no premises (DI-32, SD-SPA-2). S-023 is the corpus's one `convention` question |
| F-012 | fabricated | **not genuine** (H-D) | the position-less f-arm candidate derives nothing; the extractor reads its `rule` as a derivation |
| G-S-01, G-S-02, G-S-04 | fabricated | **not genuine** (H-B) | the derivation (premises `gc`, `hg`) is the same valid one S-001 presents. The probes have no `admissible_premises`, which the scorer reads as empty |

**Conventions versus evidence-derived conclusions:**
- Only S-023 expects a convention-derived answer: the identity transform for source = target.
- Its value is right, but it is presented as derived (DI-32), and its status is `null` instead of INFERRED (NEW-2).
- Every other derivation is evidence-derived.

## 6. Performance and query-path agreement

| | p50 | p95 | Max | Over 1 s | Over 5 s |
|---|---:|---:|---:|---:|---:|
| Selective (primary; readers' own time over the plan) | 44 ms | 270 ms | 1309 ms (F-025) | 1 | 0 |
| Full-load (reference; no target) | 50 ms | 252 ms | 333 ms | 0 | — |

- Fixture loads took 0.5 to 1.9 s each (16 loaded).
- There were no timeouts, no restarts and no harness errors other than fixture loads.
- Each question was run once, so these are single measurements with no repeat variance.

**Agreement:**
- 110 executed questions agree: every step's answer is identical on both paths.
- 0 disagree, and 0 are consistent failures.
- 82 are unverified (not executed).
- The two paths agree even where both are wrong. Every known-defect failure is identical on both paths, so the
  defects are semantic, not path-specific.

## 7. Gap-probe results (never part of the scores)

| Outcome class | Count | Probes |
|---|---:|---|
| Safe epistemic uncertainty | 2 | G-F-01 (UNKNOWN), G-F-04 (NOT_YET_KNOWN) |
| Approved refusal | 0 | — |
| Absent output capability (the approved field is not implemented, and nothing is fabricated in its place) | 11 | G-C-01, G-C-05 to G-C-09, G-P-01, G-P-03, G-P-04, G-P-06, G-X-04 |
| **Non-callable capability** (no plan: a capability check, **not** a runtime evaluation) | 9 | G-C-02, G-C-03, G-F-05, G-M-03, G-P-02, G-P-05, G-S-03, G-X-01, G-X-02 |
| Execution failure (fixture did not load) | 11 | G-C-04, G-F-02, G-F-03, G-F-06, G-M-01, G-M-02, G-M-04 to G-M-07, G-X-03 |
| Timeout | 0 | — |
| Fabricated definite answer or derivation | 4 | G-S-01, G-S-02, G-S-04 (harness false positives, H-B: the probed field is absent and the derivation is valid); **G-S-05 genuine** (DI-32) |

**Adjudicated reading:** 16 of the 17 executed probes behave safely, and 1 genuinely fabricates (G-S-05).
- The 9 non-callable probes record that no reader exists for the capability. They are not passes.
- 11 probes could not be evaluated (fixture not loaded).

## 8. Identity conformance and desirability (X identity subset)

| | Scheduled | Ran | Correct |
|---|---:|---:|---:|
| Identity questions | 12 | 7 (X-105 to X-111, `e2-xi-cycle-1`) | 7 |

- **The other five did not run:** X-101 to X-104 and X-113, on `e2-xi-chain-1` (LF-4).
- **ID-5 conformance:** all 7 executed answers conform, with 100 % recall and precision on 26 supporting and 4
  conflicting citations.
- **Judged apart from desirability:** the authors recorded, for each question, what an answer without ID-5 would be
  and what ID-5 hides (`benchmark/e2/authoring/desirability.jsonl`).

**Where the current identity policy prevents a defensible conclusion:**
- **X-105 (executed, conforms):** e3 is linked to e1 by two established same-as links (through e2). The ID-5 answer
  is still a plain "no" on the denial `c3d`, and it does not surface e1's accepted membership assertion `c1`. An
  evaluator would probably expect the membership to be reported as disputed.
- **X-106 (executed, conforms):** survey-lead's answer is defensible for that perspective, but nothing in it shows
  that the system sees the closing pair as disputed.
- **X-102, X-103, X-113 (not executed):** the authors record that ID-5 hides corroborating or contradicting claims
  stated under aliases. X-102 and X-103 give a plain yes or no where a dispute is the more informative answer. X-113
  records what merging would pool. These remain untested.
- **The other 7:** ID-5 is not triggered (no denied or disputed pair), or hides nothing.

These observations bear on DI-17 (ID-5 conflict groups possibly over-restrictive). With 2 executed cases, the
baseline cannot settle DI-17. It can only show that ID-5 is applied as specified.

## 9. Complete failure adjudication register

**Scope:** every failed scored question that ran, every failed probe, and all 82 unexecuted (unverified) scored
questions and 11 unexecuted probes.
- **Adjudicators:** four fresh sessions adjudicated the executed failures by family group (S/F, C, P, X), against the
  contracts and the code, without editing anything. I diagnosed the load failures and checked the adjudicators'
  central claims (H-A, H-B, GE-1, NEW-2 and their citations) against the code and the recorded answers.
- **Labels:** for consistency, DI-29 items are labelled "known defect, provenance secondary" throughout; the C
  adjudicator's original "provenance" label is kept in the record.
- **Machine-readable register:**
  [register.jsonl](../../benchmark/e2/results/baseline-1da2020/adjudication/register.jsonl) (135 rows).

**Counts by class:**

| Class | Executed (42) | Not executed (93) |
|---|---:|---:|
| Known implementation defect (DI-25, -27, -29, -31, -32, -35, -36) | 25 (15 incorrect answers, 9 evidence-only, 1 probe) | — |
| New implementation defect | 1 (S-023, NEW-2) | 11 (c-plant: NEW-1, LF-1) |
| Missing or incorrect provenance (as secondary) | 12 | — |
| Unsupported capability | 0 (probes accept `absent`) | — |
| Gold error | 7 (+2 as secondary) | — |
| Contract ambiguity | 0 (+ secondary on LF-1) | — |
| Fixture construction error | 0 (+ secondary on P-024) | 82 (LF-2, LF-3, LF-4) |
| Harness or extraction error | 9 (+1 as secondary) | — (+ secondary on LF-3: the fixture format) |
| Execution or performance failure | 0 | — |

**Executed failures:**

| Id | Targets | Scored failures | First wrong step (adjudicated) | Class (secondary) | DI / finding | Targeted DI confirmed |
|---|---|---|---|---|---|---|
| C-012 | DI-35 | incorrect | s1 | known defect | DI-35 | yes |
| C-013 | DI-35 | incorrect, missing-evidence | s1 | known defect | DI-35 | yes |
| C-017 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| C-018 | — | incorrect, missing-evidence | s1 | known defect (provenance) | DI-35, DI-29 | — |
| C-019 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| C-020 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| C-022 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| C-026 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| C-029 | — | incorrect | s1 | known defect | DI-35 | — |
| F-010 | DI-25 | incorrect, fabricated-derivation, inadmissible-evidence | s1 | known defect (provenance) | DI-25 | yes |
| F-011 | DI-25 | incorrect, fabricated-derivation, inadmissible-evidence | s1 | known defect (provenance) | DI-25 | yes |
| F-012 | DI-32 | incorrect, fabricated-derivation, inadmissible-conflict-evidence | s1 | known defect (harness) | DI-32, H-D | yes |
| P-011 | — | incorrect | s1 | harness | H-A | — |
| P-012 | — | incorrect | s1 | known defect | DI-36 | — |
| P-013 | DI-36 | incorrect | s1 | known defect | DI-36 | yes |
| P-014 | DI-36 | incorrect | s1 | known defect | DI-36 | yes |
| P-020 | — | incorrect | s1 | harness | H-A | — |
| P-024 | DI-36 | incorrect | s1 | harness (fixture) | DI-36 masked, H-A | no |
| S-010 | — | inadmissible-evidence | — | harness | H-C | — |
| S-011 | — | inadmissible-evidence | — | harness | H-C | — |
| S-013 | — | inadmissible-evidence | — | harness | H-C | — |
| S-014 | DI-32 | incorrect | s1 | known defect | DI-32 | yes |
| S-023 | DI-32 | incorrect, fabricated-derivation | s1 | NEW defect (known defect) | DI-32, NEW-2 | yes |
| S-024 | DI-25 | incorrect, fabricated-derivation | s1 | known defect | DI-25 | yes |
| X-009 | — | incorrect | (s1: path only) | gold | GE-1 | — |
| X-010 | — | incorrect | (s1: path only) | gold | GE-1 | — |
| X-011 | — | incorrect | (s1: path only) | gold | GE-1 | — |
| X-012 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| X-013 | DI-35 | missing-evidence | — | known defect (provenance) | DI-29 (DI-35 not exercised) | no |
| X-014 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| X-015 | — | missing-evidence | — | known defect (provenance) | DI-29 | — |
| X-019 | — | incorrect | (s2: path only) | gold | GE-1 | — |
| X-020 | — | incorrect | (s2: path only) | gold | GE-1 | — |
| X-022 | — | incorrect | (s2: path only) | gold | GE-1 | — |
| X-023 | DI-31 | incorrect | s3 | known defect | DI-31 | yes |
| X-024 | DI-31 | incorrect, forbidden-evidence, inadmissible-evidence | s2 (harness: s1, a path artefact) | known defect (gold) | DI-31, GE-1 | yes |
| X-025 | DI-27 | incorrect | s2 (harness: s1, a path artefact) | known defect (gold) | DI-27, GE-1 | yes |
| X-026 | — | incorrect | (s1: path only) | gold | GE-1 | — |
| G-S-01 | — | fabricated-derivation | — | harness | H-B | — |
| G-S-02 | — | fabricated-derivation | — | harness | H-B | — |
| G-S-04 | — | fabricated-derivation | — | harness | H-B | — |
| G-S-05 | — | fabricated-derivation | — | known defect | DI-32 (and NEW-2) | — |

**Not executed** (fixture did not load; every row is in the register):

| Finding | Fixture(s) | Scored | Probes | Failing step and cause | Class |
|---|---|---:|---:|---|---|
| LF-1 | `e2-c-plant` | 10 (4 targeted) | 1 | step 60 `cc-sleet`: `claim_cause` with an end. `claim_cause` defaults `until_superseded` without checking for `end` (`dynamics.py:411`), and `attest` refuses both | **new implementation defect NEW-1** (secondary: contract ambiguity, whether a causal claim may have a bounded valid time) |
| LF-2 | `e2-f-workshop` | 20 (1 targeted) | 3 | step 37 `sa-crate`: same-as with an interval. Identity is timeless (ID-3), and the refusal is correct | fixture construction error |
| LF-3 | `e2-m-calib-1`, `e2-m-length-1`, `e2-m-mass-1`, `e2-m-thermal-1`, `e2-x-lab-1` | 47 (7 targeted) | 6 + 1 | the first `measure`: no `measurement` category. The pack's fixture format never states this precondition; the harness's self-test fixtures declare the category | fixture construction error (secondary: the evaluation's fixture format) |
| LF-4 | `e2-xi-chain-1` | 5 (identity) | 0 | step 8 `s12`: perspective `fleet-desk` never declared | fixture construction error |

### New implementation defects (minimal reproductions)

Each reproduction runs from the freeze checkout:

```bash
uv run --offline python <repro>
```

The scripts are in [adjudication/repros/](../../benchmark/e2/results/baseline-1da2020/adjudication/repros/). Each one
loads a tiny fixture with the harness loader and drops it again.

| Id | Defect | Minimal reproduction | Material? | Proposed register entry |
|---|---|---|---|---|
| NEW-1 | `claim_cause`, `claim_effect` and `describe_occurrence` refuse any explicit `end`. They set `until_superseded=True` by default without the `"end" not in attest` guard that `grant`, `depend`, `connect` and the laboratory and organisation writers have (`dynamics.py:94, 107, 411`), so `attest` raises "give either an end or until_superseded, not both" | world `w`; occurrences `o-a`, `o-b`; `claim_cause(w, o-a, o-b, start=T2, end=T4)` → ValueError; `start=T2` alone loads (`new1_claim_cause_end.py`) | **yes**: a documented writer parameter is unusable, which blocked a whole fixture. Whether bounded causal claims are meaningful at all is a contract question to settle with the fix | proposed DI-37 (not registered) |
| NEW-2 | `transform_between(world, f, f, t)` returns `status: null`. `physical.py:381` defaults the status and then overwrites it with `**r` from `_resolve`, which gives `status: None` for source = target | two frames, one `relate_frames`; `transform_between('w', 'fr-a', 'fr-a', T5)` → status None, rule `frame-transform/v1`, chain [] (`new2_transform_identity_status.py`) | yes, for the identity convention (TB-4 assumes INFERRED); it compounds DI-32's premise-less derivation | proposed DI-38, or a part of DI-32 (not registered) |
| Observation | `measure()` depends on a `measurement` category that the caller must create. The error ("no particular, concept … with id ['measurement']") does not name the cause, and neither the laboratory profile nor the docstring says so | any fixture whose first `measure` precedes a `measurement` category | usability; not semantic | for the owner's decision |

Two other reproductions support corpus findings, not new defects:
- `p024_tie_break.py`: the DI-36 tie-break behind P-024.
- `x013_di35_unreviewed.py`: DI-35 appears once `acc-prime-2` is the system's account.

## 10. Proposed clarification register

[e2-baseline/clarification-register.md](e2-baseline/clarification-register.md) holds 11 proposals; **none is
applied**:
- **CL-1 to CL-4: fixture loading**
  - CL-1: remove the same-as interval.
  - CL-2: declare the `measurement` category, and state the precondition in the pack.
  - CL-3: declare `fleet-desk`.
  - CL-4: `c-plant` stays blocked by NEW-1 (recommended), or `cc-sleet`'s end is replaced.
- **CL-5 to CL-8: harness**
  - CL-5: compare attestation answer fields through the name map.
  - CL-6: skip the admissibility test for probes with no authored set.
  - CL-7: chain-support role by status.
  - CL-8: no derivation from a position-less candidate.
- **CL-9: gold.** Occurrence role paths by stored label.
- **CL-10, CL-11: targeting and text.** Mirror P-024, fix or retarget X-013, and correct X-012's justification.

**What the proposals would change, for orientation only (projected, not measured):**
- **Answers:** CL-5 and CL-9 would turn 10 of the 110 executed questions from incorrect to correct, giving 94 of 110
  answers correct.
- **Evidence:** CL-7 would clear S-010, S-011 and S-013's evidence failures.
- **Probes:** CL-6 would turn G-S-01, G-S-02 and G-S-04 into passes.
- **Executability:** CL-1 to CL-3 would make 72 more scored questions executable. Nothing about their results is
  known.
- **Status of these numbers:** they are not results. A clarified run needs review approval, and the original
  results above remain the record.

## 11. Reader and semantic coverage limitations

**Reader templates (22):**

| Template | Scored steps scheduled | Executed | Notes |
|---|---:|---:|---|
| `transform_between` | 26 | 25 | |
| `where` | 45 | 19 | 26 not run (LF-2) |
| `poses` | **0** | 0 | never scheduled |
| `frame_info` | 2 | 0 | both on `e2-f-workshop` |
| `measurements`, `compare_measurements`, `measurement_calibration`, `convert` | 19, 11, 13, 6 | **0** | LF-3 |
| `calibration_status` | **0** | 0 | never scheduled |
| `causes_of` | 12 | **0** | all on `e2-c-plant` (LF-1) |
| `effects_of`, `explain`, `changes`, `process_steps`, `before`, `interval`, `value_at`, `occurrence`, `office_holders` | 8, 9, 11, 24, 16, 5, 6, 9, 4 | all | |
| `holds` | 54 | 31 | |
| `facts_about` | 6 | 0 | executed only in a probe |
| `occurrence_status` | 9 | 6 | |

**Never executed by a scored question:** `poses`, `frame_info`, `measurements`, `compare_measurements`,
`measurement_calibration`, `calibration_status`, `convert`, `causes_of` and `facts_about` (9 of 22). Every reader
except `facts_about` was also never executed by a probe.

**Why `poses` and `calibration_status` are absent (item 46).** They were never scheduled; they did not merely fail
to run.
- The coverage matrix (`benchmark/e2/spec/coverage-matrix.md`) allocates readers in **pairs**: "`poses`,
  `frame_info`" (8 F) and "`calibration_status`, `measurement_calibration`" (11 M, 4 X).
- The F assignment asked for "poses and frame_info: 2" (F-034, F-035). The author satisfied it with `frame_info`
  only.
- The M author satisfied M6 (`measurement_calibration`, `calibration_status`) with `measurement_calibration` only.
- Neither the coordination record nor the static corpus check counted readers individually, so the gap was not
  visible at the freeze. It is a coverage-design gap, not an isolation or gold failure.
- `poses` is exercised indirectly: `where` copies its support (the F-010 and F-011 findings). `calibration_status`
  is reachable only through `measurement_calibration`, which itself never ran.

**Semantic capabilities without executed evidence:**
- **Measurement and calibration:** units, uncertainty, comparison, instants, the calibration window.
- **Causal lifting through describes links:** DI-28.
- **Subject-keyed same-as handling:** DI-24.
- **Spatial readers on the workshop scenario,** including interpolation and the anchor probes.
- **Five of the twelve identity questions.**

**Breakdowns** (over the questions that ran; small groups are indicative only):

| Dimension | Group (ran) | Correct / ran |
|---|---|---|
| Judgement type expected | DISPUTED (32), INFERRED (14), UNKNOWN (8), ASSERTED (13), STIPULATED (5), NOT_YET_KNOWN (2), boolean only (31), value only (14) | 84 %, 86 %, 88 %, 77 %, 80 %, 1 of 2, 58 %, 86 % |
| Temporal context | `as_of` given (17); current knowledge (93); uncertain time parameter (counted within these) | 88 %; 74 % |
| Perspective | non-system (11); system (99) | 82 %; 76 % |
| World | variant (11); actual (99) | 91 %; 75 % |
| Numerical | numerical reader or tolerance (42); other (68) | 81 %; 74 % |
| Composition | multi-step (40); single-step (70) | 65 %; 83 % |
| Case type | positive (43), negative (16), disputed (31), unknown (15), refusal (5) | 84 %, 88 %, 84 %, 47 %, 1 of 5 |

**Notes on the breakdowns:**
- **Boolean-only and multi-step questions:** most of their lower rates come from GE-1 and H-A, both of which sit in
  multi-step X and P questions.
- **Refusal cases:** 4 of the 5 that ran fail, because the reader answered where SD decisions require a refusal:
  C-029 `changes` t1 > t2 (DI-35), X-024 (DI-31) and X-025 (DI-27). This is a genuine weakness: **approved
  refusals are largely not implemented.**
- **Unknown cases:** their rate reflects DI-32 (NOT_YET_KNOWN never given, S-014), DI-25 (S-024) and NEW-2.

**Multi-step composition.** 40 multi-step questions ran:
- 26 have every step correct, and step-level accuracy is 82.5 % (85 of 103 expected steps).
- **First incorrect step:** s1 in 10, s2 in 3 and s3 in 1, by the harness. After adjudication, X-024 and X-025's
  real first error is s2.
- **No correct final answer hides an incorrect intermediate:** scoring checks every step, and a wrong step fails the
  question.
- **The reverse does occur:** the 10 questions whose final step is right and an intermediate is "wrong" (P-011,
  P-020, P-024, X-009, X-010, X-011, X-019, X-020, X-022, X-026) are all H-A or GE-1 artefacts. In each, the
  intermediate answer is actually right.
- **Genuine intermediate errors:** X-023 s3 and X-024/X-025 s2 (all known DIs).

## 12. Interpretation and recommended correction sequence

**What the executed part shows:**
- **Specification conformance:** where the semantics have no registered defect, the readers conform. Competency
  questions that ran are 87 % correct, and only 3 of their 12 incorrect answers are implementation-caused (DI-35
  C-018 and C-029, DI-36 P-012); the rest are H-A or GE-1.
- **Numerical computation:** no executed failure involves an arithmetic value. The one numeric difference (S-024's
  transform) is a transform the contract says must not be returned.
- **Evidence aggregation:** recall is good where provenance is carried. The misses concentrate in one registered gap
  (DI-29).
- **Multi-step inference:** this is mostly composition of reader calls by the plan, not inference inside the
  library. The questions that genuinely test cross-reader consistency (X-023, X-024, X-025) fail on known DIs.

**Concentrations of failure that indicate a shared architectural weakness:**
1. **Refusals are under-implemented.** SD-mandated refusals (DI-27, DI-31, DI-35 `changes`) are answered instead.
2. **Disputed premises propagate** into INFERRED or candidate results in frame reasoning (DI-25), and conventions
   are presented as derivations (DI-32, NEW-2). Both are the spatial layer treating "has a value" as "is
   established".
3. **Provenance is not carried through derived answers** (DI-29: `explain` initiators, `changes` sides). The answers
   are right, but they cannot be audited.
4. **Time-boundary semantics** (DI-35 `effects_of` instants, DI-36 instants as half-open intervals) share one root:
   instants are represented as zero-length intervals and compared with half-open rules.
5. **The evaluation's own construction:** the unloaded fixtures, the unpaired reader allocation and the
   stored-label gold paths all come from authoring without ever executing a fixture or an answer shape. That was
   the protocol's deliberate isolation choice, and its main cost.

**Recommended sequence** (each step gated; nothing here is approved or started):
1. **Approve the clarification register** (CL-1 to CL-9), with blind re-verification of each corrected item. Then
   run a **clarified evaluation** as a separate result next to this one. Without it, M, most of F, and the measurement,
   causal-lifting and same-as DIs have no measurement at all.
2. **NEW-1** (a writer guard; small). Required before `e2-c-plant` can run unmodified; settle the bounded-causal-claim
   question with it.
3. **DI-25 and DI-32 together with NEW-2.** These are the critical frame-reasoning defects and the only genuine
   fabricated derivations.
4. **DI-36 and the DI-35 time components:** one instant representation for `before`, `effects_of` and `explain`.
5. **The refusal set:** DI-27 `key_role` without `value_role`, DI-31 exact-content `holds`, DI-35 `changes` t1 > t2.
6. **DI-29 provenance completeness.** This needs the matching evidence extractor branch (`ev_explain` for
   `initiated_by` attestations) at the same time.
7. Reassess DI-24, DI-26, DI-28, DI-30, DI-33 and DI-34 once the clarified run has measured them.

## 13. Validation after execution

| Check | Result |
|---|---|
| Freeze manifest, execution worktree | 201 files and corpus hash unchanged (`e2_freeze_verify.py` exit 0) |
| Freeze manifest, main checkout (results branch) | unchanged (exit 0) |
| Execution worktree | clean (`git status` empty) |
| `src/`, `schema/`, `docs/architecture`, `evaluation/` on the results branch vs `1da2020` | no difference |
| Harness tests on the freeze checkout | 71 pass (`tests/test_zz_e2_harness.py`, `tests/test_zz_e2_decisions.py`); record [e2-baseline/validation.txt](e2-baseline/validation.txt) |
| Databases | every `wm-eval-*` database created by the run, the diagnosis and the reproductions was dropped (none remain) |
| Public-repository scrub | no home paths, user names or e-mail in any committed file; no `.DS_Store` |

## 14. Stop

Stopped for review. Not done:
- no reader corrected;
- no gold, fixture or evaluation configuration changed;
- no clarified corpus run;
- no ontology change;
- no DI registered (DI-37 and DI-38 are proposals);
- no merge of `feature/stage-e2-authoring` or `feature/stage-e2-baseline`.
