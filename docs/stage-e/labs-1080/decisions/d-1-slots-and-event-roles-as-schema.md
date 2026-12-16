# D-1: functional-slot and event-role declarations as schema (design investigation)

**Status: design investigation (LABS-1.080 G). No schema change made.** Source: E3 review §6 D-1.
Native inventory §3.7, §3.8, §11.

## 1. Question

Two kinds of constraint are declared today as **string data**:
- **functional slots:** the `functional-slot` entity, with `slot-predicate`, `slot-role` and `value-role` strings
  (`schema/core/core-0.4-a0-slots.tql`);
- **event-role constraints:** the `event-role-constraint` entity, with `constrained-event-type`, `constrained-role`,
  `constraint-kind` and `role-multiplicity` strings (`schema/core/core-0.4-event-roles.tql`).

Python interprets both. Can they become schema (role specialisation, abstract types) or schema functions, generated or
generic?

## 2. Current declarations and the Python that interprets them

**Functional slots:**
- `CORE_SLOTS`: `located-at` (located → place) (`model.py:97`).
- `MODULE_SLOTS` (`model.py:111-113`):
  - `anchored-to` (frame → anchor);
  - `positioned-in` ((frame, positioned) → `@params`);
  - `frame-transform` ((child, parent) → `@params`).
- Profiles declare none today: `Profile.slots` is empty for all three shipped profiles.
- Declared by `declare_slot` (`model.py:643-671`), which checks role names through `core_role` and refuses an invalid
  slot. Read by `slots()` (`:673-692`). Inherited through the Python type lattice (`_constraints`, `:694-698`).
- Rivals are found in Python during judgement (native inventory §3.7: `model.py:1435`), including `@params` slots
  compared by range overlap and rotation equality.

**Event roles:**
- Declared through `Profile.event_roles`:
  - mechanical 0.3: `replacement` patient / fitted, kind `mechanical:one-for-one`, multiplicity `one`;
  - organisation 0.3: `official-act` actor / office / office-context, multiplicity `one`, plus actor with kind
    `organisation:co-signed`, multiplicity `set`.
- Read by `event_role_constraints()` (`model.py:517-534`) and `_event_constraints`.
- Evaluated across admissible accounts in `dynamics.py:761+`, with the kind-scoped override (MP-3).

**Contracts:**
- `reader-contracts.md`:
  - `value_at` / `holds` (the slot conflict rules; DI-19 `constraint_support` "a declared functional slot is schema
    data, so it never adds an entry");
  - `occurrence` §2 roles (ER-1 to ER-5, MP-2/MP-3).
- U-5 (LABS-1.003): an inherited constraint is never weakened.

## 3. Experiments

Script: [d1_slot_schema.py](d1_slot_schema.py). Output: [d1_slot_schema.out](d1_slot_schema.out). The script uses
TypeDB 3.14.1 on the LAB server with disposable `b0-sem-d1-*` databases, which are deleted. It runs on **an existing
database written by the current library** (E1 fixture `temp-1`, 4 stored `located-at` contents), not on new types as
in the audit's E7 Q6.

| Step | TypeQL | Result |
|---|---|---|
| A | `define relation functional-proposition @abstract, sub proposition, relates slot-key @abstract, relates slot-value @abstract;` | ok |
| B1 | `define relation located-at sub functional-proposition;` | `[DEX13] … a different 'located-at sub proposition' is already defined. Try redefine instead?` |
| B2 | `redefine relation located-at sub functional-proposition;` | **ok**, with 4 instances present |
| C1 | `define relation located-at relates located as slot-key, relates place as slot-value;` | **ok** |
| D | a generic `fun slot_rivals($c: functional-proposition) -> { functional-proposition }` (rival = same exact type, same key player, different value) | ok. It returns the 2 record-level rival pairs (both directions), untimed |
| — | library answers before and after (value_at for every located thing at 4 times; `core_role`) | **identical** value answers and `core_role("located-at:located") == "located"`. The only change is `ancestors("located-at")`, which gains `functional-proposition` |
| E1 | `frame-transform` re-parented; `relates child as slot-key, relates parent as slot-key` (a composite key: two roles specialising one abstract role) | ok |
| E2 | a new abstract type with `relates key-part @abstract @card(1..)` and two roles specialising it | ok |
| F1 | a second specialisation of `official-act:official`, which already specialises `event:actor` | **`[DEX19] … a different 'official-act relates official as actor' is already defined`**: one role has one parent role |
| F2 | `relation single-actor-event @abstract, sub event, relates sole-actor as actor;` | **`[SVL14] Abstract type 'single-actor-event' must have an abstract supertype, but it has 'event'`** |

## 4. Design options

### 4.1 Functional slots

**Option S-b: role specialisation through an abstract `functional-proposition` (schema-first).**

```typeql
define
relation functional-proposition @abstract, sub proposition,
  relates slot-key @abstract @card(1..), relates slot-value @abstract;
redefine relation located-at sub functional-proposition;
define relation located-at relates located as slot-key, relates place as slot-value;
redefine relation anchored-to sub functional-proposition;
define relation anchored-to relates frame as slot-key, relates anchor as slot-value;

fun slot_rivals($c: functional-proposition) -> { functional-proposition }:
  match $c isa! $t; $d isa! $t;
    $c links (slot-key: $k, slot-value: $v1); $d links (slot-key: $k, slot-value: $v2); not { $v1 is $v2; };
  return { $d };
```

Properties and limits of S-b:
- The declaration *is* the schema. Inheritance comes from TypeDB's own subtyping (U-5 "never weakened" holds
  structurally, because a subtype cannot drop its parent).
- The `functional-slot` entity, `declare_slot` validation, `slots()` and `_constraints` become unnecessary for
  role-valued slots.
- **Composite keys** (`positioned-in`, `frame-transform`) work: E1 and E2 above. But the generic rival function then
  needs *set equality* of the key players, that is, two double negations. That is heavier than the per-slot form, and
  it is affected by TL-P-1 (composed functions panic) when nested in a judgement function. Not yet tested here.
- **`@params` values** (positions, transforms) are not roles. They need arithmetic comparison (range overlap, rotation
  equality), so these two slots stay **per-slot functions** in any case (S-a).
- **A type can carry only one slot.** One parent type gives one `slot-key` / `slot-value` pair. Today a type "may
  declare several" (`declare_slot` docstring). No current type does, but a profile would lose that ability.
- The rival function is **record-level**. Judgement (time, acceptance, world, perspective) still wraps it, in Python
  today and in the native `judged` functions (B1) later. TL-7 rules out storage-level enforcement (`@card(0..1)` on
  `plays located-at:located` counts every stored relation).

**Option S-a: a generated per-slot function at install time.**

`fun located_at_rivals($c: located-at) -> { located-at }` (the audit's E3 `slot_conflicts`), written by the module or
profile schema file.
- It handles composite keys and `@params` arithmetic directly.
- There is no type-hierarchy change. The string entity can remain, as documentation, or be dropped.
- Inheritance must be encoded by generating functions over the parent type, which `$c isa located-at` already
  covers for subtypes.

**Option S-c: keep the data, store scoped labels; one generic function over `label()`.** Audit E8 shows this works
for role-valued slots. It works around TL-2, which forbids string → type: the function compares
`label($role) == $slot-role`. It is the smallest change, but the declaration stays data and `@params` is still not
covered.

### 4.2 Event-role constraints

- **Role specialisation is blocked.** A profile role already specialises its core role
  (`official-act relates official as actor`), and a role has exactly one parent (F1, `[DEX19]`).
- **An abstract marker subtype is blocked.** `event` is concrete, and an abstract subtype needs an abstract supertype
  (F2, `[SVL14]`). A *concrete* intermediate type (`single-actor-event sub event`) with `redefine official-act sub
  single-actor-event` is possible (like B2), but:
  - it cannot express a **kind-scoped** constraint (MP-3: the co-signed `set` override applies only when the
    description is classified with `organisation:co-signed`, which is data, not type);
  - it cannot express per-role multiplicity differences within one type.
- **Option E-a (recommended): one function per declared constraint, installed by the profile's schema file.**
  Native inventory §3.8 sketch:

  ```typeql
  fun official_act_actor($e: official-act, $w: world, $p: particular, $k: datetime-tz)
      -> { particular, string }:       # player, status: agreed / disputed / missing
  ```

  The multiplicity and the kind override are inside the function body. The `event-role-constraint` entity stays as a
  **manifest**, because export, compatibility and the `constraint_support` evidence read it, but it is no longer
  interpreted.
- **Option E-c:** scoped labels plus a generic function (as S-c). This is viable for unconditional roles only.

## 5. Python validation removed

| Removed | S-b | S-a | S-c | E-a |
|---|---|---|---|---|
| `declare_slot` role validation (`model.py:655-664`) | yes (TypeDB refuses a specialisation of a non-existent role) | partly (generator still validates) | no | n/a |
| `slots()` / `_constraints` lattice walk | yes, for role slots | yes | no | n/a |
| rival detection in judgement | moves to the native function | moves | moves | n/a |
| `event_role_constraints()` interpretation, `dynamics.py:761+` | n/a | n/a | n/a | moves to the profile function. The account-comparison report stays Python |

## 6. Effect on existing databases and migration

- **S-b** is a core schema change (`redefine … sub`, plus role specialisation).
  - Experiment B2/C1 shows it commits on a populated database and leaves the library's answers unchanged.
  - The changed schema facts (supertypes and role parents) make the compatibility gate's `LIBRARY_FACTS` comparison
    fail for the old module version, so it must ship as a **new core module version**, applied by the SQ-4 upgrader.
  - `ancestors()` changes, so every Python `is_a` / `ancestors` user must treat `functional-proposition` as
    transparent. `CORE_LABELS` must **not** treat `slot-key` as a core role name; otherwise `core_role` of a future
    profile slot type would report `slot-key` instead of its own role.
- **S-a / E-a:** additive functions in module or profile files. `upgrade_profile` must admit functions; today it
  admits only cardinality widening (MP-1). The gate's opaque-extension check must accept profile functions (see D-4).
- **The string entities:** keep them for one release as a manifest, then drop them by a module version.

## 7. TypeDB limitations involved

- **TL-2** (no string → type): it is the reason the data form needs either Python or scoped `label()` comparisons
  (S-c, E-c).
- **TL-6** (no composite keys): composite slot keys need set-equality negation, not a key.
- **TL-7** (`@card` counts stored instances): slots cannot be storage constraints, under any option.
- **TL-P-1** (panic on composed functions): a generic `slot_rivals` composed into `judged` must be tried on the crash
  server before adoption.
- New, reproduced here (TypeDB 3.14.1): **one parent per role** (`[DEX19]`), and an **abstract subtype needs an abstract
  supertype** (`[SVL14]`). These constrain event-role design, not slots.

## 8. Recommendation and open points

**Recommendation.**
- **Functional slots:** S-b for the two role-valued slots (`located-at`, `anchored-to`), and S-a, generated functions,
  for the two `@params` slots.
  - This is feasible on existing data (B2, C1) and gives schema-level semantics where TypeDB can express them.
  - Precondition: a crash-server test of the generic function composed into the native judgement (TL-P-1).
- **Event roles:** E-a, profile-installed functions with the entity kept as a manifest. Role specialisation and
  abstract markers are blocked (F1, F2), and kind-scoped overrides are data-dependent.
- Sequence both after B1 (the native judgement core), because the functions are only useful inside it.

Owner points:
1. Accept that a type can carry at most one role-valued slot under S-b (U-5 currently allows several)? Or keep S-a
   for every slot for uniformity?
2. Profiles would declare slots by schema (`sub functional-proposition`) instead of `Profile.slots`. This is a public
   profile-authoring change (native inventory §11, U-5).
3. Is the event-role manifest entity part of the public schema contract (export, evidence), or internal?
