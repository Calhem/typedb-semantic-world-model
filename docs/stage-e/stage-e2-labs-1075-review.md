# LABS-1.075 review: Production Correction 6, DI-35 and DI-36

**Status: for review. DI-35 and DI-36 are not merged. The remaining correction programme is planned, not implemented.**
- **Branch:** `feature/di35-di36-causal-temporal-reasoning`, from main `4c4143f` (the DI-28 merge).
- **Revision tested:** `dbd126e`, the last production commit. Every later commit changes only `docs/`.
- **Retained databases:** only read. Every database written was disposable (`wm-test-*`, `wm-eval-*`, `wm-copy-*`,
  `wm-probe-di36-fresh`) and was dropped afterwards.
- **Records:** [di35-di36/](di35-di36/): decisions, temporal inventory, regression records per part and per boundary,
  the remaining-programme plan.

**What it does:**
- **DI-28 merged** (`4c4143f`) and the LABS-1.075 and LABS-1.075-A decisions recorded (§1, §2).
- **DI-35, causal reasoning** (§3):
  - **35-A:** a causal claim is judged timelessly, not at the reader's t (SD-CAU-7); `changes` refuses an inverted
    window and returns nothing for an empty one (SD-CAU-8).
  - **35-B:** `effects_of.accepted_change` comes from world-state transitions, with `transitions` and `attribution`
    added (SD-CAU-1, SD-CAU-6).
  - **35-C:** `explain` lists accepted initiators under B-time with a `timing`, and reports unaccepted ones apart as
    `alternatives` (SD-CAU-2, OD-4).
- **DI-36, temporal reasoning** (§3):
  - **36-A:** occurrences are ordered by temporal kind (SD-CAU-5); an open account precedes nothing.
  - **36-B:** temporal certainty holds only under every admissible account (SD-CAU-10), through one mechanism; every
    account is reported (`usable_accounts`, the new reader `temporal_accounts`).
  - **36-C:** an explicitly empty interval orders nothing and gives no time (D-33-D, OD-2); a write without an end is an
    instant (OD-3, option B).

**Results in brief:**
- **Suite:** 1,541 passed in each of the four configurations (DI-28: 1,344; end of DI-35: 1,439). 0 failed.
- **Defect tests:** every part's defect tests fail at the previous revision and pass at the part (§4).
- **Reference answers (106,752 on each of four databases):**
  - DI-35 boundary: 90 changed, every one attributed;
  - DI-36 boundary: 103 changed, every one the additive `usable_accounts`, each list checked against storage;
  - 0 unexplained; the 398 occurrence views identical at both boundaries.
- **E1:** 267/272 and 272/272, identical per question to DI-28 at every part.
- **E2 (frozen e2-r1): 185/192**, up from 178 (DI-28), 175 (DI-33) and 156 (pre-correction). 7 gained, 0 lost.
- **Supplemental corpus: 24/29**, up from 19. 5 gained, 0 lost.
- **All ten named targets are correct.** C-013 and SU-C-08 are still `missing-evidence` (DI-29).
- **Forbidden evidence:** 1 in E2 (X-024, `ap-hale`, DI-31), 0 in the supplemental corpus. 0 new forbidden citations,
  0 fabricated derivations.
- **Historical empty intervals:** 3,390 `before` orderings lost across 12 retained databases, all through D-33-D, as
  OD-2 accepted (§6).
- **Not done:** no merge; DI-39 and INFRA-1 are registered, not implemented; the remaining programme is a plan.

**For the owner (§11):**
1. Approval to merge DI-35/DI-36.
2. C-029 and path agreement: the approved `changes` refusal is scored as an execution error by the frozen evaluator
   (EF-4), so path agreement is 191/192 with one consistent failure.
3. The proposed evaluator revision e2-r2 (EF-1 to EF-5).
4. The order of the remaining programme, starting with DI-31.

## 1. DI-28 integration (items 1–6)

Recorded in [di35-di36/decisions-labs-1075.md](di35-di36/decisions-labs-1075.md):
- `feature/di28-causal-applicability` verified at `1665a39`, tested revision `3826195`. The commits after `3826195`
  change only `docs/`.
- main was at `a74f71f`.
- All five freezes were verified at their own revisions, rc 0.
- **Merge `4c4143f`** (`--no-ff`, DI-28 history kept), pushed and confirmed with `git ls-remote`. Its tree is identical
  to `1665a39`.
- **Executable baseline `4c4143f`.** Its production code equals `3826195`'s, so DI-28's results at `3826195` are the
  baseline for every comparison here.
- `feature/di35-di36-causal-temporal-reasoning` was created from it.

## 2. Recorded architectural decisions (items 7–23, A1–A11)

All recorded, as given, in [decisions-labs-1075.md](di35-di36/decisions-labs-1075.md). How each was applied:

| Decision | Applied |
|---|---|
| D-OS-3: describes links judged at the reader's valid time | unchanged from DI-28; 35-A changes claim judgement only, so link applicability stays distinct |
| `links_considered` omitted | not added; revisited in the DI-29 plan (29-G) |
| EF-3 confirmed | the frozen evaluator is unchanged; C-002, C-003, SU-C-03, SU-C-06 stay evidence-only failures |
| DI-39 registered (A6: a potential semantic correctness defect) | in the register with its reader inventory; not corrected |
| `lifted_via` contract change | CC-1 in [compatibility-notes.md](../readers/compatibility-notes.md) |
| OD-2: D-33-D uniform, no migration | 36-C readers (`d9f6804`); historical losses counted (§6) |
| OD-3 option B, applied to `move` | 36-C writers (`dbd126e`); explicit equal endpoints stay empty intervals |
| OD-4: `alternatives` with 35-C | `6e0986e`, a commit of its own |
| OD-5, A1, A2: every account reported | `interval()` returns a tuple, so it cannot take a field: a separate reader `temporal_accounts`, and `usable_accounts` on the dictionary-shaped `effects_of` and `process_steps` |
| A3: one canonical mechanism | `_admissible_accounts` (dynamics.py) feeds every temporal reader (inventory §4) |
| A4: `interval()` kept | its frozen docstring is unchanged; [docs/readers/temporal.md](../readers/temporal.md) says its representative establishes no certainty |
| A5: internal `certainly_before` retired | raises `NotImplementedError`; the public `WorldModel.certainly_before` is kept and corrected (CC-9, CC-10) |
| A7: identifiers never change judgements | `test_account_identifiers_do_not_change_judgements` and the id-order defect tests (36-B) |
| A8: invalid logs kept | five invalid runs kept with their reasons (§4.3); none used as evidence |
| A9: INFRA-1 | registered with a bounded plan; not implemented |

## 3. Per-part implementation

| Part | Commit(s) | Change | Contract note |
|---|---|---|---|
| 35-A | `e435d5b` | causal claims judged with the valid-time filter bypassed for the claim only; knowledge time, perspective, world and supersession still apply. `changes(t1 > t2)` raises; `t1 = t2` returns no transitions | CC-3, CC-4 |
| 35-B | `e44e06a`, `d932e16` | `accepted_change` from `changes` world-state transitions (an UNKNOWN-to-held judgement change alone is not a change; a delayed effect is); `transitions` and entry `attribution` added | CC-5, CC-8 |
| 35-C | `3aa75d5`, `6e0986e` | `initiated_by` holds accepted claims under B-time with `timing` (consistent or unresolved; an unavailable time is unresolved, not excluded); unaccepted claims move to `alternatives`, with their own status | CC-6, CC-7 |
| 36-A | `8c80b11` (`e9881a5` fixes a test fixture) | `occurrence_precedes`: durative intervals that meet are ordered; instants only when certainly earlier; an open end never takes its start; nothing precedes a description with no start. `endpoint_before` and `b_time` kept apart | CC-9, CC-10 |
| 36-B | `2681a8f` | `before` and every B-time `timing` judged across all admissible accounts: certain only under every account, `None` / `unresolved` otherwise, and when there is none. `temporal_accounts` added; `usable_accounts` on `effects_of` and `process_steps` | CC-11 to CC-13 |
| 36-C | `d9f6804` (readers), `dbd126e` (writers) | an empty interval [s, s) orders nothing and gives B-time no start (`occurrence_start`); `record_event` without an end, and so `move`, writes an instant | CC-14, CC-15 |

**Inventories (items 57, 65, 66, 87, 88).** [temporal-inventory.md](di35-di36/temporal-inventory.md) lists every
caller of the changed helpers before and after each part:
- no ordering reader calls `endpoint_before`, and a test checks this;
- no spatial or measurement reader calls the changed helpers, so DI-28's exemption was not assumed: it was checked
  (item 108);
- every writer caller of `record_event` and `move` is listed (§6).

**The representative account (items 23, 71–72).** It remains only for presentation: `interval()`'s tuple,
`start` / `end`, `state.before` / `state.after` and the `process_steps` order. No temporal judgement uses it alone. The
profile readers that call `interval()` to judge occurrence status are DI-39 and are not changed (§9).

## 4. Validation per part

### 4.1 Gates

Each part was gated alone, on mains power, with no sleep (checked in `pmset -g log`), against the previous part's
record. A gate runs:
- the focused tests on both query paths;
- the causal sweep (5,388 answers) and, from 35-C, the temporal sweep (8,659 answers), both with path agreement;
- E1, original and revised;
- freeze verification before and after;
- the frozen E2 and supplemental corpora.

Every changed sweep answer is attributed field by field (`scripts/attr_part.py`). Rows that need a check against the
fixtures are re-derived independently (`scripts/di36_check.py`).

| Part (gated at) | Focused tests | Sweep changes (all attributed) | E2 | e2s |
|---|---|---|---|---|
| DI-28 (`3826195`) | – | – | 178 | 19 |
| 35-A (`e435d5b`) | 205 | 12 timeless claims; temporal sweep 6 empty windows | 179 | 19 |
| 35-B (`e44e06a`) | 241 | 612 `transitions` only, 108 `accepted_change` with it | 181 | 20 |
| 35-C inclusion (`3aa75d5`) | 300 | temporal sweep 205 `explain` (139 `timing` only, 66 inclusion, checked answer by answer) | 182 | 22 |
| 35-C alternatives (`6e0986e`) | 316 | temporal sweep 798 `alternatives` only | 182 | 22 |
| 35-B attribution (`442738d`) | 318 | 720 entry `attribution` only | 182 | 22 |
| 36-A (`e9881a5`) | 339 | 10 `before`, each confirmed | 185 | 23 |
| 36-B (`2681a8f`) | 395 | 720 `usable_accounts` (each list confirmed against the fixture); 2 `before` (disagreeing accounts) | 185 | 24 |
| 36-C (`dbd126e`) | 423 | none semantic (310 build-id) | 185 | 24 |

The sweep counts above exclude build-id changes (random attestation ids written without a fixture id) except where
noted. Path agreement was complete in every sweep at every part.

### 4.2 Defect tests (item 98)

| Part | Defect tests | Fail at | Pass at |
|---|---|---|---|
| 35-A | `test_zz_di35a_claim_time.py` | `4c4143f` | `e435d5b` |
| 35-B | `test_zz_di35b_change_semantics.py` | `e435d5b` | `e44e06a` |
| 35-C | `test_zz_di35c_explain.py`, `test_zz_di35c_alternatives.py` | `e44e06a` / `3aa75d5` | `3aa75d5` / `6e0986e` |
| 36-A | `test_zz_di36a_occurrence_order.py` (8 defects, including the open-end defect, item 56) | `442738d` | `e9881a5` |
| 36-B | `test_zz_di36b_accounts.py` (each defect under at least one id order) | `e9881a5` | `2681a8f` |
| 36-C | `test_zz_di36c_empty_interval.py` (12 reader defects; 4 writer defects) | `2681a8f` / `d9f6804` | `d9f6804` / `dbd126e` |

Details, and the tests whose expectations were changed with the decision that changed them, are in the
[regression README](di35-di36/regression/README.md).

### 4.3 Invalid runs (A8)

Kept with their reasons and never used as evidence:
- two gates in which the Mac slept (35-C alternatives, 35-B attribution);
- two runs that overlapped one of my own test runs, whose teardown deletes every `wm-test-*` database (35-B
  attribution, the 36-C full suite). This is the cause registered as INFRA-1;
- one gate that named a wrong focused file (36-A).

Each was repeated alone.

### 4.4 Boundaries (items 100, 105, 109–111)

| Check | DI-35 (`442738d`, against DI-28) | DI-36 (`dbd126e`, against DI-35) |
|---|---|---|
| full suite, four configurations | 1,439 each | 1,541 each |
| retained `wm-probe-stage-e`, `wm-probe-pre-e-mp-u` (read only) | 90 changed of 106,752, all explained | 103 changed of 106,752, all explained |
| fresh build (disposable), both codes | the same 90 | the same 103 |
| migrated disposable copy | compatible; the same 90 | compatible; the same 103 |
| occurrence views | 398, identical | 398, identical |

- **DI-35:** 80 `effects_of` answers (35-B transitions, attribution and `accepted_change`, each checked against its
  transitions) and 10 `mechanical.replacement` answers, which copy `effects_of`'s `accepted_change` entry by entry.
- **DI-36:** only the additive `usable_accounts` field, on 80 `effects_of` and 23 `process_steps` answers.
  - `scripts/accounts_check.py` recomputes the admissible accounts for all 274 lists, independently of the library.
    Every list, including the 56 empty ones, holds exactly those accounts.
  - No `before`, timing, profile-reader or view answer changed on these databases. The snapshot does not ask `before`;
    the recount in §6 does.

## 5. Benchmark results (items 116–125)

### 5.1 Against the historical baselines

| Corpus | pre-correction (`f183dde`) | DI-33 (`72b865f`) | DI-28 (`3826195`) | end of DI-35 (`442738d`) | **end of DI-36 (`dbd126e`)** |
|---|---|---|---|---|---|
| E2 final | 156/192 | 175/192 | 178/192 | 182/192 | **185/192** |
| supplemental | 17/29 | 17/29 | 19/29 | 22/29 | **24/29** |
| conformance K-S-04, K-S-05 | – | pass | pass | pass | **pass** |
| E1 original, revised | – | 267/272, 272/272 | same | same | **same** |

Results are stored under each gated revision ([regression/](di35-di36/regression/)). The frozen results, the freezes
and DI-28's results are unchanged.

### 5.2 The named targets (items 117–118), correctness and evidence separately

| Question | Correct at | Part | Evidence now |
|---|---|---|---|
| C-007 | 35-A | timeless claim (`cc-sleet`) | clean (evidence changed: `cc-sleet` now cited) |
| C-012 | 35-B | UNKNOWN-to-held is not a change | clean |
| C-013 | 35-B | delayed change | **missing-evidence**: `att-crack` (transitions carry no support ids: DI-29 29-C) |
| SU-C-09 | 35-B | world-state transition | clean |
| SU-C-07 | 35-C | inclusion under B-time | clean |
| SU-C-08 | 35-C | inclusion under B-time | **missing-evidence**: the initiating claim's attestation (DI-29 29-A) |
| P-013 | 36-A | SD-CAU-5 row 4 | clean |
| P-014 | 36-A | SD-CAU-5 row 5 | clean |
| SU-P-03 | 36-A | touching instant windows | clean |
| SU-P-01 | 36-B | accounts that disagree | clean |

### 5.3 Untargeted changes (item 119)

Each was investigated, and none was "corrected":
- **C-018** (gained at 35-C). Its gold tests exactly the SD-CAU-2 inclusion rule, but it carries no `targets` entry. Its
  evidence is still `missing-evidence` (DI-29 29-A).
- **P-012** (gained at 36-A). Two instants at the same moment: SD-CAU-5 row 3. It is not tagged DI-36.
- **C-029** went from incorrect to execution-error at 35-A, and is not correct either way.
  - It asks `changes` for an inverted window. The approved SD-CAU-8 refusal raises `ValueError`.
  - The frozen evaluator lists no refusal for the `changes` template, so it scores the refusal as an execution error.
  - The library follows the approved contract. This is **EF-4**, an evaluator limitation, not a library defect.
  - Both paths fail the same way, so **path agreement is 191/192**, with one consistent failure and no disagreement.
- **Probes G-C-05, G-C-06, G-C-07** now score `fabricated-answer`, joining G-C-09 from DI-28. Probe passes went from
  25/35 to 22/35.
  - These frozen gap probes accept only "absent". Each field they test is now approved and implemented (`attribution`,
    `timing`, `alternatives`).
  - This is **EF-5**. It is not a fabricated derivation, which stays at 0.

No other question changed its verdict or evidence, in 229 questions and probes and 31 supplemental entries.

### 5.4 E2-D6 criteria, families, path agreement, conformance, latency (items 121–122)

| Criterion (E2 final) | DI-28 | **DI-36** | Verdict |
|---|---|---|---|
| correctness S / F | 1.0 / 1.0 | 1.0 / 1.0 | pass |
| correctness M | 0.914 | 0.914 | fail (DI-34, DI-26) |
| correctness C | 0.833 | **0.967** | **pass** (was fail) |
| correctness P | 0.88 | **1.0** | **pass** (was fail) |
| correctness X | 0.929 | 0.929 | fail (DI-31, DI-27) |
| supporting recall S, F, M, P, X | pass | pass | pass |
| supporting recall C | 0.754 | 0.772 | fail (EF-3; DI-29 29-A, 29-C) |
| supporting precision | 0.9976 | 0.9976 | fail (X-024) |
| inadmissible conflicting evidence | 4 | 4 | fail (EF-1: F-010, F-011) |
| forbidden evidence cited | 1 | 1 | fail (X-024, DI-31) |
| alternatives as support / unattributed evidence | 0 / 0 | 0 / 0 | pass (no alternative is cited as support) |
| fabricated derivations | 0 | 0 | pass |
| path agreement | 192/192 | **191/192** (1 consistent failure, C-029) | fail (EF-4) |
| selective p95 | 351 ms | 279 ms | pass |
| over the 5 s budget | 0 | 0 | pass |

**Families (correct / scheduled, selective p95):**

| Family | DI-28 | DI-36 |
|---|---|---|
| S | 25/25, 47 ms | 25/25, 36 ms |
| F | 35/35, 96 ms | 35/35, 75 ms |
| M | 32/35, 349 ms | 32/35, 197 ms |
| C | 25/30, 344 ms | **29/30**, 223 ms |
| P | 22/25, 216 ms | **25/25**, 156 ms |
| X | 39/42, 496 ms | 39/42, 388 ms |

**Latency.** Every family is faster in this run, including S and F, which DI-35/36 do not touch (about 20–25%). The
differences are therefore run-to-run variation, not an effect of the code. No question is near the budget.

**Supplemental corpus:**
- correctness C 0.7 → **1.0** and P 0.333 → **1.0**;
- precision 0.963, unchanged (SU-M-07);
- forbidden 0 (pass);
- path agreement 29/29;
- selective p95 105 → 98 ms.

**Conformance:** K-S-04 and K-S-05 pass, with 0 fabricated derivations.

### 5.5 EF-1 and EF-3 preserved; X-024 reconciled (items 120, 123)

- **EF-1** (F-010, F-011, inadmissible conflicting evidence) and **EF-3** (C-002, C-003, SU-C-03, SU-C-06, link
  attestations in `lifted_via` not extracted) are unchanged. The frozen evaluator was not edited.
- **X-024** is the one remaining forbidden citation, `ap-hale`, unchanged since DI-33.
  - `holds` answers an office-holding question that omits the mandatory class role through a subset match, instead of
    refusing it.
  - DI-35 and DI-36 do not touch `holds`, which is why it is unchanged.
  - It is expected to clear with DI-31 31-B, the missing-mandatory-role refusal ([remaining-programme-plan.md](di35-di36/remaining-programme-plan.md) §1.2).
  - Newly introduced forbidden citations: 0.

## 6. Historical empty-interval impact (items 91–96)

Read-only recount on the 12 retained databases of the DI-33 equal-ended inventory, at `2681a8f` and `dbd126e`
([36c record](di35-di36/regression/36c-dbd126e/recount/)):
- **3,390 `before` orderings are lost**, from 175 description-world pairs:
  - 76 in each of the six probe databases;
  - 2,862 in `wm-probe-pre-e-d-x`;
  - 16 in `wm-reference-gearbox`, 24 in `-gearbox-c` and 20 in `-gearbox-d1`;
  - 12 in `wm-reference-organisation`;
  - 0 in `wm-reference-lab`.
- Every lost ordering was True or False before 36-C and is None now. No other answer changed.
- Example: the inspector's `ev-sign-off` in the reference gearbox is no longer ordered after the disassembly.
- No record was migrated, reinterpreted or exempted (OD-2, items 93–94). The four classified-but-held records are
  untouched.
- **Frozen fixtures (item 95):** no E2 or supplemental fixture writes an empty interval, so every fixture loads
  unchanged and no E2 or supplemental answer changed at 36-C.

## 7. New writer compatibility consequences (items 84–90, 96–97, 111)

- `record_event` without an end, and so `move`, now writes an **instant**. An explicit end equal to the start is still
  an empty interval. Existing records are unchanged (CC-15).
- **E1 (item 96):** `lab-2`'s `move` is now an instant. Every E1 answer is identical; only timings differ.
- **Fresh reference build (items 96, 111):** at the DI-36 boundary, a fresh build (written by the new code) answers
  like the retained databases, with the same 103 changes. The only representational difference is acme's
  `ev-appoint-fay` account:
  - the retained databases hold it as an empty interval;
  - the fresh build writes it as an instant;
  - the DI-33 copy migration already turns it into an instant in disposable copies.

  Those answers have no transitions with either code, so the writer change alters nothing else.
- **Movement semantics (item 89):** a movement's effects still start at the event's start, and the movement now
  orders like any instant (36-C writer tests). E1's movement questions and the boundary's position, occurrence and
  view answers are unchanged.
- The loader's `record_event` and `move` ops are frozen and unused by any frozen E2 or supplemental fixture.
- `move`'s docstring is frozen in the E1 reader docs and is unchanged: it never stated an end.
- Documented in [compatibility-notes.md](../readers/compatibility-notes.md) (CC-14, CC-15) and
  [temporal.md](../readers/temporal.md).

## 8. Multi-account certainty validation (items 67–80)

- **One mechanism.** `_admissible_accounts` defines the admissible set: positive, and usable for the perspective at
  as_of. It already embodies world, branch point and supersession. Every temporal reader draws on it.
- **The rule.** `precedes_across` and `b_time_across`: certain only under every account (every pair, for `before`).
  - Accounts that disagree give None or `unresolved`.
  - An empty set gives None or `unresolved`, never certainty (item 68).
- **Tests on both query paths** (`test_zz_di36b_accounts.py`):
  - every account agrees, only some do, or they support opposite conclusions;
  - an unaccepted account is not admissible for the system, but is for its own source;
  - knowledge time, supersession and a hypothetical world's stipulated account change the set;
  - `explain`, `changes` and `effects_of` timing each need every account;
  - `process_steps` and `temporal_accounts` list every account;
  - permuting account identifiers changes no judgement (A7, item 78).
  - Several accounts of one description stay accounts of one occurrence (item 80): they are judged together for that
    description, never listed as separate events or steps.
- **Independent checks:**
  - 720 sweep lists (36-B gate) and 274 reference lists (DI-36 boundary) equal the admissible accounts recomputed
    outside the library;
  - every changed timing equals the across-accounts timing;
  - the 2 `before` changes are the disagreeing accounts of `flush-1`.

## 9. Remaining defects and evaluator limitations

**Still failing, with the registered owner of each:**

| Owner | Questions |
|---|---|
| DI-34 | M-022, SU-M-06, SU-M-07 |
| DI-26 | M-027, M-030 |
| DI-31 | X-023, X-024 |
| DI-27 | X-025 |
| DI-30 | SU-M-04, SU-M-05 |
| DI-24 | SU-M-08 |
| EF-4 (evaluator) | C-029 |

**Evidence-only failures (the answers are correct):**

| Cause | Questions |
|---|---|
| production: DI-29 29-A (claim attestations in `explain`) | C-018, SU-C-08 |
| production: DI-29 29-C (support ids on transitions) | C-013 |
| evaluator: EF-3 | C-002, C-003, SU-C-03, SU-C-06 |
| production and evaluator: DI-29 29-D, EF-1 | F-010, F-011, SU-F-02 |
| outside this increment, unchanged | C-017, C-019, C-020, C-022, C-026, M-020, X-012 to X-015 |

**Evaluator findings** (the frozen evaluator is unchanged):
- EF-1: dispute sides;
- EF-2: list-valued fields;
- EF-3: `lifted_via`;
- EF-4: refusals per template;
- EF-5: gap probes for fields now approved.

**Registered, not implemented:**
- **DI-39:** the profile readers that judge occurrence status at the representative account's time, and non-causal
  listings that admit a disputed describes link. It is a potential semantic correctness defect (A6). The DI-36
  boundary shows no profile-reader change on the reference databases.
- **INFRA-1:** execution-specific test-database ownership and teardown isolation.

**Diagnostics:**
- DX-12 is corrected and DX-14 is no longer reproduced.
- DX-11 is partly addressed: the unreviewed claim is no longer listed, but the attestations are DI-29.
- The others are unchanged from LABS-1.074.

## 10. Remaining correction plans (items 126–131)

[remaining-programme-plan.md](di35-di36/remaining-programme-plan.md), plans only:
- **DI-31, DI-27, DI-26, DI-24, DI-34, DI-30**, in that order.
  - Five shared mechanisms: subject selection through the identity group, exact content addressing, judgement with
    denials at t, judgement throughout a window, and established refusals.
  - Each part has its own attribution key.
- **DI-29.** The landed `alternatives` field gets the same attestation field as `initiated_by` (29-A). The plan
  separates production provenance defects from evaluator extraction defects.
- **A proposed evaluator revision, e2-r2,** with its own freeze, reported beside r1 and never instead of it:
  - EF-1 to EF-5;
  - the `poses` evidence-role limitation;
  - reading `transitions` and `initiated_by` attestations.
- DI-39 follows the merge and reuses `_admissible_accounts`.

## 11. Outstanding architectural decisions

| Id | Decision | Recommendation |
|---|---|---|
| **merge** | approve merging `feature/di35-di36-causal-temporal-reasoning` into main | DI-35/36 meet their criteria: 0 unexplained changes at every gate and both boundaries, all ten targets correct, 0 new forbidden citations or fabricated derivations, suite green in all four configurations |
| **C-029 / EF-4** | accept that path agreement is 191/192 because the frozen evaluator scores the approved SD-CAU-8 refusal as an execution error | accept it as an evaluator limitation, resolved only in e2-r2; do not weaken the refusal |
| **e2-r2** | approve the proposed evaluator revision (EF-1 to EF-5, poses evidence role, transitions and attestation extraction) | approve, frozen before its first run, reported beside r1 |
| **programme order** | DI-31 first, then DI-27, DI-26, DI-24, DI-34, DI-30; DI-29 from 29-A after the causal readers; DI-39 after the merge | as planned |
| **INFRA-1** | when to correct test-database isolation | before the next programme's first gate, since overlapping runs invalidated two runs here |
| **historical losses** | confirm the 3,390 lost orderings under OD-2 as the accepted consequence | confirm; any record repair is a per-record owner decision, never a reinterpretation |

## 12. Commits

| Commit | What |
|---|---|
| `4c4143f` | main: the DI-28 merge (the executable baseline) |
| `eb32ea4` | docs: the LABS-1.075 integration and decisions |
| `e435d5b`, `8a19586` | 35-A and its record |
| `e44e06a`, `40113aa` | 35-B and its record |
| `3aa75d5`, `6e0986e`, `ce1e827` | 35-C inclusion, alternatives, their records and the temporal sweep baselines |
| `d932e16`, `442738d`, `db4500e` | 35-B entry attribution, the temporal sweep, the gate record |
| `06d9bc5` | the DI-35 boundary record |
| `eb3de40` | the LABS-1.075-A decisions and INFRA-1 |
| `8c80b11`, `e9881a5`, `2d3a90b` | 36-A, its fixture fix, its record |
| `2681a8f`, `637bd85` | 36-B and its record |
| `d9f6804`, `dbd126e`, `9ed5385` | 36-C readers, writers, the record and recount |
| `7db1235` | the remaining-programme plan |
| `a7d7889` | the DI-36 boundary record |
| this commit | this review |

Each was pushed and confirmed with `git ls-remote`.

**Stopped here for review.** DI-35/DI-36 are not merged, and the remaining correction programme is not implemented.
