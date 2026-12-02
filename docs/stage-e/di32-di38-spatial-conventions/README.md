# DI-32 + DI-38: frame-chain conventions (LABS-1.071)

Branch `feature/di32-di38-spatial-conventions`, from the DI-32/DI-38 executable baseline `354fade` (`main` after the
DI-25 merge). Plan: [../e2-final/di32-di38-implementation-plan.md](../e2-final/di32-di38-implementation-plan.md).
Review: [../stage-e2-labs-1071-review.md](../stage-e2-labs-1071-review.md). Production change: `src/worldmodel/physical.py`
only (commit `831df8f`); no schema, ontology, temporal representation or other reader changes.

## 1. Decision records (LABS-1.071)

| Decision | Ruling | How it is applied here |
|---|---|---|
| **D-25-2** approved | rival positions stay individually admissible for geometric comparison; individual admissibility never establishes a unique position while the slot is disputed | unchanged from DI-25: rivals are compared by `where`; a verified conflict between them makes the answer DISPUTED and the label `conflicting` |
| **D-25-3** accepted temporarily | both sides of a dispute are preserved without changing the output representation | unchanged: `position_support` keeps the assertion and the denial. **DI-29 must add evidence-role attribution before E2 closure** |
| **EF-1** deferred to DI-29 | production evidence reporting and evaluator classification are corrected separately, with independently attributable results | not touched; F-010 and F-011 keep their `inadmissible-conflict-evidence` failure |
| **D-32-1** approved | the additive fields `chain_tolerance` and `basis` | implemented (K5, K6); no other field added |
| **D-32-2** approved with qualification | premise-disputed candidates with usable coordinates may take part in geometric comparison; compatibility never establishes certainty, resolves a dispute or makes an inadmissible premise usable | K7 compares them; no status depends on the label (tests in §4) |

## 2. Semantics implemented (K1-K7)

**`transform_between(world, f, f, t, …)`, a frame mapped into itself** (SD-SPA-2; DI-38 is K1):

| Frame | Status | `transform` | `rule` | `chain` | `basis` | Evidence |
|---|---|---|---|---|---|---|
| stored frame, a record involving it visible in the world at `as_of` | **INFERRED** (K1: was `None`) | identity | **None** (K2: was `frame-transform/v1`, a premise-less derivation) | `[]` | `{"convention": "frame-identity"}` (K6) | none |
| stored frame, no visible record (K3) | **NOT_YET_KNOWN** (was None, with the identity) | None | None | `[]` | None | none |
| an id that names nothing stored (K3) | **NOT_YET_KNOWN** | None | None | `[]` | None | none |
| a stored thing that is not a frame | **refused**: ValueError, a P-5 precondition (was the identity) | — | — | — | — | — |

- **Visibility** follows the world lineage and knowledge time (contracts 0.2), whatever the record's valid time or
  acceptance. The perspective decides what is usable, not what is visible. So a frame known only through a record
  that the perspective has not accepted is still a visible frame. Its identity is the convention, while a chain
  through that record is not usable (UNKNOWN). This reading is recorded for review as **D-32-3**.
- **Any record counts:** the identity needs no frame-transform. Any record involving the frame (a position in it,
  an anchoring) is enough.

**`transform_between(world, s, t, …)` for distinct frames:**
- **K4:** a completed search with no chain is **NOT_YET_KNOWN** when no `frame-transform` involving `s` or `t` is
  visible at `as_of`, and UNKNOWN otherwise.
- **Never for a truncated search:** a truncated search stays UNKNOWN (an unverified candidate, or no chain reached),
  or DISPUTED (DI-25 C2).
- **Unchanged otherwise:** INFERRED, DISPUTED and the truncated outcomes are as before. `rule` stays
  `frame-transform/v1`, `basis` is None.

**Both readers** report **`chain_tolerance: 1e-9`** (K5, SD-SPA-1): the fixed angular tolerance at which frame
chains must agree. The chain check now passes it explicitly. `where`'s `angle_tolerance` still governs only the
comparison of position claims, and no configurable chain tolerance is introduced.

**`where`'s `judgement` label (K7, SD-SPA-4)** describes geometry only:

| Candidates | Label |
|---|---|
| none | None |
| one | `single` |
| a verified conflict | `conflicting` |
| two or more, every one positioned and verified, no incomparable statement, every pair compared and agreeing | `compatible` |
| any other case (a position-less candidate, an unverified one, an incomparable statement) | **None** (was `compatible`) |

- **D-32-2 in practice:** a premise-disputed candidate with mapped coordinates is compared like any positioned,
  verified candidate. It can contribute to `compatible` or `conflicting`, but its own status and the answer's status
  stay DISPUTED.
- **Incomparable statements (recorded for review as D-32-4):** they block `compatible`. The label claims that every
  candidate was compared, and an incomparable statement was not. One candidate with an incomparable statement keeps
  the `single` convention, as before.

## 3. Additive-field compatibility (item 42)

| Consumer of `transform_between` / `where` output | Effect of `chain_tolerance` and `basis` |
|---|---|
| model code (`src/`) | none: no reader consumes these answers (DI-25 inventory, unchanged) |
| E2 harness: derivation extraction (`readers.dv_transform`, `dv_where`, `generic_derivations`) | none: they read `rule`, `chain`, `x` and `{rule, premises}` objects. `basis` is not a rule, and the identity's `rule` is None, so no derivation is extracted (tested) |
| E2 harness: evidence (`evidence.ev_transform_between`, `ev_where`) | none: they read `chain`, `search` and candidates |
| E2 harness: scored questions | none: expected paths are selected, extra fields are ignored |
| E2 harness: G probes G-S-04 (`chain_tolerance`) and G-S-05 (`basis`) | **evaluator limitation EF-2** ([ef2/](ef2/)): both probes accept only `absent`, so a correct implementation scores `fabricated-answer`. Worse, G-S-05 tests `returned in accept` on a dict, so **the frozen harness aborts the whole E2 run there** (TypeError). Recorded, not fixed; E2 was measured with a separately identified wrapper (review §8) |
| probes (`pre_e_b_snapshot`, `di25_spatial_sweep`) and scripts (`show_spatial_reasoning`) | none: they serialise whole answers (the new fields appear in snapshots and are attributed as additive) or print chosen fields |
| export (`schema_export`) | none: answers are not exported |

No approved correction needed a public output change beyond the two authorised fields. The shape of `basis` (an object
naming the convention, as the contracts mark convention questions) was kept although it is what makes G-S-05 abort:
reshaping an authorised field to suit an evaluator defect would mask the limitation.

## 4. Tests

`tests/test_physical_conventions.py`: 24 tests. Every case is answered on both query paths, and the test asserts that
the two answers agree.

| Test | Covers | On `354fade` (DI-25) |
|---|---|---|
| identity of a visible frame: INFERRED convention, no derivation or evidence | K1, K2, K5 | **fails** |
| identity needs no frame-transform | K3 | **fails** |
| an established evidence-derived transform is unchanged | control | passes |
| the added fields on every transform answer | K5, K6 | **fails** |
| identity of a frame with no visible record | K3 | **fails** |
| identity of an absent frame | K3 | **fails** |
| identity of a thing that is not a frame is refused | K3 (P-5) | **fails** |
| identity follows knowledge time | K3, `as_of` | **fails** |
| identity visibility does not depend on acceptance | K3, perspective (D-32-3) | **fails** |
| identity in a hypothetical world | K3, world | **fails** |
| no chain, no visible frame-transform | K4 | **fails** |
| no chain with a visible frame-transform | K4 control (UNKNOWN) | passes |
| a frame-transform outside the valid time still counts | K4 boundary | passes |
| no chain follows knowledge time | K4, `as_of` | **fails** |
| a truncated search is never NOT_YET_KNOWN | K4 with DI-25 | passes |
| a truncated search through a disputed transform stays DISPUTED | DI-25 C2 | passes |
| chain tolerance fixed, independent of `angle_tolerance` | K5, SD-SPA-1 | **fails** |
| labels for none, one, agreeing and conflicting candidates | K7 control | passes |
| a position-less candidate gives no label (F-012) | K7 | **fails** |
| an unverified candidate creates no compatibility | K7 | **fails** |
| an incomparable statement gives no label | K7 (D-32-4) | **fails** |
| a premise-disputed candidate is compared but never established | D-32-2 | passes |
| a premise-disputed candidate that disagrees is a conflict | D-32-2 | passes |
| compatibility never elevates disputed candidates (DISPUTED, never INFERRED or ASSERTED) | item 38 | passes |

- **On the DI-25 code (`354fade`):** the 15 defect-specific tests fail, and the 9 controls and the 15 DI-25 tests
  pass. With DI-32/DI-38, all 39 pass.
- **Why the item-38 tests also pass on DI-25:** the label never changed a status there either. They pin that it
  never will.
- **Harness test:** `tests/test_zz_e2_decisions.py` pinned the old premise-less identity derivation. It now pins its
  absence on the reader's actual answer, and shows that the old presentation, put back, is still scored
  `fabricated-derivation`. The evaluator code is unchanged.

## 5. Validation record

See [validate/README.md](validate/README.md) and the LABS-1.071 review §5. EF-2: [ef2/README.md](ef2/README.md).
