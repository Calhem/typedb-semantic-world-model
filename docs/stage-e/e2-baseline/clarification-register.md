# E2 clarification register (LABS-1.066): proposals only

**Status: proposed. None is applied.** The frozen corpus, gold, fixtures and evaluation configuration are unchanged
(freeze `1da2020`, corpus hash `b98c43da…`, re-verified after execution). The original results
([benchmark/e2/results/baseline-1da2020/](../../../benchmark/e2/results/baseline-1da2020/)) stay the record whatever
is approved here. No clarified corpus is executed without review approval.

Each entry says what would change, why, the scope (which cases would become executable or be rescored), and what
must happen before a clarified run. Entries CL-1 to CL-4 make unexecuted fixtures loadable. CL-5 to CL-8 correct the
harness. CL-9 corrects gold. CL-10 and CL-11 concern targeting and text. Every corrected item would be re-verified
blind before a clarified run, as at the freeze.

## Fixtures that did not load (82 scored questions, 11 probes)

| Id | Finding | Proposed change | Why | Scope |
|---|---|---|---|---|
| CL-1 | LF-2: `e2-f-workshop` step 37 `sa-crate` gives a same-as attestation `start: T1` and `until_superseded` | remove the interval from `sa-crate` | identity is timeless (ontology v0.2, as given in the pack; ID-3), and the implementation refuses an interval on same-as. A fixture construction error | 20 scored F questions and 3 probes become executable. F-002 and F-009 cite `sa-crate`: re-verify their gold (their questions are at t ≥ T1, so no change is expected) |
| CL-2 | LF-3: `measure` needs a category entity `measurement`, which the pack's fixture format never mentions | (a) add `{"op": "entity", "kind": "category", "id": "measurement"}` to the five fixtures that measure; **and** (b) state the precondition in the fixture format (pack v1.2). Alternative to (a): the loader declares the category whenever a fixture measures | the fixtures follow the pack as written. The omission is in the evaluation's fixture format, and the harness's own self-test fixtures declare the category | 47 scored questions (all 35 M, 12 X) and 7 probes become executable; no gold value changes. The 39 of them that expect `attestation` fields depend on CL-5 |
| CL-3 | LF-4: `e2-xi-chain-1` lists the perspective `fleet-desk`, which no step declares | add `{"op": "entity", "kind": "social-object", "id": "fleet-desk", "name": "fleet desk"}` before step 8 | a fixture construction error (the only undeclared perspective in the corpus) | 5 identity questions (X-101 to X-104, X-113) become executable |
| CL-4 | LF-1: `e2-c-plant` step 60 `cc-sleet` is `claim_cause` with `start: T20, end: T22`, which the implementation refuses (proposed DI-37, NEW-1) | **(a, recommended)** keep the fixture: the 10 questions and 1 probe stay unexecutable until NEW-1 is corrected, and are reported as blocked by it. (b) For an evaluation before the correction: replace `end: T22` with `until_superseded: true` on `cc-sleet` only; C-007, the one question that cites `cc-sleet`, would be re-verified | the fixture is valid under the pack's fixture format. The fault is the implementation's (NEW-1). Option (b) changes the represented world, so only the questions that do not involve `cc-sleet` would be unaffected | 10 scored C questions (4 targeted: DI-28 ×3, DI-35 ×1) and 1 probe |

## Harness corrections (evaluation configuration)

| Id | Finding | Proposed change | Why | Scope |
|---|---|---|---|---|
| CL-5 | H-A: answer fields whose value is an attestation are compared as raw ids. `account` writes a generated `att:…` id, so the step id the gold expects can never match | before comparing, map attestation-valued answer fields (and `[attestation=…]` selectors) through the fixture name map the harness already builds for evidence (`names.py`) | the answer form tells authors to expect step ids for attestations; the evidence scoring already translates them. The comparison omits the step that the evidence check has | P-011, P-020 and P-024 are rescored (each fails on this field alone). 39 unexecuted measurement questions expect attestation fields; `measure` takes the step id as its content's id, so they are expected to match, but this is unverified |
| CL-6 | H-B: a gap probe has no `admissible_premises` (check.py exempts class G), so `fabricated()` reads the set as empty and counts every premise as inadmissible | for class G only: when `admissible_premises` is absent, skip the admissibility test and keep the visibility, applicability, rule and convention tests. The alternative is to author the sets on the nine probes that call `where` or `transform_between` | the probes accept `absent` and present a valid derivation; S-001 gives the same derivation and passes | G-S-01, G-S-02 and G-S-04 change from fabricated-derivation to pass. G-S-05 stays a failure (convention identity under a rule with no premises, a genuine DI-32 failure). Unexecuted G-F-02, G-F-03, G-F-06 and G-X-03 are covered too |
| CL-7 | H-C: `ev_transform_between` marks every undisputed chain step's support as supporting whatever the answer's status. The contract makes chain support supporting only when the answer is INFERRED | assign chain support by the answer's status as the `transform_between` evidence table says | the reader's output is right; the extractor's role assignment is not | S-010, S-011 and S-013 (correct answers, inadmissible-evidence only) are rescored; the S supporting precision changes from 0.8636 |
| CL-8 | H-D: `dv_where` presents a derivation for a position-less candidate, and `ev_where` marks its `position_support` as conflicting | extract a derivation only from a candidate that has a position (as `dv_transform` already does), and give position-less candidates' support the role the `where` table gives it | the two extractors disagree; the contract's WH-21 candidate derives nothing | F-012 loses its fabricated-derivation and inadmissible-conflict-evidence failures. It stays incorrect: its `judgement` is a genuine DI-32 failure |

## Gold

| Id | Finding | Proposed change | Why | Scope |
|---|---|---|---|---|
| CL-9 | GE-1: every `occurrence` step's gold addresses roles by core name (`roles.patient`, `roles.official`) and expects bare ids in `resolved.players` | address roles by stored label (`roles["event:patient"]`, `roles["official-act:official"]`) and expect `resolved.players[*].names` | the contracts key `roles` by stored label (ER-5), and `resolved.players` entries carry `names`, `accounts` and `status` (R1). The author pack never shows a stored label's form (a pack omission), and the blind verifier repeated the same reading | 9 X questions. X-009, X-010, X-011, X-019, X-020, X-022 and X-026 would pass; X-024 and X-025 would still fail at s2 (DI-31, DI-27). Each corrected path was checked against the recorded answers with the harness's own selector. Pack v1.2 should show the label form |

## Targeting and text

| Id | Finding | Proposed change | Scope |
|---|---|---|---|
| CL-10 | P-024 (DI-36) passes its trap by luck: `interval` picks the usable account with the lowest attestation id, and `account_again`'s step id always sorts first. X-013 (DI-35) does not exercise DI-35: `acc-prime-2` has no accepted account, so `explain` drops it by another path (D-EX-3) | P-024: add a mirror case in which the clerk's account sorts first (reproduction `p024_tie_break.py`: `before` then wrongly returns True). X-013: make `acc-prime-2` the system's account, which exposes DI-35 (reproduction `x013_di35_unreviewed.py`), or retarget X-013 to DI-29 only | 2 targeted questions; coverage of DI-35 and DI-36 |
| CL-11 | X-012's justification says `eff-fit-1` is "admissible, not required", but its `required_evidence` lists it (from the verification resolution, which cites a section the frozen contracts do not contain) | correct the justification text only | no scoring change |

## Pack v1.2 (for any later authoring, not the frozen corpus)

- The fixture format states the `measurement` category precondition (CL-2), that same-as takes no interval, and that
  every perspective named in `accepted_by` or `holder` must be declared.
- The answer form shows occurrence role keys by stored label and the shape of `resolved.players` (CL-9).
- The answer form says an `account` step's attestation id differs from its step id, until CL-5 is applied.
- Static validation (corpus check) should load each fixture once in a throwaway database before a freeze. The
  LABS-1.065 protocol excluded this on purpose, and every LF finding above would have been caught by it.
