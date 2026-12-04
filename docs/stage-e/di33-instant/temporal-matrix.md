# The DI-33 temporal matrix, as implemented (LABS-1.073)

This is the approved matrix ([di33-design.md](../di33-compatibility-prerequisites/di33-design.md) §7), with what DI-33
implements and what stays with DI-36. The shared semantics are in `src/worldmodel/semantics.py`:
- `in_interval` and `verdict` say what an attestation establishes at a time t;
- `applicability` says whether it is established, possible, excluded or silent at t;
- `temporal_kind` says which case of the matrix a stored record is;
- `certainly_before` decides ordering.

Intervals are half-open `[s, e)`. A window `[e₁, l₁]` is the possible values of one uncertain time, and is closed.

## How each case is stored, and what it says

| Case (`temporal_kind`) | Stored representation | `in_interval` / `verdict` at t | `applicability` at t |
|---|---|---|---|
| certain instant at s (`certain-instant`) | exact start s, no end, end basis `instant` | t = s: **yes**. Any other t: silent (never "no") | t = s: established. Otherwise: silent |
| uncertain instant in [e₁, l₁] (`uncertain-instant`) | start window [e₁, l₁], no end, `instant` | **never yes** (silent everywhere): an uncertain instant never implies validity throughout its window | inside [e₁, l₁]: **possible**. Outside: silent |
| explicitly empty interval [s, s) (`empty-interval`) | start = end = s, `stated`. Written only by an explicit end equal to the start. The 40 ambiguous and 4 owner-decided records, and every record not migrated, stay in this form | at no time: silent before s, "no longer holds" from s (as before) | silent before s, excluded from s |
| bounded interval [s, e) (`bounded-interval`) | start, end, `stated` | s ≤ t < e: yes. t ≥ e: no. t < s: silent | established, or possible inside an uncertain start or end window |
| unknown end (`open-unknown`) | start, no end, `unknown` | silent from s | possible only inside the start window |
| until-superseded end (`open-until-superseded`) | start, no end, `until-superseded` | yes from s until superseded | established from s |

A denial says "does not hold" where the positive form would say "holds", and nothing elsewhere. So a denied certain
instant is "no" at s and silent elsewhere.

## Ordering (`certainly_before`)

| Case | Result | Owner |
|---|---|---|
| an instant against anything | ordered by its start, exactly as its pre-DI-33 form [s, s) was ordered. A migration therefore changes no ordering involving the migrated record | DI-33 (unchanged behaviour) |
| an equal-ended interval [s, s), on either side | **as before DI-33** (ordered by its endpoints). D-33-D (an explicitly empty interval cannot establish ordering) is **not applied here** | **DI-36** |
| interval end = instant (`[a, 12)` against 12) | established | unchanged |
| instant = interval start; two instants at the same time; strict order for uncertain instants; unknown and until-superseded ends | as before DI-33 (for example, 12 against `[12, …)` is True) | **DI-36**: not changed here |

**Separation from DI-36.** No ordering result changes in DI-33. An instant's ordering equals what its pre-DI-33
representation gave, so a migration changes no ordering. D-33-D is an ordering correction: the design assigns its
reader changes to DI-36 (di33-design.md §7, decisions.md: "`before` and every ordering reader (DI-36)"), so it is not
applied here. A first implementation applied it inside `certainly_before`; the full suite showed that it changed the
ordering of records DI-33 must leave unchanged (the 40 ambiguous and 4 owner-decided records stay [s, s), and the
frozen E2 loader writes [s, s) explicitly), so it was withdrawn before any push. DI-36 must apply D-33-D together
with a decision about records that are [s, s) only because their provenance is ambiguous. No representation-dependent
ordering behaviour was found that cannot be separated from DI-36, so no scope decision was needed.

## Writers

| Writer | Without an end | With an explicit end |
|---|---|---|
| `WorldModel.attest(..., instant=True)` | an instant at `start` (an exact time or a window). Needs a start and the `core-0.4-e-instant` module | refused with `instant=True` (an instant has no end). Refused with until_superseded |
| `WorldModel.attest` (no flag) | `unknown`, or `until-superseded` (unchanged) | `stated`, kept as given: an end equal to the start is an explicitly empty interval |
| `account`, and through it `organisation.act_in_office`, `mechanical.replace_part`, `laboratory.take_sample` | **instant** (was [s, s)) | kept as given |
| `qualities.measure` | the activity **and** the reported content are instants (was [s, s), which held at no time: SD-MEA-2) | kept as given. `persists` unchanged |
| `WorldModel.end` | refuses an instant (an instant has no end to add) | — |

On a database without the instant module, a writer that would write an instant **refuses** and names
`upgrade_to_instant()`. It never falls back to [s, s). The contradictory-argument refusals are kept: an end together with
until_superseded, an instant with an end, and an instant without a start.

## Readers that look at extents

| Reader | An instant is read as |
|---|---|
| `explain` (has an initiating event finished by t?) | ending at its start (`occupied_end`), as its [s, s) form did |
| `changes()` | judged at its time and just after it; the change is reported at the instant, never carried to the next boundary |
| `compare_measurements` (SD-MEA-4, do two valid times overlap?) | the closed point [start.earliest, start.latest]: the same instant overlaps, different instants do not, and an instant inside [x, y) overlaps it |

Every other reader goes through `in_interval` / `applicability` (the table above), or is unchanged.
