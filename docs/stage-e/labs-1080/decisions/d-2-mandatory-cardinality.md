# D-2: mandatory roles and attributes as `@card(1..1)` (design investigation)

**Status: design investigation (LABS-1.080 G). No schema change made.** Source: E3 review §6 D-2.
Native inventory §8 (E7 Q10, Q10c).

## 1. Question

Several record fields are mandatory by contract but optional in the schema:
- an attestation's stance, polarity, basis, end basis and recording time;
- an acceptance's verdict;
- a world's kind;
- every non-optional role of a proposition type.

Today they hold only because the library's writers always supply them. Should the schema say so with `@card(1..1)`?

## 2. Affected contracts and code

**Contracts:**
- `benchmark/e2/spec/reader-contracts.md` §0.2 (the attestation fields every reader relies on).
- SD-CORE-1 / CC-17 (`docs/readers/compatibility-notes.md`): a question without a mandatory role is malformed.

**Schema:** `schema/core/core-0.3.tql`. Cards are declared only on attestation roles, supersession, acceptance and
`same-as` (lines 102, 117, 124, 129). Owned attributes and other proposition roles use the TypeDB defaults.

**Code that supplies or assumes the fields:**
- `model.attest` (`model.py:904-990`) always writes stance, polarity, basis, end-basis and recorded-at.
- `mandatory_roles` / `check_complete` (`model.py:620-635`) and `OPTIONAL_ROLES` (`model.py:99-101`) refuse
  **questions** only.
- Nothing refuses an incomplete **write**.

## 3. Evidence

**The library stores incomplete content today.** Script:
[d2_library_incomplete.py](d2_library_incomplete.py). Output: [d2_library_incomplete.out](d2_library_incomplete.out).
- `wm.attest("w", "part-of", {"part": "bolt"})` succeeds (`att:…`), and so does `classified-as` without `class`.
- One `part-of` without a whole is stored.
- The only question that could address it, `holds('w','part-of',{part: bolt})`, is refused with
  `IncompleteContentError`.

So the write creates a record that no contract question can ever read, though listings and full loads still see it.

**The constraint is feasible on current data.** Script: [d2_card_constraints.py](d2_card_constraints.py). Output:
[d2_card_constraints.out](d2_card_constraints.out).
- The constraint text is **generated from the library**: `mandatory_roles` for every proposition type installed, plus
  the five attestation attributes, acceptance verdict and recorded-at, supersession recorded-at, and world kind. That
  comes to 41-43 role constraints, depending on the profiles. `same-as` and `connected-to` are skipped because they
  already have cards.
- It was applied as one `define` on LAB databases loaded from five E2 fixtures: `e2-x-proc-1`, `e2-m-calib-1`,
  `e2-f-workshop`, `e2-c-plant` and `e2-x-plant-1`.
  - The schema commit is **ok** on all five, with the data present.
  - Library writes and reads still work afterwards (`holds` gives ASSERTED).
  - A bare attestation is refused: `[CNT5] Constraint '@card(1..1)' has been violated: found 0 instances … [DVL10]`.
  - A `part-of` without its whole is refused (`[DVL11]`).
- The retained server was checked read-only: **0 instances** in any of the 14 retained databases would violate any of
  the constraints.

## 4. Design options

**Option A: `@card(1..1)` in the module schema (recommended).**

```typeql
define
relation attestation owns stance @card(1..1), owns polarity @card(1..1), owns basis @card(1..1),
  owns end-basis @card(1..1), owns recorded-at @card(1..1);
relation acceptance owns verdict @card(1..1), owns recorded-at @card(1..1);
relation supersession owns recorded-at @card(1..1);
entity world owns world-kind @card(1..1);
relation part-of relates whole @card(1..1), relates part @card(1..1);
relation classified-as relates classified @card(1..1), relates class @card(1..1);   # context stays @card(0..1)
# … one line per mandatory role, generated from mandatory_roles (d2_card_constraints.out lists all of them)
```

Notes on Option A:
- The upper bound must copy the role's existing upper bound. For a role that already allows several players, use
  `@card(1..)`, not `(1..1)`, so that no existing multi-player write is narrowed.
- Event types stay unconstrained, because their roles are governed by event-role constraints (D-1).
- Optional roles (`OPTIONAL_ROLES`) stay `@card(0..1)`.

**Option B: a validation function** (`fun incomplete_contents() -> { proposition }`) checked after writes. This is
weaker than Option A: it is not enforced at commit, and it still has to be called. Its only use is to report legacy
violations before Option A is applied.

**Option C: keep Python only, adding `check_complete` to the writers.** This closes the write gap but keeps the rule
outside the schema, against the architectural objective.

## 5. What Python validation each option removes

| Validation | A | B | C |
|---|---|---|---|
| "the writer supplied stance / polarity / basis / end-basis / recorded-at" (implicit in `attest`) | made a schema guarantee, so any client, not only this library, is held to it | reported only | unchanged |
| incomplete content on write (absent today) | enforced by TypeDB | reported | Python check added |
| `check_complete` on questions | **stays**: it refuses a malformed question before any query and gives the contract's error (`IncompleteContentError`). TypeDB cannot refuse a `match` | stays | stays |
| readers' defensive handling of a missing stance/basis | can be removed | no | no |

## 6. TypeDB limitations involved

- **TL-7** (`typedb-limitations.md`, "`@card` counts stored instances"): it does **not** block D-2. These are
  per-instance cardinalities (each attestation has one stance, each `part-of` has one whole), independent of time,
  world or acceptance, so storage-level counting is exactly the intended meaning. TL-7 blocks only *functional slots*
  ("one location at a time"), which are judgement-time rules (D-1, D-4).
- **TL-6** (no composite keys): not involved.
- **TL-2**: not involved.
- **Commit-time behaviour.** A `define` that adds `@card(1..1)` is refused when a stored instance violates it. This is
  E7 Q10c, reproduced here as the bare attestation. Migration must therefore check first (§7).

## 7. Effect on existing databases and migration

- New databases get the cards in the module schema. This is a new core module version, so the compatibility gate
  registry (`compatibility.py:93-111`) and `LIBRARY_FACTS` change.
- Existing databases need an upgrade step (`upgrade_to_mandatory`, inside the SQ-4 upgrader) that:
  1. runs Option B's query read-only and refuses, naming the offending records, if any exist;
  2. applies the generated `define` in one schema transaction;
  3. records the module.

  The retained databases have 0 violations (§3), so the upgrade would succeed on all of them.
- Profiles: profile modules declare cards for their own new mandatory roles. `install_profile` already rejects
  non-additive schema, so the gate's opaque-extension check must accept cards on the profile's own types.
- Compatibility gate: a database without the new module stays readable by the old rules (an older generation, under
  SQ-4 P-1/P-2).

## 8. Recommendation and open points

**Recommendation:** Option A, as a core module version plus an upgrade step with a pre-check. Keep `check_complete`
for questions.
- It is feasible now: the commit succeeds with data present, and there are 0 retained violations.
- It closes a real gap: the library writes unaddressable content.
- It is the clearest case of "schema-level semantics first".

Owner points:
1. Should the gap be closed in the writers too (`attest` calling `check_complete`), so that the error message is the
   contract's own and not `[CNT5]`? This is recommended in addition to Option A, because a refused commit is a poor
   API message.
2. Should `recorded-at` on attestations be mandatory even for imported data? The answer is yes if import goes through
   `attest`.
