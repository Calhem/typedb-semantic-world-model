# Temporal representation: what the readers do now (DI-33)

The full matrix, with its tests and history, is [temporal-matrix.md](../stage-e/di33-instant/temporal-matrix.md). In
short:

| Stored as | Holds at t |
|---|---|
| certain instant at s (end basis `instant`) | at t = s only |
| uncertain instant, start window [e₁, l₁] | never established; **possible** inside the window |
| explicitly empty interval [s, s) (an explicit end equal to the start) | at no time |
| bounded interval [s, e) | s ≤ t < e |
| unknown end | silent from s (possible inside the start window) |
| until superseded | from s until superseded |

- `account()` and `measure()` without an end write an **instant**. `record_event()` without an end still writes
  [s, s) (temporarily accepted, to be resolved in DI-36); `record_event(..., instant=True)` writes an instant.
- Measurement comparison reads an instant as the closed point [start.earliest, start.latest].
- **Ordering was unchanged by DI-33** (DI-36 changes it: below). An instant orders by its start. An explicitly empty interval still orders by its
  endpoints: the rule that it cannot establish ordering (D-33-D) is deferred to DI-36 and is **not** in effect.
- Retained databases are not migrated: their equal-ended records stay [s, s).

## DI-36 (LABS-1.075)

**36-A: occurrence ordering by temporal kind** (SD-CAU-5). `before(a, b)` is strict occurrence precedence
(`semantics.occurrence_precedes`), never an endpoint comparison:

| a is | a precedes b when |
|---|---|
| a bounded interval [s, e) (it excludes e) | every possible end ≤ every possible start of b (`e.latest ≤ b.start.earliest`): "meets" is before |
| an instant (certain, or within a window) | the instant is certainly earlier than every possible start of b (`start.latest < b.start.earliest`): a shared possible instant is never discarded |
| open: unknown end, or until superseded | never (until LABS-1.075 its start was taken as its end: the open-end defect) |
| an explicitly empty interval [s, s) | as its endpoints say, until 36-C applies D-33-D |

Nothing precedes a description with no start. `before` answers True (a precedes b), False (b precedes a) or None.

**B-time is a different relation** (`semantics.b_time`): an event starting in window S can explain a change in window
[early, late] unless the change is certainly before the start (excluded); "consistent" when the start is certainly not
later than the change's earliest instant (simultaneity allowed), otherwise "unresolved" (including no usable account).
`changes`, `effects_of` and `explain` share it (no change in behaviour from DI-35).

`semantics.certainly_before` is retired (it raises, naming its replacements); `semantics.endpoint_before` is the plain
endpoint comparison. The inventory of callers is [temporal-inventory.md](../stage-e/di35-di36/temporal-inventory.md).

**36-B: every admissible account** (SD-CAU-10; LABS-1.075-A A1-A4, A7). A description may have several accounts of its
one occurrence (several accounts are never several occurrences). The **admissible** accounts are the occurrence
attestations the perspective can use at `as_of`: accepted, visible, not superseded for it, positive. One function
decides them (`_admissible_accounts`), and every temporal reader uses it.

- `before(a, b)`: True only if every pair (aᵢ, bⱼ) is certainly ordered a first, False only if every pair is ordered b
  first, otherwise None; None when either side has no admissible account (`semantics.precedes_across`).
- B-time (`semantics.b_time_across`), in `changes`, `effects_of` and `explain`: excluded only if the event certainly
  starts after the change under every account; "consistent" only if it certainly started by it under every account;
  otherwise, and with no admissible account, "unresolved".
- Every admissible account is reported: the reader `temporal_accounts(world, description, as_of, perspective)` returns
  `{description, usable_accounts}`, each account `{attestation, attester, start, end, end_basis}` (start and end are
  Windows or None; end_basis "stated", "instant", "unknown" or "until-superseded"). `effects_of` entries and
  `process_steps` steps carry the same `usable_accounts` field (steps add `description`). The list is sorted by
  attestation id for presentation only.
- **`interval()` is kept for compatibility, and its account establishes no certainty.** It still returns
  (start, end, record) of the lowest-id admissible account: a presentation of one account, chosen by identifier, not
  a judgement. The same holds for `start` / `end` in `explain`, `changes` explanations and `process_steps`, for the
  order of `process_steps` (a listing order), and for `state.before` / `state.after` in `effects_of` (the judged
  states at that account's start and end). Whether the event's change is accepted (`accepted_change`) is judged across
  every account.
- Account identifiers cannot change a judgement; only presentation order may differ (tested by permuting ids).
- Not changed (DI-39): the profile readers that report one account's times and judge occurrence status at its start
  (`agency.check_action`, laboratory sampling, `mechanical.replacement`, `organisation.official_act`, measurement
  activities). That is registered as a potential semantic correctness defect (LABS-1.075-A A6).
- `WorldModel.certainly_before(a, b)` compares two `events()` entries, each one account; `before` is the reader for
  descriptions.

**36-C: explicitly empty intervals** (D-33-D; owner decision OD-2; LABS-1.075 items 81-85). An account whose stated end
equals its exact start, [s, s) (`semantics.temporal_kind` "empty-interval"), holds at no instant. Uniformly, for every
such account, historical records included and with no migration or reinterpretation:
- it establishes no occurrence ordering: `before` is None when a side's account is empty (with several accounts, any
  empty pair makes the answer None), and `WorldModel.certainly_before` is False for it on either side;
- it gives its occurrence no time for B-time (`semantics.occurrence_start` is None): timing against it is
  "unresolved", never "consistent" and never excluded; `effects_of` searches for transitions only from accounts that
  give a time, so an event whose only accounts are empty lists none and establishes no change, as any event with no
  usable time;
- the account itself is still reported (`temporal_accounts`, `usable_accounts`, `interval()`), with `end_basis`
  "stated";
- its endpoints are still comparable by `semantics.endpoint_before`, the endpoint comparison, which no reader in
  `dynamics` calls (tested).
Instants (an `account` without an end, or `instant=True`) and bounded intervals are unchanged.

**36-C: writers without an end** (owner decision OD-3, option B; LABS-1.075 items 86-90). `record_event` without an
end now writes the occurrence as an instant at `start` (DI-33's instant kind), not the explicitly empty interval
[start, start) it wrote before. `move` has no end, so it follows: a movement is an instant at `at`. Unchanged:
`instant=True` with an end is refused; an explicit end equal to the start is kept as an empty interval (and so, under
D-33-D, orders nothing); `ends` are ended and `effects` begin at the start. This applies to new writes only: a record
written before 36-C as [s, s) stays as it is (OD-2), and D-33-D applies to it. Writer contract, in short: give an end
for a durative occurrence, no end (or `instant=True`) for an instant, and an equal end only for an occurrence you mean
to occupy no time.
