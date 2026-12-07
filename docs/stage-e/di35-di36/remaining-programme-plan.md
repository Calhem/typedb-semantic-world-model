# The remaining correction programme: plans only (LABS-1.075 §12, items 126-131)

**Nothing in this document is implemented.** It plans the corrections that follow DI-35 and DI-36, for the owner's
review. The frozen evaluator (e2, e2-r1) is not changed; §3 proposes a *new* evaluator revision. Every correction keeps
the LABS-1.075 discipline: one part per independently attributable commit, defect tests that fail at the previous
revision, a gate per part (focused tests on both query paths, the sweeps that reach the reader, E1, frozen E2 and e2s
with freeze verification), and a full four-configuration and reference regression at each programme boundary.

Register entries: [deferred-issues.md](../../core-0.4/deferred-issues.md) (DI-24 to DI-34, DI-39, INFRA-1).

## 1. DI-24, DI-26, DI-27, DI-30, DI-31, DI-34 (item 126)

### 1.1 Shared mechanisms (item 127)

| Mechanism | Used by | Already exists |
|---|---|---|
| **M1. Subject selection through the identity group** (ID-8; ID-5 groups stay apart) | DI-24 (`where`, `poses`, `measurements`) | yes: DI-12's traversal identity (`_view`, `ident.members`), used by `changes` and the traversals |
| **M2. Exact content addressing** (type, given role bindings, parameters; a missing mandatory role is refused) | DI-31 (`holds`), DI-27 (a role set that forms no declared slot is refused), DI-26 (the measured content, with its denials) | partly: `proposition_key` / `proposition_id` address exact content; `_contents` judges a content with its denials |
| **M3. Judgement of a content with its denials at a valid time** (verdicts at t that are not silent, denials kept, DISPUTED reported) | DI-26 (`compare_measurements`, `measurements` with t), DI-27 (`value_at` dispute sides) | yes: `answer_status` / `_contents` (the `holds` path); the measurement readers bypass it |
| **M4. Judgement throughout a window** (established only if established at every judgement transition inside the window; never at one bound) | DI-34 (calibration over an uncertain activity start); DI-30b (time unknown when no accepted time) | partly: `changes()` computes a subject's judgement boundaries; DI-36 36-B's "certain only under every account" is the same shape over accounts |
| **M5. Established refusals** (documented, scored as refusals) | DI-27 (half-specified role pair, roles forming no slot), DI-31 (missing mandatory role) | yes: SD-CAU-8's `changes` refusal is the model (35-A) |

### 1.2 Order and dependencies

1. **DI-31** (M2) first: `holds()` is under `explain`, the measurement readers and many profile readers, so exact
   addressing must be settled before the readers that call it change. Parts: 31-A exact identity, no load-order
   selection; 31-B the missing-mandatory-role refusal (M5). Expected reference changes: answers that matched a role
   subset now report UNKNOWN or a refusal; each must be attributable to a question whose roles were a strict subset.
   **X-024's remaining forbidden citation** (`ap-hale`: `holds` answers an office-holding question that omits the
   mandatory class role, through the subset match, instead of refusing it) is expected to clear with 31-B; it is
   reconciled in the LABS-1.075 review.
2. **DI-27** (M2, M3, M5): 27-A refuse a role set forming no declared slot; 27-B report dispute sides apart from
   support in `value_at` (additive fields); 27-C refuse `key_role` without `value_role`. Depends on DI-31's addressing.
3. **DI-26** (M2, M3): 26-A judge the measured content with its denials (DISPUTED, the denial listed); 26-B `t` as
   valid time for every non-silent verdict. Depends on DI-31 (the measured content is addressed exactly).
4. **DI-24** (M1): one subject-selection helper for `where`, `poses`, `measurements`. Independent of 1-3 in code, but
   placed after DI-26 because `measurements` changes in both: the identity change is then attributable on its own.
   Needs the spatial regression (DI-25's spatial sweep) and the measurement sweep.
5. **DI-34** (M4): calibration established only throughout the activity's start window. After DI-26 (same reader
   family). Uses the boundary computation of `changes()` restricted to the calibration content; no new helper unless
   the boundary code can be shared without changing `changes()` (a refactor that must show no reference change).
6. **DI-30**: 30-b ("time unknown" instead of "no certificate" when the activity has no accepted time) with DI-34 (both
   in the calibration check); 30-a (canonical units) last and alone: it is a reporting normalisation with no
   dependency, and it touches many measurement answers, so it is attributable only on its own.

### 1.3 Independently attributable parts and their attribution keys

| Part | May change | Nothing else |
|---|---|---|
| 31-A | `holds` answers where the given roles are a strict subset of the stored content's, or several contents match | |
| 31-B | answers to questions missing a mandatory role become refusals | |
| 27-A, 27-C | refusals added (scored only where the template lists them: see EF-4) | |
| 27-B | additive dispute-side fields in `value_at` | no existing field |
| 26-A | `compare_measurements` / `measurements` status and listing where an accepted denial exists | |
| 26-B | `measurements(t)` keeps answers whose verdict at t is negative or disputed | |
| 24 | subject-keyed answers by an alias or canonical name of a same-as group | ID-5 groups unchanged |
| 34 | calibration established only throughout the window | exact-start activities unchanged |
| 30-b | the "no certificate" label where the activity has no accepted time | |
| 30-a | unit normalisation of generic statements | |

### 1.4 Not decided here
- Whether DI-27's refusals need new frozen-template refusal lists: that is the evaluator revision (§3, EF-4); the
  library follows the approved contract regardless.
- DI-39 (profile readers that judge occurrence status at the representative account's start) is a potential semantic
  correctness defect (LABS-1.075-A, A6). It belongs with these corrections, after DI-36 is merged, and reuses DI-36's
  `_admissible_accounts` and the "certain only under every account" rule. Not implemented in LABS-1.075.

## 2. DI-29: provenance completeness (item 128)

DI-29 is additive (no existing field changes value). One part has landed: **`alternatives` in `explain`** (35-C,
`6e0986e`, OD-4), which lists unaccepted initiates claims with their judgement and status. The rest:

| Part | Field | Reader | Builds on |
|---|---|---|---|
| 29-A | attestations of each initiating claim (DX-11): `attestations` on `initiated_by` **and on `alternatives`** entries, so an alternative's claim is cited too (both lists draw from `_events_claiming`, which already has `entry.claims()`) | `explain` | 35-C `alternatives` |
| 29-B | `attestations` on `changes` explanations (SD-CAU-4, the reserved name) | `changes` | 35-B transitions |
| 29-C | support ids on `effects_of` `transitions` (the change's own attestations), so C-013's `att-crack` can be cited | `effects_of` | 35-B |
| 29-D | dispute sides: per-id polarity (or separate supporting and conflicting lists) in `position_support` and the other DISPUTED listings (DX-13, D-25-3); the production half of EF-1 | `where`, `poses`, `facts_about`, `changes` transition sides | DI-25 |
| 29-E | `constraint_support` on constraint disputes (SD-CORE-3) | `facts_about` | DI-19 |
| 29-F | off-chain disputed edges; unaccepted transforms as alternatives (D-TB-3, D-TB-7) | `transform_between` | DI-25 |
| 29-G | aggregate link provenance (`links_considered`, LABS-1.075 item 11) | causal readers | DI-28 `describe_link` |

**Accounting for `alternatives`.** 29-A must give `alternatives` the same attestation field as `initiated_by`, so the
two lists stay symmetric. No alternative may gain causes or become an explanation. The evaluator proposal (§3)
decides whether alternatives' attestations are conflicting or merely admissible evidence. The production side only
reports them.

**Production defects vs evaluator extraction (item 130).** Questions whose supporting recall is below 1 for provenance
reasons:

| Question | Cause | Side |
|---|---|---|
| C-013 | `transitions` carry no support ids | production (29-C) |
| C-018, SU-C-08 | `explain` entries carry no claim attestations (DX-11) | production (29-A) |
| F-010, F-011 | `position_support` has no per-id polarity | production (29-D) **and** evaluator (EF-1: `ev_where` cites a disputed candidate's whole support as conflicting) |
| C-002, C-003, SU-C-03, SU-C-06 | `lifted_via` link attestations are reported but not extracted | evaluator only (EF-3) |

Order: 29-A, 29-B, 29-C (the causal readers, after DI-35/36), then 29-D with DI-25's spatial sweep, then 29-E to 29-G.

## 3. Proposed evaluator revision (e2-r2; items 129-131)

A new evaluator revision with its own freeze. e2 and e2-r1 and every historical result are kept unchanged, and results
under r2 are reported beside r1, never instead of it.

| Finding | Limitation in e2-r1 | Proposed change |
|---|---|---|
| **EF-1** | `ev_where` cites all of a DISPUTED candidate's support as conflicting, so an assertion in a premise-disputed chain is never supporting (F-010, F-011) | once 29-D reports dispute sides, read them: assertion supporting, denial conflicting; until then, unchanged |
| **EF-2** | the frozen scorer's `returned in accept` raises on a list-valued field | membership test that handles lists (r1 already reports fabricated-answer rather than raising) |
| **EF-3** | link attestations in `lifted_via` (DI-28's list form) are not extracted | extract `lifted_via[*].attestations` and `support` as supporting evidence of the lifted claim |
| **EF-4** | the `changes` template lists no refusals, so SD-CAU-8's inverted-window refusal (C-029) scores as an execution error | add the documented refusals of each template (SD-CAU-8 for `changes`; DI-27/DI-31's when they land) |
| **EF-5** | gap probes for fields that are now approved and implemented accept only "absent" (G-C-05, G-C-06, G-C-07, G-C-09, G-P-06) | apply the r1 precedent (G-S-04, G-S-05): a probe whose field is approved becomes a conformance check of the approved value |
| **poses evidence role** | the `poses` extractor cannot tell an assertion from a denial in `position_support` (the same sides limitation as EF-1) | as EF-1, after 29-D |
| explain / transitions evidence | the extractor reads `effects_of` evidence from the claim and the states at the event's start and end, not from `transitions`; `explain` evidence from claims only | read `transitions[*]` support (after 29-C) and `initiated_by[*].attestations` (after 29-A); never `alternatives` as supporting |

**Not proposed:** changes to questions, gold or historical results; any revision that would make a past result
better or worse. r2 would be frozen before it is first run, and run on the same revisions as r1 for comparison.
