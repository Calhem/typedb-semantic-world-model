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

