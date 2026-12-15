# Evaluator revision e2-r2: specification as corrected after its isolated review (LABS-1.078 items 39-51)

This is the specification r2 is built and frozen from. It is the LABS-1.077 specification
([../../labs-1077/e2-r2-specification.md](../../labs-1077/e2-r2-specification.md), unchanged as the record), with every
required change of the isolated specification review ([spec-review.md](spec-review.md)) and of the isolated
implementation review ([implementation-review.md](implementation-review.md)) applied. §6 lists each finding and how it
was resolved. The principles P1-P7 of the LABS-1.077 specification stand. Two additions:

- **P8. Implemented means ancestry.** A rule's production prerequisite, a refusal's, and a transition's capability count
  as present on an evaluated revision only when the implementing commit is that revision or one of its ancestors
  (`git merge-base --is-ancestor`). Whether a field happens to appear in an answer is never the test. The rules applied
  are recorded in each run (`meta.rules_applied`); a rule not applied leaves the r1 reading.
- **P9. No result chooses a rule.** Field paths come from the production code and its documentation. Recorded answers
  may only confirm that a documented field exists with its documented shape. If a confirmation fails, the specification
  is amended and reviewed again in isolation. After the freeze, any change to a rule is a new revision (r3) with its own
  review, never an edit of r2. A question that r2 newly fails is reported with its rule and contract row; it is not a
  reason to change r2.

EF-2 (r1's total, type-sensitive probe comparison) is carried forward unchanged: r2 scores with the r1 scorer.

## 1. Rules

| Rule | Kind | Readers | Production prerequisite (implementing commit) |
|---|---|---|---|
| R-1 | extraction | `causes_of` | DI-28 `lifted_via` as judged links (`c33c904`) |
| R-2 | extraction | `where`, `poses` | DI-29 29-D `position_sides`, `sides` (`dfdbd81`) |
| R-3 | extraction | `changes` | DI-29 29-B `sides` on transition sides (`2a4475c`) |
| R-4 | extraction | `effects_of` | DI-29 29-C `transitions[*].support` (`265c882`) |
| R-5 | extraction | `explain` | DI-29 29-A `claim_support` (`c7813c4`); `alternatives` from DI-35 35-C (`6e0986e`) |
| R-6 | extraction | `calibration_status`, `measurement_calibration` | none (per-certificate `judgement` already reported) |
| R-7 | extraction | `compare_measurements` | DI-26 `denials`, `disputed_by` (`d2a4656`) |
| R-8 | refusal | `changes`, `holds`, `value_at` | per refusal: 35-A `e435d5b`; DI-31 31-B `c252a40`; DI-27 27-A/C `d1ea711` |
| R-9 | conformance | five probes (§3) | per transition (§3) |

Every extraction rule falls back to r1 when its field is absent or malformed. With no rule switched on, the extraction is
exactly the frozen one. This was checked (`scripts/e2r2_null_equivalence.py`) on every recorded step answer of the
77 result files in the repository other than the original-evaluator baseline: 13,704 steps, 0 differences. The
baseline (`baseline-1da2020`, 188 steps) has 4 differences, all from the extraction the clarified freeze corrected.

### R-1: lifted causal claims rest on their links
- **Rule:** an entry of `causes_of` with `lifted: true`, `judgement == "accepted"` and `applies is True`: for each
  `lifted_via[k]` whose `state` is `established`, its `support` → **supporting**. Each `lifted_via[k].attestations`
  entry whose `acceptance` is not `accepted` → **alternative**. Both go in component `[n].lifted_via[k]`, so an id in
  both is reported `alternative-as-support` (P4). A link that is not established cites nothing, and neither does a
  denied, disputed, unreviewed or non-applying claim.
- **Never read:** `links_considered`, `occurrence_links`, `description_links` (P5). Causal entries nested in `explain`
  keep r1.
- **Fallback:** `lifted_via` must be a non-empty list of objects, each with a `state` string and a `support` list. Any
  other shape, including the pre-DI-28 `{description, occurrence}` object, gives r1.
- **All rules:** only string ids are cited; a malformed nested id adds nothing and never raises where the frozen
  extractor does not (implementation review D-4).
- **Basis:** D-CO-2 and PLAN §9.3 (the links are cited); DI-28 "cite the links" (DX-9); e2s author edition §0.12; common
  §0.4 (supporting: what the answer rests on); the frozen gold of C-002, C-003, SU-C-03, SU-C-06.

### R-2: the sides of a polarity dispute (`where`, `poses`)
- **`where`:** a candidate that is
  - verified, with a position, and not a side of a verified conflict pair (P-WH-1 takes precedence);
  - `DISPUTED`, with a non-empty `position_sides.against` (its position is denied);
  - free of inconsistent chains (a candidate disputed by chains that disagree keeps r1);
  - built from chain steps that all have well-formed `sides`.

  For such a candidate, `position_sides.for` → supporting and `position_sides.against` → conflicting. Each undisputed
  chain step's `sides.for` → supporting: the candidate's own transform claims, as F-010's and F-011's frozen gold says
  ("pos-rod and the chain transform are its own claims"). A disputed chain step keeps r1 (its support is conflicting).
  Every role goes in component `candidates[i]`. **The sides must account for the citation** (implementation review
  D-3): the candidate's `position_support` must be exactly `position_sides.for ∪ against`, and each undisputed chain
  step's `support` exactly its `sides.for ∪ against` (its `against`, if any, is conflicting). Otherwise the candidate
  keeps r1, so R-2 re-reads a citation and never drops one. A `sides.for` id that the answer lists as an alternative (top-level
  `alternatives`, `incomparable` support) is also recorded as alternative in that component, so the frozen
  `alternative-as-support` check sees it.
- **`poses`:** a `DISPUTED` entry with no rival (`conflicts` empty), well-formed `sides`, a non-empty `sides.against`
  and a `support` exactly `for ∪ against`: `for` → supporting, `against` → conflicting. A slot dispute (rival positions) keeps r1, which follows
  P-VA-1 as qualified: mutually exclusive rivals stay conflicting.
- **Not `frame_info`:** no registered failure needs it, and its disputes are typically slot disputes (FI-3). 29-D does
  add `sides` to `frame_info` (its commit message says so; the review supposed otherwise), but by P2 r2 changes only what
  an approved basis and a registered failure need.
- **Basis:** common §0.4; poses §6 ("the denials of a polarity dispute"); D-25-3; the frozen gold of F-010, F-011 and
  SU-F-02.

### R-3: a justified negative `changes` side rests on its denial
- **Rule:** a transition side with well-formed `sides`, a `status` present and other than `UNKNOWN`, `NOT_YET_KNOWN` or
  `DISPUTED`,
  `holds` False, `sides.against` non-empty and `sides.for` empty: `sides.against` → **supporting**, in component
  `transitions[n].<side>`. A DISPUTED side keeps r1 (its `support` and `conflicts` are conflicting). Explanations are
  never cited.
- **Basis:** changes §6 row 1 and D-CH-1; DX-13 ("a negative transition side has an empty support while its status
  rests on a denial"); e2s §0.12 ("an accepted 'does not hold' side cites its deciding attestations"); the frozen gold
  of C-022 and C-026. The part is 29-B: `sides` on `changes` transition sides landed in `2a4475c`, as that commit's
  message says. The closure plan had assigned them to 29-D.

### R-4: transition support on `effects_of`
- **Rule:** for an entry whose `claim` is `accepted`, each transition with `category == "world-state"` and a `support`
  list: `support` → **supporting**, in its own component `[n].transitions[k]`, apart from the claim's component.
  Judgement transitions, transitions of claims that are not accepted, and malformed transitions cite nothing. The
  condition that the claim is accepted is a deliberate narrowing: it cites nothing the contract does not.
- **Basis:** effects_of §6 (the judged state's support); SD-CAU-1 (UNKNOWN and DISPUTED transitions are not accepted
  physical changes; the outcome is kept apart from the claim); 35-B; the frozen gold of C-013.

### R-5: initiating claims (`explain`)
- **Rule:** for each `initiated_by[n]` with a well-formed `claim_support` (a list of strings):
  - its ids → **supporting** when that entry's `claim == "accepted"`, otherwise → **alternative**; the evaluator does
    not depend on the reader's SD-CAU-2 conformance;
  - its unaccepted `attestations` → **alternative**;
  - all in component `initiated_by[n]`.

  Every attestation of `alternatives[m]` → **alternative**, whatever its acceptance, in component `alternatives[m]`. An
  id that is both in a `claim_support` and listed in `alternatives` is also recorded as alternative in the initiator's
  component, so the frozen check reports it. Nested `causes` keep r1.
- **Basis:** explain §6 "Initiating-claim provenance (D-EX-4)"; SB B0; SD-CAU-2 (unaccepted claims are alternatives,
  never explanations); DX-11; common §0.4. OD-4 is not cited: OD-4 only scheduled `alternatives` with 35-C.

### R-6: per-certificate calibration judgement
- **Rule:** the precedence is:
  - an unaccepted entry → alternative;
  - an overall `disputed` judgement → conflicting (P-CS-1);
  - otherwise, the overall judgement or the certificate's own `judgement` is "not yet effective" → the accepted entries
    are **supporting** (the certificate's component).

  A certificate with no judgement of its own keeps r1.
- **Basis:** SD-MEA-5 as entered in the contract, which gives the per-certificate path verbatim
  (`certificates[judgement=not yet effective].evidence[acceptance=accepted].attestation`); the frozen gold of M-020.
- **Corpus inventory** (from the fixtures and gold, not from results): only two frozen questions have an instrument
  with a not-yet-effective renewal at a measurement time. They are M-020 (`cal-g7b`, the target) and SU-M-06
  (`cal-m5b`, already in its admissible set). R-6 can therefore make no new inadmissible citation in the frozen corpora.

### R-7: measurement denials (`compare_measurements` only)
- **Rule:** in a `DISPUTED` answer, an accepted entry of `denials` with a non-empty `denies` that disputes a listed
  measurement (it is in that measurement's `disputed_by`) → **conflicting** (component `denials[n]`). An unaccepted
  denial → alternative.
- **Removed:** the `measurements` part. It contradicted the frozen [E] row that makes denials "alternative, always".
  Its only effect would have been M-027's evidence part, which is corpus defect CR-2, reserved for a separately
  reviewed corpus revision. M-027 stays `incorrect` under r2.
- **Basis:** common §0.4; v0.2 §5.3; D-CM-6; DI-26; the frozen gold of M-030.

### R-8: documented refusals
| Template | Refusal | Exception | Pattern (anchored to the raised message) | Basis | Available from |
|---|---|---|---|---|---|
| `changes` | `inverted-window` | `ValueError` | `^changes: t1 \(.*\) is after t2 \(.*\); the window \(t1, t2\] must not be inverted$` | SD-CAU-8 | 35-A `e435d5b` |
| `holds` | `incomplete-content` | `worldmodel.IncompleteContentError` | `^'[^']+' content needs its mandatory role\(s\) .* \(mandatory: \[.*\]\): the question is malformed \(SD-CORE-1; nothing answered\)$` | SD-CORE-1; DI-31 | 31-B `c252a40` |
| `value_at` | `half-specified-slot` | `worldmodel.SlotQuestionError` | `^'[^']+': key_role=.*, value_role=.* name no declared functional slot \(half-specified; give both key_role and value_role, or neither; nothing answered\)$` | SD-CORE-2; DI-27 | 27-C `d1ea711` |

- r2 supplies its own templates (the frozen templates with the added refusals first). It passes them to the frozen
  plan runner and never patches a frozen module.
- A refusal is added only when its implementing commit (the last column) is an ancestor of the evaluated revision (P8)
  and its exception class is in that revision's public API; the results record which refusals were added. On such a revision the exception stays an execution error, as in r1.
- Any other exception, or the same class with a non-matching message, stays an execution error. A refusal on a step
  that does not expect one stays `unexpected-refusal`.
- **Removed:** "unappliable-slot" (`no-declared-slot`). No approved decision text establishes it and no question needs
  it.

### R-9: conformance checks, only where the capability is implemented
The transitions are registered in [benchmark/e2/revisions/r2/transitions.json](../../../../benchmark/e2/revisions/r2/transitions.json)
with each frozen probe's line hash and the implementing commit. The checks themselves are in
[conformance.jsonl](../../../../benchmark/e2/revisions/r2/conformance.jsonl). The expected values are the isolated
reviewer's independent derivations. r1's own transitions (G-S-04, G-S-05 at DI-32 `831df8f`) are gated the same way,
so on DI-25 they stay probes. r1 had applied them on every revision.

| Probe | Check | Expected (the reviewer's derivation) | Implemented by |
|---|---|---|---|
| G-C-05 | K-C-05 | `effects_of(e-unlock, T10) [*].attribution == ["ambiguous"]` | 35-B attribution `d932e16` |
| G-C-06 | K-C-06 | `initiated_by[*].event == ["e-tremor"]`, its `timing == "unresolved"` | 35-C `3aa75d5` |
| G-C-07 | K-C-07 | `initiated_by[*].event == ["e-jam"]`, `alternatives[*].event == ["e-kick"]`, its claim `unreviewed`; ce-kick forbidden | 35-C alternatives `6e0986e` |
| G-C-08 | K-C-08 | the e-fill explanation's attestations are exactly `["ce-fill"]` (accepted), attribution `unique` (H-9); ce-fill forbidden | 29-B `2a4475c` |
| G-X-04 | K-X-04 | `[type=office-holding].constraint_support[*].support == [["ex-ql"]]`; no evidence required | 29-E `59c36c4` |

How the checks are built:
- **Evidence.** Nothing is required: each check tests a field's value. Where a frozen scored question has the identical
  plan step, its admissible and forbidden sets are used: C-018 for K-C-06, C-017 for K-C-07, C-022 for K-C-08. For
  K-C-05 and K-X-04 the sets are derived from the contract and the fixture, as written in each check's justification.
- **Kept as probes** (the review's remedies, so no new decision is needed):
  - G-C-09: the derived value `applies: true` needs the owner's confirmation, because the frozen probe's text reads
    differently;
  - G-P-06: `usable_accounts` is implemented on `temporal_accounts`, not on the probed `interval` reader.

## 2. Controls (`tests/test_zz_e2r2.py`)

Every rule has positive and negative controls on synthetic answers. They cover supporting, conflicting, alternative,
absent and malformed evidence. The required tests:
- every rule switched off equals the frozen extraction, and each rule changes only its own readers;
- malformed answers raise only where the frozen extractor raises;
- R-8 near-miss messages, other exception classes, a missing class and refusals on steps not expecting them;
- R-9 by ancestry (none, all, schedule kept or retired);
- attribution (single rule, a combination of rules, unattributed);
- broader extraction never makes a wrong answer correct (items 71-72);
- a newly cited forbidden id is reported, and a fabricated derivation is unchanged.

No recorded corpus answer is scored under r2 before the freeze (items 73-74, 94).

## 3. Expected applicability per revision (from the registry, before any run)

The entries mark the revisions on which each rule's prerequisite or each check's capability is present (P8). R-6
applies everywhere. Only these rules can change an outcome on a revision; which outcomes actually change is reported by
the run.

| Part | Revision | R-1 | R-2 | R-3 | R-4 | R-5 | R-7 | inverted-window | half-specified | incomplete-content | K-S-04/05 | K-C-05 | K-C-06 | K-C-07 | K-C-08 | K-X-04 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DI-25 | fcb83ad |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| DI-32 | 831df8f |  |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| r1 gate | a816f7d |  |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| DI-28 | 3826195 | x |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| DI-33 a | a32e586 |  |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| DI-33 b | 72b865f |  |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| DI-33 c | 74e9483 |  |  |  |  |  |  |  |  |  | x |  |  |  |  |  |
| 35-A | e435d5b | x |  |  |  |  |  | x |  |  | x |  |  |  |  |  |
| 35-B | bb460a0 | x |  |  |  |  |  | x |  |  | x |  |  |  |  |  |
| 35-C inclusion | 3aa75d5 | x |  |  |  |  |  | x |  |  | x |  | x |  |  |  |
| 35-C alternatives | 6e0986e | x |  |  |  |  |  | x |  |  | x |  | x | x |  |  |
| 35-B attribution | 442738d | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 36-A | e9881a5 | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 36-B | 2681a8f | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 36-C | dbd126e | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 1.076 24 | 69eabbb | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 1.076 26 | ce6d7b5 | x |  |  |  |  |  | x | x | x | x | x | x | x |  |  |
| 1.076 27-A/C | d1ea711 | x |  |  |  |  |  | x | x | x | x | x | x | x |  |  |
| 1.076 27-B | de38352 | x |  |  |  |  |  | x | x | x | x | x | x | x |  |  |
| 1.076 30-A | b8bb5ed | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 1.076 30-B | 4003d0b | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 1.076 31-A (superseded) | 6af726c | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 1.076 31-A | 8465082 | x |  |  |  |  |  | x |  |  | x | x | x | x |  |  |
| 1.076 31-B | c252a40 | x |  |  |  |  |  | x |  | x | x | x | x | x |  |  |
| 1.076 34 | 1ec13ce | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 39-A | c28c1dc | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 39-B | f42c87d | x |  |  |  |  | x | x | x | x | x | x | x | x |  |  |
| 29-A | c7813c4 | x |  |  |  | x | x | x | x | x | x | x | x | x |  |  |
| 29-B | 2a4475c | x |  | x |  | x | x | x | x | x | x | x | x | x | x |  |
| 29-C | 265c882 | x |  | x | x | x | x | x | x | x | x | x | x | x | x |  |
| 29-D | dfdbd81 | x | x | x | x | x | x | x | x | x | x | x | x | x | x |  |
| 29-E | 59c36c4 | x | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| 29-F | 20c583f | x | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| 29-G | 7249684 | x | x | x | x | x | x | x | x | x | x | x | x | x | x | x |

The integrated main (DI-29 merged) has the production code of `7249684` and the same column set.

## 4. Freeze and runs

- **Freeze:** `benchmark/e2/FREEZE-r2.json`, built and checked by `scripts/e2r2_freeze.py`. It fixes:
  - r2's own files: `evaluation/e2r2`, the overlay `benchmark/e2/revisions/r2`, the self-test, the tools, this
    specification and both reviews;
  - the verifiers it runs (`scripts/e2r2_freeze.py`, `scripts/e2r1_freeze.py`, `scripts/e2_freeze_verify.py`; D-6);
  - the r1 manifest's hash, so r2 verification fails whenever r1, final or e2s verification fails.
- **Isolated implementation review** before the freeze (item 73).
- **Retrospective (§3 revisions), protocol:**
  - a clean detached checkout of each revision, with only the r1 and r2 files added as new paths;
  - the frozen questions, fixtures and gold commits;
  - fresh disposable databases;
  - `scripts/wm_exclusive.py`, under `caffeinate -ims`;
  - a run during which the Mac slept is kept, marked invalid and repeated.
- **Report:** each r2 record carries the r1 outcome of the same answers and the attribution of every difference to a
  rule (`score.py`). The r1 outcome is also compared with the historical r1 result of that revision.
- **Blocking:** an unattributed difference, a newly cited forbidden id, a new `alternative-as-support`, or anything
  **concealed** (`score.concealed`): an answer made correct by evidence extraction (compared with the outcome under
  R-8 alone, since a documented refusal may correct a verdict), a forbidden id or `alternative-as-support` that r1
  reports and r2 does not, or a `forbidden-evidence` or `fabricated-derivation` failure removed.
- **Attribution:** a fact made by exactly one rule alone is that rule's; a fact made by none or by several alone is
  attributed to the combination of the question's rules only if scoring with exactly that combination reproduces the
  r2 outcome; otherwise it is `unattributed` (implementation review D-2).
- **r1 view of a refusal:** a step that r2 records as an R-8 refusal is, for r1, the execution error the frozen runner
  records, and the plan ends there; a later step's error or plan error is not carried into the r1 view (D-1).
- **Historical comparison:** `scripts/e2r2_compare.py` sets each run's r1 view beside the historical r1 result of the
  same revision (D-8).

## 5. Not changed
Questions, gold, fixtures, thresholds, historical results, the frozen evaluators, M-027 (CR-1, CR-2), CR-1 and CR-2
themselves.

## 6. Review findings and resolutions

| Finding | Resolution |
|---|---|
| R-7 `measurements` part needs a contract decision (hard stop) | removed |
| G-C-09 options need a semantic decision (hard stop) | kept as a probe; the reviewer's value (`applies: true`, `occurrence_status: {}`) is put to the owner |
| G-P-06 not retirable (owner scope decision) | kept as a probe; a `temporal_accounts` template is put to the owner |
| R-1 a-f | applied (literal condition, shape fallback, listing fields never read, per-link component, explain scope stated, basis corrected) |
| R-2 a-f | applied; frame_info dropped by P2 (the review's statement that 29-D adds no frame_info sides is incorrect, see R-2) |
| R-3 a-d | applied; part label confirmed as 29-B from the commit |
| R-4 a-b | applied |
| R-5 a-d | applied |
| R-6 a-b | applied; corpus inventory in R-6 |
| R-8 a-e | applied; unappliable-slot removed |
| R-9 a-f | applied (ancestry registry, per-revision schedule and unimplemented list, complete K definitions, G-C-07 at 35-C, G-C-08 exact list, G-X-04 concrete) |
| Malformed controls, components, kinds and prerequisites, per-revision table | applied (§1-§3) |
| §5 check 1 and post-boundary scores in §2.2 | P9; the LABS-1.077 document is kept unchanged as the record; this document carries no results |

Implementation review ([implementation-review.md](implementation-review.md)): approve with required changes, no
semantic decision.

| Finding | Resolution |
|---|---|
| D-1 r1 view keeps a later plan error | the r1 view drops a later error and plan error when a refusal is converted; control added |
| D-2 multi-rule facts unattributed | combination check covers them; the test asserts nothing is unattributed |
| D-3 R-2 can drop a cited id | R-2 applies only when the sides account for the support (above); concealment criterion added |
| D-4 malformed nested ids raise | string ids only on every r2 path; nested-junk controls per rule |
| D-5 P8 not applied to extraction rules or inverted-window | rule and refusal registries gated by ancestry; `meta.rules_applied` |
| D-6 freeze does not fix its verifiers | the three verifiers are in the freeze; recursive globs |
| D-7 test commits named as implementing | R-1 `c33c904`, G-C-05 `d932e16`; no schedule changes on any §3 revision (checked) |
| D-8 historical comparison missing | `scripts/e2r2_compare.py` |
| D-9 missing controls | added (partial ancestry schedule and checker, `is_ancestor` on a throwaway repository, refusal by class and commit, malformed `alternatives`) |
| D-10 minor | conformance rows name their file line; references corrected; R-3 text aligned with the code (status must be present) |
| K-C-05 "ce-unlock must not support the transition" | not enforceable by the component-blind frozen scorer; not required by the specification; put to the owner as an evaluator-scope option |

Re-check ([implementation-recheck.md](implementation-recheck.md)): approve; D-1 to D-10 fixed. Its two minor notes were
then applied: the worker records `cited` with the rules active on the revision (N-1), and `active_rules` decides R-8 by
the same commit test as the refusals (N-2).
