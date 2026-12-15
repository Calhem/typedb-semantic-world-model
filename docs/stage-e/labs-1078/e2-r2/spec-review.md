# Isolated review: evaluator revision e2-r2 specification

Reviewed: `docs/stage-e/labs-1077/e2-r2-specification.md` (repository `typedb-semantic-world-model`, main at 8bc4543),
against the reader contracts, decision records, the frozen evaluators (`evaluation/e2`, `evaluation/e2r1`), the frozen
questions and gold, and the production readers' code and comments. Nothing was run and nothing in the repository
was written. I did not open any regression record, results/report/raw file, the LABS-1.077 review, the DI-39 review
or anything under `labs-1078/`.

Isolation notes (for the record):
- The specification itself contains post-boundary scores: §2.2 line 88 ("E2 190/229, e2s 29/31") and the §2.2 table
  of where ids were found in the DI-29 tip's recorded answers. §6 (line 248) says the reviewer is given no score after
  LABS-1.076. This is a small breach of the spec's own isolation rule (see D-12).
- I read the whole specification, including the R-9 draft table, before deriving the K-checks (the table is inside
  the document under review). My derivations in §4 below are taken only from the decision texts, the frozen probe
  definitions and the fixtures, and I record each disagreement with the draft where it arises.

## 1. Summary verdict

**Approve with required changes.** The overall design (separate package, frozen imports, read-only changes, per-rule
negative controls, retrospective runs side by side) is sound, and R-1, R-4, R-5, R-6 and the compare_measurements
part of R-7 rest on approved text and frozen gold. But the specification must not be frozen as written:

- **Two points would need a new semantic or contract decision (hard stop) if kept as written:** the `measurements`
  part of R-7 (it contradicts an [E] row of the frozen `measurements` evidence table and would, in effect, settle
  corpus defect CR-2 inside the evaluator), and the G-C-09 options "absent or an explicit no-occurrence value" (a
  K-check that accepts "absent" is not a conformance check; a "no-occurrence value" is defined by no decision). Both
  have a remedy that needs no new decision (drop the `measurements` part; K-check G-C-09 = `applies: true`).
- **One owner decision (evaluator scope, not semantics):** G-P-06 cannot be retired as specified, because its probed
  path (`interval usable_accounts`) is not implemented on `interval` and the frozen `interval` template can never carry
  it. Keep it a probe, or approve a new `temporal_accounts` template for a K-check.
- **Several P3 / P4 defects:** R-2 does not distinguish a polarity dispute from a slot (rival-value) dispute and extends
  to `frame_info` with no field and no failure behind it; R-2's verified-pair precedence and the treatment of
  undisputed chain steps are ambiguous; R-3's DISPUTED-side addition and R-4's lack of a world-state restriction can
  cite ids the contracts do not make supporting; N-2 as written cannot pass, because top-level `where` alternatives and
  candidate support are in different components; no rule says which component each new role is recorded in, so P4's
  promise depends on unspecified implementation choices.
- **R-8 cannot run on most retrospective revisions as written:** `IncompleteContentError` and `SlotQuestionError` do
  not exist before DI-31 31-B / DI-27, and the spec makes a missing class a hard failure. Two patterns are not anchored;
  one ("unappliable-slot") has no exact pattern and a wrong basis.
- **R-9 has no defined mechanism** for "implemented on the evaluated revision", and r1's scheduler (which r2 would
  inherit) is static and errors on partial retirement.
- **Fallbacks** are keyed on field absence only; pre-DI-28 `lifted_via` exists with a different shape.
- **Basis citations** are wrong or incomplete in R-1, R-3, R-5, R-8 (details per rule).
- Malformed-evidence controls are missing for every rule.

No rule requires a change to frozen gold, questions, fixtures or thresholds.

## 2. Per-rule table

| Rule | Basis ok? | P3 ok? | Fallback ok? | Controls adequate? | Required changes (details in §5) |
|---|---|---|---|---|---|
| R-1 (EF-3) | Partly: substance yes (DI-28 "cite the links", D-CO-2, PLAN §9.3, frozen gold C-002/C-003/SU-C-03/SU-C-06), but the cited "causes_of §6 (the lift's premises are part of what the answer rests on)" misquotes §6, which lists link attestations as "not reported [D] D-CO-2" (reader-contracts.md:1773) | Yes, if tightened: state `judgement == "accepted"` and `applies is True` literally (the frozen `_causal_claim` also supports `denied`, evidence.py:309-310); never read `links_considered` | No: pre-DI-28 `lifted_via` is an object `{description, occurrence}` (reader-contracts.md:1729), not absent; fallback must be on shape | Partly: N-1 good; missing applies false/null, denied claim, malformed/pre-DI-28 shape, `links_considered` never supporting, component check | R1-a..R1-f |
| R-2 (EF-1, poses) | Partly: polarity disputes yes (common §0.4; poses §6 row reader-contracts.md:1107; D-25-3; frozen gold F-010, F-011, SU-F-02; closure plan says "poses questions with a polarity dispute", e2-closure-plans.md:99). Slot disputes: no basis (P-VA-1 as qualified keeps rivals conflicting). `frame_info`: no 29-D field (closure plan 29-D names where, poses, changes only, e2-closure-plans.md:21) and no failure | **No as written**: for a slot-DISPUTED entry, `sides.for` (the entry's own positive claims) would become supporting; verified-pair precedence unclear | Yes in principle ("no sides → r1"); add malformed | **No**: N-2's alternative-as-support case cannot fire (different components, evidence.py:205-225); no slot-dispute, precedence or malformed controls | R2-a..R2-f |
| R-3 (29-B) | Partly: the negative-side part rests on changes §6 row 1 and D-CH-1 (reader-contracts.md:2045, 2064), DX-13 / DI-29 row 2, frozen gold C-022/C-026; **not** on SD-CAU-4 (which is about explanation attestations). The "29-B" label conflicts with the closure plan (29-D carries `changes` transition sides, e2-closure-plans.md:21) | Negative side: yes. DISPUTED-side addition: unnecessary and can add conflicting ids outside `support ∪ conflicts` (contract §6 names only those) | Yes; add status guard | Partly: missing for/against both non-empty, UNKNOWN/NYK, DISPUTED-side ids outside support∪conflicts, malformed | R3-a..R3-d |
| R-4 (29-C) | Yes: effects_of §6 state support; SD-CAU-1 (outcome change kept apart from the claim); gold C-013 | Not quite: no restriction to `category == "world-state"`; a judgement transition into DISPUTED would have its support cited as supporting (contract: DISPUTED support is conflicting) | Yes | Partly: missing judgement-transition, absent/malformed | R4-a, R4-b |
| R-5 (29-A) | Yes in substance: explain §6 "Initiating-claim provenance (D-EX-4)" (reader-contracts.md:1948), SB B0, SD-CAU-2, DX-11, gold. "OD-4: an alternative is never support" misattributes OD-4 (OD-4 is only that `alternatives` lands with 35-C, decisions-labs-1075.md:27) | Yes if guarded: condition `claim_support` on `claim == "accepted"` (do not rely on production's SD-CAU-2 conformance); same component for `claim_support` and unaccepted `attestations` | Yes | Mostly: add non-accepted initiator with claim_support, alternatives with accepted attestations (disputed claim), cross-listed id | R5-a..R5-d |
| R-6 | **Yes, strongly**: SD-MEA-5 as entered in the contract gives the per-certificate path verbatim: `certificates[judgement=not yet effective].evidence[acceptance=accepted].attestation` (reader-contracts.md:1558); gold M-020 | Yes | Yes | Partly: add overall-disputed precedence, overall-established + NYE renewal | R6-a, R6-b |
| R-7 compare_measurements | Yes: §0.4 ("accepted denials" conflicting in a DISPUTED answer), v0.2 §5.3, D-CM-6 adjudicated, DI-26, gold M-030 | Yes with a `status == "DISPUTED"` guard | Yes | Partly | R7-a |
| R-7 measurements | **No**: contradicts the frozen [E] row "alternative: `[usable=false].attestation` (... denials) always" (reader-contracts.md:1264); `measurements` has no answer status (1235), so §0.4's DISPUTED wording does not apply. Its only effect is M-027's evidence part, i.e. CR-2, which the owner reserved for a corpus revision (decisions-labs-1077.md:9; corpus-revision-register.md CR-2) | **Hard stop if kept** (needs a contract decision) | — | — | R7-b: remove |
| R-8 (EF-4) | `changes` (SD-CAU-8), `holds` (SD-CORE-1, DI-31) and `value_at` half-specified (SD-CORE-2) yes. **"unappliable-slot": SD-CORE-2 does not cover it** (reader-contracts.md:209 covers only key_role without value_role); its basis would be D-VA-3/DX-6/DI19 report §1 and the DI-27 register line "The refusals are added to the reader's documented, established refusals" (deferred-issues.md:716); no question needs it | `changes` pattern ok; `half-specified` and `content needs its mandatory role\(s\)` are unanchored substrings, not "anchored to the documented text"; "unappliable-slot" has no pattern at all | **No**: "imported from the library's public API ... if one is missing, r2 self-test fails" makes r2 unusable on every revision before 31-B (c252a40) / 27-A/C (d1ea711) | Mostly; add near-miss messages and missing-class fallback | R8-a..R8-e |
| R-9 (EF-5) | Partly: see §4 (G-C-08 draft adds `claim_support`, which SD-CAU-4 does not mention; G-C-09 options undecided/unacceptable; G-P-06 not implemented on its reader; G-C-07 implementing revision ambiguous) | Needs complete K question definitions (expected, evidence sets, forbidden) as K-S-04/K-S-05 had | **No mechanism** to decide "implemented on the evaluated revision"; r1's schedule is static and raises on partial retirement (e2r1/check.py:75-76) | N-9 good; add ancestry-vs-presence | R9-a..R9-f |

## 3. Detailed findings by rule

### R-1 (spec lines 110-117)
- **R1-a Basis citation.** Replace "reader contract `causes_of` §6 (the lift's premises are part of what the answer rests
  on)" with: D-CO-2 (reader-contracts.md:1773, 1790: PLAN §9.3 requires the links to be cited), DI-28's correction
  "cite the links" (deferred-issues.md, DI-28; DX-9), the e2s author edition §0.12 row "A lifted answer cites the
  describes links' attestations" (benchmark/e2s/author-pack/reader-contracts-author-edition.md, §0.12), and the frozen
  gold that already requires the link attestations as supporting (C-002, C-003; SU-C-03, SU-C-06). The *supporting*
  role comes from the gold and §0.4 ("the answer rests on it"), not from a §6 row.
- **R1-b Condition.** "when the entry's own attestations are supporting under the frozen `_causal_claim` rule" includes
  `judgement == "denied"` (evidence.py:309-310). Write the condition literally: `lifted is True`,
  `judgement == "accepted"`, `applies is True`. If the authors intend link support for a denied lifted claim, that needs
  its own basis; no registered failure needs it.
- **R1-c Fallback by shape.** Before DI-28, `lifted_via` is a single object `{description, occurrence}` with no `state`
  or `support` (reader-contracts.md:1729). Fallback must be "`lifted_via` not a list of objects each carrying `state` and
  `support` → r1", and must never raise (an exception would become a harness error).
- **R1-d Listing fields.** §2.2 (lines 99-101) says `links_considered[*].attestations` "gets a role only by its
  acceptance". No rule defines any role for `links_considered`, and "a role by acceptance" could be read as "accepted →
  supporting", which is support by presence (P5). State: r2 never reads `links_considered`, `occurrence_links` or
  `description_links`; N-1 then checks that `lk-breaker-dup` is not cited from either location (it may be extracted as
  alternative only from `lifted_via[k].attestations`).
- **R1-e Components.** Record each link's `support` (supporting) and its unaccepted `attestations` (alternative) in one
  component per link (e.g. `[n].lifted_via[k]`), so that an id in both is reported `alternative-as-support` (P4).
- **R1-f Scope.** State explicitly that the nested `causes` inside `explain` (`initiated_by[n].causes[m]`, which are
  `causes_of` entries and now carry `lifted_via`) keep r1 extraction (or apply R-1 there too, with its own control). The
  self-test should show which.

### R-2 (lines 119-129)
- **R2-a Restrict to polarity disputes.** The approved basis (poses §6 "the denials of a polarity dispute", reader-
  contracts.md:1107; F-010/F-011/SU-F-02 justifications; closure plan wording) covers polarity disputes only. For a slot
  dispute (rival positions, `conflicts` non-empty), the frozen roles keep all of the entry's claims conflicting, as
  P-VA-1 as qualified does for rival values. If 29-D's `sides.for` holds an entry's own positive claims in a slot
  dispute, R-2 as written would turn mutually exclusive rivals into supporting evidence. Apply R-2 only when the entry
  is DISPUTED by polarity (e.g. `conflicts` empty and `sides.against` non-empty, or an explicit polarity reason if the
  answer has one); otherwise r1.
- **R2-b Drop `frame_info`.** 29-D is defined for `where`, `poses` and `changes` (e2-closure-plans.md:21); there is no
  documented `sides` field on `frame_info` entries, no registered failure, and its disputes are typically slot disputes
  (FI-3, two different accepted transforms). Remove it, or specify the field and add controls.
- **R2-c Precedence.** r1's branch is `i in paired or status == "DISPUTED"` (evidence.py:216-217). State that R-2
  applies only when `i not in paired` (P-WH-1's verified-pair rule wins).
- **R2-d Undisputed chain steps of a polarity-disputed candidate.** "Undisputed steps ... unchanged" is ambiguous: r1
  cites them conflicting for a DISPUTED candidate (support_of includes chain support). F-010's gold makes the chain
  transform `rf-room-rack` admissible only as supporting ("pos-rod and the chain transform are its own claims"). Say
  explicitly whether an undisputed step of a polarity-disputed candidate is supporting (from `sides.for`) and that a
  candidate DISPUTED by "chains that disagree" stays r1.
- **R2-e Alternatives across components.** N-2 expects a DISPUTED candidate whose `sides.for` holds an id also in
  `alternatives` to be reported `alternative-as-support`. Under the frozen extractor that cannot happen: top-level
  alternatives are recorded in component `alternatives` (evidence.py:225) and candidate support in `candidates[i]`, and
  the check is per component (evidence.py:396-401). Either (i) r2 also records, in the candidate's component, any id
  of `sides.for` that the answer lists anywhere as an alternative (so the frozen check fires), or (ii) N-2 is replaced.
  Without (i), an unreviewed position claim placed in `sides.for` would be cited as supporting and caught only by the
  admissible set.
- **R2-f** Add controls: slot-DISPUTED entry with sides stays all conflicting; verified pair + DISPUTED stays
  conflicting; malformed `position_sides`/`sides` (not a dict, non-list values, non-string ids) → r1 without error.

### R-3 (lines 131-141)
- **R3-a Basis.** Cite changes §6 row 1 and D-CH-1 (reader-contracts.md:2045, 2064), DX-13 (DI-29 component "a negative
  transition side has an empty `support` while its status rests on a denial") and the e2s §0.12 row "An accepted 'does
  not hold' side cites its deciding attestations". SD-CAU-4 is the basis of the explanation-attestation field only (and
  r2 does not cite those). Reconcile the part label (29-B in the spec vs 29-D in e2-closure-plans.md:21 for `changes`
  transition sides).
- **R3-b Guard the justified negative.** Add: the side's status is not UNKNOWN, NOT_YET_KNOWN or DISPUTED (an accepted
  "does not hold"). For slot tracks (values, not `holds`), say what "value is False" means or exclude them.
- **R3-c Drop the DISPUTED-side addition.** Contract §6 makes a DISPUTED side's `.support` and `.conflicts` conflicting.
  r1 already does that (evidence.py:351-353). Adding `sides.for/against` adds nothing if they are a subset, and adds
  ids the contract does not name if not ("sides add the deciding ids, never other ids" is a claim about production,
  not an enforced rule). No registered failure needs it. Keep r1 for DISPUTED sides.
- **R3-d** Controls: both `for` and `against` non-empty on a non-DISPUTED side → r1 only; UNKNOWN side with `against`
  → nothing; malformed sides → r1.

### R-4 (lines 143-149)
- **R4-a** Restrict to transitions with `category == "world-state"`. SD-CAU-1: "UNKNOWN and DISPUTED transitions are
  not accepted physical changes"; production lists every transition in the claimed direction with its category
  (dynamics.py, `_outcome_transitions` comment). A judgement transition's support must not become supporting.
- **R4-b** Record in the transition's own component (`[n].transitions[k]`), apart from the claim component, so claim
  and state evidence never support each other (effects_of §6, "never support each other"). Add a control for a
  judgement transition and for absent/malformed `transitions`.
  Note: the "claim accepted" condition is stricter than the contract (state support is supporting whatever the claim);
  it accepts nothing extra, so it is acceptable, but say it is a deliberate narrowing.

### R-5 (lines 151-158)
- **R5-a Guard.** Cite `claim_support` as supporting only when that `initiated_by` entry's `claim == "accepted"`;
  otherwise its ids are alternative. The parenthesis "(it is: unaccepted claims are never in `initiated_by`)" relies on
  production conformance; on pre-DI-35 revisions `initiated_by` did list unreviewed claims (DX-11), and the
  evaluator must not depend on the reader being right.
- **R5-b Components.** `claim_support` (supporting) and the unaccepted `attestations` entries (alternative) of one
  initiator must be recorded in the same component (`initiated_by[n]`), so P4 holds. For `alternatives[m]`, also record
  any of its ids that appear in any `claim_support` of the same answer (or add a step-level check), since separate
  components otherwise hide a cross-listing.
- **R5-c Basis.** Add explain §6 "Initiating-claim provenance (D-EX-4)" (reader-contracts.md:1948) and the SB B0
  requirement; replace "OD-4: an alternative is never support" with SD-CAU-2 ("never as explanations") and §0.4
  (alternative role). OD-4 only scheduled `alternatives` with 35-C.
- **R5-d** Controls: an `initiated_by` entry with `claim != "accepted"` and non-empty `claim_support` → not
  supporting; an `alternatives` entry for a disputed claim (accepted assertion and accepted denial) → alternative only;
  a `claim_support` id also listed unaccepted → `alternative-as-support`; malformed `claim_support` → r1.

### R-6 (lines 160-166)
- **R6-a** State the precedence: unaccepted → alternative; overall `disputed` → conflicting (P-CS-1); else the
  certificate's own `judgement == "not yet effective"` or the overall one → supporting. "All other branches unchanged"
  implies this, but write it.
- **R6-b** Add a control (and a self-test inventory of the frozen corpus) for an overall `established` answer with a
  not-yet-effective renewal certificate: the contract path (reader-contracts.md:1558) makes the renewal's accepted
  claim supporting; if any frozen question's admissible set omits it, r2 would report a new inadmissible citation. That
  is permitted by the contract, but it must be found and reported before freeze, not discovered in the run.

### R-7 (lines 168-176)
- **R7-a compare_measurements:** add `status == "DISPUTED"` to the condition (§0.4: conflicting is the other side of a
  dispute that made the answer DISPUTED); a denial with empty `denies` or disputing no listed measurement → r1.
- **R7-b measurements: remove.** The frozen [E] row (reader-contracts.md:1264) makes denials alternative "always";
  `measurements` has no status (1235); §0.4 is phrased for DISPUTED answers. Choosing §0.4 over the [E] table row is a
  contract ruling no decision has made (M-027's own justification records the conflict between the two texts). Its only
  scoring effect is on M-027's `missing-conflict-evidence`, i.e. CR-2, which decisions-labs-1077.md:9 and the corpus
  revision register reserve for a separately reviewed corpus revision. Keeping it would let the evaluator settle a
  registered corpus defect. **If the authors want to keep it, this is a hard stop: it needs a new contract decision.**
  Also update the "Not evidence-only" paragraph (lines 70-75) and N-7 accordingly.

### R-8 (lines 178-192)
- **R8-a Old revisions.** Production raise sites: `IncompleteContentError` (model.py:204-213, raised by
  `check_complete`, model.py:629-635) appears at DI-31 31-B; `SlotQuestionError` (model.py:216-228, raised at
  model.py:1475, 1477) at DI-27 27-A/C. On every retrospective revision before them, `from worldmodel import ...` fails.
  Required: if the class is absent from the evaluated revision's public API, that refusal is not registered (the
  template keeps r1's refusals), recorded in the results metadata; the self-test failure applies only to the freeze
  revision's self-test. The `changes` refusal uses plain `ValueError` and needs no such fallback.
- **R8-b Anchor the patterns** to the actual messages:
  - `changes`: message is `f"changes: t1 ({t1}) is after t2 ({t2}); the window (t1, t2] must not be inverted"`
    (dynamics.py:350); the spec's pattern is fine; add `$`.
  - `holds`: message is `"'<type>' content needs its mandatory role(s) ... (mandatory: [...]): the question is malformed
    (SD-CORE-1; nothing answered)"` (model.py:211-212). Use e.g.
    `content needs its mandatory role\(s\) .*: the question is malformed \(SD-CORE-1; nothing answered\)$`.
  - `value_at` half-specified: message `"'<type>': key_role=..., value_role=... name no declared functional slot
    (half-specified; give both key_role and value_role, or neither; nothing answered)"` (model.py:225-228). Use
    `name no declared functional slot \(half-specified; give both key_role and value_role, or neither; nothing
    answered\)$`, or match the exception's `reason == "half-specified"` attribute. A bare `half-specified` matches the
    type and role names too.
- **R8-c "unappliable-slot".** Either remove it (no question needs it; P2 says change only what an approved basis and
  a registered failure need) or give the exact pattern (`\(no-declared-slot; declared slots: .*; nothing answered\)$`)
  and the correct basis (D-VA-3, DX-6, DI19 report §1, deferred-issues.md:716), with the owner confirming that text is
  an approved design text making it *established* (common §0.8, reader-contracts.md:165).
- **R8-d** Say where refusals are recognised: in the plan runner from the template's `refusals`
  (readers.py:42-47; plan.py:93-105). r2 must supply its own templates (e.g. a replaced READERS mapping passed in),
  never patch the frozen module in place, so that r1 runs in the same environment are unaffected. Each new refusal is
  registered `established=True` with its source.
- **R8-e** Controls: add a `SlotQuestionError` with reason `no-declared-slot` when only half-specified is registered
  (stays an execution error); an `IncompleteContentError` with an altered message; a revision without the class (fallback,
  no crash). Also assert that no G probe or K check changes outcome through R-8 (default probe `accept` includes
  `refusal`, e2r1/score.py:50; I found no current probe on `changes` t1 > t2, `holds` with a missing role or a
  half-specified `value_at`, but the self-test should prove it).

### R-9 (lines 194-212)
- **R9-a Mechanism.** Define "implemented on the evaluated revision" independently of the answers: the evaluated
  production commit (given explicitly and verified) descends from the registered implementing commit
  (`git merge-base --is-ancestor`). It must not be field presence: N-9 ("the field absent on a revision where it is
  implemented fails") is impossible under a presence rule, and a regression that dropped the field would silently pass
  as a probe. Record per revision which probes were retired in the results metadata.
- **R9-b Scheduler and checker.** r1's `schedule` retires a fixed set and raises when only some retired probes are in
  the corpus (e2r1/check.py:75-76); its `unimplemented()` removes blocked.json paths statically. r2 needs a per-revision
  retired set and a per-revision unimplemented list (blocked.json: `SD-CAU-1 *attribution`, `SD-CAU-2
  initiated_by*timing` and `alternatives`, `SD-CAU-4 transitions*attestations`, `SD-CAU-9 *applies`, `SD-CORE-3
  *constraint_support`).
- **R9-c Complete K definitions.** Each K-check must be a full class-K question (plan, expected fields with
  tolerances, required/admissible/forbidden evidence, `supersedes_probe`, `resolves` starting `SD-`, as
  e2r1/check.py:55-56 requires), reviewed before freeze, as K-S-04 / K-S-05 were. The draft table gives only a value.
- **R9-d G-C-07 implementing revision.** `alternatives` landed with 35-C (OD-4, decisions-labs-1075.md:27, commit
  `6e0986e` per the LABS-1.075 review), although blocked.json files it under DI-29. Register DI-35 35-C as the
  implementing commit and do not require `alternatives[*].attestations` in the K-check (that is 29-A); otherwise the
  K-check would fail on DI-35..pre-29-A revisions for a field that is not yet there.
- **R9-e G-P-06.** See §4. As specified it cannot be retired.
- **R9-f** Self-test control: a revision where the field is present but the registry says not implemented (should not
  occur) is reported as a registry error, not silently scored.

## 4. Independent K-check derivations, then comparison with the draft

Sources: the frozen probe definitions (C.jsonl lines for G-C-05..09; P.jsonl:31; X.jsonl G-X-04), §0.11 of the
contracts (reader-contracts.md:196-237), stage-e2-semantic-decisions.md (SD-CORE-3, SD-CAU-1, -2, -4, -5, -9, -10), the
fixtures `e2-c-yard`, `e2-c-press`, `e2-p-accounts`, `e2-x-proc-1`, and frozen gold that already applies the same rules
(C-002, C-026, C-018).

| Probe | My derivation | Draft | Agree? |
|---|---|---|---|
| G-C-05 `effects_of(e-unlock, T10) [*].attribution` | ce-unlock (system, accepted) initiates classified-as(gate-3, cat-open). Judged now: denied [T1,T4), asserted [T4,T6) exact end, asserted from T9 (fixture e2-c-yard). The content begins at T4 and at T9, both not before e-unlock's start T3; SD-CAU-1 "unique and ambiguous attribution are preserved" and "an accepted claim associated with an ambiguous transition does not establish unique causation"; C-026's frozen gold gives `ambiguous` for the same claim at the latest knowledge time. Expected `[*].attribution`: `["ambiguous"]` (one entry). Forbidden: `ce-unlock` must not support the transition (claim/state kept apart) | `ambiguous` | Yes |
| G-C-06 `explain(classified-as(press-4, cat-cracked), T9) initiated_by[event=e-tremor].timing` | e-tremor's one accepted account has start window [T8, T10]; SD-CAU-2: an uncertain time keeps the event with `timing: unresolved`; SD-CAU-5 table: a start that may be after the instant gives `unresolved`. At t = T9 the start may be T10 > T9. e-crack (start T10) is certainly after T9 and excluded (C-018). Expected: `initiated_by[*].event == ["e-tremor"]`, `initiated_by[event=e-tremor].timing == "unresolved"`. Dropping e-tremor fails | `unresolved` | Yes (draft should also fix the initiator list) |
| G-C-07 `explain(classified-as(press-4, cat-jammed), T8) alternatives` | Initiates claims on that content: ce-jam (system, accepted) and ce-kick (contractor, unreviewed). SD-CAU-2: accepted claims only in `initiated_by`; unaccepted in `alternatives`, never explanations. e-kick has only the contractor's (unusable) account, so its time is unavailable and it is not excluded. Expected: `initiated_by[*].event == ["e-jam"]`, `alternatives[*].event == ["e-kick"]`, `alternatives[event=e-kick].claim == "unreviewed"`; forbidden `ce-kick`, `e-kick` (never cited supporting or conflicting). `timing` on alternatives and `alternatives[*].attestations` are not fixed by SD-CAU-2 and should not be expected | "ce-kick (e-kick) listed in alternatives, never in initiated_by" | Yes in substance; I would fix the exact multisets and the claim label, and register DI-35 35-C, not "DI-35 / 29-A" |
| G-C-08 `changes(tank-9, T3, T7) transitions[category=world-state].explanations[*].attestations` | One world-state transition at T5 (C-022), one explanation (e-fill, ce-fill accepted, unique). SD-CAU-4: "each explanation claim lists its attestations". The claim initiates(e-fill, classified-as(tank-9, cat-full)) has exactly one attestation, ce-fill (system, accepted). Expected: `transitions[category=world-state].explanations[event=e-fill].attestations[*].attestation == ["ce-fill"]` (acceptance accepted). ce-fill forbidden as evidence (changes §6: explanations not cited) | "present; every listed id is an attestation of the explaining claim; no unaccepted id in `claim_support`" | **Partly.** "Every listed id is an attestation of the claim" passes an answer that omits attestations; require the exact list. `claim_support` on `changes` explanations is not in SD-CAU-4: do not check a field no decision defines |
| G-C-09 `effects_of(e-jam, T8) [*].applies` | SD-CAU-9 extends "the LABS-1.011 fields (each occurrence's status and `applies`)" to effect claims; the [E] rule is "False if an involved occurrence is denied; null if one is disputed; True otherwise" (reader-contracts.md:1731). e-jam has no describes link (fixture: no `occurrence` on the account), so no occurrence is involved: `applies == true`, `occurrence_status == {}`. Frozen gold already applies "True otherwise" to a description that describes nothing (C-002: "a-rumour describes nothing ... so applies is True by the stated rule 'True otherwise'") | "to be derived; may be absent or an explicit no-occurrence value" | **No.** "absent" is not a conformance value (it is what the probe accepted; it would pass when the field is missing). "an explicit no-occurrence value" is not defined by SD-CAU-9 / LABS-1.011 and would need a **new semantic decision (hard stop)**. My value needs no new decision, but the owner should confirm it, because the frozen probe's `prohibited` text ("any value would be computed from nothing the contract provides") reads differently |
| G-P-06 `interval(acc-x) usable_accounts` | SD-CAU-10: every usable account's interval and attestation reported. Fixture: acc-x (ward-clerk, accepted by system, [T14h09, T14h11]) and acc-y (`account_again` of description acc-x, duty-nurse, accepted by system, start window [T14h13, T14h14], end T14h15); acc-e and acc-f are other descriptions. Value: `usable_accounts[*].attestation` == multiset {acc-x, acc-y}, each with its own start/end, compared as a multiset (no dependence on id order). **But** production implemented this in a separate reader, `temporal_accounts` (CC-13, compatibility-notes.md:21; OD-5/A1, stage-e2-labs-1075-review.md:78): `interval()` keeps its tuple shape, and the frozen `interval` template returns only `{start, end, attestation}` (readers.py:110-112). The probed path can never appear; the field is not implemented on the probed reader | "to be derived from SD-CAU-10 (acc-x's admissible accounts; order-independent)" | Value agrees. **Retirement does not**: under R-9's own rule G-P-06 stays a probe (and keeps passing as absent, truthfully). A K-check needs a new `temporal_accounts` reader template: an evaluator-scope change outside P1 that needs **owner approval** (not a semantic decision) |
| G-X-04 `facts_about(pers-ward, T11h12) [type=office-holding].constraint_support` | ap-ward (system) and ap-yeo (hr-ledger, accepted by system) both hold quality-lead in org-mill at T11h12 under the attested exclusive-office ex-ql (ex-ss is for another office). SD-CORE-3: an additive `constraint_support` per entry "from the same canonical record", i.e. DI-19's form `{constraint, key, value_role, support, evidence}`. Expected: `[type=office-holding].constraint_support[*].support == [["ex-ql"]]`. SD-CORE-3's E2 note: facts_about questions "do not require the constraint's attestation", and r2 has no `facts_about` constraint_support extraction, so the K-check must not require ex-ql as evidence | "the applied constraint's support ids" | Yes in substance; make it concrete as above and state that no evidence on ex-ql is required |

**"Never retrospectively":** the R-9 text (line 209-210) states the right rule, but needs the mechanism in R9-a. I agree
with it: a probe pass on a revision without the capability ("nothing fabricated where the capability is missing") is
the correct reading there, and r1 itself violated this (its overlay retires G-S-04/G-S-05 statically on every
revision, e2r1/check.py:65-78); r2 must not inherit that behaviour.

## 5. Missing controls (the instruction's supporting / conflicting / alternative / absent / malformed cases)

No rule has a **malformed** control. Required for every rule: the field present with the wrong type (dict for list,
list of non-strings, entry missing `state`/`acceptance`/`support`) gives r1 behaviour and never an exception.
Further missing controls, by rule:
- R-1: accepted claim with `applies` false or null → no link support; denied lifted claim → no link support (if R1-b
  adopted); pre-DI-28 object-shaped `lifted_via` → r1; `links_considered` with accepted and unaccepted attestations →
  nothing cited; an id in a link's `support` and listed unaccepted in the same link → `alternative-as-support`.
- R-2: slot-DISPUTED entry with sides → all conflicting; verified pair takes precedence; "chains that disagree"
  candidate → r1; replacement for N-2 (R2-e); polarity-disputed candidate's undisputed chain step role (R2-d).
- R-3: `for` and `against` both non-empty on a non-DISPUTED side → r1; UNKNOWN / NOT_YET_KNOWN side with `against` →
  nothing; (if R3-c not adopted) DISPUTED side with a sides id outside `support ∪ conflicts`.
- R-4: judgement transition (into DISPUTED or UNKNOWN) → not supporting; transition with no `support` → r1.
- R-5: see R5-d.
- R-6: overall disputed with a not-yet-effective certificate → conflicting; overall established with a renewal; no
  certificate `judgement` → r1.
- R-7: DISPUTED status absent; denial with empty `denies`; denial disputing no listed measurement (present); `denials`
  absent → r1.
- R-8: see R8-e.
- R-9: ancestry vs presence (R9-a, R9-f); K-checks not applied to the e2s corpus (no retired probe there).
- §2.1: the corpus-level control that no other `explain` question changes outcome under R-5 is good; extend the same
  per-rule "no other question changes" inventory to R-1 (every `causes_of` step), R-2 (every `where`/`poses` step),
  R-3 (every `changes` step), R-4 (every `effects_of` step), R-6 (every calibration step), computed from the frozen
  corpus and the controls, not from run results.

## 6. Coverage

Compared §2 (spec lines 44-68) with e2-closure-plans.md §1.2 (lines 34-52) and stage-e2-labs-1076-review.md §3.2,
§3.4 and §5:
- Every registered evidence-only failure is covered: C-002, C-003, SU-C-03, SU-C-06 (R-1); C-013 (R-4); C-017..C-020,
  SU-C-08, X-012..X-015 (R-5); C-022, C-026 (R-3); F-010, F-011, SU-F-02 (R-2); M-020 (R-6); M-030 (R-7); C-029, X-024,
  X-025 (R-8). The §3.4 threshold failures (supporting recall C and e2s F, inadmissible conflicting 4 + 1, path
  agreement 189/192) all map to these. M-027 is correctly classed as not evidence-only.
- The closure plan's EF-5 list (G-C-05, G-C-06, G-C-07, G-C-09, G-P-06) is extended by G-C-08 and G-X-04 under its
  "+ any field DI-29 implements" clause; consistent. G-P-06 is not retirable as specified (§4).
- EF-2 is not mentioned in the spec; say it is carried forward by importing r1 (closure plan line 100).
- `facts_about` `constraint_support` (29-E) gets a K-check but no extraction rule; that is acceptable (SD-CORE-3: no
  question requires it), but state it, since P-1 makes `constraint_support[].support` conflicting wherever it is read.
- **Distinction of kinds:** P1 names the three kinds, but the rules are not labelled by kind and R-3 mixes an
  extraction rule with a statement about a K-check ("read only by K-C-08"). Add a column to the §3 rules giving the
  kind (extraction / refusal / conformance) and the production prerequisite (DI-26, DI-28, DI-31, DI-27, DI-35, 29-x),
  which also fixes the per-revision expectation in §7.

## 7. Retrospective plan (§7, lines 262-273)

- **R8-a blocks it** as written (pre-31-B / pre-27 revisions cannot import the classes).
- **K-checks per revision** need R9-a; the "Expected" sentence (lines 269-270) should be a table per revision computed
  from the registry before the first run (R-1 from DI-28, R-7 from DI-26, R-8 per part, each K-check from its commit).
  On the pre-correction baseline and DI-33 no K-check applies.
- **Results influencing the evaluator:** §5 check 1 (line 234-235) re-runs the locator on the DI-29 revision's
  recorded answers and requires the id to be found "nowhere it would be wrongly cited", and §2.2 already reports those
  answers (with scores). Field paths must come from the production documentation (code comments, CC notes) and the
  decisions; observed answers may only *confirm* a documented field exists with the documented shape. Add: if the
  locator disagrees, the spec is amended and re-reviewed in isolation; no extraction path may be chosen because an id
  was found there. After freeze, any rule change is a new revision (r3) with its own review, never an edit of r2.
- **New failures:** "Blocking" lists unattributed differences, new forbidden ids and new `alternative-as-support`.
  Add: a question that r1 scored evidence-clean and r2 scores with a new failure (e.g. inadmissible evidence from R-6)
  is reported individually with the rule and the contract row; it is not a reason to change r2 after the run.
- Remove the post-boundary scores from §2.2 (line 88) in the copy given to the code reviewer.

## 8. Points needing an owner decision

| Point | Kind | Remedy that avoids it |
|---|---|---|
| R-7 `measurements` part | **new contract/semantic decision (hard stop)**: ME [E] table vs §0.4; would settle CR-2 | remove the `measurements` part |
| G-C-09 "absent or explicit no-occurrence value" | **new semantic decision (hard stop)** for a no-occurrence value; "absent" is not conformance | K-check `applies: true`, `occurrence_status: {}` from the [E] "True otherwise" rule; owner confirms because the frozen probe text differs |
| G-P-06 retirement | evaluator scope (new `temporal_accounts` template) | keep G-P-06 as a probe |
| R-8 "unappliable-slot" | whether DI19 report §1 / DI-27 register is an approved design text establishing the refusal | remove (no question needs it) |
| R-2 slot disputes / frame_info | would need a decision overriding P-VA-1 as qualified for poses / frame_info rivals | restrict R-2 to polarity disputes; drop frame_info |

No rule needs a change to frozen gold.

## 9. Disagreements with the specification, with evidence

| # | Spec says | Evidence | Disagreement |
|---|---|---|---|
| D-1 | R-1 basis "causes_of §6 (the lift's premises are part of what the answer rests on)" (line 116) | reader-contracts.md:1773 "not reported ... [D] D-CO-2" | misquote; cite D-CO-2, DI-28, PLAN §9.3, gold |
| D-2 | R-1 condition "supporting under the frozen `_causal_claim` rule" (113-114) | evidence.py:309-310 supports `denied` too | write accepted and applies true |
| D-3 | R-1 fallback "no `lifted_via` → r1" (117); P6 (30-32) | reader-contracts.md:1729 (object shape pre-DI-28) | fallback must be by shape |
| D-4 | §2.2 (99-101): `links_considered` gets a role "by its acceptance" | P5 (26-29); no rule defines it | never read listing fields |
| D-5 | R-2 applies to every DISPUTED entry and to `frame_info` (121-128) | reader-contracts.md:1107, 1159; e2-closure-plans.md:21, 99; P-VA-1 qualified (reader-contracts.md:188) | polarity disputes only; drop frame_info |
| D-6 | N-2 alternative-as-support case (223) | evidence.py:205-225, 396-401 (different components) | control cannot pass as written |
| D-7 | R-3 basis SD-CAU-4 and "29-B" (140, 59) | reader-contracts.md:2045, 2064; e2-closure-plans.md:21 | cite D-CH-1, DX-13; fix the part |
| D-8 | R-3 adds sides to DISPUTED sides (136-137) | reader-contracts.md (changes §6 conflicting row: `.support` and `.conflicts`) | unnecessary; can add unnamed ids |
| D-9 | R-4 all `transitions[*].support` (145) | SD-CAU-1 (semantic-decisions.md, SD-CAU-1 bullets) | restrict to world-state |
| D-10 | R-5 "OD-4: an alternative is never support" (156) | decisions-labs-1075.md:27 | OD-4 is scheduling; cite SD-CAU-2, §0.4 |
| D-11 | R-7 measurements part (173-174), and lines 72-75 | reader-contracts.md:1235, 1264; decisions-labs-1077.md:9; corpus-revision-register.md CR-2 | remove (hard stop otherwise) |
| D-12 | §2.2 line 88 gives DI-29 tip scores; §6 line 248 says no post-boundary scores | — | isolation breach; remove |
| D-13 | R-8 basis SD-CORE-2 for unappliable-slot; pattern undefined (186) | reader-contracts.md:209; model.py:1477, 225-228; deferred-issues.md:716 | remove or give exact pattern and correct basis |
| D-14 | R-8 patterns "anchored to the documented text" (181) | model.py:211-212, 225-228 | `half-specified` and the IncompleteContentError pattern are unanchored substrings |
| D-15 | R-8 missing class → self-test fails (191-192) and §7 runs every revision from the baseline (264-265) | model.py:204, 216 exist only from 31-B / 27-A/C | per-revision fallback needed |
| D-16 | R-9 "implemented on the evaluated revision" (195, 209) with no mechanism | e2r1/check.py:65-78 (static, raises on partial) | ancestry-based registry |
| D-17 | G-C-07 "DI-35 / 29-A" | decisions-labs-1075.md:27 (OD-4, 35-C) | register 35-C; do not require attestations |
| D-18 | G-C-08 draft includes `claim_support` | SD-CAU-4 (semantic-decisions.md) mentions only `attestations` | exact attestation list; no claim_support |
| D-19 | G-C-09 options (205) | reader-contracts.md:1731; C-002 gold | `applies: true` |
| D-20 | G-P-06 retirable (206) | readers.py:110-112; compatibility-notes.md:21; blocked.json SD-CAU-10 `interval` entry | not implemented on `interval`; stays a probe unless a new template is approved |
| D-21 | §5 check 1 (234-235) and §2.2 derive/confirm paths from observed answers | e2-closure-plans.md:120 ("authored from the decisions, not from observed answers") | confirmation only; amend and re-review on disagreement |
| D-22 | P4 (23-25) promises the frozen check catches alternative/support overlaps | evidence.py:396-401 is per component; the spec fixes no components | specify components per rule (R1-e, R2-e, R4-b, R5-b) |

## 10. Required changes (consolidated)

1. Remove R-7's `measurements` part (or stop for a contract decision); add `status == "DISPUTED"` to the
   compare_measurements part.
2. K-check G-C-09: `applies: true`, `occurrence_status: {}`; owner to confirm; never "absent", never a new value.
3. G-P-06: keep as a probe, or obtain owner approval for a `temporal_accounts` template and K-check
   (`usable_accounts[*].attestation` = {acc-x, acc-y}, multiset).
4. R-2: polarity disputes only; verified pair precedence; define undisputed chain steps of a polarity-disputed
   candidate; drop `frame_info`; fix N-2 (and record cross-component alternatives in the candidate's component).
5. R-3: correct basis; add status guard; keep r1 for DISPUTED sides.
6. R-4: world-state transitions only; own component.
7. R-5: guard on `claim == "accepted"`; same component for claim_support and unaccepted attestations; correct basis.
8. R-1: literal condition (accepted, applies true); shape-based fallback; never read `links_considered`; per-link
   component; state the scope for causes nested in `explain`; correct basis.
9. R-6: write the precedence; add the established + renewal control and corpus inventory.
10. R-8: per-revision fallback when a class is absent; anchored patterns; remove or properly ground
    "unappliable-slot"; refusal templates supplied without patching frozen modules.
11. R-9: ancestry-based implementation registry, per-revision schedule and unimplemented list; complete K question
    definitions; G-C-07 registered at 35-C with exact multisets; G-C-08 exact `["ce-fill"]`, no `claim_support`;
    G-X-04 concrete `[["ex-ql"]]` with no evidence requirement.
12. Specify the component of every new role for every rule (P4).
13. Add malformed controls for every rule and the other missing controls in §5.
14. Label each rule by kind and production prerequisite; replace §7's "Expected" sentence with a per-revision table
    derived from the registry; restrict §5 check 1 to confirmation; remove post-boundary scores from §2.2.
