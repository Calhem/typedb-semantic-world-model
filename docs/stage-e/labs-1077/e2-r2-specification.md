# Evaluator revision e2-r2: specification (LABS-1.077 items 63-84)

**Status: specification only.** Nothing here is implemented, frozen or run (LABS-1.077 item 84). r2 is built, reviewed
in isolation (§6), frozen and only then run (§7). The frozen evaluators e2 and e2-r1, the questions, gold, fixtures,
thresholds and historical results do not change. This document makes the LABS-1.076 plan
([e2-closure-plans.md](../labs-1076/e2-closure-plans.md) §3) precise, per question and per production field.

Two corrections to that plan, found while mapping each failure to the actual answers (§2):
- **EF-3 cites a link's `support`, not every listed attestation.** The plan said "extract `lifted_via[*].attestations`
  and `support` as supporting". SU-C-06's answer lists the contractor's unreviewed `lk-breaker-dup` in
  `lifted_via[1].attestations`, and the frozen gold forbids it. The rule below rests the lift on the link's deciding
  ids (`support`) and lists unaccepted attestations as alternatives.
- **SU-F-02 is a `poses` question, not a `where` question.** Its remedy is the "poses roles" row (§3, R-2), not EF-1.

## 1. Principles (unchanged from the plan, restated as rules)

- **P1. Read only.** r2 changes how answers are read: evidence extraction, the refusals a template recognises, and
  which gap probes are retired into conformance checks. Nothing else.
- **P2. Approved basis only.** Each change cites an approved decision or contract, and is justified without reference
  to any score.
- **P3. No weakening.** r2 never accepts an answer the contracts reject. Each change has a negative control (§4)
  showing it still rejects what it must.
- **P4. Alternatives never become support.** A field documented as alternatives is read only as `alternative`. An id
  that the answer places in an alternatives field and in a support field of the same component is still reported by
  the frozen `alternative-as-support` check, which r2 keeps unchanged.
- **P5. No support from presence.** An id is supporting only when it is in a field the contract defines as support
  (`support`, a `for`/`against` side, `claim_support`, a transition's `support`), never because it appears somewhere in
  the answer. Listing fields (`attestations`, `occurrence_links`, `description_links`, `links_considered`) give roles by
  their entries' acceptance only as each rule states.
- **P6. Unavailable means unchanged.** Every rule reading a DI-29 or DI-39 field falls back to the r1 extraction when
  the field is absent. So r2 run on a revision before DI-29 gives r1's result for that question, apart from the rows
  that need no production change (EF-3, EF-4, R-6, R-7).
- **P7. Package and freeze.** `evaluation/e2r2/` imports the frozen `evaluation.e2` and `evaluation.e2r1` unchanged and
  overrides extractors by name. `benchmark/e2/FREEZE-r2.json` lists its own files and the hashes of every frozen file it
  executes or reads. r2 verification fails whenever FREEZE-final or FREEZE-r1 verification fails.

## 2. Every evidence-only failure: production field and extraction rule (items 64-66)

Measured at the LABS-1.076 boundary (`30a-b8bb5ed`; E2 188/192, e2s 29/29). "Answer today" is the path where the
missing id is found in the recorded boundary answer (located by searching each step answer for the id). "Production
field" is the DI-29 field that will carry it; those rows are checked again on the DI-29 revision's answers before r2
is frozen (§5).

| Question | Failure | Missing / inadmissible | Answer today | Production field | r2 rule |
|---|---|---|---|---|---|
| C-002 | missing supporting | `dl-surge`, `dl-trip` | `causes_of [0].lifted_via[*].support` | present (DI-28) | R-1 |
| C-003 | missing supporting | `dl-spike`, `dl-surge`, `dl-trip` | `causes_of [*].lifted_via[*].support` | present (DI-28) | R-1 |
| SU-C-03 | missing supporting | `lk-overfill`, `lk-spill` | `causes_of [0].lifted_via[*].support` | present (DI-28) | R-1 |
| SU-C-06 | missing supporting | `lk-blackout`, `lk-breaker` | `causes_of [0].lifted_via[*].support`; `lk-breaker-dup` (forbidden) only in `.attestations`, unreviewed | present (DI-28) | R-1 (negative control N-1) |
| C-013 | missing supporting | `att-crack` | absent | `effects_of [*].transitions[*].support` (29-C) | R-4 |
| C-017 | missing supporting | `ce-jam` | absent | `explain initiated_by[*].attestations` / `claim_support` (29-A) | R-5 |
| C-018 | missing supporting | `ce-tremor` | absent | as C-017 (29-A) | R-5 |
| C-019 | missing supporting | `ce-crack`, `ce-tremor` | absent | as C-017 (29-A) | R-5 |
| C-020 | missing supporting | `ce-heat` | absent | as C-017 (29-A) | R-5 |
| SU-C-08 | missing supporting | `ce-drain` | absent | as C-017 (29-A) | R-5 |
| X-012, X-015 | missing supporting | `eff-fit-1` | absent | the plan's `explain` step: `initiated_by[*].claim_support` (29-A) | R-5 |
| X-013 | missing supporting | `eff-flush` | absent | as X-012 (29-A) | R-5 |
| X-014 | missing supporting | `eff-drain` | absent | as X-012 (29-A) | R-5 |
| C-022 | missing supporting | `deny-full` | absent | `changes transitions[*].before.sides.against`, the justified negative state (29-B) | R-3 |
| C-026 | missing supporting | `deny-open` | absent | as C-022 (29-B) | R-3 |
| F-010 | inadmissible conflicting | `pos-rod`, `rf-room-rack` | `where candidates[0].position_support`, `.chain[0].support` | `candidates[*].position_sides`, `chain[*].sides` (29-D) | R-2 (EF-1) |
| F-011 | inadmissible conflicting | `pos-disc`, `rf-room-rack` | as F-010 | as F-010 (29-D) | R-2 (EF-1) |
| SU-F-02 | missing supporting, inadmissible conflicting | `pos-pallet` | `poses [0].support` | `poses [*].sides` (29-D) | R-2 (poses roles) |
| M-020 | missing supporting | `cal-g7b` | `measurement_calibration [0].attested.certificates[1].evidence[0]` | present | R-6 |
| M-030 | missing conflicting | `d1` | `compare_measurements .denials[0]`, `.measurements[0].disputed_by[0]` | present (DI-26; 29-H verified) | R-7 |
| C-029 | execution error | (refusal) | `ValueError` "the window (t1, t2] must not be inverted" | present (SD-CAU-8) | R-8 (EF-4) |
| X-024 | execution error | (refusal) | `IncompleteContentError` "mandatory role(s)" | present (SD-CORE-1, DI-31) | R-8 (EF-4) |
| X-025 | execution error | (refusal) | `SlotQuestionError` "half-specified" | present (SD-CORE-2, DI-27) | R-8 (EF-4) |

**Not evidence-only:** M-027 (`incorrect` on `[attestation=d1].usable`, missing `d1` as conflicting). Its frozen gold is
internally inconsistent; the owner decided it stays frozen under r1 and r2 and is registered for a separate corpus
revision (CR-1, CR-2 in the corpus revision register). Its outcome stays `incorrect` under r2 whatever the extraction,
because of CR-1 (the `usable` field). R-7's `measurements` part may cite `d1` as conflicting, if the answer lists d1 as
an accepted denial with non-empty `denies`; that would meet the evidence part only. Either result is reported and
attributed to R-7; neither changes gold.

### 2.1 Every initiating-claim question (item 66)

Every scored question with an `explain` step is affected by R-5, because 29-A adds `attestations` and `claim_support`
to every `initiated_by` entry. The set is computed by the r2 self-test from the frozen corpus (every plan step whose
reader is `explain`), not listed by hand. At LABS-1.076 those whose required supporting evidence includes an initiating
claim are C-017, C-018, C-019, C-020, SU-C-08 and the plan steps of X-012 to X-015. The others must not change outcome
under R-5: any other change is a defect in r2 (§7).

### 2.2 Checked on the DI-29 revision (LABS-1.077)

The §2 mapping was checked on the E2 and e2s answers of the DI-29 tip (`feature/di29-provenance-r2`, 7249684; E2
190/229, e2s 29/31, the same as at the boundary), by locating each missing or inadmissible id in the recorded answers.
Every DI-29 row holds: the id is in the production field this table names.

| Rows | Found at (DI-29 tip) |
|---|---|
| C-013 | `effects_of [0].transitions[0].support[0]` and `.sides.after.for[0]` |
| C-017 to C-020, SU-C-08, X-012 to X-015 | `explain .initiated_by[*].claim_support[0]` and `.attestations[0].attestation` |
| C-022, C-026 | `changes .transitions[0].before.sides.against[0]` (and `.began[0].sides.before.against[0]`) |
| F-010, F-011 | `where .candidates[0].position_sides.for[0]`, `.chain[0].sides.for[0]` (alongside the existing support fields) |
| SU-F-02 | `poses [0].sides.for[0]` |

N-1 (SU-C-06): after 29-G, `lk-breaker-dup` appears in two listing fields, `lifted_via[1].attestations[1]` and
`links_considered[0].attestations[1]`, and in no support field. N-1 therefore covers both locations: an id listed in
`links_considered[*].attestations` gets a role only by its acceptance (P5), never `supporting` by presence.

These rows remain failures under the frozen e2 and e2-r1 evaluators (they do not read the new fields); only r2 would
read them, and r2 is not built.

## 3. Rules

Each rule names the reader, the fields read, the roles produced, its approved basis and its fallback.

### R-1 (EF-3): lifted causal claims rest on their links
- **Reader:** `causes_of` (each entry with `lifted: true`).
- **Rule:** for each `lifted_via[*]` whose `state` is `established`: its `support` ids are **supporting** of that
  entry, when the entry's own attestations are supporting under the frozen `_causal_claim` rule (the claim is
  accepted and applies). Each `lifted_via[*].attestations` entry whose `acceptance` is not `accepted` is
  **alternative**. A `lifted_via` entry not `established` cites nothing (DI-28: a lift requires established links).
- **Basis:** DI-28; SD-CAU-9; reader contract `causes_of` §6 (the lift's premises are part of what the answer rests on).
- **Fallback:** no `lifted_via` → r1.

### R-2 (EF-1 and poses roles): dispute sides
- **Readers:** `where`, `poses`, `frame_info`.
- **Rule:**
  - `where`: for a candidate that r1 treats as DISPUTED ("chains that disagree" or a DISPUTED status), with
    `position_sides` present: `for` → supporting, `against` → conflicting, in place of r1's "all position support
    conflicting". Chain steps with `sides`: `for` supporting, `against` conflicting, for a disputed step. Undisputed
    steps, verified-pair conflicts (P-WH-1), unverified candidates (alternative), CL-7 and CL-8 are unchanged.
  - `poses`: a DISPUTED entry with `sides`: `for` supporting, `against` conflicting. Non-DISPUTED entries unchanged.
  - `frame_info`: as `poses`, per `parents` / `children` entry.
- **Basis:** reader contracts common §0.4 (evidence roles); D-25-3; 29-D.
- **Fallback:** no sides → r1 (all of a disputed entry's support conflicting).

### R-3 (29-B): `changes` explanations and justified negative states
- **Reader:** `changes`.
- **Rule:**
  - A transition side whose state is a **justified negative** (the side's value is False, with `sides.against`
    non-empty and `sides.for` empty): `sides.against` → **supporting** of that side (the denial is what the "does not
    hold" rests on). A DISPUTED side: `sides.for` and `sides.against` → **conflicting** (r1 already cites its support
    and conflicts as conflicting; sides add the deciding ids, never other ids). An established positive side: r1.
  - Explanations: **not evidence of the change** (frozen `ev_changes`: "explanations are not evidence of the
    change"). Their new `attestations` are read only by the conformance check K-C-08 (§3, R-9), never cited.
- **Basis:** SD-CAU-4; reader contract `changes` §6; 29-B.
- **Fallback:** no `sides` → r1.

### R-4 (29-C): transition support on `effects_of`
- **Reader:** `effects_of`.
- **Rule:** each `transitions[*].support` (29-C: `after.for` for an initiation, `after.against` for a termination) →
  **supporting** of the entry, when the entry's claim is `accepted`. With a claim not accepted, the ids are not cited
  (the transition is reported, not attributed to this claim). r1's claim and state roles are unchanged.
- **Basis:** SD-CAU-1; 35-B; 29-C.
- **Fallback:** no `support` on transitions → r1.

### R-5 (29-A): initiating claims and alternatives
- **Reader:** `explain`.
- **Rule:** for each `initiated_by[*]`: `claim_support` → **supporting** when the initiator is listed as an explanation
  (it is: unaccepted claims are never in `initiated_by`, SD-CAU-2). `attestations` entries whose `acceptance` is not
  `accepted` → **alternative**. Each `alternatives[*].attestations` → **alternative** only, whatever its acceptance
  (OD-4: an alternative is never support). `causes` under each initiator keep r1's `_causal_claim`.
- **Basis:** SD-CAU-2; OD-4; DX-11; 29-A.
- **Fallback:** no `claim_support` → r1 (no initiating-claim evidence).

### R-6: per-certificate calibration judgement
- **Readers:** `calibration_status`, `measurement_calibration`.
- **Rule:** in r1's `_calibration`, an accepted certificate evidence entry is supporting when the certificate's **own**
  `judgement` is "not yet effective", not only when the overall judgement is. All other branches unchanged
  (unaccepted → alternative; overall disputed → conflicting).
- **Basis:** SD-MEA-5 (LABS-1.064): "the accepted future claim decides it", which applies per certificate.
- **Fallback:** a certificate with no `judgement` → r1.

### R-7: measurement denials
- **Readers:** `compare_measurements`, `measurements`.
- **Rule:** `compare_measurements`: each `denials[*]` entry that disputes a listed measurement (its attestation is in
  some `measurements[*].disputed_by`) and is accepted → **conflicting**; an unaccepted denial → alternative. Its listing
  in `statements` keeps r1's alternative role in the `statements` component (a different component: no
  `alternative-as-support` interaction, since it is conflicting, not supporting). `measurements`: a denial entry
  (`polarity` False) that is accepted and has non-empty `denies` → conflicting; otherwise r1.
- **Basis:** v0.2 §5.3; common §0.4; DI-26; 29-H.
- **Fallback:** no `denials` / `disputed_by` → r1.

### R-8 (EF-4): documented refusals
- **Templates and additions** (each an established, documented refusal):

| Template | Refusal | Exception | Message pattern (anchored to the documented text) | Basis |
|---|---|---|---|---|
| `changes` | `inverted-window` | `ValueError` | `^changes: t1 \(.*\) is after t2 \(.*\); the window \(t1, t2\] must not be inverted` | SD-CAU-8 |
| `holds` | `incomplete-content` | `worldmodel.IncompleteContentError` | `content needs its mandatory role\(s\)` | SD-CORE-1; DI-31 |
| `value_at` | `half-specified-slot` | `worldmodel.SlotQuestionError` | `half-specified` | SD-CORE-2; DI-27 |
| `value_at` | `unappliable-slot` | `worldmodel.SlotQuestionError` | the documented "no ... functional slot" message other than half-specified | SD-CORE-2; DI-27 |

- **Rule:** a step expecting `{"refused": true}` is correct only on a documented refusal of its template. Any other
  exception, or the same exception class with a non-matching message, stays an **execution error** (P3; N-8).
  A refusal on a step that does not expect one stays incorrect, as in r1.
- The exception classes are imported from the library's public API at the frozen revision; if one is missing, r2
  self-test fails (it does not silently fall back).

### R-9 (EF-5): conformance checks for approved, implemented fields
- Retire into class K (reported apart, never among the 192): each probe whose field is approved and implemented on the
  evaluated revision. Registered in `benchmark/e2/revisions/r2/transitions.json` with the frozen line hash, the
  production commit and the expected value; the frozen probe stays in the corpus.

| Probe | Field | Implemented by | K-check (expected value, authored from the decision) |
|---|---|---|---|
| G-C-05 | `effects_of [*].attribution` | DI-35 | e-unlock's claim fits the beginnings at T4 and T9: `ambiguous` |
| G-C-06 | `explain initiated_by[event=e-tremor].timing` | DI-35 | start window [T8, T10] straddles T9: `unresolved` |
| G-C-07 | `explain alternatives` | DI-35 / 29-A | ce-kick (e-kick) listed in `alternatives`, never in `initiated_by` |
| G-C-08 | `changes transitions[category=world-state].explanations[*].attestations` | 29-B | present; every listed id is an attestation of the explaining claim; no unaccepted id in `claim_support` |
| G-C-09 | `effects_of [*].applies` | DI-28 | **to be derived from SD-CAU-9** (e-jam is linked to no occurrence; the frozen probe's text says any value would be computed from nothing: the K-check may be "absent or an explicit no-occurrence value", decided by the reviewer and owner) |
| G-P-06 | `interval usable_accounts` | DI-36 | **to be derived from SD-CAU-10** (acc-x's admissible accounts; the value must not depend on identifier order) |
| G-X-04 | `facts_about [type=office-holding].constraint_support` | 29-E | the applied constraint's support ids |

- A probe whose field is approved but not implemented on the evaluated revision stays a probe (so r2 run on an earlier
  revision keeps the probe).
- The expected values above are **drafts from the decisions**. Each must be re-derived by the isolated reviewer from
  the decision text (§6) before freeze; a disagreement is resolved by the owner, never by an observed answer.

## 4. Controls (item 67)

Each rule gets a positive control (the rule produces the role it should) and a negative control (it does not
accept what it must not). All are synthetic answers in the r2 self-test (no database), plus the named corpus
questions on the evaluated revision.

| Rule | Positive control | Negative control |
|---|---|---|
| R-1 | C-002, C-003, SU-C-03, SU-C-06 cite their `dl-*`/`lk-*` as supporting | **N-1:** SU-C-06's `lk-breaker-dup` (unreviewed, listed in `lifted_via[1].attestations`) is alternative, never supporting; a synthetic `lifted_via` with `state` "disputed" cites nothing; an entry whose claim is not accepted cites no link support |
| R-2 | F-010, F-011: `for` supporting, `against` conflicting; SU-F-02: `pos-pallet` supporting, `den-pallet` conflicting | **N-2:** a synthetic DISPUTED candidate with sides whose `for` holds an id also in `alternatives` is reported `alternative-as-support`; a non-DISPUTED candidate with sides is unchanged from r1; an unverified candidate stays alternative |
| R-3 | C-022 (`deny-full`), C-026 (`deny-open`) supporting | **N-3:** `deny-full-aud` (C-022 forbidden; not deciding) is not cited; explanation attestations are never cited (`ce-fill`, `ce-unlock`, `ce-shut` forbidden stay uncited); a side with value None (unknown) cites nothing |
| R-4 | C-013: `att-crack` supporting | **N-4:** C-013's forbidden `ce-tremor` not cited; a transition of an unaccepted claim cites nothing |
| R-5 | C-017..C-020, SU-C-08, X-012..X-015 cite their initiating claims | **N-5:** C-017's forbidden `ce-kick`/`e-kick` (unaccepted, in `alternatives`) is alternative only; C-018's forbidden `ce-crack` (not yet initiating at T9) is not cited; a synthetic unaccepted entry in `initiated_by[*].attestations` is alternative |
| R-6 | M-020: `cal-g7b` supporting | **N-6:** an unaccepted entry on a "not yet effective" certificate stays alternative; a certificate judged "expired" contributes nothing new |
| R-7 | M-030: `d1` conflicting | **N-7:** an unaccepted denial is alternative; a denial disputing no listed measurement is not conflicting; M-027 stays `incorrect` (CR-1), whatever R-7 extracts |
| R-8 | C-029, X-024, X-025 refused and correct | **N-8:** a `ValueError` with another message on `changes`, a `KeyError`, a `TypeError`, a database `TypeDBDriverException`, and an `IncompleteContentError` on a step not expecting a refusal all remain execution errors / incorrect |
| R-9 | each K-check passes on a synthetic answer with the approved value | **N-9:** a wrong value fails; the field absent on a revision where it is implemented fails; the probe stays a probe on a revision without the field |

## 5. Checks before freeze

1. Re-run the locator (search each step answer for the missing ids) on the **DI-29 revision's** E2 and e2s results:
   every "absent" row of §2 must show the id in its named production field, and nowhere it would be wrongly cited.
2. Self-test: every control of §4 passes; every frozen r1 self-test still passes through r2's imports.
3. `git diff --quiet 05f1002 -- benchmark/e2/spec`; FREEZE-final, FREEZE-r1 and the e2s FREEZE verify.

## 6. Isolated reviewer brief (items 68-69)

**Reviewer:** someone who did not write r2 or any DI-29 / DI-39 code, with no access to production results after the
LABS-1.076 boundary and without the scores r2 would produce.

**Materials given:** this specification; the reader contracts (`benchmark/e2/spec/reader-contracts.md`); the decision
records (`docs/stage-e/stage-e2-decisions.md`, `stage-e2-semantic-decisions.md`, the LABS-1.076 and LABS-1.077
decision files); the frozen evaluators (`evaluation/e2`, `evaluation/e2r1`); the r2 code and self-test; the frozen
questions and gold. **Not given:** any results file, report or score after LABS-1.076; the authors' expectations of
which questions will change.

**The reviewer checks, and records for each rule:**
1. Basis: the cited decision or contract says what the rule implements, and nothing more.
2. P3: no answer the contracts reject is accepted; in particular, that no rule turns an alternative, an unaccepted
   attestation, an explanation or a listed-but-not-deciding id into support.
3. R-8: each refusal pattern matches only the documented message; other exceptions stay errors.
4. R-9: each K-check's expected value, derived independently from the decision text (the reviewer writes their own
   before reading §3's draft values).
5. Fallbacks: each rule reduces to r1 when its field is absent.
6. Controls: each negative control would fail if the rule were loosened.

**Outcome:** approve, or a list of required changes. Only after approval: commit the freeze manifest, then run (§7).

## 7. Retrospective plan (item 70)

- **Revisions:** the pre-correction baseline, DI-33, DI-28, the DI-35/36 merge, INFRA-1, each LABS-1.076 part, the
  LABS-1.076 boundary, each DI-39 and DI-29 part, and the LABS-1.077 boundary.
- **Protocol:** the same fixtures and gold commit, fresh disposable databases, `scripts/wm_exclusive.py`, under
  `caffeinate -ims`; a run during which the Mac slept is invalid, kept and repeated.
- **Report:** r1 and r2 side by side per revision and per question. Every difference is attributed to exactly one rule
  (R-1..R-9) by the self-test's per-rule trace. Expected: on revisions before DI-29 only R-1, R-6, R-7, R-8 and the
  DI-35/DI-36/DI-28 K-checks change outcomes; on DI-29 revisions also R-2..R-5 and G-C-08, G-X-04.
- **Blocking:** a difference with no attribution, a newly cited forbidden id, or a newly reported
  `alternative-as-support` blocks r2's adoption.
- Historical records and FREEZE files are never rewritten; r2 results sit beside r1's.

## 8. Not proposed

Changes to questions, gold, fixtures, thresholds or historical results; M-027 (corpus revision, separately reviewed);
any rule motivated by a score.
