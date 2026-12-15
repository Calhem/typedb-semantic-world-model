# TypeDB 3.14.1 limitations found by the native-semantics audit (tag `nat`)

Server TypeDB 3.14.1, Python driver 3.14.0. Every entry was observed in a disposable database `wm-e3a-nat-<n>` loaded
with `<repo>/docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql`. Scripts and verbatim outputs are in
`nat-experiments/` (this directory's sibling). Reproduce any entry with
`WM_REPO=<main checkout> nat-experiments/run.sh <script>` (takes the `e3a-nat` TypeDB lock, writes `<script>.out`).
"Workaround" says how the audit's native designs avoid the limitation.

Severity for USWM: **blocking** (prevents a fully native version of a semantic operation), **friction** (costs a
rewrite, not capability), **design fact** (by design; constrains schema choices).

---

## TL-1 `min`/`max` built-ins do not accept datetimes (friction)
- **Description.** The expression built-ins `min(a, b)` / `max(a, b)` reject `datetime-tz` arguments; they work on
  doubles. Needed for the tightest knowledge limit along a world lineage.
- **TypeQL.** `match $a isa attestation, has valid-from-earliest $s, has valid-to-earliest $e; let $m = min($s, $e);`
- **Observed.** `[CEX12] Built-in function 'std::math::min' cannot be applied to arguments of type 'datetime-tz'.
  Caused: [QUA3] Error inferring correct expression types. Caused: [QEX8] Error analysing query.`
  (control: `let $m = min(1.0, 2.0);` returns `1.0`.)
- **Reproduction.** `run.sh exp0_probes` (P5b, P5c).
- **Workaround.** Two-branch disjunction: `{ $a < $b; let $m = $a; } or { $a >= $b; let $m = $b; };` (used in
  `exp1b_lineage.py` `visible_atts`). `reduce $m = max($x);` over a stream of datetimes works (P3).

## TL-2 A type cannot be obtained from a string value (friction: the opposite direction works)
- **Description.** A type variable can only be bound by a label literal, so a function cannot turn stored strings such
  as `slot-predicate "located-at"` or `constrained-role "actor"` into a type or role. A type variable also cannot be
  compared with a string attribute directly. The opposite direction exists: `label($t)` returns a type's label as a
  string (E7 Q3c), and role labels come back scoped (`located-at:located`, E8).
- **TypeQL.** `match let $n = "located-at"; $t label $n;` and
  `match $t label located-at; $s isa functional-slot, has slot-predicate $p; $p == $t;`
- **Observed.** `[TQL03] TypeQL Error: There is a syntax error parsing error: expected identifier Near 1:38:
  --> match let $n = "located-at"; $t label $n; ^` and
  `[REP1] The variable 't' cannot be declared as both a 'AttributeOrValue' and as a 'Type'.`
- **Reproduction.** `run.sh exp0_probes` (P6), `run.sh exp7_design` (Q3b, Q3c).
- **Workaround.** Compare in the other direction with `label()`: one generic slot function works once the slot
  data stores scoped role labels (E8: unscoped names find nothing, scoped labels find exactly the rivals); or generate one function per declaration at
  install time, or move the declaration into the schema (role specialisation, E7 Q6).

## TL-3 No `sqrt`, `erf`, `atan2` and no string `concat` (blocking for trigonometric/statistical reporting)
- **Description.** The expression language has arithmetic and `abs`, `round`, `floor` (E7 Q4b) but no square root,
  error function, arctangent or string concatenation.
- **TypeQL.** `match let $x = sqrt(2.0);` / `let $x = erf(1.0);` / `let $x = atan2(1.0, 1.0);` /
  `let $s = concat("a", "b");`
- **Observed.** `[REP4] Could not resolve function with name 'sqrt'.` (likewise `'erf'`, `'atan2'`, `'concat'`).
- **Reproduction.** `run.sh exp7_design` (Q3, Q4, Q4d).
- **Workaround.** Compute `coverage_level` (erf) at write time (already stored); compare angles without them
  (`|v|^2 <= tan^2(tol/2) w^2` for quaternion separation); report angles from Python; build keys in Python.

## TL-4 Value-carrying recursion over a cyclic graph does not terminate (blocking for native chain resolution)
- **Description.** Entity-only recursive functions terminate on cycles (set semantics: `frames_linked`, E2 `reach`).
  A recursive function that *computes values* per hop (here: composed transforms) produces a new answer on every trip
  round the cycle, so on a cyclic frame graph the answer stream is unbounded.
- **TypeQL.** `pose_in` in `exp7_design.py` (Q7) evaluated after adding a frame transform `f3 -> f0` that closes a
  cycle: `match ...; let $x, $y, $z, $w, $i, $j, $k in pose_in($c, $root); limit 50;`
- **Observed.** `50 answers in 163 ms; distinct x: 50` (every answer a different pose; only `limit` stops it). On the
  acyclic chain the same function is exact: max abs difference 0.0 against `spatial.Transform`, 46.7 ms (Q7).
- **Reproduction.** `run.sh exp7_design` (Q7, Q8). The unlimited query was deliberately not run.
- **Workaround.** A hop-count argument decremented per recursion (`$n > 0`, E0 P10 shows integer arithmetic in
  recursion) bounds it, but simple-path enumeration (no repeated frame) still needs path values (TL-5): chain
  agreement across cycles stays in Python.

## TL-5 No list values (blocking for returning paths and routes)
- **Description.** A list literal cannot be bound to a variable in a `let`; functions cannot return a path or route.
- **TypeQL.** `match let $l = [1, 2];`
- **Observed.** `[REP1] The variable 'l' cannot be declared as both a 'ValueList' and as a 'Value'. Caused: [CEX20]
  Error building expression reprentation. Caused: [QUA3] Error inferring correct expression types.`
- **Reproduction.** `run.sh exp7_design` (Q4c).
- **Workaround.** Return edges (hop, step) as rows and assemble paths in Python (frame chains, provenance routes,
  `changes` segments).

## TL-6 No composite keys and no uniqueness of role players (design fact; affects content identity)
- **Description.** `@key`/`@unique` apply to single owned attributes. There is no key over several attributes or
  role players, `@unique` is not allowed on `relates`, and two relations with identical players are both stored.
- **TypeQL.** `define relation pair-test, relates l, relates r, owns name @key(l, r);`;
  `define relation pair-test2, relates l @unique;`; two `located-at (located: $x, place: $pl)` inserts.
- **Observed.** `[TQL03] ... expected annotation Near 2:56`; `[ANN5] Annotation '@unique' is not supported for
  relates.`; second insert committed, `count` = 2 (E7 Q2).
- **Reproduction.** `run.sh exp0_probes` (P7, P7b), `run.sh exp7_design` (Q2).
- **Workaround.** The current one: canonical key string computed by the client and held as `@key` (keys.py).
  `put` is not a substitute: it matches a pattern, so `put` of a `has-quality` without the optional `value` role
  found the existing content *with* a value (count stayed 1, E7 Q1), which violates exact content identity (SD-CORE-1).

## TL-7 `@card` constraints count stored instances only (design fact; functional slots cannot be storage constraints)
- **Description.** Cardinality on `plays`/`owns`/`relates` is checked against every stored instance, independent of
  validity time, world, acceptance or polarity. USWM's functional slots (one location at a time, per world and
  perspective) are therefore judgement-time constraints, not storage constraints.
- **TypeQL.** `define physical-object plays located-at:located @card(0..1);` with one object located twice (at
  different times).
- **Observed.** `[CNT5] Constraint '@card(0..1)' has been violated: found 2 instances. Caused: [DVL12] Instance [...]
  of type 'physical-object' violated constraint for playing role type 'located-at:located'.`
- **Reproduction.** `run.sh exp0_probes` (P8).
- **Workaround.** Conflict functions (`slot_conflicts`, E3; generic `slot_rivals`, E7 Q6; data-driven, E8).

## TL-8 Struct values are definable but could not be written (friction; unverified beyond two syntaxes)
- **Description.** `struct` definitions and struct-valued attributes are accepted by `define` (E0 P2, P2b; E7 Q5), but
  the two literal forms tried for inserting a struct value fail to parse. Structs were considered for uncertain
  windows (`earliest`, `latest`).
- **TypeQL.** `insert $x isa world, has wm-id "w2", has probe-window window { earliest: 2026-01-01T00:00:00Z };`
  and `insert $x isa attestation, has probe-window { earliest: ..., latest: ... };`
- **Observed.** `[TQL03] ... expected PLUS, MINUS, TIMES, DIVIDE, POWER, MODULO, or NAMESPACE_SEP Near 1:81` and
  `[TQL03] ... expected comparator, expression_base, or var Near 1:44`.
- **Reproduction.** `run.sh exp7_design` (Q5).
- **Workaround.** Keep scalar attributes (`valid-from-earliest` etc.), as today. Low impact.

## TL-9 Variable naming rules across disjunction branches (friction)
- **Description.** A variable reused in two branches of a disjunction inside a function fails type checking unless it
  is the output, and a value assigned in one branch cannot be bound by a function call in another; each branch needs
  its own names. The project already records the first as REP44 (`<repo>/schema/core/core-0.4-a2.tql:5`).
- **Observed.** `[REP44] The variable 'se' must be bound to a value before it's used. Caused: [FRP4] Function pattern
  contains an error.` (first version of `inside`, `exp1_holds.py`) and `[CEX18] The variable 'kl' cannot be assigned
  to, as it was already assigned in a previous stage.` (first version of `visible_atts`, `exp1b_lineage.py`).
- **Reproduction.** Rename `$ie/$il` back to `$se/$sl` in the instant branch of `inside` (`exp1_holds.py`), or
  `$kl0` back to `$kl` in `visible_atts`, and run the script.
- **Workaround.** Distinct names per branch; bind function outputs to a fresh variable and `let $kl = $kl0;`.

## Performance note (not a limitation; recorded because it decides feasibility)
Small-data timings, single client, laptop, wm-e3a databases: `judged` for all 30 contents of one world in one query:
median 262 ms (E1); recursive `same_class` for 10 names: median 7.7 s, max 31.9 s (E2); the native set of 6
queries per question context: median 2137 ms vs Python median 605 ms (E3). The identity closure as written
(`reach` recomputing `judged` for every link at every recursion step) is too slow; tabling across recursive calls is
not something the query author controls in 3.14.1. A native port needs a cheaper link function (e.g. a non-recursive
`link_state` materialised per query with given rows) and measurement on the E3 baseline worlds before adoption.
