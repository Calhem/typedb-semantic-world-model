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

## DI-26: measurement denials (`d2a4656`; gated as `ce6d7b5`)

Compared with 27-B (`de38352`). The gate ran at `ce6d7b5`; its one suite failure was
`test_reader_docs_are_up_to_date`, because the generated `benchmark/e2/spec/reader-docs.md` (not frozen; regenerated
in the same commit by DI-25 and DI-32) did not yet carry the new `compare_measurements` docstring. It was regenerated
from `ce6d7b5` and the commit amended to `d2a4656`, which differs only in that file; `tests/test_zz_e2_harness.py` was
rerun at `d2a4656`: 51 passed ([harness-d2a4656.log](26-ce6d7b5/harness-d2a4656.log)). Attribution by
[attr_26.py](attr_26.py).

**Correction (found in the DI-24 gate).** `benchmark/e2/spec/` belongs to the e2-r1 frozen spec:
`tests/test_zz_e2r1.py::test_the_four_freezes_are_unchanged_and_r1_files_are_outside_them` requires it unchanged since
`05f1002`, and reader docstrings are not to change. The regeneration above therefore made `d2a4656` fail that test;
only the harness tests were rerun there, so it was not seen. The follow-up `938bf1c` restores the two reader
docstrings to their frozen wording (the DI-26 behaviour is described in code comments and in CC-20) and
`reader-docs.md` to its `05f1002` content, with no behaviour change. At `938bf1c`, `test_zz_e2r1.py` and
`test_zz_e2_harness.py` pass (154 passed); the full suite runs in the DI-24 gate, whose revision contains it.

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di26_measurement_denials.py`: 26 passed at `ce6d7b5`, both paths. At `de38352` 24 fail: the defect tests on status (ASSERTED where an accepted denial disputes) and on `measurements(t)` dropping a denial in force; the others only on the new fields (`disputed_by`, `denials`) |
| coverage | accepted, unreviewed, rejected denials; a denial of an unaccepted measurement; interval, instant and until-superseded measurements; a denial outside the valid time; an incompatible pair (unchanged); `measurements(t)` by temporal kind and without t |
| full suite (in the gate) | 1,623 passed, 1 failed (`test_reader_docs_are_up_to_date`, above) |
| focused tests | 192 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 119 of 106,752 changed, all additive: 39 `measurements` answers gain `polarity` on each entry; 80 `compare_measurements` answers gain `polarity`, `disputed_by` (all empty) and `denials` (all empty). The reference data holds no measurement denial, so no status, listing or usability changed. [snapshot-stage-e-changes.txt](26-ce6d7b5/snapshot-stage-e-changes.txt) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | **187/192** (+1). **M-030** gained: DISPUTED, as D-CM-6 requires; its evidence still fails (`missing-conflict-evidence`, d1) because e2-r1's `ev_compare_measurements` reads conflicting evidence only from incompatible pairs (an e2-r2 item). **M-027**: d1 is now listed (26-B), so `[*].attestation` matches; still `incorrect` on one field, `[attestation=d1].usable`, where the gold expects `true` against its own justification ("the denial is listed but not usable", ME §2). Its gold also requires d1 as conflicting evidence while the justification says it is "not required in any role" and the frozen extractor labels denials alternative. Both gold inconsistencies are reported, not changed. No other question changed; no forbidden evidence |
| e2s (r1) | 24/29, unchanged |
| freezes | verified before and after |

## DI-24: identity-class subject selection (`69eabbb`)

Compared with DI-26 (`26-ce6d7b5`; the DI-26 follow-up `938bf1c` changes no behaviour). Spatial and identity sweeps
compared with a run at `d2a4656` (no earlier record ran them in LABS-1.076). Two earlier gates are **invalid** and not
used: one at `1aa6e4d` (the Mac slept; that revision was also replaced, see the DI-26 correction above) and a first
run at `69eabbb` (maintenance sleep during the suite). This run used `caffeinate -ims`; the power log has no sleep
between its start and end ([VALIDITY.txt](24-69eabbb/VALIDITY.txt)).

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di24_identity_subjects.py`: 14 passed at `69eabbb`, both paths. At `938bf1c` 10 fail: `poses`, `where` and `measurements` asked by either name of an established pair (DX-2, DX-3; SU-M-08's pattern); the 4 that pass are the unchanged cases (ID-5 disputed pair, literal id) |
| full suite (in the gate) | 1,638 passed |
| focused tests | 234 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| spatial / identity sweeps | 0 of 16,680 and 0 of 2,225 changed (both ask `transform_between` only, which DI-24 does not touch) |
| `wm-probe-stage-e` | 0 of 106,752 changed. The database holds no same-as attestation in any world (read-only count, [count_sameas.py](count_sameas.py)), so identity classes are singletons and selection is unchanged there; DI-24 is exercised by its tests and by SU-M-08 |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 187/192, unchanged. **M-015** (untargeted): still correct; its cited evidence gains `mm1`, the mass recorded against ingot-n4's alias, now selected by ID-8. The gold lists `mm1` as admissible ("whether it is listed is not fixed"); precision and recall stay 1.0. Explained by DI-24 |
| e2s (r1) | **25/29** (+1). **SU-M-08** gained: correct, evidence `meas-f3` found (recall 1.0, precision 1.0) |
| freezes | verified before and after |

## DI-34: calibration over an uncertain start window (`1ec13ce`)

Compared with DI-24 (`24-69eabbb`). Run under `caffeinate -ims`; no sleep ([VALIDITY.txt](34-1ec13ce/VALIDITY.txt)).

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di34_calibration_window.py`: 12 passed at `1ec13ce`, both paths. At `8e58de3` 8 fail: the three defect tests (a gap, an accepted denial and an expiry inside the window were judged at the earliest bound only: established / ASSERTED) and the overlapping-certificates case on `support` (only the certificate in force at the earliest bound was cited) |
| full suite (in the gate) | 1,650 passed |
| focused tests | 200 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 0 of 106,752 changed. Its 65 `measurement_calibration` rows (57 with `attested`) all have a certain activity start, so each is judged at that instant exactly as before and none gains `window` |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | **188/192** (+1). **M-022** gained: not established over [T9, T13] (cal-g3 expires at T11); its cited evidence loses `cal-g3` (no longer support), recall and precision 1.0 |
| e2s (r1) | **27/29** (+2). **SU-M-06** gained: `in_force` [] (gap [T10, T14) inside [T8, T16]); evidence `meas-m5` (`cal-m5a` no longer cited; both certificates were admissible, not required). **SU-M-07** gained: DISPUTED, `support` [] and `in_force` [] over [T10, T14]; the inadmissible supporting citation of `cal-m6` (precision 0.5) is gone (precision 1.0). No other question changed |
| freezes | verified before and after |

**SU-M-07 evidence reconciliation.** The gold is consistent: `cal-m6` and `den-m6` are admissible only as conflicting
evidence (P-CS-1), never supporting. Before DI-34 the reader judged the calibration established at T10 and put
`cal-m6` in `attested.support`, which the frozen extractor cites as supporting; that was the inadmissible citation.
After DI-34 the answer is disputed with empty support, so nothing is cited as supporting except `meas-m6`. The
conflicting pair is not cited (not required; e2-r1's extractor reads no conflict from `measurement_calibration`), which
the gold permits.

## DI-30 30-b: reference check without an accepted time (`4003d0b`)

Compared with DI-34 (`34-1ec13ce`). Run under `caffeinate -ims`; no sleep ([VALIDITY.txt](30b-4003d0b/VALIDITY.txt)).

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di30_reference_check.py`: 8 passed at `4003d0b`, both paths. At `0975954` the two defect tests fail on both paths: an unreviewed measurement's stated reference was reported as "no certificate recorded for the instrument" whatever the instrument's certificates |
| full suite (in the gate) | 1,658 passed |
| focused tests | 168 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 0 of 106,752 changed. Its 8 `measurement_calibration` rows without `attested` have no instrument and no stated reference ("no instrument recorded"), unchanged by 30-b |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 188/192, unchanged; no question changed |
| e2s (r1) | **28/29** (+1). **SU-M-05** gained: "matches a certificate" for the unreviewed meas-m4 (no evidence required or cited) |
| freezes | verified before and after |

## DI-30 30-a: ranges reported in the SI unit (`b8bb5ed`)

Compared with DI-30 30-b (`30b-4003d0b`). Run under `caffeinate -ims`; no sleep ([VALIDITY.txt](30a-b8bb5ed/VALIDITY.txt)).

| Check | Result |
|---|---|
| defect tests | `tests/test_zz_di30_si_ranges.py`: 8 passed at `b8bb5ed`, both paths. At `21337d7` 6 fail and 2 pass: the two defect tests and the `compare_measurements` test (the same defect through that reader) fail on both paths, a range stated in grams or degrees Celsius being reported as stored, in the stated unit; the already-SI test passes on both paths |
| full suite (in the gate) | 1,666 passed |
| focused tests | 204 passed on each path |
| causal / temporal sweeps | 0 semantic changes (310 `build-id`); path agreement 5,388/5,388 and 8,659/8,659 |
| `wm-probe-stage-e` | 30 of 106,752 changed, all one statement (sample-12, q-mass) stated in `u-kg`, a second id for the kilogram (factor 1): `unit` "u-kg" becomes "kg", the dimension's SI unit that every `measure` entry already reports, and the additive `stated` keeps the original. Range unchanged; 15 `measurements` and 15 `compare_measurements` answers ([snapshot-stage-e-changes.txt](30a-b8bb5ed/snapshot-stage-e-changes.txt)) |
| E1 | 267/272 and 272/272 (unchanged) |
| E2 (r1) | 188/192, unchanged; no question changed |
| e2s (r1) | **29/29** (+1). **SU-M-04** gained: the supplier's datasheet stated in grams is listed beside the weighing in kilograms (no evidence change) |
| freezes | verified before and after |

## Programme boundary (`61a12ef`, production code `b8bb5ed`)

Against the programme start (`46457c8`), by [regress-1076.sh](scripts/regress-1076.sh) and
[attr_1076.py](scripts/attr_1076.py). Run under `caffeinate -ims`; no sleep ([VALIDITY.txt](boundary-61a12ef/VALIDITY.txt)).

| Check | Result |
|---|---|
| suite, four configurations | 1,666 passed in each |
| `wm-probe-stage-e`, `wm-probe-pre-e-mp-u` (read only), a fresh build, a migrated copy (both dropped) | on each: 14,294 of 106,752 changed; 14,256 additive (14,137 `value_sides`; 119 DI-26, 30 of them with 30-a's `stated`); 38 residual, all DI-31 31-A D-HO-2, the same questions on every database ([residual-check.txt](boundary-61a12ef/residual-check.txt)); 0 unexplained |
| occurrence views | 398 on each database; 0 judgement or existing-field changes |
