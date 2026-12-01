# DI-25 implementation plan (LABS-1.069; for approval, not implemented)

**Defect** (critical, architectural). A derivation's status must never be better than the worst of its premises and
edges (v0.2 §5.2 E6; A2 "Outcomes"; contracts §0.7). Two components break that invariant where `frame-transform/v1`
composes (`src/worldmodel/physical.py`):

| Component | Kind | Where |
|---|---|---|
| C1: a derived `where` candidate takes its chain's status only; a position premise disputed by an accepted denial (listed DISPUTED by `poses`) mapped through a consistent chain gives an INFERRED candidate and can make the answer INFERRED | reproduced (DX-1); E2 F-010, F-011 | `where`: candidate `status = r["status"]` for derived candidates |
| C2: a truncated search whose reached chain contains a disputed transform returns UNKNOWN with a transform; SD-SPA-3 requires DISPUTED and no transform | new requirement (SD-SPA-3); E2 S-024 | `_resolve`: the `search["truncated"]` branch returns before any disputed-edge check |

## Scope (bounded)

| In | Out |
|---|---|
| `_resolve` (C2) and the derived-candidate status and derivation in `where` (C1) | DI-32/DI-38 (identity convention, judgement labels), DI-24 (alias subjects) |
| tests for both components on both query paths | any schema, writer or other reader change |
| re-running E1, the reference answers and views, and (as a separate step) the frozen E2 corpora | changing any frozen corpus, gold or harness |

## Semantics to implement

**C2 (fully specified by SD-SPA-3).** When the search is truncated but has reached the target, the chain it reached
is checked for disputed transforms first. If any is disputed, the answer is DISPUTED with no transform, and the
reason is "a transform on a chain is disputed". The chain and the search metadata are still reported, with
`verified: false`.

The candidate is unverified, but SD-SPA-3 decides DISPUTED. Otherwise the existing behaviour is unchanged: UNKNOWN
with the shortest chain's transform as an unverified candidate (LABS-1.009).

**C1.** A derived candidate's status is the worse of its chain's status and its position premise's status. The
order is DISPUTED > UNKNOWN > INFERRED. A position premise is DISPUTED when `poses` lists it DISPUTED (a polarity
dispute or a slot conflict). Consequences that follow from approved text:
- The answer is never an undisputed INFERRED resting on a disputed position (D-WH-3 adjudication; §0.7).
- Under §0.7, a disputed premise is admissible only where the rule accepts one, and then only with a DISPUTED answer.
  `frame-transform/v1` is not stated to accept disputed premises, so such a candidate presents **no derivation**. The
  harness would otherwise score that derivation as fabricated.
- Evidence follows the approved where table and the CL-8 interpretation. The disputed position's support and its
  denial are the two sides of the dispute, so both are conflicting; the chain's transforms are not supporting a
  conclusion.

**Decision required (D-25-1):** does a DISPUTED derived candidate from a disputed position keep its mapped
coordinates?
- **(a, recommended)** Yes: coordinates kept, status DISPUTED, no derivation presented. This mirrors `poses`, which
  lists a polarity-disputed position "in place, marked DISPUTED" (PO-4).
- **(b)** No position, as for a disputed transform (WH-21).

The approved texts settle the status and the absence of a derivation, but not the coordinates. The E2 gold for F-010
and F-011 is not consulted in making this decision: frozen gold may disagree, and any disagreement will be
adjudicated after the decision, not before.

## Tests (new `tests/test_physical_derivation_premises.py`, both query paths)

1. C1: a position disputed by an accepted denial, mapped through a consistent chain:
   - the candidate is DISPUTED and presents no derivation;
   - the answer is DISPUTED;
   - the candidate has coordinates or not, per D-25-1.
2. C1 control: the same position undisputed gives INFERRED with its derivation, as now.
3. C1: the position is disputed by a slot conflict, not by polarity; covered by the same rule.
4. C1: a disputed position together with a disputed transform gives DISPUTED with no position (WH-21 unchanged).
5. C2: a truncated search (small `limit`) whose reached chain has a disputed transform gives DISPUTED, no transform,
   with the chain reported.
6. C2 control: a truncated search with no disputed transform on the reached chain gives UNKNOWN with the unverified
   candidate transform, as now (LABS-1.009).
7. C2: a complete search is unchanged in both the disputed and undisputed cases.
8. `transform_between` and `where` agree on both paths. The defect-specific tests fail on the pre-correction code.

## Regression gates

- Full suite in the four configurations.
- E1 original 267/272 and revised 272/272 unchanged. Any change is listed and adjudicated, never accepted silently.
- The 106,752 reference answers and 398 views:
  - every change is listed;
  - only answers whose premises or reached chains are disputed may change;
  - each change is attributed to C1 or C2.
- E2 harness suite.
- **Re-evaluation as a separate step:** the final E2 corpus and the supplemental corpus against the corrected
  implementation, compared with the DI-37 results. Expected to move: F-010, F-011 (C1) and S-024 (C2). Every other
  change is investigated.

## Risk

Medium.
- `where` is used by poses-style listings and by explanations of position. A worse status can change downstream
  judgements that rely on INFERRED positions; the reference-answer diff bounds this.
- No schema or data change.
