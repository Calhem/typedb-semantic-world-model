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
- **Ordering is unchanged by DI-33.** An instant orders by its start. An explicitly empty interval still orders by its
  endpoints: the rule that it cannot establish ordering (D-33-D) is deferred to DI-36 and is **not** in effect.
- Retained databases are not migrated: their equal-ended records stay [s, s).
