# LABS-1.070 review: Production Correction 2 (DI-25)

**Status: for review. DI-25 is not merged.** Branch `feature/di25-spatial-epistemic-correctness`. Nothing of DI-32,
DI-38, DI-33 or any other production correction is implemented.

**Primary criterion: epistemic correctness.**
- A position disputed by an accepted denial can no longer yield an INFERRED derived candidate, an INFERRED answer
  or a presented derivation.
- A truncated search can no longer turn a reached disputed transform into a usable transform.

§4 shows this on both query paths and in knowledge-time, perspective and world contexts. The benchmark score is
secondary and reported in §8.

## 1. DI-37 integration

| Check | Result |
|---|---|
| `feature/di37-explicit-end` | `b89a32a`; production revision `db3b21f`; `main` at `a391763`, an ancestor of the branch |
| production diff of the branch | `src/worldmodel/dynamics.py` only |
| the four freezes | original (`1da2020`, `b98c43da…`) and clarified (`510ea1b`, `a364f715…`) verify at their own commits; final (`c441ea4d…`) and supplemental (`117932e1…`) verify on `main` |
| frozen results and validation records | all preserved: `baseline-1da2020`, `clarified-510ea1b`, `final-f183dde`, `di37-db3b21f` (E2); `supplemental-f9aee19`, `di37-db3b21f` (E2S); `docs/stage-e/di37-explicit-end/` |
| merge | **`4c1277b`**, a merge commit (history preserved); tree identical to `b89a32a`; pushed and confirmed with `git ls-remote` |

**`4c1277b` is the DI-25 executable baseline.** The DI-25 branch was created from it.

## 2. D-25-1 decision record

Full record: [di25-spatial-epistemic-correctness/README.md](di25-spatial-epistemic-correctness/README.md) §1.
Option A is approved with binding qualifications. Each is carried by an existing field and value; no new concept,
field or derivation representation is introduced.

| Qualification | Carried by |
|---|---|
| coordinates stay visible as a disputed candidate | the candidate's `x`, `y`, `z` and `orientation`; `direct: false`; `stated_in`; `chain` |
| a conditional computation, not an established conclusion | candidate `status: DISPUTED`, answer `status: DISPUTED`, `reason: "the position premise is disputed"` |
| no valid derivation presented | candidate `rule: None` (the value direct candidates carry; a derivation is a rule with a position) |
| not consumed internally | no internal consumer exists (§4.3); pinned by a test |
| dispute evidence kept | `position_support` holds the assertion **and** the denial; the chain keeps its transforms' support; the denial is never cited as supporting. **Partly met (see below)** |

The output contract carries the conditional-versus-established distinction, so the correction proceeded.

**One qualification is only partly met by the existing output contract (item 15: for architectural review).**
- **The requirement (qualification 13):** preserve the dispute's evidence *in the established evidence roles*. The
  approved roles, as the E2 gold for F-010 and F-011 applies them, are:
  - the assertion (and the chain's transform) admissible as supporting;
  - the denial as conflicting.
- **What `where` can say:** a candidate's `position_support` is a plain list of ids, with no per-id polarity. So the
  answer cannot say which id is the denial, and a consumer (the frozen harness included) cannot assign the two
  sides their roles. The harness cites all of a verified DISPUTED candidate's support as conflicting, which gives
  F-010 and F-011 an `inadmissible-conflict-evidence` failure (§8).
- **Why it was not fixed here:** this limitation predates DI-25 (the same list was cited as all supporting before).
  It is DI-29's registered provenance item "dispute sides". Closing it needs an output change, which LABS-1.070
  rules out for DI-25.
- **Your decision (D-25-3):**
  - either accept the evidence as preserved but unsided until DI-29;
  - or authorise a sided representation (for example, the denial ids reported apart) within DI-25 or as the first
    DI-29 item.

**One interpretation is recorded for your review (D-25-2).**
- **The rule applies to:** a premise whose **own support** is disputed (an accepted denial, `support_status`
  DISPUTED). That is how WH-22, D-WH-3 and DX-1 state the defect.
- **It does not apply to:** rival positions (a slot conflict). They stay compared by `where` itself, as for direct
  candidates (D-A2-7, SD-SPA-1). Plan test 3 had suggested otherwise.
- **The reasoning:** set out in the DI-25 record §3.

## 3. DI-25 production diff

`src/worldmodel/physical.py` only (`fcb83ad`): +28/−7 lines, mostly docstrings and comments.

```python
# _resolve, truncated branch (C2, SD-SPA-3)
if any(edges[i]["disputed"] for _, i, _ in steps):
    return {"transform": None, "status": Status.DISPUTED, "chain": chain, "frames": frames,
            "reason": "a transform on a chain is disputed", "search": info}

# where, per candidate (C1, D-25-1)
premise_disputed = not direct and p["support_status"] == Status.DISPUTED
"status": p["support_status"] if direct else Status.DISPUTED if premise_disputed else r["status"],
"rule": None if direct or premise_disputed else RULE,
"reason": r["reason"] or ("the position premise is disputed" if premise_disputed else None),

# where, answer: any DISPUTED candidate decides, also when its search was truncated
if conflicts or any(c["status"] == Status.DISPUTED for c in candidates):
```

- **Before this change:** a truncated search could not give a DISPUTED candidate.
- **After it:** a DISPUTED candidate is always an established dispute (a disputed premise, or a disputed transform
  on the reached chain). Unverified candidates still cannot create conflict pairs (LABS-1.009).

**Not changed:**
- schema, ontology, export format, writers;
- every other reader;
- `poses`, `frame_info` and `transform_between`'s complete-search results;
- slot-conflict comparison;
- the identity branch (DI-38);
- labels (DI-32).

**Also not changed:** a disputed position whose frame cannot be related to the asked frame stays an `incomparable`
entry, as before.

`benchmark/e2/spec/reader-docs.md` (generated documentation of reader docstrings, not part of any freeze) was
regenerated, because a harness test requires it to match the docstrings.

**The five transformation outcomes stay distinct.** The full table is in the DI-25 record §2.

| Outcome | `status` | `transform` |
|---|---|---|
| established | INFERRED | given |
| disputed | DISPUTED | None |
| unverified | UNKNOWN | the candidate (truncated search) |
| incomplete search | UNKNOWN | None (truncated, target not reached) |
| no usable transformation | UNKNOWN | None (complete search, no chain) |

## 4. Focused tests

### 4.1 Tests

[tests/test_physical_derivation_premises.py](../../tests/test_physical_derivation_premises.py): 15 tests. Every
case is asked on both query paths, and the test asserts the two answers agree.

| Required case (item 29) | Test | On DI-37 `4c1277b` |
|---|---|---|
| established position, established chain | control: INFERRED, derivation presented, supporting evidence | passes |
| disputed position, established chain | DISPUTED candidate and answer, coordinates kept, `rule` None, no derivation; both dispute sides kept, the denial never supporting | **fails** |
| established position, disputed chain | WH-21: no position, DISPUTED | passes |
| disputed position, disputed chain | no position, DISPUTED, no derivation | **fails** |
| truncated search with an established dispute | `transform_between` and `where`: DISPUTED, no transform, chain reported, still unverified | **fails** |
| truncated search without a dispute | UNKNOWN unverified candidate (LABS-1.009) | passes |
| conflicting evidence preserved | assertion and denial kept in `position_support`, chain support kept, the denial never cited as supporting (the sides cannot be told apart in the answer: D-25-3) | **fails** |
| derivation suppression | `dv_where` (the harness's reading) empty for every disputed case | **fails** |
| also | rival positions (D-25-2); direct disputed position; complete search unchanged | pass |
| also | truncation with a disputed premise; `transform_between` and `where` agree | **fail** |
| knowledge time | before the denial: INFERRED with derivation; now: DISPUTED | **fails** |
| perspective | a perspective that does not accept the denial keeps the INFERRED derivation | **fails** |
| world | a hypothetical world inherits the dispute; restating the position there overrides it there only | **fails** |
| internal consumption | nothing stored; onward mapping restarts from the stated, disputed position | **fails** |

**On the DI-37 code: 9 fail and 6 pass. With DI-25: 15 pass.** I checked this twice:
- once before the commit (with the change stashed);
- again after narrowing the evidence assertions (with `physical.py` from `4c1277b` restored temporarily).

### 4.2 Existing spatial behaviour

The A1 and A2 suites (physical, spatial, traversal, verification) pass unchanged. That includes:
- the LABS-1.009 truncation tests;
- the selective/full-load agreement test.

The agreement test now sees DISPUTED for its truncated search through a disputed edge, on both paths.

### 4.3 Downstream consumption (items 30 and 31)

- **Inventory:** inside `src/`, only `where` calls `_resolve`, and only on stated positions from `poses`. Only
  `transform_between` calls it otherwise. No reader, rule or writer consumes a `where` candidate or a
  `transform_between` result, and derived positions are never stored.
- **The limitation:** there is no downstream reasoning path to test end to end. So I don't claim an end-to-end
  guarantee. The test pins what holds:
  - nothing is written;
  - the stated positions are unchanged;
  - mapping onward into a third frame starts again from the stated, disputed position.
- **For future work:** any future rule that consumes `where` answers must re-check premise status (v0.2 E6).

## 5. Full regression and reference attribution

Record: [di25-spatial-epistemic-correctness/validate/](di25-spatial-epistemic-correctness/validate/). The
validation ran from a worktree at `fcb83ad`, 10:43–12:37 UTC on 2026-12-01, with no sleep or wake events.

| Check | Result |
|---|---|
| full suite, 4 configurations (`WM_SELECTIVE` × `WM_PROFILES`) | **1071 passed** in each (1056 + the 15 DI-25 tests) |
| E2 and E1 harness suites (+ the 5 new comparison tests) | 174 passed |
| 106,752 reference answers vs the DI-37 baseline, kept `wm-probe-pre-e-mp-u` | 0 changed |
| the same, kept `wm-probe-stage-e` | 0 changed |
| the same, fresh build by DI-25 vs the DI-37 fresh build | 0 differ, after masking generated ids, the two builds' wall-clock times, list order and the symmetric measurement-reason sides |
| 398 occurrence views, both kept databases | 0 changes |
| E1 original / revised | 267/272 and 272/272, **item-for-item identical** to DI-37 |
| contract diagnostics (DX-1 to DX-14), DI-37 vs DI-25 code | **DX-1 no longer reproduced**: where and candidate INFERRED become DISPUTED. The other 13 have identical observations |
| schema, ontology, export format | unchanged: the only `src/` file changed is `physical.py` |

### 5.1 Why the reference answers cannot change, and what was added (items 45 to 49)

**The 106,752-answer reference set does not exercise DI-25.**
- It never calls `where`.
- It calls `transform_between` only with the default limit, so no search is truncated.
- Its data (the gearbox, organisation and laboratory reference worlds) contain **no** position disputed by a
  denial and **no** disputed frame transform.

So "0 changed" is required (no collateral change), but it is no evidence that DI-25 works.

**Supplement:** `probes/di25_spatial_sweep.py` reads the same kept databases with the same enumeration. It covers:
- every world, the 5-point time grid, and every attester perspective;
- the earlier knowledge time;
- `where` for every positioned thing in every frame;
- `transform_between` for every ordered frame pair with limit None, 1, 2 and 3.

It produces 16,680 answers per database, compared between the DI-37 and the DI-25 code:

| Database | Answers | Changed | Unexpected | Exercised |
|---|---|---|---|---|
| `wm-probe-stage-e` | 16,680 | 0 | 0 | 773 derived INFERRED candidates, 421 direct; 520 truncated `transform_between` (300 reaching the target with an unverified candidate) |
| `wm-probe-pre-e-mp-u` | 16,680 | 0 | 0 | the same |

**Change attribution (items 47 and 48).** Across the reference answers and the sweep:

| Class | Count |
|---|---|
| intended epistemic status corrections | 0 |
| intended derivation suppression | 0 |
| intended transformation suppression | 0 |
| evidence changes | 0 |
| unexpected changes | **0** |

Every DI-25 change appears where the defect's conditions exist, and nowhere else:
- **The 15 focused tests and DX-1:** they show status corrections, derivation suppression and transform suppression.
- **The frozen E2 corpus (§8):** exactly F-010, F-011 and S-024 change. Each change is attributed below.

The sweep's classifier (`--compare`) attributes each change to C1 or C2 field by field. It found nothing to
attribute, and nothing unexplained.

## 6. E1 reconciliation

[benchmark/e1/RECONCILIATION-2026-12-01.md](../../benchmark/e1/RECONCILIATION-2026-12-01.md) (dated; the
historical report and results are unchanged).
- **Historical record:** ORG-011 is a `wrong-judgement` in the report of 2026-11-20.
- **Current baseline:** it is an `UnknownRoleError`, because reconciliation R2 (`184aa80`, after the results
  commit) refuses role names a content type does not have.
- **Score:** unchanged at 267/272. The revised evaluation re-asks it with the core role names (272/272).

## 7. Fabricated-derivation count reconciliation

**The two runs agree; my LABS-1.069 review misreported the count.**
- **The misreport:** its §5.3 said "30 (2 fabricated: F-010, F-011)". I had read only the first rows of the
  derivation list.
- **The data:** the LABS-1.068 run (`final-f183dde`) and the LABS-1.069 run (`di37-db3b21f`) record identical
  derivations:

| | LABS-1.068 (`final-f183dde`) | LABS-1.069 (`di37-db3b21f`) |
|---|---|---|
| presented derivations | 30 | 30 (identical records) |
| invalid or fabricated (harness) | 5 | 5 |
| of which genuine (adjudicated LABS-1.066 to 1.068) | 5 | 5 |
| affected scored questions | 4: F-010, F-011, S-024 (DI-25); S-023 (DI-32) | the same 4 |
| affected gap probes | 1: G-S-05 (DI-32) | the same 1 |
| invalid convention-based presentations (frame identity as a premise-less derivation) | 2: S-023, G-S-05 (DI-32, DI-38) | the same 2 |
| supplemental corpus | — | 0 presented |

| Question | Registered defect | Invalid because |
|---|---|---|
| F-010 | DI-25 C1 | INFERRED pose from a position disputed by an accepted denial; the denial is listed as a premise |
| F-011 | DI-25 C1 | the same |
| S-024 | DI-25 C2 | candidate transform through the disputed edge under a truncated search |
| S-023 | DI-32 (SD-SPA-2), DI-38 | identity convention presented as a derivation with no premises |
| G-S-05 | DI-32 (SD-SPA-2), DI-38 | the same, in a probe |

The historical LABS-1.069 review is not edited. This section is the correction. The DI-25 run's counts are in §8.

**The comparison script's normalisation (items 40 and 41).**
- **Before:** `scripts/e2_correction_compare.py` treated any "... (X vs Y)" text as unordered.
- **Now (`SYMMETRIC_REASONS`):** only a `reason` field, only the two incomparability reasons of
  `compare_measurements` ("different coverage levels", "different measurement conditions"), and only when exactly
  one split gives two sides of the right kind (numbers, or condition lists). Both of those reasons are symmetric
  tests (`qualities._incomparable`).
- **Tests:** [tests/test_zz_e2_correction_compare.py](../../tests/test_zz_e2_correction_compare.py) shows that these
  are **not** merged:
  - different sides;
  - different reasons;
  - directional or other "(X vs Y)" texts;
  - non-reason fields;
  - ambiguous splits.
- **Re-check:** re-running the restricted script on the LABS-1.069 inputs reproduces its stored comparisons exactly
  (final: 194 identical, 24 order-only, 0 changed; supplemental: 30, 1, 0).

## 8. Frozen E2 re-evaluation

**Before and after.**
- **Freezes:** all four verified before (§1). Final and supplemental verified in the execution worktree at
  `fcb83ad` before and after the runs.
- **Evaluator:** the harness, fixtures, gold and scoring are unchanged.
- **Runs:** 12:38–12:39 UTC, with no sleep events.
- **Results:** [benchmark/e2/results/di25-fcb83ad/](../../benchmark/e2/results/di25-fcb83ad/README.md) and
  [benchmark/e2s/results/di25-fcb83ad/](../../benchmark/e2s/results/di25-fcb83ad/README.md), with
  `comparison-di37.json` and (final) `comparison-pre-correction.json`.

| | Pre-correction (`final-f183dde`) | DI-37 (`db3b21f`) | DI-25 (`fcb83ad`) | DI-25 increment | Cumulative |
|---|---|---|---|---|---|
| final corpus, scored correct | 156/192 | 162/192 | **165/192** | **+3** (F-010, F-011, S-024) | **+9** (DI-37 +6, DI-25 +3) |
| correct and evidence clean | 147 | 153 | 154 | +1 (S-024) | +7 |
| supplemental, scored correct | 17/29 | 17/29 | 17/29 | 0 (every answer identical) | 0 |
| presented derivations / fabricated | 30 / 5 | 30 / 5 | **27 / 2** | −3 / −3 (DI-25's three) | −3 / −3 |

**Previously executable answers against DI-37 (both paths, ids masked).**
- **Final:**
  - 206 identical;
  - 20 identical up to generated-id order;
  - 3 changed: F-010, F-011, S-024, the three DI-25 targets.
- **Supplemental:** 31 identical.
- **Everything else:** no other answer and no other outcome changed.

### 8.1 F-010, F-011 and S-024

| | F-010 (C1) | F-011 (C1, ops-lead's perspective) | S-024 (C2, limit 2) |
|---|---|---|---|
| expected (gold) | `status: DISPUTED` | `status: DISPUTED` | `DISPUTED`, `transform: null`, `search.truncated: true` |
| answer, DI-37 → DI-25 | **incorrect → correct** | **incorrect → correct** | **incorrect → correct** |
| epistemic status | INFERRED → **DISPUTED** (candidate and answer) | INFERRED → **DISPUTED** | UNKNOWN → **DISPUTED** |
| coordinates | x = 1.2: kept (D-25-1, a disputed candidate) | x = 1.1 to 1.2: kept | transform (90° about z, t = (0, 1, 0)) → **none** |
| derivation | `frame-transform/v1` from `pos-rod`, `deny-rod`, `rf-room-rack`: fabricated → **none presented** | the same with `deny-disc`: fabricated → **none** | from `ac`, `ac-deny`: fabricated → **none** |
| supporting evidence | `deny-rod`, `pos-rod`, `rf-room-rack` (the denial as support: inadmissible) → **none** | likewise → none | none → none |
| conflicting evidence | none → `deny-rod` (admissible), `pos-rod` and `rf-room-rack` (inadmissible as conflict) | likewise | `ac`, `ac-deny` → the same |
| remaining failure | `inadmissible-conflict-evidence` | `inadmissible-conflict-evidence` | none: correct and evidence clean |
| path agreement | agree | agree | agree |

**The remaining evidence failure in F-010 and F-011** is the sides limitation of §2 (D-25-3), together with the
frozen harness rule:
- **The gold:** the assertion and the transform are supporting, the denial conflicting.
- **The answer:** it lists the assertion and the denial together in `position_support`, with no polarity.
- **The harness:** it therefore cites all of the DISPUTED candidate's support as conflicting.

It is registered here as **evaluation finding EF-1** for a materiality assessment, not corrected:
- **Effect:** the evidence-clean count of two questions; it does not affect correctness.
- **The production side:** DI-29 "dispute sides".
- **The evaluator side:** whether `ev_where` should treat a premise-disputed candidate's chain as supporting.

### 8.2 Metrics

**E2-D6 per family** (correct/scheduled; supporting recall, supporting precision; conflicting recall;
inadmissible conflicting citations; fabricated derivations; selective p95 ms). DI-37 → DI-25:

| Family | Correct | Sup. recall | Sup. precision | Conf. recall | Inadm. conf. | Fabricated | p95 (ms) |
|---|---|---|---|---|---|---|---|
| C | 22/30 → 22/30 | 0.754 → 0.754 | 0.889 → 0.889 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 138 → 252 |
| F | 32/35 → **34/35** | 1.0 → 1.0 | 0.947 → **1.0** | 1.0 → 1.0 | 0 → **4** (EF-1) | 2 → **0** | 71 → 102 |
| M | 25/35 → 25/35 | 0.744 → 0.744 | 1.0 → 1.0 | 0.538 → 0.538 | 0 → 0 | 0 → 0 | 169 → 208 |
| P | 22/25 → 22/25 | 1.0 → 1.0 | 1.0 → 1.0 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 162 → 202 |
| S | 22/25 → **23/25** | 1.0 → 1.0 | 1.0 → 1.0 | 1.0 → 1.0 | 0 → 0 | 2 → **1** (S-023 remains) | 24 → 36 |
| X | 39/42 → 39/42 | 0.970 → 0.970 | 0.995 → 0.995 | 1.0 → 1.0 | 0 → 0 | 0 → 0 | 376 → 536 |

**Subsets.**
- **Competency:** 155/164, unchanged.
- **Targeted:** 7/28 → 10/28; DI-25 3/3, of which 1 is evidence clean.
- **Identity (X):** 12/12, evidence clean, unchanged.

**Gap probes (37).** Unchanged from DI-37:
- 23 absent output capability;
- 9 non-callable capability;
- 4 safe epistemic uncertainty;
- 1 fabricated (G-S-05, DI-32).

The supplemental corpus's 2 probes are safe.

**Path agreement and latency.**
- **Agreement:** every completed scored question agrees on both paths (192, as at DI-37).
- **Selective-path latency** on the same 220 executions:
  - median 43.5 → 48.7 ms;
  - p90 201 → 227 ms;
  - max 630 → 773 ms.

  DI-25 adds no query: it is one status check per candidate and one disputed-edge check on truncation. The shift
  goes the other way from LABS-1.069's (which ran faster with no relevant change), so I read it as run-to-run
  variation, not a cost of DI-25. All runs are well within the 5 s budget.

**DI-32 and DI-38 failures stay detectable (item 60).**
- **Still incorrect, as before:** S-023 (identity convention, `fabricated-derivation`), S-014 (NOT_YET_KNOWN) and
  F-012 (label).
- **Still fabricated:** G-S-05, the identity convention presented as a premise-less derivation.

**Unrelated failures.** None were corrected (§9).

## 9. Remaining implementation defects

Every remaining scored failure is attributed to a registered defect. The competency failures are the 9 attributed
at LABS-1.068 and LABS-1.069, unchanged.

| Defect | Final corpus (incorrect) | Supplemental (incorrect) |
|---|---|---|
| DI-24 | — | SU-M-08 |
| DI-26 | M-027, M-030 | — |
| DI-27 | X-025 | — |
| DI-28 | C-001, C-002, C-003 | SU-C-04, SU-C-05 |
| DI-30 | — | SU-M-04, SU-M-05 |
| DI-31 | X-023, X-024 | — |
| DI-32 (and DI-38) | F-012, S-014, S-023; probe G-S-05 | — |
| DI-33 | M-024 | — |
| DI-34 | M-022 | SU-M-06, SU-M-07 |
| DI-35 | C-007, C-012, C-013 | SU-C-07, SU-C-08, SU-C-09 |
| DI-36 | P-013, P-014 | SU-P-01, SU-P-03 |
| competency (attributed earlier) | C-018, C-029, M-018 to M-021, M-023, M-035, P-012 | — |
| DI-29 (evidence only) | EF-1 in F-010, F-011 (sides) | — |

**DI-25 has no remaining failing question.** Its open point is the sides of a position dispute (D-25-3, with DI-29).

## 10. DI-32 + DI-38 implementation plan

[e2-final/di32-di38-implementation-plan.md](e2-final/di32-di38-implementation-plan.md).
- **Scope:** K1–K7.
  - **K1:** the identity transform's `status: None`.
  - **K2:** identity as a declared convention, with no derivation or evidence.
  - **K3:** a visible frame is required, otherwise NOT_YET_KNOWN.
  - **K4:** NOT_YET_KNOWN for no chain when nothing is visible.
  - **K5:** report the chain tolerance.
  - **K6:** report the convention's basis.
  - **K7:** the `where` label from compared pairs.
- **Two decisions:**
  - **D-32-1:** authorise the two approved but unimplemented fields, `chain_tolerance` and `basis`, or leave out
    K5 and K6.
  - **D-32-2:** whether a premise-disputed candidate (DI-25) counts as a compared, positioned candidate for the
    SD-SPA-4 label. Recommended: yes. The label then describes geometry and the status stays DISPUTED.
- **Dependencies on DI-25:**
  - K4 never applies to a truncated search;
  - K2 uses the same "no derivation" mechanism (`rule: None`);
  - otherwise independent.
- **Expected to move:** S-023, S-014, F-012 and G-S-05, and the fabricated count by 2.

## 11. DI-33 architectural decision package (complete)

The investigation stays on `feature/di33-investigation` (`48551ac`), separate from every production diff:
- [stage-e-di33-architectural-review.md](https://github.com/Calhem/typedb-semantic-world-model/blob/feature/di33-investigation/docs/stage-e/stage-e-di33-architectural-review.md)
- its probe outputs.

The explicit `instant` end basis is approved in principle. Its implementation and migration are not authorised.

### 11.1 Findings the decisions rest on

- **Schema (TypeDB 3.14.1):**
  - `define` is refused (DEX15), and an annotation-only `redefine` is refused (ANN3).
  - `redefine attribute end-basis value string @values("stated", "unknown", "until-superseded", "instant")` is
    accepted, and every existing record is preserved.
  - An undeclared value is still refused.
  - Repeating the redefine is refused (REX25), so the upgrade must be guarded.
  - Reverting to three values is refused while an `instant` record exists, so a rollback must migrate the data
    first.
- **Equal-ended records:** the kept databases hold 8, all event-description intervals.
  - The data cannot tell "no end given" from "an end equal to the start".
  - Writer and content category do not decide intent; only external provenance can, such as replay of a known
    builder or a log.
- **Readers:** today's readers give an `instant` record no meaning (silent after the start: wrong but safe).
- **The full writer and reader inventory** is in that review §5.

### 11.2 The four migration alternatives

| | Policy | Unambiguous records | Ambiguous records | Provenance | Audit and repeatability |
|---|---|---|---|---|---|
| **M1** (recommended) | migrate only what is unambiguous; report the rest | migrated to `instant` (end removed) by a versioned migration | **kept** as stated, equal-ended (empty); listed per record for an owner decision | original superseded by a migrated attestation (visible at earlier knowledge times), or, if in place, the old values kept in a migration record | a migration record per run (version, counts, ids); re-running does nothing |
| **M2** | category policy: migrate every equal-ended measurement and event-description interval | migrated | **migrated by assumption** (a writer default is the likely cause) | as M1 | as M1; the assumption stated in the record |
| **M3** | no migration: only new writes use `instant` | unchanged | unchanged | unchanged | trivial |
| **M4** | owner-supplied mapping per database (ids or categories to classes) | per mapping | per mapping | as M1 | the mapping file is part of the migration record |

**Mechanics within any of M1, M2 and M4:**
- **Supersession by a system migration attester** (recommended): honest knowledge-time history; record counts
  double for the migrated records.
- **In place, with a migration record:** counts kept; auditable only through the record.

### 11.3 Export compatibility (item 69): two separate questions

| Question | Answer | Basis |
|---|---|---|
| **Does format 3 validate under the upgraded implementation?** | **Yes.** The export builds and validates with no errors, and the fourth value appears in the exported schema | probe (`schema-probe.out.json`), both the raw redefine and the recorded module |
| … and is its module attribution verified? | **Only if the change ships as a recorded core module** (`core-0.4-e-instant`). A raw redefine leaves the 4-value constraint unresolved ("in the database but not in the replay") | the same probe |
| **Can existing format-3 consumers interpret the new value correctly?** | **Not established, and validity cannot establish it.** Format 3's JSON schema does not enumerate `end-basis` values (attribute value constraints are generic), so an existing consumer **accepts** the document. But the format carries no semantics for `instant`. A consumer that maps the three known values to meanings meets an undocumented fourth one. No in-repo consumer (exporter, validator, explorer, docs) interprets `end-basis` values; external consumers are unknown | `wm-schema-export-3.schema.json`; `grep` of `schema_export/` |
| older implementations reading a migrated **database** (not an export) | they read `instant` as giving no information: wrong but safe, no false certainty. Their exporter reports the constraint as unresolved | probe; review §4 |

So "no new format version is needed" holds for **validity** only. Correct interpretation needs:
- the format-3 compatibility note, defining `instant`;
- a minimum implementation version in the module record, so a consumer can tell it is too old.

Whether that is enough, or a format bump is wanted to force consumers to notice, is decision 5.

### 11.4 The seven decisions

1. **Representation:**
   - confirm `end-basis "instant"`;
   - deliver it as the recorded core module `core-0.4-e-instant`;
   - with a guarded upgrade, since the redefine is not repeatable.
2. **Migration policy:** M1, M2, M3 or M4 (§11.2).
3. **Migration mechanics:** supersession by a migration attester (recommended), or in place with a migration
   record.
4. **Provenance for "unambiguous":** whether replay of known builders (the reference databases' example scripts)
   may establish that a record had no end.
5. **Export:** a format-3 compatibility note plus a minimum implementation version in the module record
   (recommended), or a new format version (§11.3: validity is not interpretability).
6. **Baselines:** after migration, regenerate the reference answers and views as a new, separately identified
   baseline, attributing every change to SD-MEA-2 or SD-CAU-5. Never replace a baseline silently.
7. **Sequencing:** DI-33 before DI-36, on the same representation (programme step 4, then step 6).

## 12. For your review

1. **Approve DI-25 for merging** (`feature/di25-spatial-epistemic-correctness`). The epistemic criterion holds:
   - in every tested context, a disputed position or a reached disputed transform no longer yields an INFERRED
     candidate, an INFERRED answer, a presented derivation or a usable transform;
   - nothing else changed in the reference answers, the sweep, the views or E1.
2. **D-25-2:** a slot rival is not treated as a disputed premise; `where` compares rivals itself (§2).
3. **D-25-3 (item 15):** the dispute's sides cannot be told apart in `where`'s answer without an output change.
   Either accept "preserved, unsided" until DI-29, or authorise a sided representation.
4. **EF-1:** the evaluation finding for materiality (F-010 and F-011 evidence only).
5. **DI-32 + DI-38:** approve the plan; decide D-32-1 (the two approved but unimplemented fields) and D-32-2 (the
   label for premise-disputed candidates).
6. **DI-33:** the seven decisions (§11).
