# DI-35 and DI-36: a bounded combined implementation plan (LABS-1.074 items 75–82)

**Status: plan only.** Nothing here is implemented (item 82). It is written against the DI-28 revision
(`feature/di28-causal-applicability`) and assumes DI-28 is merged first. The registered defects are in
[deferred-issues.md](../../core-0.4/deferred-issues.md) (DI-35, DI-36 and the block added at LABS-1.074). The governing
decisions are SD-CAU-1, -2, -5, -6, -7, -8 and -10 in
[stage-e2-semantic-decisions.md](../stage-e2-semantic-decisions.md). The DI-33 representation is in
[temporal-matrix.md](../di33-instant/temporal-matrix.md).

## 1. Shape: six parts, each independently attributable (item 76)

Three kinds of change must stay separate:
- causal timing (when an initiating event counts);
- occurrence applicability (which occurrences a description is about);
- temporal ordering (which of two happenings certainly comes first).

Occurrence applicability is DI-28 and is done. The plan therefore splits DI-35 and DI-36 into six parts. Each part
gets its own commit, its own tests that fail at the previous part, and its own attribution rule set (as
`probes/di28_attribute.py` does for DI-28). Every changed reference answer can then be traced to exactly one part.
A change that no rule of the part being attributed explains is UNEXPECTED, and stops the work.

| Part | Issue | What it changes | Readers | Depends on |
|---|---|---|---|---|
| **35-A** claim time | DI-35 (SD-CAU-7, SD-CAU-8) | timeless claim judgement; `changes(t1 > t2)` refused | `causes_of`, `effects_of`, `changes`, `explain` (claim judgement only) | DI-28 |
| **35-B** change semantics | DI-35 (SD-CAU-1, SD-CAU-6) | `effects_of.accepted_change` from `changes()` world-state transitions; attribution reported | `effects_of` | 35-A |
| **35-C** explain inclusion | DI-35 (SD-CAU-2) | accepted claims only; B-time inclusion on the representative account; `timing` | `explain` | 35-A, 35-B (shared timing helper) |
| **36-A** strict precedence | DI-36 (SD-CAU-5) | instants and windows never discard a shared possible instant; open ends | `before` (and `process_steps` ordering, unchanged in form) | — |
| **36-B** every account | DI-36 (SD-CAU-10) | certainty across every admissible account; every account reported | `before`, B-time (35-C's helper), `effects_of` instants, `interval`, `process_steps` | 36-A, 35-C |
| **36-C** empty intervals | DI-36 (D-33-D) | an explicitly empty interval establishes no occurrence ordering | `before`, B-time | 36-A; **owner decisions OD-2 and OD-3** |

The order puts the claim-time change first, because it is the most widely visible change: every causal reader
judges claims. Each later part then compares against a stable base. 36-B comes after 35-C so that B-time is defined
once (in 35-C, on one account) and generalised once (in 36-B, across accounts). The attribution can tell the two
apart because the 36-B rules apply only to descriptions with more than one admissible account.

Attribution keys per part (sketch):
- 35-A: a claim's `claim_status` or `judgement` changes only where the claim attestation carries a valid interval
  that excludes t. Nothing else may change.
- 35-B: only `state.accepted_change` and the new `attribution` field may change.
- 35-C: `initiated_by` loses unaccepted claims, gains initiators excluded only by the old "ended by t" rule, and
  every item gains `timing`.
- 36-A: `before` changes only on pairs where one side is an instant or an open interval, as the
  SD-CAU-5 table says.
- 36-B: `before` and timing change only on multi-account descriptions; `accounts` fields are added.
- 36-C: `before` and timing change only where one side is `temporal_kind == "empty-interval"`, and the new answer is
  None or `unresolved`.

## 2. Explicit treatment (item 77)

### 2.1 Accepted causal claims and effective occurrence times (35-A, 35-C)
- **Now.** Claims (`causes`, `initiates`, `terminates`) are judged by `_contents(..., t)`, so a claim attestation's
  valid interval decides whether the claim counts at t (D-CH-5, D-EF-6).
- **Target (SD-CAU-7).** A claim is judged independently of valid-time selection: t never changes a claim's
  judgement. Knowledge time, acceptance, perspective, world and supersession still apply.
- **Where time does enter, it is the occurrence's.** The *effective* time of a causal story is the time of the
  happenings (the initiating description's accepted account, the transition's window), never the claim's.
- **Mechanism.** A claim-judgement path that judges at a fixed sentinel ("timeless") and applies everything
  else unchanged. It must be one function, shared by all four readers.
- **Not changed: describes links.** They are not timeless claims under SD-CAU-7 (which names causes, initiates and
  terminates). DI-28 judges them at the reader's t; whether that becomes the account start or timeless is the open
  item **D-OS-3** (OD-1 below). 35-A must not change link time unless OD-1 is decided.
- **Tests.**
  - A claim attested over [T1, T2) is still accepted when asked at T5.
  - A claim superseded at knowledge time K is gone for `as_of` ≥ K.
  - `changes(t1 > t2)` raises a refusal; `changes(t1 = t2)` answers no transitions (SD-CAU-8).

### 2.2 Untimed initiating accounts (35-C)
- **Now.** `explain` skips an initiator whose interval is unavailable (`occupied_end(...)` is None or `span` is None),
  and filters on "ended by t" (DX-12, D-EX-2). An account with an unknown or until-superseded end is dropped too,
  because `occupied_end` is None for it.
- **Target (SD-CAU-2).** B-time inclusion:
  - an initiator is excluded only if its accepted occurrence **certainly starts after t**;
  - an unavailable or uncertain time keeps it, marked `timing: unresolved`;
  - otherwise it gets `timing: consistent`.
  - The end of the initiating event plays no part (a long event that began before t can still have initiated a
    state that holds at t).
- **Added field.** `timing` is a G field. It is additive, so the frozen reader docs are unaffected: like SD-CAU-9's
  fields, it is documented in `docs/readers/causal.md`, not the docstring.

### 2.3 Unreviewed initiating accounts and claims (35-C)
There are two different "unreviewed" cases, kept apart:
- **An unreviewed initiating *claim*** (DX-11, D-EX-1).
  - Now: listed in `initiated_by`.
  - Target: removed from `initiated_by`; it is not an explanation.
  - SD-CAU-2 puts such claims in a separate `alternatives` list, but that list is assigned to **DI-29**.
  - Removing them without the list loses visible information. **OD-4** asks whether DI-29's `alternatives` lands
    with 35-C (recommended), or whether a temporary loss is accepted until DI-29.
- **An accepted claim whose initiating description has only an unreviewed *account*** (its occurrence attestation
  is pending).
  - `interval()` already refuses unaccepted times ("an unaccepted account's times are never used for a judgement").
  - So there is no usable time: the initiator is **kept with `timing: unresolved`**, never excluded and never
    "consistent".
  - Its times are not read from the unreviewed account.

### 2.4 UNKNOWN-to-established transitions (35-B)
- **Now.** `effects_of` samples `holds` just before the start and at the end. A move from UNKNOWN to held therefore
  counts as an accepted change (DX-14), and a delayed effect is missed (D-EF-2).
- **Target (SD-CAU-1, SD-CAU-6).**
  - `accepted_change` is true only when a **world-state transition** of the outcome, in the claimed direction, falls
    at or after the event's start (B-time), as reported by `changes()`.
  - UNKNOWN → held is a judgement transition, not an accepted world-state change. The only merged case is SD-CAU-6's:
    accepted A, then UNKNOWN, then accepted B ≠ A.
  - DISPUTED transitions are not accepted changes.
- **Attribution.** Each change reports `attribution` (`unique` or `ambiguous`) from `changes()`.
  - An accepted claim on an ambiguous transition does not establish unique causation.
  - The established outcome change, the accepted effect claim and the established causal attribution stay three
    separate fields; none implies another.
- **Window.** The transition's window is reported as `changes` reports it. No precision is invented.

### 2.5 Multiple admissible temporal accounts (36-B)
- **Now.** `interval()` takes the lowest-id usable account (D-IV-1, D-EF-3, D-PS-3). `before`, B-time and
  `effects_of` read certainty from that representative alone.
- **Target (SD-CAU-10).**
  - **Admissible** means usable for the perspective at `as_of` (accepted, visible, not superseded).
  - Certainty holds only if it holds for **every** admissible account and every relevant combination. For
    `before(a, b)`:
    - True iff every pair (aᵢ, bⱼ) is certainly ordered a-first;
    - False iff every pair is certainly ordered b-first;
    - otherwise None.
  - No admissible account gives None (`timing: unresolved`), never "certain".
  - Every admissible account is reported with its interval and attestation (`accounts`, G, additive).
- **Not changed.** `interval()`'s return shape is frozen (it is in the E2 reader docs). The representative stays
  as it is, and the full list goes in a new field or a new reader. **OD-5** chooses which.

### 2.6 Certain and uncertain instants (36-A)
- **Representation.** As DI-33 stores them (`end_basis == "instant"`; a certain instant has an exact start window, an
  uncertain one a window).
- **Ordering.** An instant occupies one instant, somewhere in its closed window [e₁, l₁]. An uncertain instant is
  never treated as occupying its whole window, and never as a point fixed at e₁ or l₁.

### 2.7 Strict precedence and shared possible instants (36-A)
`before` is strict precedence: x certainly ends before y begins. One rule covers the SD-CAU-5 boundary table:

| x | y | x certainly precedes y iff |
|---|---|---|
| durative [s, e) (e a window) | durative or instant | `e.latest ≤ y.start.earliest` (half-open: x excludes its end) |
| instant in [e₁, l₁] | durative starting in window S | `l₁ < S.earliest` (the instant may coincide with y's first instant) |
| instant in [e₁, l₁] | instant in [e₂, l₂] | `l₁ < e₂` (a shared possible instant is never discarded) |

This reproduces every binding row of SD-CAU-5:
- [10, 12) before [12, 14) is True;
- the instants at 12 and 12 give None both ways;
- [10, 12] against [12, 14] (instants) gives None;
- the instant at 12 against a durative starting at 12 gives None;
- a durative ending at 12 against the instant at 12 gives True.

Today `certainly_before` uses `≤` for an instant on the left. That gives True for 12 against [12, …) and for two
instants at 12; both are wrong under SD-CAU-5. B-time is a different relation (non-later-than: simultaneity allowed)
and must not reuse this rule.

### 2.8 Explicitly empty intervals (36-C)
- **D-33-D.** [s, s) (`temporal_kind == "empty-interval"`) holds at no instant, so it occupies none: it
  **establishes no occurrence ordering**. `before` answers None when either side is empty, and B-time answers
  `unresolved`.
- **Endpoint comparison.** Comparing its endpoints stays possible only where a reader contract asks about
  boundaries (§4).
- **Owner decisions.** The effect on existing records is §3 and OD-2 and OD-3.

### 2.9 Unknown and until-superseded ends (36-A)
- **Now** (inspection, to be reproduced as the first 36-A test). `certainly_before` uses
  `a.end.latest if a.end is not None else a.start.latest`. An interval with an **unknown** or **until-superseded**
  end (no stored end) is therefore ordered as if it ended at its start. "Ongoing since T1, end unknown" then
  certainly precedes anything that starts after T1.
- **Reachability.** `account` never writes such an event interval: it writes an instant or a stated end. The case
  can still be reached through `attest(world, event=..., until_superseded=True)` or without an end, and through
  records written that way.
- **Target.**
  - An unknown end has no latest bound, so x can never certainly precede y on the x side: the answer is None,
    unless the reverse is certain because y certainly ends before x starts.
  - An until-superseded end is open until a supersession gives it a stated end, at which point the stated end is
    used. The judgement layer already applies supersession, so `before` reads the judged end, not the raw open one.
- **Related, not changed here.** An explicitly empty describes link is judged UNKNOWN with reason end_unknown after
  s, not "ended" (observed in DI-28's tests). It is a judgement-layer question, recorded for DI-36's review and not
  part of ordering.

## 3. D-33-D: impact on existing records and the frozen fixtures (item 79)

### 3.1 Retained databases
- **Which records.** Every equal-ended event record in a retained database that DI-33 did not migrate:
  - the 40 ambiguous and 4 owner-decided records of the LABS-1.073 inventory, unchanged by decision;
  - the further unmigrated records listed in
    [equal-ended-all-retained.out.json](../di33-compatibility-prerequisites/equal-ended-all-retained.out.json).
- **Movements.** Whether movement events written by `move` (§6) appear in those inventories, or in the retained
  databases in other numbers, must be counted again at the start of 36-C. This plan did not query the databases,
  because the DI-28 regression was using TypeDB.
- **Effect of D-33-D.** Each of them would lose every ordering it now gives: `before` → None, and B-time →
  `unresolved`.
- **No intent is invented to prevent that** (item 80). A record written as [s, s) whose provenance does not show it
  was meant as an instant is not treated as an instant to keep its old answer.
- **The honest options:**
  - **(a) recommended:** apply D-33-D uniformly, and report every lost ordering in the regression as a 36-C
    attribution;
  - **(b):** before 36-C, the owner adjudicates individual records with verified provenance, and those are migrated
    to instants by the existing audited migration (M1: verified provenance only).

  (a) and (b) combine. What is not offered is an exemption by record age, database or writer, which would be
  inferred intent.
- **Measuring the effect.** The 36-C regression measures it on the 106,752 answers before any decision is final.
  Retained databases are read-only, so the measurement is on snapshots and disposable copies.

### 3.2 Frozen E2 fixture loading (static inspection at this revision)
- **No frozen step writes an equal-ended interval.** No frozen E2 or supplemental fixture step has `end == start`
  (0 of all steps).
- **The loader's [s, s) path is not used.** `_op_account_again` passes the start as the end when a step gives no
  end, but all 3 `account_again` steps (`e2-p-accounts`; `e2-sup-cip-line` twice) give an explicit later end.
- **Other writers give no empty intervals:**
  - no frozen fixture uses `record_event` or `move`;
  - the 25 `measure` steps and the 9 `account` steps without an end are written as instants (DI-33).
- **Expected result: D-33-D changes no frozen E2 or supplemental fixture load.** This is a static reading of the
  frozen inputs. 36-C must confirm it with the frozen runs, which is item 7 of §5.
- **The latent loader path.** It is frozen evaluator code and is not changed. If a future fixture used it, it would
  write an empty interval, and D-33-D would apply to it like any other.

## 4. Mathematical endpoint comparison versus established ordering (item 81)
These are two relations, and they must never feed each other.
- **Occurrence ordering** (`before`, B-time, `process_steps` ordering):
  - about the instants a happening occupies;
  - follows §2.7–§2.9 and D-33-D;
  - certain only across every admissible account (§2.5);
  - an empty interval, an unknown end or an uncertain instant never yields a certainty it does not support.
- **Endpoint comparison:**
  - a comparison of stored bounds (numbers and windows) as data;
  - available only where a reader's contract explicitly asks about boundaries, for example "is the recorded start
    of a earlier than the recorded start of b";
  - reported as a comparison of records, never as "a happened before b".
- **Code.** `semantics.py` gets two separately named functions:
  - `occurrence_precedes` (the ordering, which replaces `certainly_before` for `before`);
  - `endpoint_compare` (the bounds).

  A test asserts that no ordering reader calls `endpoint_compare`. The existing `certainly_before` is kept with its
  current behaviour for any non-ordering caller until each one is inventoried. The inventory is the first step of
  36-A, as DI-28's was.

## 5. Validation and regression per part
For each part:
1. Inventory the readers it touches, before the change.
2. Tests:
   - each defect test fails at the previous part, on both query paths;
   - the governing SD's binding examples are tests (SD-CAU-5's table row by row).
3. Run the suite in the four configurations.
4. Attribute the 106,752 reference answers and the 398 views. Zero UNEXPECTED is required.
5. Run a focused sweep: DI-28's causal sweep, extended with instants, windows, empty intervals, open ends and
   multi-account descriptions for 36-A to 36-C.
6. E1, both forms.
7. The frozen E2-r1 and supplemental runs, with freezes verified before and after:
   - per target question;
   - correctness and evidence correctness separately;
   - forbidden-evidence citations reconciled;
   - zero new fabricated derivations.

Spatial sweeps are skipped unless a part's inventory shows a spatial reader calling a changed function.

**Expected E2 movement (to be measured, not assumed):**
- 35-A to 35-C: the C-family questions on `effects_of`, `explain` and `changes` (8, 12 and 10 questions in E2;
  1, 2 and 1 in the supplemental corpus).
- 36-A to 36-C: the `before` questions (13 and 3), the `process_steps` ordering questions (22 in E2) and the
  `interval` questions (6).

Benchmark movement is secondary. Every part is judged first on whether it removes an unsupported certainty without
removing supported ones.

## 6. The `record_event` no-end default (item 78)
- **Now.** `record_event(..., end=None)` without `instant=True` stores [s, s): an explicitly empty interval, holding
  at no instant. `ends` and `effects` take the event's end (= start). This was temporarily accepted at LABS-1.074 and
  registered under DI-36.
- **Callers.**
  - Direct callers: `evaluation/loader.py` (the `record_event` fixture op, which no frozen E2 or supplemental
    fixture uses), the `pre_e_a` probes and five test files.
  - **An internal caller: `WorldModel.move`** (model.py), which calls `record_event` without an end. **Every movement
    event is therefore written as [s, s).**
  - `move` is used by E1 (`evaluation/run.py`), the E1 fixture loader, the scale and selective probes that build the
    reference databases, and seven test files. No frozen E2 or supplemental fixture uses it.
- **Consequence.** The default decision and D-33-D (§3) are coupled through `move`:
  - under option A with D-33-D, every movement event would hold at no instant and order nothing;
  - under option B, new movements become instants and keep their ordering under the instant rules.

  Either way, E1 and fresh builds of the reference databases are affected, and the 36-C regression must measure both.

| Option | New writes without an end | Effect | Assessment |
|---|---|---|---|
| **A** keep [s, s) | empty interval | under D-33-D such events hold at no time and order nothing; `test_event_order_uses_windows_and_does_not_guess` changes | consistent but surprising: a writer default that produces a record which says nothing |
| **B** instant (recommended) | an instant at `start`, as `account` and `measure` already do (DI-33) | ordering and `holds` follow the instant rules; `ends` / `effects` at the start (unchanged); `move` follows | aligns all event writers. A contract change for **new writes only**; existing records are not reinterpreted (no inferred intent) |
| **C** unknown end | open, end unknown | the event never ends for ordering; `ends` / `effects` have no time | wrong for the callers, which all mean a momentary event |
| **D** refuse | refuse unless `end` or `instant=True` is given | callers must say what they mean | strictest; `move` and every direct caller must each be decided |

**Recommendation: B**, in 36-C or immediately before it, with:
- the docstring and the reader-doc boundary updated (`record_event` is not in the frozen reader docs);
- a regression showing that only fresh builds change. Retained databases are never rewritten.

D is the alternative if the owner prefers every caller to state its meaning. This is **OD-3**.

## 7. Outstanding owner decisions
| Id | Decision | Needed before |
|---|---|---|
| OD-1 (D-OS-3) | the valid time of a describes link: the reader's t (DI-28 as implemented), the account start (DI-28 plan), or timeless | 35-A |
| OD-2 | D-33-D on unmigrated equal-ended records: uniform application (recommended), with or without prior record-by-record adjudication and migration | 36-C |
| OD-3 | the `record_event` no-end default: A, B (recommended), C or D | 36-C |
| OD-4 | whether DI-29's `alternatives` lands with 35-C (recommended) or unaccepted initiators are temporarily invisible | 35-C |
| OD-5 | how every account is reported without changing frozen `interval()`: an added field or a new reader | 36-B |

## 8. Not in this increment
No DI-35 or DI-36 code, tests or behaviour changes are made at LABS-1.074 (item 82). DI-28's
`occurrence_status` / `applies` fields and its link judgement are inputs to this plan, not part of it.
