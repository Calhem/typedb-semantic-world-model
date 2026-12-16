## 2. TL-P-1: server panic on read queries (`checker.rs:485:83` and `:493:83`). CONFIRMED engine defect

### 2.1 Minimal standalone reproduction (`repro-minimal/`)
```
define
attribute valid-from-latest, value datetime-tz;
entity attestation, owns valid-from-latest;

fun deciding($t: datetime-tz) -> { attestation, boolean }:
  match
    $a isa attestation;
    { not { $a has valid-from-latest $x0; }; } or { $a has valid-from-latest $x1; $x1 <= $t; };
    let $v = true;
  return { $a, $v };
```
```
insert $a1 isa attestation, has valid-from-latest 2026-11-03T09:00:00Z;
```
```
match let $a, $v in deciding(2026-11-10T09:00:00Z);
  not { let $a2, $v2 in deciding(2026-11-10T09:00:00Z); $v2 != $v; };
select $a, $v;
```
- **Shape.** One entity type, one attribute, one schema function (a single disjunction with a negation branch) and
  one instance. There is no `with fun`, no relation and no recursion.
- **Logically**, the `not { }` can never match, because every `$v` is `true`.
- **Correct answer:** 1 row (`$v = true`). Every answered run returned it.
- **Rate.** On the first query after `create database` + schema commit + data commit it panicked in **40 of 100**
  runs (95% CI about 30-50%).
  - Two slightly larger intermediate forms: L8 42 / 100 and L6 45 / 100.
- **Verbatim server log (every panic in this work has this form):**
```
ERROR ThreadId(102) common/logger/log_panic.rs:101: A panic occurred panic.payload="internal error: entered unreachable code" panic.location="executor/instruction/checker.rs:485:83"

thread 'tokio-rt-worker' (1547) panicked at executor/instruction/checker.rs:485:83:
internal error: entered unreachable code
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```
- **Exit and backtrace.** The process exits with code 1; the container is not OOM-killed. No backtrace was captured,
  because the image does not set `RUST_BACKTRACE` and we did not change the container configuration. A backtrace
  from a server started with `RUST_BACKTRACE=1` is the first thing we would ask you to collect.
- **Panic counts.**
  - Crash server after the 03:13 recreate: **156** panics at `:485:83` and **35** at `:493:83` (the latter only from
    the value_at form, §2.6).
    Log: `results/crash-server-log-after-recreate-0316.log`.
  - First session: 77 panics, all at `:485:83` (`repro/TL-P-1/results/crash-server-full.log`).
  - The earlier audit logged 37, and the lab server crashed once (2026-12-15T17:25:55Z) from a schema-functions-only
    form run by another agent.

Run it:
```
python3 -I repro-minimal/run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
  --schema repro-minimal/schema.tql --data repro-minimal/data.tql --query repro-minimal/query.tql \
  --runs 30 --fresh-each-run --restart-cmd "docker start tlp1"
```

### 2.2 The original (full) reproduction (`repro/TL-P-1/`)
- **Data and schema.** The project's fixture `e2-x-core-1`: synthetic data with 32 entities and 4 relations, exported
  with `Database.export_to_file` and also dumped as one TypeQL insert. The full schema has 18 functions.
- **Trigger:** `queries/e3-basis.tql`, a `with fun` over the pilot library `wm_*`, with negation and disjunction over
  it.
- **Rates for e3-basis:**
  - fresh database each run: 24 / 30;
  - one database after the query had answered once: 0 / 100;
  - fresh after a driver `import_from_file`: 2 / 3.
- **Original pilot queries (`.q1` files), fresh databases:**
  - 10 of 12 panicked 5 / 5: PI-02a, 02b, 02d, 03a, 03b, 04a, 04b, 05b, 06a, 06b;
  - PI-02c.q1 and PI-05a.q1 answered 5 / 5;
  - PI-02a.q1 control in the avoidance session: **30 / 30**.

### 2.3 Reduction steps: one element changed at a time, panics / runs on fresh databases
Bisect runs before 17:27 (2026-12-15) were exploratory and run without the lock. The L-series ran under the
machine-wide lock. Files are in `repro-minimal/reduction-early/` and `repro-minimal/reduction/`; logs are in
`repro-minimal/results-*.jsonl`.

| Step | Change from the previous form | Panics / runs |
|---|---|---|
| a0 | e3-basis (full fixture, `with fun`, negation + disjunction, two has after) | 18/30 |
| a1 | drop the has-constraints after the disjunction | 19/30 |
| a2 | keep only `not { f(); $v2 != $v }` (no disjunction, no join branch) | 15/30 |
| a3 | only the positive join `let ... in f(); $v3 != $v` (no negation) | 0/30 |
| a4 | a single call of the function, with has | 0/30 |
| a5 | a single call, nothing else | 0/30 |
| b1 / b2 / b4 | from b0 (= a2 without has, 5/15): drop `wm_members` / `wm_usable` / `not { $c links ... }` | 7/15, 5/15, 3/15 |
| c0 | the function body reduced to `$a isa attestation; let $v in wm_verdict($a,$t)` | 6/15 |
| c1 | `wm_verdict` replaced by its callee `wm_inside` | 6/15 |
| c2 | the function returns a stored attribute instead of a function value | 0/15 |
| c3 | no wrapper: `let $v in wm_verdict($a, t)` in the main query, with the negation over `wm_verdict($a2, t)` | 0/15 |
| m1 | a new 17-line standalone schema (`wm_inside` copied), 2 instances | 11/15 |
| f1 / f2 / f3 | drop the instant branch / the existence branch / both | 7/15, 7/15, 5/15 |
| f4 | drop the `{ not {...} } or {...}` "from" disjunction | 0/15 |
| L0 | m1 with the wrapper as a **schema** function (no `with fun`) | 11/20 |
| L1 | L0 with one instance | 8/20 |
| L2 | flat types, minimal `wm_inside` (two disjunctions, each with a negation branch) | 11/20 |
| L3 | L2 with only the "from" disjunction | 7/20 |
| L4 | L2 with only the "to" disjunction | 0/20 |
| L5 | L2 with an instance that has no attributes | 0/20 |
| L6 | L2 with `attestation` as an entity (no relations) | **45/100** |
| L7 | L6 with the wrapper returning `{ boolean }` only (no concept) | 0/20 |
| L8 | L6 with `wm_inside` inlined into `deciding` (one function) | 11/20, then 42/100 |
| L10 | L6 with the query `$v == true; not { ...; $v2 == false; }` | 6/20 |
| L11 | L8 with only the "from" disjunction | 9/20 |
| L12 | L8 with only the "to" disjunction | 0/20 |
| L13 | L8 without the parameter (constants inlined) | 0/20 |
| **L14** | L11 without the unused second attribute = **the minimal form** | **40/100** |

**Reading.** A panic needs all of the following. In each case removing the element gave 0 panics in 15-30 runs;
that is strong evidence, not proof.
- A function whose body has a **disjunction with a negation branch** (removing it in f4 gave 0/15).
  - Not every such disjunction triggers. The "to" disjunction, whose two branches each assign `$v`, did not (L4 and
    L12, 0/20 each).
  - Nor did the trigger function with its parameter `$t` replaced by constants (L13, 0/20).
- A function that returns a **concept together with a value** (L7: a boolean-only stream did not panic; c2: a stored
  attribute did not).
- The main query consumes that function once positively and once **inside `not { }`** (a3, a4 and a5 did not
  panic).
- Data that makes the non-negated branch match (L5).
- The first execution on that database or server (§2.4).

The following are **not required**: `with fun` (L0, L6 and L8 are schema functions), recursion, relations, nested
function calls (L8), has-constraints after the disjunction (a1), and the outer disjunction (a2). The audit's
earlier reading ("has-constraints after the disjunction") came from single runs on warm databases. It is withdrawn.

### 2.4 Nondeterminism: when it panics
All on L6, crash server. Logs are in `repro-minimal/results-batch-output.txt`.

| Condition | Panics / runs |
|---|---|
| fresh database, first execution of the query | 45/100 |
| the same database, after the query has answered once (100 repeats) | **0/100** (also e3-basis 0/100) |
| fresh database, with a different query over the same function run first (`let $a,$v in deciding(t)`, no negation) | 13/30 (no protection) |
| fresh database, wait 20 s after the data commit | 4/10 (no effect) |
| database on which the query has answered; server restarted (by crashing it with another database); first run | 1/8 |
| the same, second run after the restart | 0/10 |

**Observed.**
- The outcome is decided per first compilation or execution of a query shape, in a server process, for a database.
- Once a run has answered, repeats in the same process never panicked (200 runs).
- After a restart, the risk returns at a lower rate (1/8).
- Waiting does not help, and neither does warming the function with a different query.

**Suspected, not shown.**
- Plan selection is nondeterministic between processes and between fresh databases (for example, iteration order of
  randomly seeded hash maps in the planner), and only some plans reach the `unreachable!()` in the checker.
- The answered plan is then cached, so repeats in the same process are safe.
- We cannot see plans through the HTTP API, so this is a hypothesis for the engineers.

### 2.5 Avoidance: supported rules versus non-reproduction
Each candidate is semantically equivalent (same answer signature) and was run on fresh databases. "No panic in N
runs" bounds the per-run panic rate below about 3/N (95%, rule of three).

| Form | Control (original) | Candidate | Panics / runs | 95% upper bound |
|---|---|---|---|---|
| **Count instead of negation**: `let $n = n_other(t, $v); $n == 0;` with `fun n_other(...) -> integer: match let $a2,$v2 in deciding($t); $v2 != $v; return count;` | L6 45/100 | L6agg | **0/200** | 1.5% |
| the same | PI-02a.q1 30/30 | pi02a-agg (two `with fun`) | **0/200** | 1.5% |
| the same | L8 42/100 | L8agg | **0/200** | 1.5% |
| the same | L14 40/100 | L14agg | **0/200** | 1.5% |
| **No function stream under `not`**: write the negated pattern out (call the inner functions with bound inputs, or inline them) | L6 45/100 | L6inline | **0/200** | 1.5% |
| the same | PI-02a.q1 30/30 | pi02a-inline (no wrapper; `wm_members`/`wm_usable`/`wm_verdict` called inside `not`) | **0/200** | 1.5% |
| the same | L8 42/100 | L8inline | **0/200** | 1.5% |
| the same | L14 40/100 | L14inline | **0/200** | 1.5% |
| a schema function instead of `with fun` | e3 form | L0 / schema-fn | 11/20, 2/4 | **not an avoidance** |
| has-constraints moved into the function ("workaround" in the pilot) | | PI-02a.q1 | 30/30 | **not an avoidance** |
| removing the disjunction | | a2 | 15/30 | **not an avoidance** |
| a warm-up query first | | | 13/30 | **not an avoidance** |

**Verdict.** There is one supported avoidance rule (in two variants), shown on the minimal forms and the full form:
- **Do not consume, inside `not { }`, the concept-returning stream of a function whose body has a negation inside a
  disjunction.** Use a count-returning helper compared with 0, or write the negated pattern out.
- Each rule was tested 0 of 200 on each of four forms (L6, L8, L14 and the full PI-02a), so 0/800 per rule. Pooled,
  the 95% upper bound is about 0.4% per first execution, against controls of 40-45% and 100%.
- This is an empirical rule. The mechanism is unknown, so it is not a guarantee. The project's native library now
  uses count/min helpers.
- Everything else in the table only reduces or moves the rate.

### 2.6 A second location, `checker.rs:493:83` (value_at template)
- **Query:** `repro/TL-P-1-493/query-part0.tql`, on fixture `e2-x-plant-1` with the project's later library
  (schema exported in the same directory).
- **Shape:** a disjunction branch with a negation over `wm_judged` and a comparison with a scalar function
  `wm_depth`:
  `{ $j == "holds"; let $d = wm_depth(...); not { $q isa located-at (...); let $jq in wm_judged($q, ...); $jq == "holds"; let $dq = wm_depth($q, ...); $dq < $d; }; } or { $j == "disputed"; };`
- **Fresh databases:**
  - part 0: **20 / 20** panics, all `panic.location="executor/instruction/checker.rs:493:83"`, same payload;
  - part 1 (the same branch twice): 15 / 20.
- We take it to be the same defect family, reaching a neighbouring `unreachable!()`.

### 2.7 Impact on USWM, classification
- **Impact.** Any read query can terminate the server process, taking every database and client on it down. There is
  no restart policy by default. USWM's judgement layer is "holds unless a deciding attestation disagrees", and it
  needs exactly the "consume a function, then negate the same function" form.
- **Severity: critical** for a native architecture: a process crash that needs only small data and is
  nondeterministic.
- **Classification:** engine defect, CONFIRMED (two panic sites, standalone reproduction).
