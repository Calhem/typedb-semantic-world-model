# D-4: attested constraints as profile schema functions (design investigation)

**Status: design investigation (LABS-1.080 G). No schema change made.** Source: E3 review §6 D-4. Native inventory
NI-21, NI-22, §11 item 4.

## 1. Question

An **attested constraint** is a constraint that is itself claimed content, judged like any other content. Today there
is one: the organisation profile's exclusive office. Where `exclusive-office(office, context)` is established at t,
`office-holding(class = office, context)` has at most one `classified` holder.

The constraint is declared in a **Python object** (`AttestedConstraint`, `<repo>/src/worldmodel/judgement.py:47-56`;
`EXCLUSIVE_OFFICE`, `organisation.py:41-42`) and enforced in Python:
- `_attested_scopes`, `judgement.py:293`;
- `_attested_conflicts`, `:303-332`;
- `_judge_constraints`, `:334+`;
- `_scope_rivals`.

The database does not know its own constraint. Should a profile's schema file declare it as a function?

## 2. Affected contracts and code

**Contracts:**
- `benchmark/e2/spec/reader-contracts.md` SD-CORE-3 (line 210).
- `facts_about` / `holds` `constraint_support` (lines 280, 299, 342: "one entry per applied attested constraint",
  [E] DI19 §1).
- `office_holders` (choice A: judgement before the attested constraint; NI-24).
- LABS-1.036: the constraint applies only where its own judgement is ESTABLISHED, and is never applied recursively.

**Code:**
- `judgement.py:284` `parse_scopes`, `:293-332`, `:369`, `:438`;
- `model.py:1476` (the `value_at` refusal when only attested scopes exist);
- `dynamics.py:401`;
- `organisation.py:122-167` (`_constraint`, `_appointments`, `office_holders`, `offices_of`);
- the compatibility gate `compatibility.py` (profile modules: additive schema only; functions not yet admitted for
  profiles).

## 3. Current behaviour and evidence

- **Not declared in TypeDB.** `schema/profiles/organisation/organisation-0.1.tql:13` says no functional slot is
  declared, because "exclusivity is the attested constraint below". The only trace in the database is the
  `exclusive-office` relation type. Which content it constrains, by which keys and which value role, exists only in
  `EXCLUSIVE_OFFICE`. A non-Python client reading the database cannot know that two office holdings conflict.
- **Native feasibility.** The audit's E3 pattern (NI-22) matched the production reader on the conflict sets (640/640,
  native inventory §3.10), with `excluded_by` taking players rather than a stored content. The constraint function
  itself needs the native `judged` function, both for the constraint (applies only if ESTABLISHED) and for the rivals.
- **TL-P-1.** Composed native functions (identity closure composed with judgement) made the server panic in the
  py-independent pilot (`py-independent-matrix.md` PI-05b: "not run: TL-P-1", 3/3 attempts). A constraint function
  composed with `judged` is the same shape, so it must be proven on the crash server first.

No new experiment was run for D-4. It depends on B1 (the native judgement core), and running a composed function
outside the crash server is forbidden by the session rules.

## 4. Design options

**Option C-a: a profile schema function per attested constraint (recommended target).** This goes in
`schema/profiles/organisation/organisation-0.4.tql`:

```typeql
define
fun exclusive_office_rivals($c: office-holding, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz)
    -> { office-holding, exclusive-office }:
  match
    $c links (class: $o, context: $x, classified: $h1);
    $d isa office-holding, links (class: $o, context: $x, classified: $h2); not { $h1 is $h2; };
    $e isa exclusive-office, links (office: $o, context: $x);
    let $je in wm_judged_at($e, $w, $p, $k, $t); $je == "holds";        # applies only where ESTABLISHED (LABS-1.036)
    let $jd in wm_judged_at($d, $w, $p, $k, $t); $jd == "holds";
  return { $d, $e };
```

Notes on C-a:
- Identity (same-as classes) wraps players through the native identity function. Without it, the function is exact on
  stored ids, like the E3 prototype.
- `wm_judged_at` is the core's judgement function (B1) with **no attested constraints of its own**. That implements
  "never recursively" by construction.
- The Python side keeps a **manifest**: constraint type, constrained type, key pairs and value role, read from the
  module record or a schema comment. It uses the manifest to build `constraint_support` (the contract's report shape)
  and `office_holders` choice A.

**Option C-b: generic attested constraints over a declared shape.** An abstract `attested-constraint` relation, with
`key-part` / `value-part` role specialisation as in D-1 S-b, and one generic rival function. This is blocked in
practice:
- `exclusive-office` relates `office` and `context`, while the constrained `office-holding` uses `class`, `context`
  and `classified`. The correspondence between the constraint's roles and the constrained content's roles ("office
  is class") is a mapping between two relations' roles, and TypeQL cannot state it in the schema.
- It would need data or TL-2-blocked string → role conversion.

**Option C-c: data manifest plus a generic `label()` function** (like D-1 S-c). The mapping is stored as scoped label
pairs, and one function joins through `label($r)`. This works around TL-2, but the constraint stays data, and the
function is complex (variable role labels on both relations).

## 5. Python validation and logic removed

| Removed / moved | C-a | C-c |
|---|---|---|
| `AttestedConstraint` scope objects as the *authority* | yes (become a manifest) | yes (become data) |
| `_attested_scopes`, `_attested_conflicts`, `_scope_rivals` grouping and rival detection | move to the function | move |
| `_judge_constraints` (judging the constraint content) | moves into the function's `wm_judged_at` | moves |
| `constraint_support` assembly, choice-A presentation (`without_attested`, `attested_conflict`) | **stays Python** (report shape) | stays |

## 6. Effect on existing databases and migration

- **Profile version bump** (organisation 0.3 → 0.4), adding a function to its schema file.
  - `upgrade_profile` currently admits only cardinality widening (MP-1, `profiles.py:396-410`), so it must also admit
    **adding functions**.
  - The compatibility gate's `LIBRARY_FACTS` must include profile functions.
  - The opaque-extension check (user extensions) must accept functions that a profile declares (native inventory §11
    item 4).
- **Existing databases** (`wm-reference-organisation` at 0.1; the probe databases at 0.2 and 0.3, per SQ-4) are
  upgraded by the SQ-4 upgrader. No data changes, because the `exclusive-office` attestations are already stored.
- **Contracts:** none change. Same answers, by construction (the E3 regression standard: the E2 office questions and
  the `constraint_support` gold).

## 7. TypeDB limitations involved

- **TL-2** (no string → type or role): it blocks C-b and C-c's clean form, and it is why each constraint needs its own
  function.
- **TL-7** (`@card` counts stored instances): exclusivity at a time under acceptance cannot be `@card(0..1)` on
  `plays office-holding:classified`, because several holders over time is normal. This rules out storage constraints.
- **TL-6** (no composite keys): the constraint key (office, context) is matched in the function, not keyed.
- **TL-P-1** (panic on composed functions): the main risk. C-a composes `wm_judged_at` twice per row.

## 8. Recommendation and open points

**Recommendation:** C-a, as the pattern for every profile-defined attested constraint. It should be sequenced:
1. after B1 delivers `wm_judged_at` and a TL-P-1-safe composition shown on the crash server;
2. with the gate and `upgrade_profile` extended to admit profile functions;
3. with the Python `AttestedConstraint` kept only as the report manifest.

Until then the current Python remains the reference implementation. Do not move the declaration without the
function, because a declaration that nothing enforces natively is worse than today.

Owner points:
1. Admit functions in profile modules: a public profile-authoring capability, with the compatibility gate checking
   them as library facts. Is it approved in principle?
2. Should the manifest (key pairs, value role) live in the schema (a comment the exporter parses, or an annotation-like
   naming convention) or in the module record? It is needed for `constraint_support` and the export.
3. Does a generated function per constraint, as opposed to a hand-written one in the profile file, need to be
   supported for user profiles?
