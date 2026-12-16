## 4. Language and engine items TL-1 to TL-9 and TL-P-2, TL-P-3 (re-verified on 3.14.1)

**How these were checked.**
- Every item was re-run on 2026-12-15 against the lab server, TypeDB CE 3.14.1 with the same image digest, over HTTP.
- Each item has a self-contained probe: `repro/<id>/probe.tqlx`, a small schema, data and queries.
- Each probe's verbatim output is in `repro/<id>/result-3.14.1.txt`.
- Run any probe with `python3 -I tools/probe.py --url http://127.0.0.1:8000 repro/<id>/probe.tqlx`. It creates a
  database, runs the steps and deletes the database.

**Classification terms.**
- Classes: *engine defect*, *language limitation*, *performance problem*, *query-formulation issue*,
  *documentation gap*.
- Status: CONFIRMED defect, or NEEDS ENGINEERING CLARIFICATION (by design? planned?).

**USWM.** USWM is the project: a bitemporal, multi-perspective world-model ontology. It aims to run its semantics
(acceptance, supersession, validity intervals, identity closure, functional slots, frames, measurement) as TypeDB
functions.

### TL-1 `min`/`max` built-ins reject `datetime-tz`
- **Minimal TypeQL:** `match $w isa window, has from-t $s, has to-t $e; let $m = min($s, $e);`, where `from-t` and
  `to-t` are `datetime-tz`.
- **Expected:** the earlier of the two instants. Datetimes are totally ordered, `<` works on them, and
  `reduce $m = min($x)` over a stream of datetimes works.
- **Actual:**
  `[CEX12] Built-in function 'std::math::min' cannot be applied to arguments of type 'datetime-tz'. [QUA3] Error inferring correct expression types.`
  - Controls: `min(1.0, 2.0)` gives `1.0` and `min(1, 2)` gives `1`.
- **Workarounds, both verified:**
  - `{ $s < $e; let $m = $s; } or { $s >= $e; let $m = $e; };`
  - `reduce $m = min($x);` over a stream.
- **USWM impact:** low. Knowledge limits along a world lineage need the tightest bound; the disjunction costs one
  extra branch per use.
- **Classification:** language limitation (an inconsistency between the scalar built-in and the reducer).
  Severity: low.
- **Status:** NEEDS CLARIFICATION. Is the scalar `min`/`max` meant to be numeric only?

### TL-2 A type variable cannot be bound from a string value
- **Minimal TypeQL:**
  - `match let $n = "located-at"; $t label $n;`
  - `match $t label located-at; $s isa slot-decl, has slot-predicate $p; $p == $t;`
- **Expected:** USWM stores declarations as data (`slot-predicate "located-at"`). It would like a generic function
  to reach the type those strings name.
- **Actual:**
  - First query: `[TQL03] ... parsing error: expected identifier Near 1:38`.
  - Second query: `[REP1] The variable 't' cannot be declared as both a 'AttributeOrValue' and as a 'Type'.`
- **The opposite direction works.** `let $l = label($t); $p == $l;` matches, and role labels come back scoped
  (`located-at:located`).
- **Workaround:** compare with `label($t)`, store scoped role labels, or generate one function per declaration.
- **USWM impact:** medium. Generic data-driven slot functions work only through `label()`.
- **Classification:** language limitation, probably by design (types are bound statically). Severity: low.
- **Status:** NEEDS CLARIFICATION. Confirm that string-to-type lookup is intentionally unsupported, and that
  `label()` comparison is the supported idiom (documentation).

### TL-3 Missing math built-ins (`sqrt`, `erf`, `atan2`); string concatenation EXISTS (correction)
- **Minimal TypeQL:** `match let $x = sqrt(2.0);`, and likewise `erf(1.0)`, `atan2(1.0, 1.0)` and `concat("a", "b")`.
- **Actual:** `[REP4] Could not resolve function with name 'sqrt'.`, and the same error for `erf`, `atan2` and
  `concat`.
- **Corrections to the audit.**
  - `"a" + "b"` returns `"ab"`, so string concatenation exists as `+`.
  - `2.0 ^ 0.5` returns `1.4142135623730951`, so the power operator gives `sqrt`.
  - `abs`, `round`, `floor` and `ceil` work.
  - What is really missing is `erf` and the trigonometric functions (`atan2` and others). The audit's "no concat" and
    "no sqrt" are withdrawn: the first is a documentation gap, the second is covered by `^`.
- **Workaround:** compute coverage levels (erf) at write time; compare angles algebraically; use `+` and `^`.
- **USWM impact:** low (only reporting).
- **Classification:** language limitation (erf, trigonometry) plus a documentation gap (`+` on strings, `^ 0.5`).
  Severity: low.
- **Status:** NEEDS CLARIFICATION (roadmap for math built-ins).

### TL-4 Value-carrying recursion over a cyclic graph does not terminate
- **Minimal TypeQL:** frames `f0..f3` joined by `link (child, parent)` relations that own `dx`. The recursive function:
  ```
  fun offset_to($f: frame, $to: frame) -> { double }:
    match { $l isa link (child: $f, parent: $to), has dx $d; let $o = $d; } or
          { $l isa link (child: $f, parent: $g), has dx $d; let $r in offset_to($g, $to); let $o = $d + $r; };
    return { $o };
  ```
- **Expected and actual, by graph shape:**
  - Acyclic chain: one answer, `7.0`. This is correct.
  - After a closing edge `f3 -> f0`: `offset_to(f0, f3) ... limit 20` returns `7, 22, 37, 52, ...`, one new value per
    trip round the cycle. Without `limit` it would not terminate; the unlimited query was deliberately not run.
  - Control: entity-only recursion (`reach`) on the same cycle terminates with 4 frames (set semantics).
- **Workaround:**
  - Pass a hop budget (`$n > 0; let $n2 = $n - 1;`).
  - Simple-path enumeration still needs a visited set, which needs list values (TL-5, TL-P-2).
- **USWM impact:** high for native frame-chain resolution (`transform_between` over arbitrary frame graphs). Chain
  agreement across cycles stays in the client.
- **Classification:** language limitation, by design. The fixpoint is a set of distinct answers, and every value is
  new. Severity: medium.
- **Status:** NEEDS CLARIFICATION. Is there, or will there be, a bounded or cycle-safe recursion idiom? Is
  non-termination without an error intended (no depth or row guard)?

### TL-5 No list values in expressions or function returns
- **Minimal TypeQL:**
  - `match let $l = [1, 2];`
  - `fun pair() -> integer[]: ... return first [$x, $x];`
- **Actual:**
  - `[REP1] The variable 'l' cannot be declared as both a 'ValueList' and as a 'Value'. [CEX20] Error building expression reprentation.`
  - `[TQL03] ... parsing error: expected var Near 4:15`.
- **Expected:** USWM wants to return a path or route (an ordered list of frames or hops) from a function.
- **Workaround:** return one row per hop (hop index, edge) and assemble the path in the client.
- **USWM impact:** medium (paths, provenance routes, `changes` segments).
- **Classification:** language limitation. Severity: medium.
- **Status:** NEEDS CLARIFICATION. Are list values planned? (The grammar mentions `ValueList` and `list_index`.)

### TL-6 No composite keys and no uniqueness of role players
- **Minimal TypeQL:**
  - `define relation pair-test, relates l, relates r, owns name @key(l, r);`
  - `define relation pair-test2, relates l @unique;`
  - Two identical `located-at (located: $x, place: $p)` inserts.
- **Actual:**
  - First define: `[TQL03] ... expected annotation Near 1:63`.
  - Second define: `[ANN5] Annotation '@unique' is not supported for relates.`
  - Both inserts commit, and `count` = 2.
  - `put $r isa located-at (located: $x);` matched the two existing relations, which also have a `place`, and inserted
    nothing. So `put` is not exact-content identity either.
- **Workaround:** a client-computed canonical key string held as `@key`.
- **USWM impact:** medium. Exact content identity (SD-CORE-1) depends on client-side keys.
- **Classification:** language limitation, by design. Severity: medium.
- **Status:** NEEDS CLARIFICATION (roadmap for composite or role-player uniqueness).

### TL-7 `@card` counts stored instances only
- **Minimal TypeQL:** `entity item, plays located-at:located @card(0..1);`, and one item located at two places with
  different `valid-from`.
- **Actual (at commit):**
  `[CNT5] Constraint '@card(0..1)' has been violated: found 2 instances. [DVL12] Instance [...] of type 'item' violated constraint for playing role type 'located-at:located'.`
- **Assessment:** this is correct, by design. Cardinality is a storage constraint, while USWM's functional slots are
  judgement-time constraints (per world, perspective and valid time).
- **Workaround:** conflict functions (`slot_conflicts`).
- **USWM impact:** low.
- **Classification:** none: this is a design fact, and no defect is claimed. Severity: informational.
- **Status:** CONFIRMED as by-design behaviour (no action needed).

### TL-8 Struct values: definable, but no insert literal found
- **Minimal TypeQL:**
  - The define is accepted:
    `struct window: earliest value datetime-tz, latest value datetime-tz?; attribute probe-window, value window;`
  - Three insert forms all fail to parse:
    - `has probe-window window { earliest: ... }` → `[TQL03] ... expected PLUS, MINUS, TIMES, DIVIDE, POWER, MODULO, or NAMESPACE_SEP`
    - `has probe-window { earliest: ..., latest: ... }` → `[TQL03] ... expected comparator, expression_base, or var`
    - `let $w = window { ... }` → `[TQL03]` (same message as the first form)
- **USWM impact:** low. Scalar attributes are used instead.
- **Classification:** documentation gap, or not implemented. Severity: low.
- **Status:** NEEDS CLARIFICATION. Is there a struct literal syntax in 3.14, or are struct writes not yet supported?

### TL-9 Variable scoping across disjunction branches (REP44) and stage assignment (CEX18)
- **TL-9c (recursive function reusing a non-output variable across branches):**
  ```
  fun reach2($f: node) -> { node }:
    match { $c isa link2 (a: $f, b: $g); } or { $c isa link2 (b: $f, a: $g); } or
          { $c isa link2 (a: $f, b: $m); let $g in reach2($m); } or { $c isa link2 (b: $f, a: $m); let $g in reach2($m); };
    return { $g };
  ```
  - Result: `[REP44] The variable 'm' must be bound to a value before it's used. [FRP4] Function pattern contains an error.`
  - The caret points at branch 1, which does not mention `$m`.
- **TL-9d (a name bound in one branch and inside a nested negation in another):**
  - Pattern: `{ ... $a has valid-from-earliest $se; $se == $t; ... } or { $eb != "instant"; { not { $a has valid-from-latest $se; }; } or { $a has valid-from-latest $se; $se <= $t; }; ... }`
  - Result: `[REP44] The variable 'se' must be bound to a value before it's used.`
- **Not reproduced.** Plain reuse of a name across two branches without a negation or recursive call was accepted
  (`inside_a`, `inside_c` in the probe).
- **TL-9b, function output in one branch and an expression in another:**
  - Value-typed function: `[CEX18] The variable 'v' cannot be assigned to, as it was already assigned in a previous stage.`
    (in `repro/TL-P-3`).
  - Attribute-typed function: `[REP1] ... declared as both a 'Thing' and as a 'Value'`. That is a legitimate type
    error.
- **Expected:** branch-local variables are independent across `or` branches, so both REP44 forms are logically
  well-formed.
- **Workaround:** distinct names per branch; bind function outputs to a fresh name, then copy.
- **USWM impact:** low (a rewrite cost). The error message points at the wrong branch and misnames a concept variable
  as a "value".
- **Classification:** engine defect (scoping) or documentation gap. Severity: low.
- **Status:** NEEDS CLARIFICATION. Are branch-local names meant to be shared across branches? The error message at
  least is misleading.

### TL-P-2 Function parameters cannot be lists
- **Minimal TypeQL:** `fun visit($f: frame, $seen: string[]) -> { frame }: match ...; not { $id in $seen; }; ...`
- **Actual:** `[TQL03] ... parsing error: expected type_constraint_base, thing_constraint, relation, comparator, list_index, IS, PLUS, MINUS, TIMES, DIVIDE, POWER, or MODULO Near 3:62`.
  The control, with a scalar `string` parameter, is accepted.
- **USWM impact:** medium. A recursive path search cannot carry a visited set, so it cannot report cycles or
  completeness (see TL-4).
- **Classification:** language limitation, the same family as TL-5. Severity: medium.
- **Status:** NEEDS CLARIFICATION.

### TL-P-3 One variable cannot be assigned from function calls in two disjunction branches
- **Minimal TypeQL:** `{ $c has polarity true; let $r = pos_ok($c); } or { $c has polarity false; let $r = neg_ok($c); };`
- **Actual:** `[CEX7] Variable 'r' cannot be assigned to multiple times in the same branch.`
- **Controls:**
  - The same disjunction assigning literals (`let $r = true;` / `let $r = false;`) is accepted and answers 2 rows.
  - Mixing `let $v = $s` and `let $v in scores($c)` gives `[CEX18] The variable 'v' cannot be assigned to, as it was already assigned in a previous stage.`
- **Expected:** the branches are alternatives, so `$r` is assigned once per answer, and the message ("same branch")
  is wrong about where the conflict is.
- **Workaround:** bind a concept per branch and call both functions once after the disjunction (verified).
- **USWM impact:** low-medium (rewrites in judgement functions).
- **Classification:** engine defect (an inconsistency between literal and function assignment) or language
  limitation. Severity: low.
- **Status:** NEEDS CLARIFICATION. The literal case is accepted, so we suspect a defect in the function-call path.
