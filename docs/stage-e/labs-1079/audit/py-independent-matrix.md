# E3-A Python-independent execution pilot (LABS-1.079, auditor `perf`)

Can USWM questions be answered with TypeQL alone, through TypeDB's HTTP API, with no `worldmodel` import?

This pilot follows the design in `<repo>/docs/stage-e/labs-1078/e3a-reviewer-brief.md` ("Proposed Python-independent
execution test"). Python was used only to build the reference data and to compute the expected answers.

## 1. Protocol

- **Data.** Seven E2 fixtures (`<repo>/benchmark/e2/fixtures`) were loaded with the unchanged E2 loader
  (`<repo>/evaluation/loader.py`) into disposable `wm-e3a-perf-*` databases. This was done by
  `py-independent/python_reference.py`, which also writes `manifest.json` (database names, fixture name → stored id,
  marks).
  - After the shared-server incident (§5, TL-P-1), every pilot query ran on a **private disposable TypeDB 3.14.1
    container**: the same image digest as the shared server, with 127.0.0.1 ports only, removed at the end.
- **Expected answers.** The Python reader ran on the same database (`python_reference.py` → `expected.json`). Each
  question was timed over 15 repetitions, with the queries and transactions per call counted by a runtime wrapper.
- **Native answers.** `py-independent/http_run.py` (standard library only) does the following:
  - It signs in, defines the candidate function library (`queries/functions.tql`, plus
    `queries/functions-spatial.tql` for PI-09) once per database in a schema transaction, and substitutes knowledge
    marks.
  - It runs each query file's parts as one-shot HTTP read transactions, 15 repetitions each.
  - Results are in `http-results.json`.
  - `compare.py` compares the native answer with the Python answer field by field, mapping ids through the fixture
    names. Output: `comparison.json`.
- **Latency.**
  - "Native" is the sum over the file's queries of the median HTTP round trip, including transaction open.
  - "Python" is the reader call in process through the driver.
  - Both ran under `caffeinate -ims` and the INFRA-1 lock. The sleep check showed no Sleep/Wake after 14:57Z. The
    runs were at 16:37-16:45Z.
- **Round trips.** For native, this is the HTTP queries per question. For Python, it is the driver queries, with the
  transactions shown in brackets.
- **Classification.**
  - `native-complete`: every field the question asks for is computed by TypeQL and equals the Python answer.
  - `native-partial`: the right candidates and core answer are computed; the part still needing Python or more
    queries is named.
  - `not native`: blocked, with evidence.

## 2. Matrix

All the native answers that ran **match the Python reader** on every compared field (`comparison.json`). Latency is
the median in ms. The p95 values are in `comparison.json`.

| Q | Area | Question (fixture) | Contract | TypeQL file | Class | Match | Native ms / round trips | Python ms / queries (tx) |
|---|---|---|---|---|---|---|---|---|
| PI-01 | record lookup | visible attestations of world w (x-slot-1) | visibility, `visible` (`<repo>/src/worldmodel/model.py:1308-1310`) | `queries/PI-01-record-lookup.tql` | native-complete | yes | 1.4 / 1 | 6.6 / 8 (1) |
| PI-02a | judgement at t | holds classified-as(pers-bex, forklift-certified) at T10 (x-core-1) | `holds`, `<repo>/benchmark/e2/spec/reader-contracts.md`; SD-CORE-1 | `queries/PI-02a-judgement.tql` | native-complete* | yes | 12.9 / 3 | 10.0 / 10 (3) |
| PI-02b | judgement, exact content (context role) | the same with context org-depot | `holds`; SD-CORE-1 | `queries/PI-02b-judgement.tql` | native-complete* | yes | 12.2 / 3 | 10.3 / 11 (3) |
| PI-02c | judgement, no content | pers-arno without context: NOT_YET_KNOWN | `holds` | `queries/PI-02c-judgement.tql` | native-partial | yes (empty) | 8.4 / 3 | 9.8 / 10 (3) |
| PI-02d | half-open validity, polarity | existence(o-trip) at T30 after its end: false (c-plant) | `holds`; `in_interval` (`<repo>/src/worldmodel/semantics.py:121-146`) | `queries/PI-02d-judgement-half-open.tql` | native-complete* | yes | 71.1 / 3 | 7.8 / 8 (2) |
| PI-03a | knowledge time (as_of) | member-of(d1, fleet-north) at T10, as_of before the denial: DISPUTED (xi-chain-1) | `holds`; acceptance at as_of (`semantics.py:86-103`) | `queries/PI-03a-knowledge-time.tql` | native-complete* | yes | 73.5 / 3 | 33.8 / 31 (5) |
| PI-03b | knowledge time (now) | the same, now: false (denial accepted) | as above | `queries/PI-03b-knowledge-time.tql` | native-complete* | yes | 66.0 / 3 | 32.3 / 31 (5) |
| PI-04a | perspectives | the same for fleet-desk: true, m1d unreviewed | `holds`; perspectives | `queries/PI-04a-perspective.tql` | native-complete* | yes | 78.2 / 3 | 33.8 / 31 (5) |
| PI-04b | perspectives | describes(a-spike, o-spike) for matcher (c-plant) | `holds`; DI-28 links | `queries/PI-04b-perspective.tql` | native-complete* | yes | 52.1 / 3 | 8.3 / 9 (2) |
| PI-05a | identity (same-as) | same-as(d1, d4): false, timeless (xi-chain-1) | ID-1, ID-3 (`semantics.py:216-230`) | `queries/PI-05a-identity.tql` | native-complete* | yes | 15.4 / 3 | 30.5 / 33 (3) |
| PI-05b | identity (closure) | member-of(d2, fleet-north) through d2 = d1 | ID-5..ID-9 (`semantics.py:349-454`) | `queries/PI-05b-identity.tql` | **not run: TL-P-1** | — | (server panic, 3/3 attempts in the final form) | 26.6 / 30 (4) |
| PI-06a | functional-slot conflict | value_at located-at(c-7) at T6: DISPUTED, bay-3 and dock-a (x-slot-1) | `value_at`; slots DI-11 | `queries/PI-06a-slot-conflict.tql` | native-complete* | yes | 27.0 / 3 | 10.0 / 9 (3) |
| PI-06b | functional-slot | the same at T3: dock-a | `value_at` | `queries/PI-06b-slot-conflict.tql` | native-complete* | yes | 21.8 / 3 | 9.1 / 9 (3) |
| PI-07a | temporal ordering | before(ev-a1, ev-b1): true (p-timing) | `before`; SD-CAU-5, SD-CAU-10 (`semantics.py:241-294`) | `queries/PI-07a-before.tql` | native-complete | yes | 7.3 / 1 | 15.1 / 10 (2) |
| PI-07b | temporal ordering | before(ev-i3, ev-j3): null (overlapping accounts) | as above | `queries/PI-07b-before.tql` | native-complete | yes | 5.9 / 1 | 15.2 / 10 (2) |
| PI-07c | ordering at as_of | before(ev-k, ev-b2) as_of m-k: null | as above | `queries/PI-07c-before-as-of.tql` | native-complete | yes | 3.5 / 1 | 13.7 / 10 (2) |
| PI-07d | ordering now | the same now: false | as above | `queries/PI-07d-before-as-of.tql` | native-complete | yes | 6.3 / 1 | 14.3 / 10 (2) |
| PI-08 | causal lifting | causes_of(o-trip) at T15: a-surge, lifted via o-surge (c-plant) | `causes_of`; DI-28, `<repo>/docs/readers/causal.md` | `queries/PI-08-causal-lifting.tql` | native-partial | yes | 73.0 / 1 | 146.7 / 128 (40) |
| PI-09 | spatial frame chain | transform_between(fr-carriage, fr-hall) at T5 (s-gantry) | `transform_between`, Part B, frame-transform/v1 | `queries/PI-09-spatial-chain.tql` | native-partial | yes (q, t) | 41.3 / 1 | 10.1 / 8 (1) |
| PI-10 | measurement comparison | compare_measurements(mast-m5, length) at T12: l1/l2 incompatible, DISPUTED (m-length-1) | `compare_measurements`, Part C; D-CM-3/4 | `queries/PI-10-measurement-comparison.tql` | native-partial | yes | 1,148 / 2 | 139.8 / 124 (39) |

\* "native-complete" for the fields the reader's answer carries: holds, status, support, alternatives, slot values.
Three scoping caveats apply to every judgement row.
- (a) The function library handles a world without branching. The fixtures used have one world. Branch inheritance
  (`_world_chain`, nearest-world depth and the restart rule, `semantics.py:328-346`) is not in the library yet. It is
  expressible: the branching relation carries branch-at and knowledge-at, and it is the same pattern as
  `wm_same_reach`. But it was not exercised.
- (b) The status label comes from the deciding attestations' basis:
  - stipulation → STIPULATED;
  - testimony or observation → ASSERTED;
  - otherwise INFERRED.
  This is a 3-line mapping done in the client from query rows (see `compare.py`).
- (c) Each question's query is generated from its parameters (type, roles, t, as_of, perspective) as text. This is
  templating, not semantics.

### Parts still needing Python or more queries

- **PI-02c.** The empty answer is correct. Telling NOT_YET_KNOWN apart from UNKNOWN (whether any attestation of the
  content exists outside the perspective's knowledge) needs one more query. It is not hard, but it was not written.
- **PI-08.** The cause entries, lifting, level, cause occurrences and `applies` are native. The DI-29 provenance
  (`lifted_via[].attestations`, sides, `links_considered`, judgement labels per link) is not. It is assembled in
  Python from the same records, and needs one more query per link listing its attestations.
- **PI-09.** The composed transform (quaternion and translation) is native: a recursive function with quaternion
  arithmetic in `let` expressions. The search metadata is not:
  - `complete`/`truncated`, edges examined, cycle detection;
  - inconsistency verification of alternative paths;
  - disputed edges.
  The recursion is depth-bounded (3), because a visited set cannot be carried (TL-P-2). It is 4× slower than Python
  on this small graph.
- **PI-10.** The pairs, relations, SI ranges and DISPUTED status are native. The valid-time overlap reason (D-CM-3)
  and denials in force (DI-26) are not covered. The pairwise comparison with nested negations runs about **8× slower
  than the Python reader** (1.15 s against 0.14 s) for 2 measurements (TL-P-4, a performance observation).

## 3. Results in brief

- **19 of 20 questions answered natively and matched.** 12 are native-complete within the scoping caveats, 1 is
  native-partial on labels, and 3 are native-partial on provenance or metadata. 1 is blocked by an engine defect.
  - Every area in the brief has at least one native answer that matches: record lookup, judgement with acceptance,
    polarity and half-open validity, knowledge time, perspectives, identity, slot conflicts, ordering, causal
    lifting, spatial chains, measurement comparison.
- **Round trips** drop from 8-128 driver queries (1-40 transactions) to **1-3 HTTP queries** per question.
- **Latency is mixed.**
  - Native is faster for ordering (2-4×), identity (2×) and causal lifting (2×).
  - It is slower where recursive identity (`wm_members`) or nested negation dominates: PI-03/04 2×, PI-02d/04b 7-9×,
    PI-10 8×.
  - The cost is in the server: single queries of 50-1,100 ms. So a native library is not automatically faster. Each
    function needs its own planner check.

## 4. Minimum native function library

These are the signatures as piloted (`queries/functions.tql`, `queries/functions-spatial.tql`). The responsibility
of each is the Python semantics it mirrors. Arguments `$w` world id, `$p` perspective, `$k` knowledge time (as_of),
`$t` valid time.

| Function | Responsibility (mirrors) | Status in pilot |
|---|---|---|
| `wm_accepted($a: attestation, $p: string, $k: datetime-tz) -> boolean` | acceptance_state == accepted: stipulation; latest decision ≤ k, rejection or retraction winning ties; own attestations with no decision (`semantics.py:86-103`) | used everywhere |
| `wm_unreviewed(...) -> boolean` | acceptance_state == unreviewed (alternatives) | used |
| `wm_superseded($a, $p, $k) -> boolean` | a supersession ≤ k by an attestation the perspective accepts (`semantics.py:106-112`) | used |
| `wm_usable($a, $p, $k) -> boolean` | supporting stance, recorded ≤ k, accepted, not superseded (`semantics.py:115-118`) | used everywhere |
| `wm_inside($a, $t) -> { boolean }` | half-open validity, instant, existence before start, until-superseded (`semantics.py:121-146`) | used |
| `wm_verdict($a, $t) -> { boolean }` | polarity at t; same-as timeless (`semantics.py:216-230`) | used |
| `wm_same_established`, `wm_same_reach` (recursive), `wm_identity_blocked`, `wm_members($x, $w, $p, $k) -> { particular }` | established links, closure, ID-5 conflict blocking, class members (`semantics.py:349-454`) | used; dominant cost |
| `wm_accounts($d: event, $w, $p, $k) -> { attestation }`, `wm_empty_interval`, `wm_precedes`, `wm_before(...) -> boolean` | admissible accounts (DI-36) and all-accounts ordering (`semantics.py:241-294`) | used (PI-07) |
| `wm_link_established($d, $o, $w, $p, $k, $t) -> boolean`, `wm_occurrence_accepted(...)` | DI-28 describes links and occurrence status | used (PI-04b, PI-08) |
| `wm_tf_edge`, `wm_tf_path($f, $to, $depth, ...)` | frame-transform edges (forward and inverse) and composition (frame-transform/v1) | used (PI-09) |
| **to add:** `wm_world_level($w, $k) -> { world, integer }` | world chain with branch-at and knowledge-at limits (`model.py:1067-1081`), feeding every function's `$w` | not written |
| **to add:** `wm_decide(content…, $t)` per predicate, or a generated query template | judgement (holds / disputed / restart rule / nearest depth, `semantics.py:328-346`) | done per query in the pilot (`with fun deciding`) |
| **to add:** `wm_status_label`, `wm_not_yet_known` | basis → status label; NOT_YET_KNOWN vs UNKNOWN | client-side in the pilot |

About 15 functions and 224 lines of TypeQL cover the core judgement semantics. The parts that stay outside are:
- provenance assembly (DI-29);
- search metadata;
- measurement uncertainty arithmetic beyond closed-bound overlap;
- answer formatting.

## 5. SDK assessment

The Python library could become a **lightweight SDK over a native core**, under four conditions:

1. **The semantics move into schema functions.** The core judgement path (acceptance, supersession, usable, validity,
   verdict, identity closure, accounts, ordering, links) is expressible in TypeQL 3.14.1 and gave the same answers on
   every question that ran. The SDK would keep:
   - query templating (parameters → TypeQL);
   - status labelling;
   - provenance assembly;
   - search metadata;
   - presentation.
2. **The function library gets a planner budget.** Recursive identity and nested negations are 2-9× slower than the
   current Python path on small fixtures, and PI-10 is 1 s. Each function needs a latency test at the DI-9 scaling
   sizes before the SDK relies on it.
3. **The engine defect TL-P-1 is fixed or reliably avoided.** Composed queries using these functions crashed TypeDB
   3.14.1 nondeterministically, including once on the shared server. Until it is fixed, a native-first SDK risks
   taking the database down. This is the main blocker.
4. **Writes stay in Python.** The write path (id-kind lookups, attestation insert, supersession) is already one
   transaction per operation. It gains from batching (performance audit §5a), not from moving logic.

A semantic note: no proposal here changes a contract answer. The pilot reproduces contract answers exactly. Any
simplification of the status labels or of the empty-answer distinction would need an owner semantic decision.

## 6. TypeDB limitations found (TL-P)

### TL-P-1: server panic from composed function queries (engine defect; severity high)

- **Version.** TypeDB 3.14.1, image `typedb/typedb:3.14.1@sha256:d39d4f29…`, the same digest on the shared and
  private servers.
- **What happens.** A read query panics the server, which exits with code 1 and has no restart policy:
  `panic.payload="internal error: entered unreachable code" panic.location="executor/instruction/checker.rs:485:83"`.
- **Queries that trigger it.** A query-local `with fun` that calls schema functions (`wm_members`, `wm_usable`,
  `wm_verdict`), whose stream is consumed in the main query beside a disjunction or negation over the same function,
  with has-constraints in the main query.
  - Minimised form: `py-independent/tlp/bisect/e3-basis.tql`.
  - Removing `wm_usable` (n3), the disjunction (n5) or one of the two has-constraints (d3, n6) made the form pass on
    that run.
- **Nondeterministic.** The same query text panicked on one run and answered correctly on the next:
  - e3-basis in `tlp/TL-P-3-and-1-results.txt`: 1 panic, then 2 correct answers;
  - PI-02a, PI-06a and PI-06b panicked in `pilot4.log` and passed in `pilot5.log`;
  - the logged private-server runs contain **37 panics** (`tlp/bisect/round3.log` 9, `round4.log` 2, `pilot3.log` 10,
    `pilot4.log` 7, `pilot5.log` 4, `pilot6.log` 4, `TL-P-3-and-1-results.txt` 1), plus the shared-server crash,
    against correct answers for the same texts on other runs.
- **A five-line standalone schema did not reproduce it.** `tlp/TL-P-1-repro.py standalone` answered both forms. The
  reproduction therefore uses the fixture: `tlp/TL-P-1-repro.py fixture` with `functions.tql`.
- **Shared-server incident.** The first pilot run of PI-02a on the shared server crashed it (wm-typedb exited at
  2026-12-15T16:19:39Z).
  - It was restarted with `docker start` (Ready 16:20:03Z), and all 23 databases, the retained ones included, were
    listed afterwards.
  - Record: `tlp/INCIDENT-server-panic.txt`.
  - Every later pilot query ran on the private container.
- **Evidence files:**
  - `tlp/bisect/*.tql` with `tlp/bisect.sh`;
  - `tlp/bisect/round3.log`, `tlp/bisect/round4.log`, `pilot3.log`, `pilot4.log`, `pilot5.log`, `pilot6.log`;
  - the variants that crashed: `tlp/panicking-variants/`.

### TL-P-2: function parameters cannot be lists (needed for simple-path search)

- **TypeQL:** `fun tlp_visit($f: spatial-frame, $seen: string[]) -> { spatial-frame }: ...` (`tlp/TL-P-2-list-argument.tql`).
- **Result, verbatim:** `HTTP 400 {"code":"TQL0","message":"[TQL0] [TQL03] TypeQL Error: There is a syntax error\nparsing error: expected list_range ...`
- **Effect.** A recursive path function cannot carry a visited set. Chains are found with a depth bound and cannot
  report cycles or "complete" as `transform_between` does.
- **Reproduction:** `tlp/run_probe.py manifest.json tlp/TL-P-2-list-argument.tql schema` (schema transaction, not
  committed).

### TL-P-3: one variable cannot be assigned from function calls in two disjunction branches

- **TypeQL (`tlp/TL-P-3-let-in-branches.tql`):**
  `{ $a has polarity true; let $r = wm_usable(...); } or { $a has polarity false; let $r = wm_superseded(...); };`
- **Result, verbatim:** `HTTP 400 [CEX7] Variable 'r' cannot be assigned to multiple times in the same branch.`
- **Control.** The same disjunction assigning literals (`tlp/TL-P-3-control.tql`) is accepted, with HTTP 200.
- **The same family:** CEX18, "cannot be assigned to, as it was already assigned in a previous stage", when mixing
  `let $v in f()` and `let $v = expr` across branches.
- **Workaround.** Bind a concept in each branch and call the function once after the disjunction (PI-08).
- Results are in `tlp/TL-P-3-and-1-results.txt`.

### TL-P-4 (performance observation, not a "cannot"): nested negation over function streams

- PI-10's first query (pairwise comparison with condition-set negations over `used()`) takes **1,019-1,148 ms** median
  for 2 measurements, against 140 ms for the whole Python reader. Its second query (the same function, no pairs)
  takes 124-129 ms.
- PI-02d and PI-04b (identity members plus verdict) take 52-71 ms, against 8 ms in Python.
- Source: `http-results.json` and `pilot*.log`.

## 7. Files

- `py-independent/`:
  - `python_reference.py`, `manifest.json`, `expected.json`: the Python side;
  - `http_run.py`, `run_pilot.sh`, `private.sh`, `compare.py`;
  - `http-results.json`, `comparison.json`, `pilot*.log`;
  - `queries/`: functions, PI files and exploration probes;
  - `tlp/`: probes, bisect, repro, incident;
  - `drop_databases.py`.

**Disposable databases (all deleted).**
- Shared server:
  - the 7 pilot databases `wm-e3a-perf-e2-{c-plant-557cea69, m-length-1-41303931, p-timing-7005064d,
    s-gantry-3844b9be, x-core-1-ef74a2a8, x-slot-1-83b61017, xi-chain-1-0ce773fa}`, dropped after the incident;
  - `wm-e3a-perf-e2-x-lab-1-ade3d76e` (smoke);
  - the per-scenario databases of the performance runs (see `performance-audit.md` §8).
- Private container `wm-e3a-perf-typedb`:
  - `wm-e3a-perf-e2-{c-plant-fd05180b, m-length-1-063d1a4b, p-timing-253fb2e4, s-gantry-63e748d6,
    x-core-1-f18afdb7, x-slot-1-225683cb, xi-chain-1-63d76e92}` and `wm-e3a-perf-tlp1`;
  - the container itself was removed.
