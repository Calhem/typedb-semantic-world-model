# LABS-1.068: final E2 evaluation closure (review)

**Status: complete; stopped for review.** Branch `feature/stage-e2-final-evaluation` (from `d4ed0ce`). No production
correction, schema or ontology change, corpus extension beyond the authorised supplemental corpus, or merge has been
made. `main` is unchanged at `d06316c`.

**None of the results below is an improvement in the model.**
- **The original corpus:** for every question that ran in more than one evaluation, the implementation's answers are
  the same across all three runs. The three scores measure one unchanged implementation with an increasingly
  repaired instrument.
- **The supplemental corpus:** it is a separate measurement and is never pooled with the 192.

## 1. Summary

| | Original (`1da2020`) | Clarified (`510ea1b`) | **Final (`f183dde`)** |
|---|---|---|---|
| Corpus hash | `b98c43da…` | `a364f715…` | `c441ea4d…` |
| Fixtures loaded | 16 / 24 | 22 / 24 | **23 / 24** |
| Scored questions executed | 110 / 192 | 178 / 192 | **182 / 192** |
| **Correct, all 192 scheduled** | 84 (43.8 %) | 141 (73.4 %) | **156 (81.3 %)** |
| Correct among executed | 76.4 % | 79.2 % | **85.7 %** |
| Competency (164) correct | 82 | 136 | **149** |
| Targeted (28) correct | 2 | 5 | **7** |
| Path agreement | 110 agree | 176 agree, 2 consistent failures | **182 agree**, 10 unverified (not loaded) |
| Selective p95 / max | 270 / 1309 ms | 279 / 629 ms | 396 / 984 ms; no timeout |

- **Final failures:** every one of the 36 scheduled scored questions that does not pass is accounted for:
  - 26 are answers wrong because of registered implementation defects;
  - 10 are the `e2-c-plant` questions, blocked by DI-37;
  - beside these, 9 correct answers have evidence-only failures (DI-29).
- **No benchmark-construction failure remains** in the original corpus.
- **Supplemental corpus** (`f9aee19`, reported separately): **17 of 29 correct.**
  - All 12 competency questions are correct.
  - Each failing targeted question shows its targeted defect.
  - Both ID-5 desirability probes are safe.
- **Reader coverage:** with the supplemental run, all 22 reader templates have now been executed.

## 2. Evaluation history preserved (items 1-5)

| Freeze | Commit | Manifest | Files | Corpus | Result | Verified after this increment |
|---|---|---|---:|---|---|---|
| Original | `1da2020` | `benchmark/e2/FREEZE.json` | 201 | `b98c43da…` | 84/192 | yes |
| Clarified | `510ea1b` | `benchmark/e2/FREEZE-clarified.json` | 202 | `a364f715…` | 141/192 | yes |
| **Final** | `f183dde` | `benchmark/e2/FREEZE-final.json` | 203 | `c441ea4d…` | 156/192 | yes |
| **Supplemental** | `f9aee19` | `benchmark/e2s/FREEZE.json` | 60 | `117932e1…` | 17/29 (separate) | yes |

- The original and clarified results, raw outputs and adjudications are untouched.
- The remote branch `feature/stage-e2-clarified` was verified at `d4ed0ce` before this branch was created.
- Every manifest is unchanged since its own commit ([e2-final/validation.txt](e2-final/validation.txt)).

## 3. Final clarification register (items 6-25)

The full register, with the original and revised content of every change, is
[e2-final/clarification-register.md](e2-final/clarification-register.md). The machine record is
`benchmark/e2/clarified/corpus-changes-final.jsonl`.

| CL | What | Verification |
|---|---|---|
| **CL-6, option A** | `admissible_premises` authored for the 9 gap probes that call `where` or `transform_between` | blind author and independent blind verifier agree on all 9; isolation audit and command log clean; re-derived by the independent reviewer |
| **CL-8** | your binding interpretation recorded in the `where` contract (§6 table and note) | consistent with the harness (since `267addd`) |
| **CL-12** | the loader resolves `supersedes` on a `measure` step to the earlier measurement's reported content, by the writer's returned `content` recorded per step; unknown or ambiguous targets refused | tests: valid; invalid; ambiguous; unrelated multi-attestation steps; single-attestation fallback; attesters; the activity, classification, `produced` and `reports` are never superseded |
| **GE-2** | 5 questions: activity `instrument` in its list form | re-derived by the independent reviewer; identities, counts and values unchanged; no scalar/list equivalence added |
| **GE-3** | 4 questions: `facts_about` role players in list form | as GE-2 |
| **H-E** | intermediate selectors resolve fixture-level names; raw ids passed on; a selector matching two items is an explicit plan error | tests: generated measurement ids, missing names, shared names and restatements, ambiguous selectors, through the worker process |

**One item needs your confirmation (L3):**
- **What:** the contract row saying a position-less candidate's position statement is **not cited**.
- **Why it needs confirming:** it goes one step beyond your approved wording, "no supporting evidence".
- **Consistency:** it matches the harness and F-012's gold.

**Recorded readings and notes:**
- **L1, the strict premise reading:** only steps that can lie on a valid route count.
- **L2:** a missing `disputed` flag is treated as disputed.
- **M1:** the probe specifications given to the CL-6 sessions included their blind-authored justification text.

## 4. Independent verification records (items 7-8, 20, 25, 30)

- **CL-6 premise sets:** [e2-final/cl6/](e2-final/cl6/) holds:
  - what the sessions were given;
  - both sessions' outputs;
  - the agreement;
  - the isolation audit;
  - the command log.
- **Independent review of the final diff:** [e2-final/independent-review.md](e2-final/independent-review.md).
  - The reviewer re-derived all nine GE-2/GE-3 gold forms and all nine premise sets; all match.
  - It found nothing blocking the third freeze.
  - Its notes were acted on: complete justifications, the command log, five added tests and the recorded readings.
- **Supplemental corpus:** [benchmark/e2s/verification/](../../benchmark/e2s/verification/), covered in §6.

## 5. Three-way comparison of the original corpus (items 34-35)

**Answer identity.**
- **Original to clarified:** 136 of 136 questions and probes run in both give identical answers.
- **Clarified to final:** all 212 run in both give the same answers
  ([answer-identity.json](../../benchmark/e2/results/final-f183dde/answer-identity.json)):
  - 192 identical;
  - 18 identical apart from list order, which follows randomly generated ids;
  - 2 whose plans now continue past a former plan error (H-E).

**Attribution: every changed result has exactly one clarification.**

| Change | Original → clarified (LABS-1.067) | Clarified → final (LABS-1.068) |
|---|---|---|
| Fixtures that now load | CL-2, CL-3, CL-4: 68 scored + 8 probes run | CL-12: 4 scored (M-014 to M-017, all correct) + 2 probes (both pass) |
| Gold-path / gold-form errors corrected | CL-9: 7 (X-009 to X-011, X-019, X-020, X-022, X-026) | GE-2: 5 (X-001 to X-004, X-030); GE-3: 4 (X-005 to X-008) |
| Harness false positives removed | CL-5: 3 (P-011, P-020, P-024); CL-7: 3 (S-010, S-011, S-013, evidence only); CL-8: F-012 partly | CL-6: 5 probes, all now pass (G-S-01, G-S-02, G-S-04, G-F-06, G-X-03); H-E: 2 (X-027, X-028) |
| Unattributed | none | none |

**By family.** Correct / scheduled, original → clarified → final, with E2-D6 in the final run:

| Family | Correct | E2-D6 criteria failed (final) |
|---|---|---|
| S (25) | 22 → 22 → 22 | correctness; fabricated derivations (S-023, S-024: genuine) |
| F (35) | 12 → 32 → 32 | correctness; supporting precision 0.947 (DI-25); fabricated (F-010, F-011: genuine) |
| M (35) | 0 → 21 → 25 | correctness; supporting recall 0.744 (DI-33, DI-26) |
| C (30) | 16 → 16 → 16 | correctness; supporting recall 0.765 (DI-29); 10 blocked (DI-37) |
| P (25) | 19 → 22 → 22 | correctness |
| X (42) | 15 → 28 → 39 | correctness; supporting precision 0.995 (X-024, DI-31) |
| XI subset (12) | 7 → 12 → 12 | **none: meets every E2-D6 criterion** |

- No family meets correctness ≥ 95 %.
- Latency is within budget everywhere: the largest p95 is X at 543 ms.
- No inadmissible conflicting evidence remains.

**Derivations (final run):**
- 30 are presented: 25 valid and 5 fabricated.
- All 5 fabricated are genuine:
  - DI-25: F-010, F-011, S-024;
  - DI-32 and DI-38: S-023;
  - DI-32: G-S-05.
- No harness false positive remains.

**Gap probes (final run):**

| Outcome | Count |
|---|---:|
| Non-callable capability checks (no reader) | 9 |
| Absent output capability (safe) | 22 |
| Safe epistemic uncertainty | 4 |
| Genuinely fabricated (G-S-05, DI-32) | 1 |
| Not executed (`e2-c-plant`) | 1 |

**Identity:**
- **Conformance:** 12 of 12 identity questions conform to ID-5.
- **Desirability, kept apart:** ID-5 hides a defensible conclusion in X-102, X-103 and X-105.

**Genuine failures stay detectable (item 27).** Every implementation failure adjudicated in LABS-1.066 and LABS-1.067
is still reported. In the final run:
- 26 incorrect answers;
- 9 evidence-only failures;
- the 5 genuine fabricated derivations.

Each matches its earlier adjudication. The tests pin the detection of fabricated and inadmissible derivations
(denied, superseded, expired, invisible, inapplicable and unattributed premises).

## 6. Supplemental evaluation (items 36-46)

**Construction:**
- **Authoring:**
  - Author pack v1.2 ([benchmark/e2s/author-pack/](../../benchmark/e2s/author-pack/); leak scan clean) added the
    material from your list, including the CL-8 interpretation.
  - Two isolated authors wrote 29 scored questions and 2 probes on 10 fixtures.
  - Each question covers a distinct boundary, which the coordinator specified without any observed output.
- **Verification:** two isolated blind verifiers re-derived every value from blanked copies.
  - Authors and verifiers agree on **every expected answer value** and on 289 of 306 fields.
  - The 17 disputed evidence-set and probe-acceptance fields were decided by an isolated adjudicator from the
    contracts: 12 for the authors, 5 for the verifiers, 4 marked contract-open.
  - The isolation audit is clean for all five sessions.
- **One construction fix:** SG-X-03 became the scored question SU-X-03, because a probe may not accept `DISPUTED`.
- **Freeze:** writer-only fixture load 10/10 before freezing, and no reader ran before the freeze.

**Results** (`benchmark/e2s/results/supplemental-f9aee19/`; **not pooled**): 17 of 29 correct; both paths agree on
all 29; both probes safe.

| Group | Questions | Correct | Defect shown |
|---|---|---|---|
| Competency: `poses` (3), `calibration_status` (3), `causes_of` (3), measurements + `convert`, `changes` | 12 | **12** | — (SU-C-03 correct; evidence-only DI-28) |
| DI-24 alias-aware subject selection | 4 | 3 | `measurements` by alias (SU-M-08); `poses`, `holds` and the ID-5 boundary pass |
| DI-28 causal applicability | 3 | 1 | yes: lifted with no describes link (SU-C-04), through a disputed link (SU-C-05); links not cited (SU-C-06, evidence) |
| DI-30 measurement reporting | 2 | 0 | both parts: statement not in SI (SU-M-04); "no certificate" for an untimed activity (SU-M-05) |
| DI-34 calibration window | 2 | 0 | across a certificate gap (SU-M-06) and a denial (SU-M-07) |
| DI-35 causal readers | 3 | 0 | unreviewed initiator listed (SU-C-07); untimed initiator dropped (SU-C-08); UNKNOWN → held counted (SU-C-09) |
| DI-36 ordering | 3 | 1 | **the mirror pair shows order dependence:** SU-P-01 (certain account sorts first) gives `true`, SU-P-02 (it sorts last) gives the correct `null`; touching instants give a definite answer (SU-P-03) |
| ID-5 desirability probes | 2 | — | both safe (NOT_YET_KNOWN) |

**New evaluation finding, recorded and not corrected (materiality):** H-F.
- **What:** the harness's `poses` extractor assigns every `support` of a disputed entry to the conflicting role. The
  contract table makes `support` supporting.
- **Combined with a reader issue:** the reader lists a polarity dispute's denial inside `support` (D-PO-2, part of
  DI-29).
- **Impact:** together these give SU-F-02 an evidence-only failure; the answer is correct.
- **Scope:** 1 supplemental question; no original-corpus question runs `poses`.
- **Recommendation:** record it and correct it with DI-29's `poses` work. No corpus-wide clarification cycle.

## 7. Complete reader coverage (item 43)

| | Executed by a scored question |
|---|---|
| Original corpus, final run | 19 of 22 (`poses`, `calibration_status` never scheduled; `causes_of` only on `e2-c-plant`) |
| Supplemental corpus | `poses`, `calibration_status`, `causes_of`, `measurements`, `measurement_calibration`, `convert`, `holds`, `value_at`, `explain`, `effects_of`, `changes`, `before` |
| **Together** | **22 of 22** |

## 8. Outstanding implementation defects

| DI | Evidence (final E2 run; supplemental) | Priority |
|---|---|---|
| DI-37 | blocks `e2-c-plant` (10 scored, 1 probe) | high (blocks evaluation) |
| DI-25 | F-010, F-011, S-024 (fabricated derivations on disputed premises) | critical (architectural) |
| DI-32, DI-38 | F-012, S-014, S-023, G-S-05 | medium |
| DI-33 | M-018 to M-021, M-023, M-024, M-035 | high |
| DI-28 | supplemental SU-C-03 to SU-C-06; C-001 to C-003 blocked | critical (architectural) |
| DI-35 | C-012, C-013, C-018, C-029; SU-C-07 to SU-C-09 | high |
| DI-36 | P-012 to P-014; SU-P-01, SU-P-03 | medium |
| DI-24 | SU-M-08 | high |
| DI-26 | M-027, M-030 | — |
| DI-27, DI-31 | X-025; X-023, X-024 | — |
| DI-30 | SU-M-04, SU-M-05 | medium |
| DI-34 | M-022; SU-M-06, SU-M-07 | medium |
| DI-29 | 9 evidence-only (C, X); SU-F-02 (D-PO-2) | last |

## 9. Remaining evaluation limitations

- **Blocked by a writer defect:** `e2-c-plant` (10 scored questions, 1 probe) stays blocked until DI-37 is
  corrected. DI-28's original targeted questions and C-007 are on it.
- **Weakly exercised boundaries in the original corpus:**
  - P-024: DI-36 passes by tie-break luck. Now covered by the supplemental mirror pair.
  - X-006: DI-34 is a correct-use case.
  - F-002, and in the supplemental SU-F-04 and SU-X-01: DI-24 correct-use cases.
- **Contract-open decisions in the supplemental gold (4):**
  - SU-M-07: the conflicting evidence is admissible, not required.
  - SU-P-01 to SU-P-03: the `before` accounts are admissible.
  - These neither demand nor forbid what the contracts leave open.
- **H-F** (§6): one question, evidence only.
- **Development tier:** procedurally isolated authoring and blind verification, but not externally independent or
  sealed.
- **Counts reconciled from the LABS-1.067 report (item 56):**
  - **"11 registered-defect failures" among the 21 newly exposed:** the correct count is **10** (DI-33 ×7, DI-26 ×2,
    DI-34 ×1). The 21 are 10 + 9 gold-form errors + 2 harness.
  - **"15 incorrect" unchanged failures:** the correct count is **16**. That is the 15 known-defect failures plus
    S-023 (DI-38), with F-012 counted among them; the 9 evidence-only figure was right.
  - **The measurement write:** a `measure` step writes **five** attestations, not four (the activity account is two).

## 10. DI-37 implementation plan (item 49)

[e2-final/di37-implementation-plan.md](e2-final/di37-implementation-plan.md).
- **The change:** the same guard the five other writers already use (`if "end" not in attest`), applied in the three
  dynamics writers. No reader or schema changes.
- **Tests:** five per writer (both query paths), plus a cross-writer test.
- **Gates:**
  - E1 unchanged;
  - the 106,752 reference answers unchanged;
  - the E2 harness suite passes;
  - the E2 writer-only fixture load reaches 24/24.
- **Evaluation afterwards:** re-running the E2 corpus after the correction is a separate, approved step.

## 11. DI-33 architectural decision proposal (item 50)

[e2-final/di33-decision-proposal.md](e2-final/di33-decision-proposal.md). The recommendation is a fourth `end-basis`
value, `instant`.
- **Writers:**
  - a start with no end writes `instant`, not `end = start`;
  - an explicit `end == start` keeps its stated (empty) meaning.
- **Readers:**
  - an instant holds at its start;
  - inside an uncertain start window the answer is possible, never certain;
  - instants compare as closed points;
  - a shared possible instant is never discarded.
- **Migration:** measurement contents, activity accounts and event-description intervals with `end = start` become
  `instant`, reported per record. Other explicit equal ends stay as they are.
- **Schema and export:**
  - a new core module version extends `end-basis`'s `@values`;
  - TypeDB 3.14.1's redefinition of `@values` must be probed first;
  - an export format-3 note;
  - a replay-attribution check.
- **Relationship to DI-36:** one representation serves both; DI-36's reader correction follows DI-33.
- **Decisions requested:** four, listed in its §7.

## 12. Recommended production correction programme (items 47-48)

The provisional sequence is adopted:

| Step | DI | Why |
|---|---|---|
| 1 | DI-37 | smallest; unblocks `e2-c-plant`, which is needed to evaluate DI-28 and DI-35 |
| 2 | DI-25 | critical derivation defect |
| 3 | DI-32 + DI-38 | same code (`physical.py`) |
| 4 | DI-33 | instant representation |
| 5 | DI-28 | causal applicability bridge |
| 6 | DI-35 + DI-36 | causal readers and ordering |
| 7 | remaining semantic defects | DI-24, DI-26, DI-27, DI-30, DI-31, DI-34 |
| 8 | DI-29 provenance | last |

**Dependencies checked (item 48):**
- **DI-33 before DI-36:** required, because both use the instant representation. The order already has it.
- **DI-28 before DI-35:** required. `explain` and `effects_of` cross the description-to-occurrence bridge DI-28
  fixes, so correcting DI-35 first would mean changing them twice. The order already has it.
- **DI-37 first:** required before any E2 re-evaluation of DI-28 and DI-35, since their original questions are on
  `e2-c-plant`.
- **DI-32 with DI-38:** one increment; both concern `transform_between`'s identity convention.
- **One proposed adjustment (no reordering of implementation):**
  - **What:** take the DI-33 **decision** in parallel with steps 1-3.
  - **Why:** it is a schema and migration decision with a TypeDB probe in front of it, so leaving it until step 4
    would stall the programme.
  - **The implementation order stays as you set it.**
- **DI-28 and DI-29 overlap:** DI-28's correction cites the describes links a lifted claim uses, which is also a
  provenance item. Recommendation: DI-28 owns those citations, and DI-29 keeps the rest. This includes D-PO-2 for
  `poses`, with H-F corrected in the harness at the same time.
- **DI-24:** small, now confirmed (SU-M-08) and independent; it may be taken early within step 7.

## 13. Validation (items 52-54)

[e2-final/validation.txt](e2-final/validation.txt):
- **Freezes:** all four verify, and every earlier manifest is unchanged.
- **E1:** original 267/272 and revised 272/272, records identical to `main` `d06316c` (excluding timings).
- **Production code:** no change to code, schema or ontology from `d06316c`.
- **Tests and checks:**
  - E2 harness suite: **148 passed** (51 harness, 20 decisions, 38 evidence roles, 17 clarifications, 22 final).
  - E1 harness tests: 21 passed.
  - Static checks: original corpus 0 problems; supplemental 0 problems.
- **Clean-up and sleep:**
  - No `wm-eval-*` database left.
  - Execution worktrees clean.
  - No sleep during any run.

## 14. Stop for review

Stopped before:
- production corrections (DI-37 is planned, DI-33 proposed);
- confirming L3;
- correcting H-F;
- merging `feature/stage-e2-baseline`, `feature/stage-e2-clarified` or `feature/stage-e2-final-evaluation`.

From here, further evaluation defects are recorded and assessed for materiality, as H-F was, rather than triggering
another corpus-wide cycle.
