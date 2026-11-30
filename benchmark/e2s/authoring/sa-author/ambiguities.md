# Ambiguities recorded by the assignment-A author

No question was dropped. The points below are where the contracts do not fix a field; the affected fields are left
out of the expected answers (and recorded in each question's `uncertainty`), and the questions expect only what is
fixed.

## AMB-A-1: the attested judgement when calibration is not established throughout the start window (SU-M-06, SU-M-07)

Passage: SD-MEA-6 (contracts §0.11): "where continuous establishment cannot be shown, the judgements found and any
dispute are kept and the answer is not 'established'"; calibration_status §3 rule Q (step 4 "not yet effective, or
not established"); CS output table `support`: "empty for disputed and undecided answers".

- Reading 1: the attested judgement is the literal word `not established` (an undecided answer; `support` empty).
- Reading 2: the judgement is the non-established judgement found inside the window: `expired` for the gap in SU-M-06
  (rule Q step 3, with `support` = the expired holding's claim `cal-m5a`), `disputed` for SU-M-07 (with `support`
  empty and the accepted assertion and denial as conflicting evidence).

Consequence: SU-M-06 expects only `attested.in_force == []` (fixed under both readings: no certificate is established
throughout the window, and without a dispute an established certificate would make the whole answer established) and
admits `cal-m5a` / `cal-m5b` as supporting without requiring them. SU-M-07 expects `attested.support == []` and
`attested.in_force == []` (both readings agree) and admits `cal-m6` / `den-m6` as conflicting without requiring them.
`attested.judgement`, `holds`, `status` and the row's `at` (instant vs window) are not expected.

## AMB-A-2: the id of "the SI unit" in `measurements` (SU-M-04, SU-M-08, SU-M-09)

Passage: measurements output table: "`[*].unit` | id | the SI unit"; §0.12 "has-quality content is reported in the SI
unit".

- Reading 1: the fixture-defined unit of that dimension with si_factor 1 and si_offset 0 (`kilogram`, `kelvin`).
- Reading 2: a library-defined canonical unit id that the pack does not name.

Consequence: `unit` is not expected; ranges (whose values are the same under both readings) are. SU-M-09's convert
step passes `unit: "kelvin"` (the fixture's SI temperature unit, factor 1 offset 0) rather than reading `unit` from s1.

## AMB-A-3: "no accepted time" for B-DI-30b (SU-M-05)

Passage: assignment A8 "a measurement whose activity has no accepted time"; MC §4 "The activity's times come from its
account and depend on the perspective".

- Reading used: the measure step's activity account is unreviewed for the question's perspective (the contractor's
  unreviewed reading, asked as system). The reference check is a text comparison with the instrument's certificates
  and does not depend on time, so it is fixed.
- Other reading (not authored): an accepted measurement whose activity has no time at all (a `measure` with no
  `start`); the fixture format does not say whether such a step is valid, so it was not used.

`attested` (None, or a non-established answer) is not fixed for this case and is not expected.
