# E2 closure: plans only (LABS-1.076 items 99-108)

**Nothing in this document is implemented.** DI-29, DI-39 and the evaluator revision e2-r2 are planned here for the
owner's review. The frozen evaluators (e2, e2-r1), their questions, gold, fixtures and historical results are not
changed. Every result figure below was measured at the LABS-1.076 programme boundary (see the review,
[stage-e2-labs-1076-review.md](../stage-e2-labs-1076-review.md)).

## 1. DI-29: provenance completeness (item 100)

DI-29 stays **additive**: no existing field changes value; every part adds a field (or entries to an existing list
field reserved for it) and is attributable on its own. The LABS-1.075 plan
([remaining-programme-plan.md](../di35-di36/remaining-programme-plan.md) §2) is updated as follows.

### 1.1 Parts, in order

| Part | Field | Reader | Builds on | Change since LABS-1.075 |
|---|---|---|---|---|
| 29-A | `attestations` on each `initiated_by` and `alternatives` entry (DX-11) | `explain` | 35-C | unchanged |
| 29-B | `attestations` on `changes` explanations (SD-CAU-4) | `changes` | 35-B | unchanged |
| 29-C | support ids on `effects_of` `transitions` | `effects_of` | 35-B | unchanged |
| 29-D | dispute sides in DISPUTED listings: `position_support` (where), `support` (poses), `changes` transition sides (DX-13) | `where`, `poses`, `changes` | DI-25 | **narrowed**: `facts_about` already reports `assertions` and `denials` (DI-1), and `value_at` now reports `value_sides` (DI-27 27-B), so 29-D reuses one shape: `{for, against}` id lists per entry |
| 29-E | `constraint_support` on constraint disputes (SD-CORE-3) | `facts_about` | DI-19 | unchanged |
| 29-F | off-chain disputed edges; unaccepted transforms as alternatives (D-TB-3, D-TB-7) | `transform_between` | DI-25 | unchanged |
| 29-G | aggregate link provenance (`links_considered`) | causal readers | DI-28 | **after DI-39** (§2) |
| 29-H | `compare_measurements` denial sides: the `denials` list and each measurement's `disputed_by` exist (DI-26); nothing left in production | — | DI-26 | **new row, production done**; only the evaluator must read them (e2-r2, §3.2) |

### 1.2 Evidence-only failures (item 101)

Questions whose answer is correct but whose evidence fails, at the programme boundary (E2 188/192, e2s 29/29;
records [30a-b8bb5ed](regression/30a-b8bb5ed/)), with the side that must change. "Production" means a DI-29 field the
answer does not yet carry; "evaluator" means the answer already carries the evidence and the frozen r1 extraction
does not read it (an e2-r2 change, §3.2). No row needs a change to a question or its gold.

| Question | Failure | Missing or inadmissible | Answer today | Side | Remedy |
|---|---|---|---|---|---|
| C-002, C-003 | missing supporting | `dl-*` link attestations | in `lifted_via[*].attestations` (DI-28) | evaluator | EF-3 |
| SU-C-03, SU-C-06 | missing supporting | `lk-*` link attestations | in `lifted_via[*].attestations` (DI-28) | evaluator | EF-3 |
| C-013 | missing supporting | `att-crack` | the transition is reported (35-B) without its support ids | production, then evaluator | 29-C, then "transition support" |
| C-017, C-019, C-020, X-012, X-014, X-015 | missing supporting | `ce-*`, `eff-*` initiating claims | `initiated_by` entries carry no attestations | production, then evaluator | 29-A, then "initiating claims" |
| X-013 | missing supporting | `eff-flush` | as above (retargeted to DI-29, CL-10) | production, then evaluator | 29-A |
| C-018, SU-C-08 | missing supporting | `ce-tremor`, `ce-drain` | as above | production, then evaluator | 29-A |
| C-022, C-026 | missing supporting | `deny-full`, `deny-open` | the "does not hold" side of a `changes` transition cites nothing | production, then evaluator | 29-B |
| M-020 | missing supporting | `cal-g7b` | **already in the answer**: `attested.certificates[cert-g7b].evidence`, that certificate judged "not yet effective" | evaluator | new r2 row "per-certificate judgement" (§3.2) |
| M-030 | missing conflicting | `d1` | listed in `denials`, with `disputed_by` on the measurement (DI-26) | evaluator | "measurement denials" |
| F-010, F-011 | inadmissible conflicting | `pos-*`, `rf-room-rack` | the whole support of a DISPUTED candidate, no sides | production, then evaluator | 29-D, then EF-1 |
| SU-F-02 | missing supporting and inadmissible conflicting | `pos-pallet` | as F-010 | production, then evaluator | 29-D, then EF-1 |

Not evidence-only (for completeness): **M-027** is `incorrect` on `[attestation=d1].usable` and misses `d1` as
conflicting evidence. Both follow from inconsistencies inside its frozen gold (the gold expects `usable` true and
`d1` as conflicting evidence, while its own justification says the denial is "listed but not usable" and "not
required in any role"); see the review §5. It stays as frozen; e2-r2 does not change gold. **C-029, X-024, X-025**
are execution errors on documented refusals (EF-4).

## 2. DI-39: non-causal listings and occurrence-status timing (items 102-103)

**Plan update.** DI-39 has two components of different kinds:
- **39-A (listing):** `occurrences_of`, `descriptions`, the O-3 `occurrence` listing and `_Memo.occurrences` admit any
  usable positive describes link, without the canonical judgement. A disputed link is listed as if it held.
- **39-B (timing, LABS-1.075-A A6):** `agency.check_action`, the laboratory sampling accounts, `mechanical.replacement`
  and `organisation.official_act` judge occurrence status at `interval(...)[0].earliest`, the representative account's
  start: with several usable accounts the instant depends on which account has the lowest id.

**Owner decision needed for 39-A:** a listing either (a) keeps only links judged ESTABLISHED, or (b) lists every link
with its judgement, as `occurrence_status` does. (b) is additive and hides nothing; (a) changes membership.
Recommendation: (b), with a listing's existing members restricted to ESTABLISHED links only where a profile reader
draws a conclusion from them (39-B's readers).

**Does DI-39 need a separate correction before DI-29?** **Yes, recommended.**
- 39-B is a semantic correctness defect (an answer depends on identifier order). DI-29 is provenance. A semantic
  defect is corrected before provenance is added to the answers it affects, so that new provenance fields are not
  introduced on answers that are about to change.
- 29-G (link provenance) must report the links a reader actually considered. If DI-39 changes which links the
  listings admit, 29-G built first would have to be redone.
- 29-A to 29-F do not read the DI-39 listings, so they could proceed in parallel in code, but the programme
  discipline (one attributable change at a time, reference regression per boundary) favours DI-39 first.
- 39-B reuses DI-36's mechanism (`_admissible_accounts`, "certain only under every account", SD-CAU-10); 39-A reuses
  DI-28's `describe_link` canonical judgement. No new mechanism.

## 3. Evaluator revision e2-r2 (items 104-107)

### 3.1 Principles
- **A new revision beside e2 and e2-r1**, in its own package (`evaluation/e2r2/`), importing the frozen packages
  unchanged, as r1 does. Its own manifest `benchmark/e2/FREEZE-r2.json` fixes its files and states its relationship
  to the final freeze and to r1 (every frozen file it executes or reads, by hash). Verification of r2 fails whenever
  the final freeze or r1 verification would.
- **No change to questions, gold, fixtures, thresholds or historical results.** r2 changes only how answers are read
  (evidence extraction), which documented refusals a template accepts, and which probes are retired into conformance
  checks. Each change is tied to an approved decision or contract and justified independently of any score.
- **Frozen before it is first run.** The freeze commit precedes every r2 result; r2 results are reported beside r1,
  never instead of it.
- **Semantics are never weakened for the evaluator**: r2 adapts to approved library behaviour; it never accepts an
  answer the contracts do not.

### 3.2 Changes

| Id | e2-r1 limitation | r2 change | Approved basis | Questions affected (expected) |
|---|---|---|---|---|
| **EF-1** | `ev_where` cites the whole support of a DISPUTED candidate as conflicting | read 29-D's dispute sides: `for` ids supporting, `against` ids conflicting; before 29-D, unchanged | §0.4 evidence roles; D-25-3 | F-010, F-011, SU-F-02 |
| **poses roles** | `ev_poses` cannot tell an assertion from a denial in `support` | as EF-1, from 29-D's sides in `poses` | §0.4 | poses questions with a polarity dispute |
| **EF-2** | `returned in accept` raises on a list-valued field | already fixed in r1 (`probe_value_equal`); carried forward | r1 | none new |
| **EF-3** | `lifted_via[*]` link attestations not extracted | extract `lifted_via[*].attestations` and `support` as supporting evidence of the lifted claim | DI-28; SD-CAU-9 | C-002, C-003, SU-C-03, SU-C-06 |
| **transition support** | `effects_of` evidence read from the claim and the states at the event's ends, not from `transitions` | read `transitions[*].support` (after 29-C) | SD-CAU-1; 35-B | C-013 |
| **initiating claims and alternatives** | `explain` evidence from claims only; `alternatives` not read | read `initiated_by[*].attestations` as supporting (after 29-A); `alternatives[*].attestations` as alternative evidence, never supporting | SD-CAU-2; OD-4 | C-018, SU-C-08 |
| **measurement denials** | `ev_measurements` labels a denial "alternative"; `ev_compare_measurements` reads conflicts only from incompatible pairs | a listed denial (`polarity` False) that disputes a measurement (`denies` non-empty, `disputed_by`) is conflicting evidence; an unaccepted denial is alternative | v0.2 §5.3; §0.4; DI-26 | M-027 (evidence part), M-030 |
| **EF-4 refusal scoring** | refusals are recognised only per template, and the templates list only UnknownRoleError / NO_SINGLE_SLOT | add every documented, established refusal per template: `changes` inverted window (SD-CAU-8), `holds` missing mandatory role (`IncompleteContentError`, SD-CORE-1, DI-31), `value_at` half-specified pair and unappliable slot (`SlotQuestionError`, SD-CORE-2, DI-27). A refusal of a question whose gold expects one is correct; any other refusal is still an execution error | SD-CAU-8; SD-CORE-1; SD-CORE-2 | C-029, X-024, X-025 |
| **per-certificate judgement** | `_calibration` extracts a certificate's evidence as supporting only when the *overall* judgement is "not yet effective"; a renewal judged "not yet effective" beside an expired certificate is not read | read each certificate's own `judgement`: "not yet effective" with accepted evidence is supporting, as SD-MEA-5 already says for the overall case (found at the LABS-1.076 boundary) | SD-MEA-5 (LABS-1.064) | M-020 |
| **EF-5 conformance probes** | gap probes for approved and implemented fields accept only "absent" | retire them into class K conformance checks of the approved value (r1 precedent G-S-04, G-S-05), registered in transitions.json | per field | G-C-05, G-C-06, G-C-07, G-C-09, G-P-06 (+ any field DI-29 implements) |

### 3.3 Conformance probes (EF-5 detail)
- A probe is retired only when its field is approved **and** implemented on the evaluated revision; its frozen
  definition stays in the frozen corpus.
- Each retired probe gets a K-check with the approved expected value, authored and reviewed **before** r2 is frozen,
  scored like class H, reported apart, never counted among the 192.
- A probe whose field is approved but unimplemented stays a probe.

### 3.4 Isolated review (item 106)
- The r2 specification (this section, made precise per question) and the r2 code are reviewed by a reviewer with no
  access to production results after the LABS-1.076 boundary, and without the scores r2 would produce. The review
  checks each change against its approved basis and that no change accepts an answer the contracts reject.
- Conformance checks (K) and refusal lists are authored from the decisions, not from observed answers.
- Only after review: freeze (manifest commit), then the first run.

### 3.5 Retrospective execution (item 107)
- r2 is run, after its freeze, on the same revisions r1 was reported on: the pre-correction baseline, DI-33, DI-28,
  the DI-35/36 merge, INFRA-1, each LABS-1.076 part, and the LABS-1.076 boundary. Each run uses the same fixtures,
  the same gold commit and fresh disposable databases, under `scripts/wm_exclusive.py`.
- The report gives r1 and r2 side by side per revision and per question, and attributes every difference to one
  r2 change (§3.2). A difference with no attribution is a defect in r2 and blocks its adoption.
- Historical records and FREEZE files are never rewritten.

### 3.6 Not proposed
Changes to questions, gold, fixtures, thresholds or historical results; any change motivated by a score.
