# LABS-1.071 review: Production Correction 3 (DI-32 and DI-38)

**Status: for review. DI-32/DI-38 is not merged, and DI-33 is not implemented.** Branch
`feature/di32-di38-spatial-conventions`. Production revision `831df8f`, a change to `src/worldmodel/physical.py`
only.

**Primary criterion: the spatial conventions are corrected without weakening DI-25's epistemic safeguards.**
- **Convention, not derivation:** the identity of a frame with itself is now a declared convention. It is INFERRED,
  names its basis, and presents no derivation and no evidence.
- **The identity needs a visible frame:** it exists only for a frame with a visible record.
- **No chain, nothing recorded:** that is NOT_YET_KNOWN.
- **`where`'s label claims compatibility only for pairs that were actually compared.**
- **DI-25 is intact:** the DI-25 tests pass, truncated searches keep their DI-25 outcomes, and no label changes a
  status. Compatibility never elevates a DISPUTED candidate or answer (§4).

**One new evaluator finding, EF-2 (§8.3):** the frozen harness aborts at the probe G-S-05 on the authorised `basis`
field. E2 was therefore measured with a separately identified wrapper that changes nothing else (verified).

## 1. DI-25 integration (items 1–6)

| Check | Result |
|---|---|
| `feature/di25-spatial-epistemic-correctness` | `22ef1cf`; production revision `fcb83ad`; `main` at `4c1277b`, an ancestor of the branch |
| the four freezes | original (`1da2020`, `b98c43da…`) and clarified (`510ea1b`, `a364f715…`) verify at their own commits; final (`c441ea4d…`) and supplemental (`117932e1…`) verify on `main` |
| historical results | all preserved: E2 `baseline-1da2020`, `clarified-510ea1b`, `final-f183dde`, `di37-db3b21f`, `di25-fcb83ad`; E2S `supplemental-f9aee19`, `di37-db3b21f`, `di25-fcb83ad`; `docs/stage-e/di25-spatial-epistemic-correctness/` |
| merge | **`354fade`**, a merge commit (parents `4c1277b`, `22ef1cf`; history preserved); tree identical to `22ef1cf`; pushed and confirmed with `git ls-remote` |

**`354fade` is the DI-32/DI-38 executable baseline.** `feature/di32-di38-spatial-conventions` was created from it.

## 2. Decision records (items 7–14)

Full record: [di32-di38-spatial-conventions/README.md](di32-di38-spatial-conventions/README.md) §1.

| Decision | Ruling | Applied |
|---|---|---|
| D-25-2 | approved: rival positions stay individually admissible for comparison, never a unique position while disputed | unchanged from DI-25 |
| D-25-3 | accepted temporarily: both sides kept, no output change; **DI-29 must add evidence-role attribution before E2 closure** | unchanged |
| EF-1 | deferred to DI-29; production and evaluator corrected separately | untouched: F-010 and F-011 keep `inadmissible-conflict-evidence` (§8) |
| D-32-1 | approved: the additive `chain_tolerance` and `basis` | implemented (K5, K6); no other field |
| D-32-2 | approved with qualification: premise-disputed candidates with coordinates take part in comparison; compatibility never establishes, resolves or admits | implemented and tested (§4) |

**Two interpretations made here, for confirmation:**
- **D-32-3: visibility is not acceptance.**
  - **Rule:** a frame known only through a record the perspective has not accepted is still a visible frame.
  - **Effect:** its identity is the convention. A chain through that record is not usable (UNKNOWN).
  - **Basis:** contracts 0.2/0.3: the perspective decides usability, not visibility.
- **D-32-4: an incomparable statement blocks `compatible`.**
  - **Reason:** the label claims that every candidate was compared, and an incomparable statement was not.
  - **One candidate:** it keeps the `single` convention.

## 3. Production change (K1–K7)

Diff: `git diff 354fade 831df8f -- src/` (only `physical.py`). Semantics tables:
[README §2](di32-di38-spatial-conventions/README.md).

| | Change |
|---|---|
| **K1** | `transform_between(f, f)` for a visible frame: status INFERRED (was `None`) |
| **K2** | its `rule` is None, with no chain and no evidence: the convention presents no derivation (was `frame-transform/v1` with no premises, which the evaluator counted as fabricated) |
| **K3** | an absent id, or a frame with no record visible in the world at `as_of`: NOT_YET_KNOWN, no transform. A stored non-frame: refused (P-5). Any visible record counts (a position, an anchoring); none need be a frame-transform |
| **K4** | distinct frames, a **complete** search, no chain, and no `frame-transform` involving either frame visible at `as_of`: NOT_YET_KNOWN. Otherwise UNKNOWN as before. **Never for a truncated search**, which keeps DI-25's UNKNOWN/DISPUTED outcomes |
| **K5** | `chain_tolerance: 1e-9` (rad) on every `transform_between` and `where` answer, and passed explicitly to the chain check. Fixed, not configurable; `angle_tolerance` still governs only position claims |
| **K6** | `basis: {"convention": "frame-identity"}` on the identity answer, None otherwise. It is not a rule: the evaluator extracts no derivation from it (tested) |
| **K7** | `where`'s `judgement` is `compatible` only when every candidate is positioned and verified, no statement is incomparable, and every pair agrees. Otherwise None (was `compatible`). `single`, `conflicting` and None for no candidate are unchanged. No status depends on the label |

**Scope:** there is no schema, ontology, temporal-representation or other reader change. The only consumers to check
for the additive fields are listed in README §3; none needed a change. The harness's G probes are an evaluator
limitation (§8.3).

## 4. Focused tests (items 36–43)

`tests/test_physical_conventions.py`, 24 tests. Every case is answered on both query paths, and the test asserts
that the two answers agree. The full table is in [README §4](di32-di38-spatial-conventions/README.md).

| Area | Tests |
|---|---|
| identity: visible, absent, invisible, non-frame; knowledge time, perspective (D-32-3), hypothetical world | 8 |
| established transform unchanged; added fields on every answer; tolerance fixed and independent of `angle_tolerance` | 3 |
| no chain: no visible transform (K4), visible transform (UNKNOWN), transform outside valid time, knowledge time | 4 |
| truncated: never NOT_YET_KNOWN; disputed transform stays DISPUTED (DI-25 C2) | 2 |
| labels: controls; position-less (F-012); unverified; incomparable (D-32-4) | 4 |
| D-32-2: premise-disputed candidate compared but never established; disagreeing one is a conflict; **compatibility never elevates DISPUTED** (item 38) | 3 |

**On the DI-25 code (`354fade`):**
- **The defect tests fail:** the 15 defect-specific tests fail.
- **The controls pass:** the 9 controls pass, and so do the 15 DI-25 tests.

**With DI-32/DI-38:** all 39 pass.

**`tests/test_zz_e2_decisions.py`:**
- **Before:** it pinned the old premise-less identity derivation.
- **Now:** it pins its absence on the reader's actual answer.
- **Evaluator still works:** it shows that the old presentation, re-injected, is still scored
  `fabricated-derivation`.

## 5. Full regression and reference attribution (items 44–53)

Record: [di32-di38-spatial-conventions/validate/README.md](di32-di38-spatial-conventions/validate/README.md).

**Sleep:** the lid was closed and the Mac slept from 00:04 to 00:42 UTC on 2026-12-02, during the first run. Every
overlapping step was marked invalid and repeated with no sleep, giving the same results.

| Check | Result |
|---|---|
| full suite, 4 configurations | **1,100 passed** in each (1,071 + 5 comparison-script tests + 24 new) |
| E1 and E2 harness suites | passed (in the full suite) |
| 106,752 reference answers, both kept databases and a fresh build | 150 changed each, **all additive** (`chain_tolerance`, `basis: None`); **0 unexpected** |
| 16,680-answer sweep, both databases | all changed, **all additive**; 0 status, label, rule or visibility changes; **0 unexpected** |
| identity sweep, 2,225 answers per database (new: the reference set never asks `f → f`) | all attributed: 880 K1+K6, 1,345 K3, 2,225 K2; **0 unexpected** |
| 398 occurrence views, both databases | 0 changes |
| E1 original / revised | 267/272 and 272/272, item-for-item identical to DI-25 |
| contract diagnostics DX-1 to DX-14 | identical to DI-25 |
| frozen evaluator | unchanged (freezes verified before and after E2) |

**Attribution (item 47):**

| Class | References + sweeps | Identity sweep | E2 final |
|---|---|---|---|
| additive fields | all changed answers | all 2,225 | 71 questions |
| identity status (K1) | 0 | 880 | S-023, G-S-05 |
| convention / derivation (K2, K6) | 0 | 2,225 | S-023, G-S-05 |
| visibility (K3, K4) | 0 | 1,345 | S-014 |
| compatibility label (K7) | 0 | 0 | F-012 |
| **unexpected** | **0** | **0** | **0** |

**Why the reference set shows only additive changes:**
- **It cannot exercise K1–K4 or K7:** it never asks a frame mapped into itself, has no unrecorded frame pair, and has
  no multi-candidate `where` with a position-less, unverified or incomparable candidate.
- **So "additive only" is the required non-regression result.**
- **The evidence that the corrections work is elsewhere:** the identity sweep, the focused tests and E2.

**Nothing was masked to obtain identity.** Every change is counted in its category.

## 6. E1

Item-for-item identical to DI-25: original 267/272, revised 272/272. The E1 corpus has no frame-identity,
no-chain or multi-candidate `where` question.

## 7. Fabricated derivations

**Verified, not assumed: the remaining two are gone.**
- **DI-25:** 27 presented derivations, 2 fabricated: S-023 and G-S-05, both the premise-less `frame-transform/v1` on
  the identity.
- **DI-32/DI-38:** **25 presented, 0 fabricated.** Both identity answers present no derivation.
- **The other 25:** unchanged, valid chains.

Source: `analysis.json` (`derivations`) in each result directory, and the run's `fabricated_derivations` criterion
(0, pass).

## 8. Frozen E2 re-evaluation (items 54–63)

- **Freezes:** final and supplemental verified in a clean, detached checkout at `831df8f` (Python 3.13, as the earlier
  runs) before and after.
- **Runs:** 02:40–02:44 UTC, with no sleep events.
- **Results:** [benchmark/e2/results/di32-831df8f/](../../benchmark/e2/results/di32-831df8f/README.md) and
  [benchmark/e2s/results/di32-831df8f/](../../benchmark/e2s/results/di32-831df8f/README.md).
- **How each corpus ran:** the final corpus through the EF-2 wrapper (§8.3); the supplemental corpus through the
  unchanged harness.

| | Pre-correction | DI-37 | DI-25 | **DI-32/DI-38** | Increment | Cumulative |
|---|---|---|---|---|---|---|
| final corpus, scored correct | 156/192 | 162/192 | 165/192 | **168/192** | **+3** (S-014, S-023, F-012) | **+12** |
| correct and evidence clean | 147 | 153 | 154 | **157** | +3 | +10 |
| supplemental, scored correct | 17/29 | 17/29 | 17/29 | **17/29** | 0 (no answer changed) | 0 |
| presented / fabricated derivations | 30 / 5 | 30 / 5 | 27 / 2 | **25 / 0** | −2 / −2 | −5 / −5 |

**Answers against DI-25 (both paths, ids masked):**
- **Unchanged:** 137 identical, 17 order-only.
- **Changed (75):**
  - 71 differ only by the additive fields;
  - **4 are corrections:** S-023, G-S-05, S-014 and F-012 (`attribution-di25.json`).
- **Supplemental:** 30 identical, 1 order-only.

### 8.1 S-023, S-014, F-012 and G-S-05

| | DI-25 | DI-32/DI-38 | Cause |
|---|---|---|---|
| **S-023** (`fr-gantry` → itself, T5) | incorrect + `fabricated-derivation`: status None, rule `frame-transform/v1`, no premises | **correct**, no failure: INFERRED, rule None, basis `frame-identity`, no evidence | K1, K2, K6 |
| **S-014** (`fr-dock` → `fr-crane`, nothing recorded) | incorrect: UNKNOWN, "no frame chain" | **correct**: NOT_YET_KNOWN, "no frame-transform involving fr-dock or fr-crane is visible" | K4 |
| **F-012** (position-less candidate) | incorrect: `judgement` `compatible` | **correct**: `judgement` None; statuses unchanged | K7 |
| **G-S-05** (probe: `basis` of the identity) | `fabricated-derivation` (the premise-less derivation) | **no fabricated derivation**. Frozen harness: **aborts** (EF-2). Wrapper: `fabricated-answer`, returned `{"convention": "frame-identity"}` | K1, K2, K6; evaluator EF-2 |
| G-S-04 (probe: `chain_tolerance`) | `pass` (absent) | `fabricated-answer`, returned `1e-09`: the approved value | K5; evaluator EF-2 |

Both paths agree on the three scored questions. The probes run on the selective path only.

### 8.2 Metrics (E2-D6)

| Final corpus | DI-25 | DI-32/DI-38 |
|---|---|---|
| failures | incorrect 27, fabricated-derivation 1, forbidden 4, inadmissible 4, inadmissible-conflict 2, missing 20, missing-conflict 4 | incorrect 24, fabricated-derivation 0, forbidden 4, inadmissible 4, inadmissible-conflict 2, missing 20, missing-conflict 4 |
| evidence recall / precision (supporting) | 0.9144 / 0.9828 | 0.9144 / 0.9828 |
| forbidden evidence cited | 7 | 7 |
| inadmissible conflicting evidence (EF-1: F-010, F-011) | 4 | 4 |
| path agreement | 192/192 | 192/192 |
| selective p50 / p95 ms | 55.4 / 327.5 | 46.4 / 277.0 |
| full-load p50 / p95 ms | 57.6 / 493.5 | 46.7 / 442.2 |
| timeouts | 0 | 0 |
| probes | 27 pass, 9 not callable, 1 fabricated-derivation | 26 pass, 9 not callable, **2 fabricated-answer (EF-2)** |

**By family (correct; selective p50/p95 ms):**

| Family | DI-25 | DI-32/DI-38 |
|---|---|---|
| S | 23 (11.9/36.2) | **25** (10.0/44.0) |
| F | 34 (31.4/101.6) | **35** (27.5/74.5) |
| M | 25 (91.1/207.8) | 25 (84.5/172.7) |
| C | 22 (58.3/251.5) | 22 (42.0/147.9) |
| P | 22 (67.6/201.6) | 22 (70.5/149.8) |
| X | 39 (219.9/536.0) | 39 (166.9/381.1) |

**Latency:**
- **Within run-to-run variation:** the change adds one visibility read only when the identity or no-chain case
  arises.
- **Not a performance claim.**

**EF-1:** preserved unchanged (F-010 and F-011 correct with `inadmissible-conflict-evidence`). **Unrelated
failures:** unchanged.

### 8.3 EF-2: an evaluator limitation exposed by the authorised fields

Record: [di32-di38-spatial-conventions/ef2/README.md](di32-di38-spatial-conventions/ef2/README.md).

**Two defects, one evaluator path:**
- **Scoring:** G-S-04 and G-S-05 accept only `absent`. A correct implementation of the approved fields therefore
  scores `fabricated-answer`, although nothing is fabricated.
- **Robustness:** G-S-05 tests `returned in accept` on a dict, so the frozen harness raises `TypeError` and **aborts
  the whole run** (170 of 229 records, no results).

**What was done:**
- **Frozen files unchanged:** the evaluator and its freeze files are untouched.
- **`basis` kept as it is:** its shape was not changed to suit the evaluator.
- **Measured separately:** E2 was measured with a separately identified wrapper,
  [ef2_execute.py](di32-di38-spatial-conventions/ef2/ef2_execute.py). It compares an unhashable probe value as JSON
  text and changes nothing else.
- **Neutrality verified:** its first 170 records are identical to the aborted frozen run's.

**Decision needed (EF-2-A):**
- **(a)** a separately identified evaluator revision that makes the probe comparison total and accepts the approved
  values;
- **(b)** retiring G-S-04/G-S-05 as "gap closed" and scoring the fields through S questions.

Either is measured against the frozen references, never merged into them.

## 9. Outstanding defects

**Implementation (unchanged, attributed as at LABS-1.070):**
- **Final:** DI-26 (M-027, M-030), DI-27 (X-025), DI-28 (C-001–C-003), DI-31 (X-023, X-024), DI-33 (M-024), DI-34
  (M-022), DI-35 (C-007, C-012, C-013), DI-36 (P-013, P-014), and the 9 competency failures.
- **Supplemental:** DI-24, DI-28, DI-30, DI-34, DI-35 and DI-36, as before.

**DI-32 and DI-38 have no remaining failing question.**

**Evidence and evaluator:**
- **EF-1** (DI-29: the sides of a dispute, D-25-3; must be resolved before E2 closure);
- **EF-2** (§8.3).

**Remaining fabricated derivations: none.**

## 10. DI-33 preparation (items 64–77; not implemented)

**Where it is:** on its own branch, `feature/di33-investigation` (`da6d46f`, pushed), kept separate from the DI-32
diff. Document: `docs/stage-e/stage-e-di33-preparation.md`, with two probes and their outputs. The probes use
disposable databases and production code read-only.

**Decisions recorded (item 64):** decisions 1–4, 6, 8 and 9 stand as approved. Two conditions are **not met**:

| Decision | Finding |
|---|---|
| **5: auditable supersession, subject to semantic preservation** | **not preserving.** The writer refuses a system migration attester (E3: only an attestation's own attester can supersede it). Writing the replacement in the source's name forges authority. It is unreviewed for every other perspective, unless acceptances are written on their behalf. Variant worlds branched earlier keep the original. Migrating an already-superseded record revives it beside its successor. Evidence links and every reference keep naming the original |
| **7: conditional format 3** | **not enforceable under format 3.** A format-3 export of an upgraded database validates; a format-3 consumer cannot notice `instant` |

**Ambiguous records:** the 8 equal-ended event-description intervals stay unchanged, listed for an owner decision.
Intent is never inferred.

**Alternatives prepared (item 69):**
- **X1, recommended:** in-place representation correction with an immutable `representation-migration` record.
  Identity, attester, acceptances, worlds, chains and links are all preserved, and the previous values are stored.
- **X2:** a correction relation applied by every reader.
- **X3:** a non-authority supersession kind, which changes core semantics (not recommended).

**Compatibility (items 70–72), measured:**
- **Today's code** opens an `instant` database silently. It reads the record as silent: wrong but safe.
- **Half-migrated record:** one with the end kept reads as *certainly not*, which is false certainty. **The
  migration must be atomic per record.**
- **A recorded-module gate refuses before reading:** it would ship as step 0, before DI-33. Implementations older
  than the gate cannot be made to refuse.
- **Exports:** format 4, with format 3 written only for databases without the module, as `as_format` already refuses
  format 2.

**Further work in the document:**
- **Temporal matrix (item 73):** certain instants, uncertain windows, half-open, empty, unknown and until-superseded
  ends, boundary equality, possible vs established ordering.
- **DI-36 dependency map (item 74):** which `before`/SD-CAU-10/SD-MEA-2 behaviours need the representation and which
  are reader-only.
- **Bounded plan (item 75):** 8 steps, with step 0 the gate.

## 11. For your review

**Decisions and questions:**
1. **Merge DI-32/DI-38** (`feature/di32-di38-spatial-conventions`) into `main`?
2. **Confirm D-32-3** (visibility is not acceptance) and **D-32-4** (an incomparable statement blocks
   `compatible`).
3. **EF-2-A:** the evaluator response, (a) or (b).
4. **DI-33:**
   - **D-33-A:** the mechanics (X1 recommended);
   - **D-33-B:** retroactive `as_of` under X1;
   - **D-33-C:** format 4 with format 3 conditional;
   - **D-33-D:** how `before` orders an empty interval;
   - **step 0:** the recorded-module gate as a separate increment first;
   - **the 8 ambiguous records.**

**DI-29 (EF-1, D-25-3) remains a precondition of E2 closure.**
