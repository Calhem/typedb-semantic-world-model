# DI-32 + DI-38 implementation plan (LABS-1.070; for approval, not implemented)

One bounded increment for the frame-chain answer conventions, in `src/worldmodel/physical.py`. DI-38 is the
reproduced core of SD-SPA-2. Both are settled by approved decisions (SD-SPA-1, SD-SPA-2, SD-SPA-4; contracts
§0.11). The baseline is the DI-25 revision once it is approved and merged.

## Components

| # | Component | Decision | Where | Kind |
|---|---|---|---|---|
| K1 | `transform_between(f, f)` returns `status: None` | SD-SPA-2; DI-38 | `_resolve` returns `status: None` for `source == target`; `transform_between` spreads `**r` after `"status": … or INFERRED`, so None wins | reproduced (S-023) |
| K2 | identity as a **declared convention**: identity transform, status INFERRED, **no derivation presented, no supporting attestation cited** | SD-SPA-2 | `transform_between` (and its result's `rule`, `chain`) | inspection; S-023, G-S-05 genuine fabrications |
| K3 | identity needs a **valid, visible frame**: NOT_YET_KNOWN when no record involving the frame is visible to the world, perspective and `as_of` | SD-SPA-2 | `transform_between` for `source == target` | new requirement |
| K4 | no chain between distinct frames: **NOT_YET_KNOWN** when no `frame-transform` involving `source` or `target` is visible at `as_of`, else UNKNOWN | SD-SPA-2; v0.2 §5.6 | `_resolve`/`transform_between`, complete search with no chain | inspection; S-014 |
| K5 | the chain-agreement tolerance (1e-9 rad) is **reported** | SD-SPA-1 | `transform_between` and `where` results | new requirement; G (approved, unimplemented) |
| K6 | a convention-derived result reports its **basis** | SD-SPA-2 | `transform_between` for `source == target` | G (approved, unimplemented) |
| K7 | the `where` judgement label is set by **compared pairs**: `compatible` only when every pair of positioned, verified candidates was compared and overlaps; `conflicting` on a verified conflict; otherwise no label; `single` and None are conventions for one or no candidate | SD-SPA-4 | `where`, `judgement` | inspection; F-012 |

**Decision needed before implementation (D-32-1).** K5 and K6 add two public result fields, `chain_tolerance` and
`basis`. The contracts approve both (SD-SPA-1, SD-SPA-2), as "approved, unimplemented".
- **Why it needs saying:** LABS-1.070 forbade new public fields for **DI-25**. Fields that are approved but not yet
  implemented need explicit authorisation in this increment.
- **Without authorisation:** K5 and K6 are left out, and the increment is K1–K4 and K7.
- **No other field is added.** K2 uses `rule: None` and an empty `chain`, as direct `where` candidates already do.

## Dependencies on DI-25

| DI-25 change | Interaction with DI-32/DI-38 | Consequence for this plan |
|---|---|---|
| C2: truncated search through a disputed transform gives DISPUTED, no transform | K4 concerns complete searches only; a truncated search stays UNKNOWN or DISPUTED, never NOT_YET_KNOWN | test: K4 never applies to a truncated search |
| C1: a premise-disputed derived candidate keeps its coordinates, DISPUTED, `rule` None | **K7: is such a candidate "positioned and verified" for the label?** It has a position and its search completed, so by SD-SPA-4's wording it is compared. Then two overlapping candidates give `compatible` beside a DISPUTED status | **decision D-32-2:** compare it, label as SD-SPA-4 says, with the status still DISPUTED (recommended: the label describes geometry, the status describes epistemics). The alternative is to exclude premise-disputed candidates from the label. Pinned by a test either way |
| `where`'s answer: any DISPUTED candidate decides | K7 changes only the label, not the status | none |
| `_resolve` identity branch (`source == target`) | untouched by DI-25 | K1–K3 change it alone |
| derivation presentation (`rule`) | K2 sets `rule: None` for identity; DI-25 uses the same mechanism for premise-disputed candidates | consistent: one mechanism for "no derivation presented" |

No ordering constraint beyond "DI-25 first": the DI-25 tests stay valid, and none of them asserts a label.

## Tests (new `tests/test_physical_conventions.py`, both query paths)

1. K1/K2: `transform_between(f, f)` with a visible frame gives:
   - INFERRED, the identity transform;
   - `rule: None`, an empty chain;
   - no supporting evidence, and no derivation as the harness reads it.
2. K3: `transform_between(f, f)` with nothing about `f` visible (`as_of` before any record; another perspective;
   another world) gives NOT_YET_KNOWN with no transform. An unknown frame id stays a P-5 precondition.
3. K4: distinct frames, complete search, no chain:
   - nothing visible about either frame gives NOT_YET_KNOWN (S-014's case);
   - a `frame-transform` visible for one of them gives UNKNOWN.
4. K4 with DI-25: a truncated search is never NOT_YET_KNOWN.
5. K5 (if authorised): `chain_tolerance` reported as 1e-9 in `transform_between` and `where`, independent of
   `angle_tolerance`.
6. K6 (if authorised): `basis` for the identity convention; absent or None otherwise.
7. K7: the SD-SPA-4 table:
   - all compared and overlapping gives `compatible`;
   - a verified conflict gives `conflicting`;
   - one position-less candidate (F-012) gives no label;
   - an unverified pair gives no label;
   - one candidate gives `single`; none gives None.
8. K7 with DI-25 (D-32-2): a premise-disputed candidate overlapping another, labelled per the decision, with status
   DISPUTED.
9. The defect-specific tests fail on the DI-25 revision.

## Regression gates

- **Suite:** the full suite in the four configurations, and the E1 and E2 harness suites.
- **Reference answers (106,752) and views (398):** every change listed and attributed to K1–K7. Expected changes:
  - `transform_between` identity answers (K1, K2);
  - no-chain answers at early `as_of` (K4);
  - `where` labels (K7);
  - the new fields, if authorised.
- **E1:** both evaluations, every change adjudicated.
- **Frozen E2, both corpora.** Expected to move:
  - S-023 (K1/K2);
  - S-014 (K4);
  - F-012 (K7);
  - G-S-05 (K6, or the probe stays "absent").

  The fabricated-derivation count should drop by the two convention presentations (S-023, G-S-05). Every other
  change is investigated.

## Out of scope

DI-33 (instants), DI-36 (ordering), identity of frames (`same-as` does not relate frames, by design), schema, writers.

## Risk

Low to medium. The status changes are confined to identity and no-chain answers, and the label is presentation
only. The fields (K5, K6) are additive, if authorised.
