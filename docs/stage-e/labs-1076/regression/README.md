# LABS-1.076 regression records

Each semantic part is gated at its own revision (items 76-81): the focused tests on both query paths, the causal and
temporal sweeps (both paths), the retained-database snapshot of `wm-probe-stage-e` (106,752 answers) where the part
reaches its readers, E1 (original and revised), the E2 contract diagnostics, and the frozen E2 and e2s corpora under
evaluator revision e2-r1 with all three current freezes verified before and after. Every gate ran alone under
`scripts/wm_exclusive.py` (INFRA-1). Baseline: DI-36 at `dbd126e` (production code equal to main `46457c8`), from the
LABS-1.075 records. Scripts: [scripts/](scripts/) (paths scrubbed).

Sweep comparisons normalise attestation ids that fixtures do not name (random per build): a difference only in such
ids is `build-id`, not a semantic change.

## DI-31 31-A: exact content addressing (`8465082`)

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di31_exact_addressing.py`: 9 fail at `46457c8` (omitted optional role, partial set, `judgement`, load order), all pass at `8465082` |
| focused tests | 207 passed on each path |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 0 semantic changes (310 `build-id`) |
| temporal sweep | 8,659 answers, path agreement 8,659/8,659; 0 changes |
| `wm-probe-stage-e` | 38 of 106,752 changed, all `holds` on parameterised content asked without parameters (GAP-SPATIAL-8), D-HO-2: 36 `has-quality` answers now cite every holding content (they cited the first in load order); one `frame-transform` and one `positioned-in` answer at the instant a transform and a position were replaced go from False (the ended record, first in load order) to True (the record that holds). [snapshot-stage-e-changes.txt](31a-8465082/snapshot-stage-e-changes.txt) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 186/192: X-023 gained, none lost; X-024 no longer cites `ap-hale` (forbidden evidence 1 → 0) but still fails, since it expects the 31-B refusal |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |
| superseded | the first gate, at `6af726c` (never pushed), found 3 `frame-transform` answers in a hypothetical world going STIPULATED → DISPUTED: the first combination rule counted a record overridden through the slot as a contradiction. The rule was refined and the commit amended; that gate is kept as found in [31a-6af726c-superseded/](31a-6af726c-superseded/) and is not acceptance evidence |

## DI-31 31-B: the missing-mandatory-role refusal (`c252a40`)

Compared with 31-A (`8465082`).

| Check | Result |
|---|---|
| defect tests | `test_defect_a_missing_mandatory_role_is_refused` and the 31-B tests in `tests/test_zz_di31_exact_addressing.py`: pass at `c252a40`; the missing-role questions were answered before (X-024's office-holding question cited `ap-hale`) |
| full suite (selective, before the commit) | 1,569 passed: no existing test asked with a mandatory role missing after 31-A's updates |
| focused tests | 217 passed on each path |
| causal / temporal sweeps | 0 semantic changes; path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 0 of 106,752 changed (no reference question omits a mandatory role) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 186/192, unchanged. **X-024** is now refused (`IncompleteContentError`), which SD-CORE-1 requires; e2-r1's `holds` template lists only the unknown-role refusal, so it scores the established refusal as an execution error, the same limitation as EF-4. It cites nothing, so no forbidden evidence |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |

## DI-27 27-A and 27-C: `value_at` refusals (`d1ea711`)

Compared with 31-B (`c252a40`).

| Check | Result |
|---|---|
| defect tests | the 4 `test_defect_*` cases in `tests/test_zz_di27_value_constraints.py` (half-specified pair; explicit roles on `office-holding` under `exclusive-office`) fail at `c252a40` and pass at `d1ea711`, both paths |
| contract reading | the registered wording ("refuse explicit roles that form no declared slot") would also refuse `employment` and `has-quality` questions that A0 and reader contracts evidence-core §2.1 establish; the refusal is limited to types an attested constraint governs (the DX-6 defect). Flagged for review |
| full suite (in the gate) | 1,592 passed |
| focused tests | 186 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 0 of 106,752 changed |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 186/192, unchanged. **X-025**: `incorrect` → `execution-error`: s2 is now refused (`SlotQuestionError`), which SD-CORE-2 requires; e2-r1's `value_at` template lists only UNKNOWN_ROLE and NO_SINGLE_SLOT (EF-4). No forbidden evidence (`loc-n2`, `st-loc-n2` not cited) |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |

## DI-27 27-B: `value_sides` (`de38352`)

Compared with 27-A/C (`d1ea711`). Attribution by [attr_27b.py](attr_27b.py): with every `value_sides` key removed
and build ids normalised, every changed answer is identical to its baseline.

| Check | Result |
|---|---|
| defect tests | the 6 27-B tests in `tests/test_zz_di27_value_constraints.py` fail at `d1ea711` (no `value_sides`) and pass at `de38352`, both paths |
| full suite (in the gate) | 1,598 passed |
| focused tests | 192 passed on each path |
| causal sweep | 310 changed: 300 `effects_of` (`value_sides: []` added to each state, plus build ids) and 10 `causes_of` (build ids only); 0 semantic; path agreement 5,388/5,388. [sweep-changes.txt](27b-de38352/sweep-changes.txt) |
| temporal sweep | 798 `explain` answers gain `holds.value_sides: []`; 0 semantic; path agreement 8,659/8,659. [tsweep-changes.txt](27b-de38352/tsweep-changes.txt) |
| `wm-probe-stage-e` | 14,175 of 106,752 changed, all additive `value_sides`: 13,978 empty (`holds`, `exists`, `occurrence_status`, `effects_of`, and 168 `value_of` answers with no value) and 197 `value_of` answers with one side each, all ASSERTED, judgement `holds`, `for` equal to the answer's support, `against` empty. No status, holds, value or support changed. [snapshot-stage-e-changes.txt.gz](27b-de38352/snapshot-stage-e-changes.txt.gz) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 186/192, no verdict or evidence change on any question |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |
