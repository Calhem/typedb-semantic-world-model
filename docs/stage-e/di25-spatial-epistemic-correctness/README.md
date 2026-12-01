# DI-25: spatial epistemic correctness (LABS-1.070)

Branch `feature/di25-spatial-epistemic-correctness`, from the DI-25 executable baseline `4c1277b` (`main` after the
DI-37 merge). Plan: [../e2-final/di25-implementation-plan.md](../e2-final/di25-implementation-plan.md). Review:
[../stage-e2-labs-1070-review.md](../stage-e2-labs-1070-review.md).

## 1. Decision record: D-25-1 (approved at LABS-1.070)

**Option A, with binding qualifications.**
- **Visibility:** a mapped coordinate computed from a disputed position premise may stay visible as a disputed
  candidate.
- **Status:** it is a conditional computation, not an established spatial conclusion, and its status reflects the
  disputed premise.
- **No derivation:** no valid inference derivation is presented where the premise is inadmissible.
- **No internal use:** the candidate is not consumed internally as an established premise.
- **Evidence:** the evidence of the dispute is kept, in the established evidence roles.
- **Nothing new:** no new ontology concepts, output fields or derivation representations.

**How the existing output contract carries it.** No new field is needed, so no stop for architectural review is
required.

| Qualification | Existing field and value |
|---|---|
| visible as a candidate, coordinates kept | the candidate's `x`, `y`, `z` and `orientation` (as computed), `direct: false`, `stated_in`, `chain` |
| conditional, not established | the candidate's `status: DISPUTED`; the answer's `status: DISPUTED`; `reason: "the position premise is disputed"` (the existing reason field) |
| no derivation presented | the candidate's `rule: None`, which is the value direct candidates already carry. A candidate presents a derivation only with a rule and a position (WH-20, WH-23; the harness reads it that way) |
| evidence of the dispute kept | `position_support` lists the assertion **and** the accepted denial (as `poses` and `facts_about` do since DI-1), and the chain keeps its transforms' support. The denial is never cited as supporting. **Limitation:** `position_support` carries no per-id polarity, so the answer does not say which id is the assertion and which the denial. The approved evidence roles (assertion supporting, denial conflicting, as the E2 gold for F-010 and F-011 has it) can therefore not be recovered from the answer alone. That is DI-29's registered "dispute sides" provenance item, not added here (no new fields). The frozen harness classifies all of a verified DISPUTED candidate's support as conflicting (§6 of the LABS-1.070 review) |
| not consumed internally | §4 below |

## 2. Semantics implemented

**Status combination.** No general ordering of statuses is introduced. Two approved rules apply, case by case:
- **Disputed premise:** v0.2 E6 (a derivation is usable only while all its premises are usable) with contracts §0.7
  and WH-22 (a disputed premise is admissible only with a DISPUTED answer). A derived candidate whose position
  premise is disputed by an accepted denial is DISPUTED, whatever its chain's status.
- **Otherwise:** the chain's status, unchanged:
  - INFERRED;
  - DISPUTED for disagreeing chains or a disputed transform (WH-21);
  - UNKNOWN for an unverified candidate.

| Position premise | Chain | Candidate (before → after) | Coordinates | Derivation presented | Answer |
|---|---|---|---|---|---|
| established | established (complete) | INFERRED (unchanged) | yes | yes | INFERRED |
| **disputed (denial)** | established (complete) | **INFERRED → DISPUTED** | yes (D-25-1) | **yes → no** | **INFERRED → DISPUTED** |
| established | disputed | DISPUTED (unchanged) | none (WH-21) | no | DISPUTED |
| disputed (denial) | disputed | DISPUTED | none | no (`rule` now None) | DISPUTED |
| established | truncated, no disputed transform reached | UNKNOWN, unverified (unchanged) | yes (unverified candidate) | no (unverified) | UNKNOWN |
| established | **truncated, reached chain has a disputed transform** | **UNKNOWN with transform → DISPUTED, no transform** (C2) | none | no | **UNKNOWN → DISPUTED** |
| **disputed (denial)** | truncated, no disputed transform | **UNKNOWN → DISPUTED**, unverified | yes (unverified) | no | **UNKNOWN → DISPUTED** |

- **C2 (SD-SPA-3).** A truncated search whose reached chain contains a disputed transform is an established
  dispute. Unchecked routes cannot undo it. So `_resolve` returns DISPUTED with no transform:
  - the chain and the search metadata are still reported;
  - the search is still `verified: false` (the search really was incomplete).
- **The five transformation outcomes stay distinct:**

  | Outcome | `status` | `transform` | `search` |
  |---|---|---|---|
  | established transformation | INFERRED | given | verified |
  | disputed transformation | DISPUTED | None | verified, or truncated (C2) |
  | unverified transformation | UNKNOWN | the candidate | truncated |
  | incomplete search that did not reach the target | UNKNOWN | None | truncated |
  | no usable transformation (complete search, no chain) | UNKNOWN | None | complete |

- **`where`'s answer.** Only one condition changes: any DISPUTED candidate now makes the answer DISPUTED, even when
  its search was truncated. Before, only a verified one did, and a truncated search could not yield a DISPUTED
  candidate. Unverified candidates still cannot create a conflict pair or support an authoritative answer
  (LABS-1.009).

## 3. Interpretation recorded for review (D-25-2)

"A position premise is DISPUTED" is read as **its own support is disputed** (a polarity dispute: an accepted
denial, `support_status` DISPUTED). This is the defect as approved:
- **WH-22:** "disputed by polarity";
- **D-WH-3 and DX-1:** "disputed by an accepted denial".

The plan's test 3 suggested that a **slot conflict** (two accepted, disjoint positions in one frame, both listed
DISPUTED by `poses`) be covered by the same rule. It is not, and it is left as it was, for three reasons:
1. A slot conflict is a disagreement between two premises, each with undisputed support. `where` already compares
   the mapped candidates under the question's tolerance and gives a DISPUTED answer through the verified conflict
   pair. This is exactly how it treats direct candidates (D-A2-7). The harness cites both sides as conflicting.
2. Using the slot status would judge rival positions at the default tolerance before `where` compares them under
   the question's tolerance, contrary to SD-SPA-1.
3. No approved text classifies a slot rival as an inadmissible premise.

The test `test_rival_positions_are_compared_by_where_not_treated_as_disputed_premises` pins this. If you want
slot rivals treated as disputed premises too, it is a one-line change (`p["status"]` for `p["support_status"]`),
but it would conflict with SD-SPA-1 as described.

## 4. Downstream consumption: inventory and limitation

| Consumer of `where`, `transform_between` or `_resolve` inside `src/` | Found |
|---|---|
| `where` | calls `_resolve` on **stated** positions from `poses`, never on a candidate |
| `transform_between` | calls `_resolve` on stored frame-transform edges |
| any other reader, rule or writer | **none** (`grep` for `.where(`, `transform_between(`, `_resolve(`, `.poses(`, `_frame_edges(`) |

- **What the guarantee covers:** derived positions are computed per question and never stored. No rule in the model
  takes a `where` answer as a premise. The evaluation harness can feed one step's answer into a later step's
  parameters, but that is the evaluator, not the model.
- **The limitation:** an end-to-end guarantee cannot be shown against downstream reasoning that does not exist.
  What is pinned (`test_a_disputed_candidate_is_never_stored_or_reused_as_a_premise`):
  - answering writes nothing;
  - the stated positions are unchanged;
  - mapping onward into a third frame starts again from the stated, disputed position, so it is DISPUTED again.
- **When a future rule consumes `where` answers:** it must re-check premise status (v0.2 E6). That requirement is
  noted here for such a rule.

## 5. Tests

`tests/test_physical_derivation_premises.py`: 15 tests. Every case is answered on both query paths, and the test
asserts that the two answers agree.

| Test | Covers | On `4c1277b` (DI-37) |
|---|---|---|
| established position, established chain | control | passes |
| disputed position, established chain | C1: status, coordinates, no derivation, conflicting evidence | **fails** |
| established position, disputed chain | WH-21 control | passes |
| disputed position, disputed chain | C1 with WH-21 | **fails** |
| rival positions (slot conflict) | D-25-2 control | passes |
| direct disputed position | control | passes |
| truncated search through a disputed transform | C2, `transform_between` and `where` | **fails** |
| truncated search with no disputed transform | LABS-1.009 control | passes |
| truncation with a disputed position premise | C1 under truncation | **fails** |
| complete search, disputed and undisputed | control | passes |
| `transform_between` and `where` agree | C1 | **fails** |
| knowledge time before the denial | `as_of` | **fails** |
| a perspective that does not accept the denial | perspective | **fails** |
| hypothetical world inherits the dispute, then restates the position | world | **fails** |
| a disputed candidate is never stored or reused | §4 | **fails** |

Result: 9 defect-specific tests fail on the DI-37 code and 6 controls pass; all 15 pass with DI-25.

## 6. Validation record

[validate/](validate/), produced by [validate/validate-di25.sh](validate/validate-di25.sh) (paths scrubbed), run
from a worktree at `fcb83ad`. Summary in the LABS-1.070 review §5.

| File | What |
|---|---|
| `suite-summary.txt`, `status.txt` | full suite, 4 configurations: 1071 passed each |
| `diff-wm-probe-*.out.txt` | 106,752 reference answers per kept database vs the DI-37 snapshots: 0 changed |
| `diff-fresh-normalised.out.txt`, `fresh_compare_di25.py` | fresh builds (DI-37 vs DI-25), masked: 0 differ |
| `views-*.out.txt` | 398 views per kept database: 0 changes |
| `e1-*-di25.md` | E1 267/272 and 272/272, item-for-item identical to DI-37 |
| `sweep-*.json` | `probes/di25_spatial_sweep.py --compare`: 16,680 `where` and truncating `transform_between` answers per kept database, DI-37 vs DI-25: 0 changed (the reference data contain no disputed position or transform) |
| `contract-diagnostics.txt` | DX-1 reproduced on DI-37, not on DI-25; DX-2 to DX-14 unchanged |
