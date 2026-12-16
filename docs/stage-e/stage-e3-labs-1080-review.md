# Stage E3-B0 review: native architecture prerequisites (LABS-1.080, completed under LABS-1.081)

Status: **for final B1 authorisation. B1 has not started.** Revised 2026-12-16 after LABS-1.081. No production code,
production schema, retained database, evaluator, question, gold or fixture was changed, apart from the approved hygiene
merge. Stage F has not begun.

| Branch | Commit | State |
|---|---|---|
| `main` | `de8ea98` | audit merged; hygiene merged with `--no-ff` after its gate passed (§8) |
| `feature/typedb-handover` | `d102b75` | engineering handover, revision 3, and its ZIP. Separate, pending final review |
| `feature/e3-b0-native` | this commit | this review, the harnesses, the discrepancy work, the proposals. Separate, pending final review |
| `feature/e3-b0-hygiene` | `56b4741` | merged into main |

**What changed from the first version of this review**
1. "Performance depends entirely on formulation" was wrong. The engine evaluates ordinary function calls again each
   time; formulation and engine share the cost (§5).
2. "Compiled-query memory is never released" was wrong. It is allocator retention of an execution peak; no leak was
   found (§4).
3. The client's identity step was called mechanical. It is **semantic**: it applies the rule that a conflicting link
   blocks a merge. B1 must not leave it in Python (§9.3).
4. "Every record identical" in the hygiene gate was too strong: 11 E2 answers differ in listing order only (§8).
5. The four open questions are explained, and all 60 now match (§6). B1's recommended form changes as a result (§9).

## 1. Summary

- **Correctness is not the obstacle.** With TypeQL alone, 60 of 60 harness questions now give the production answer
  on every field compared (56 of 60 in the recorded B0 run). Some provenance detail is still not computed (§6).
- **The cost of composing functions is now understood.** TypeDB 3.14.1 repeats an ordinary function call at every
  call site and for every row. In a generic test with three items, nine levels of nesting need 1.3 GB. It shares calls
  to recursive functions. Making 17 of our functions recursive through a redundant branch lets the composable library
  answer all 60 questions, 8 times over, in one server process, with no failure.
- **A fully native judgement is possible at close to production speed.** A staged query, with all semantic steps in
  TypeDB, answers 34 of 34 `holds` questions correctly on status and truth value: 6-23 ms for most, 50-126 ms in the
  identity fixtures, 341 ms for the slot question, against 7-38 ms in production.
- **It is not yet faster overall.** The composable form is a median of 3.5× slower than production, and two questions
  are far slower (PI-09 80×, PI-08 25×). B1 should therefore replace nothing in production.
- **Stability remains the main risk.** There are two confirmed engine panics (TL-P-1, TL-P-8), and the workaround for
  shared calls relies on current engine behaviour that the TypeDB team has not confirmed.
- **Recommendation: authorise B1 for the core judgement library only** (§9). It does not need an engine correction.

## 2. Integration and infrastructure (B)

- **Audit merged.** `feature/labs-1079-e3-audit` (`ac07d3d`) merged into main as `9b77344` with `--no-ff`; pushed and
  verified (`git ls-remote`). `src/` and `schema/` are identical to the validated DI-29 revision `7249684`; all 10
  freeze checks pass.
- **Anonymous Docker volume deleted** (item 10-13). Volume `c54de3fb475a…` (created 2026-12-15T16:20:26Z, label
  `com.docker.volume.anonymous`) was referenced by no container. Its contents were only TypeDB's `_server_id` and an
  empty `_system` database (20.5 MB); the retained data lives on the separate named volume `wm-env_wm-typedb-data`.
  It was deleted with `docker volume rm` (no prune) and confirmed gone; the retained server still lists its 15
  databases.
- **Isolated TypeDB environment** (item 14): `environments/e3-lab.compose.yaml`, project `wm-e3lab`, same image
  digest as the retained server, all ports bound to 127.0.0.1, restart policy `no`, memory and swap capped:

  | Container | Ports (driver / HTTP) | Cap | Use |
  |---|---|---|---|
  | `wm-e3-typedb` (lab) | 1736 / 8007 | 2.5 GB | timing and proven-safe runs |
  | `wm-e3-crash` | 1737 / 8008 | 2 GB | panic reproduction and memory-heavy forms, under the timing lock |
  | `wm-e3-dev` | 1738 / 8009 | 1.5 GB | function development and the Python-independent harness |

  The third (dev) server and the caps were added during the work after the lab server was OOM-killed twice (§9).
  The caps were applied with `docker update` and are recorded in the compose file.
- **Retained server** (items 15-16): not restarted, reconfigured or used for experiments. Read-only inventory queries
  (D-5, SQ-4, D-2 part 2) ran against it. It has **no memory cap**; adding one needs owner approval.

## 3. Owner decisions recorded (LABS-1.080 A and G)

- **Architectural objective (A).** USWM exists to demonstrate TypeDB as a world-modelling technology. Target: an
  executable TypeDB ontology with reusable native semantic functions and a lightweight SDK. Order of preference:
  schema-level semantics, then native TypeQL, then application code where technically justified. Validated semantic
  contracts are preserved. Native implementations are designed for TypeDB's execution model, not translated from
  Python. TypeDB limitations are product feedback.
- **D-1, D-2, D-4:** detailed native schema design investigations only, no production ontology change.
- **D-3:** design epistemic replacements for `parts_in` and `frames_linked`.
- **D-5:** keep both identifier keys pending a necessity and redundancy assessment.
- **D-6:** the frozen path-agreement criterion stays; propose a successor without modifying the evaluator.
- **D-7:** internal engineering handovers only; external publication not approved.
- **SQ-1 to SQ-4:** proposals with affected contracts, counterexamples, rules and behavioural changes; nothing
  implemented.

## 4. TypeDB engineering handover (C, LABS-1.080-A)

Delivered first, as instructed, then completed. `docs/typedb-engineering/handover/TYPEDB-HANDOVER.md` on
`feature/typedb-handover` (`d102b75`, revision 3), with `docs/typedb-engineering/typedb-handover-labs-1080.zip`
(479 files), ready for internal distribution.
Reproductions need only Python's standard library and a disposable TypeDB 3.14.1 server; no USWM code, retained data
or credentials (only the default admin/password of a local throwaway server).

**Note:** the repository is public, so the handover is visible to anyone, although it is not an issue submission.

| Rank | Id | Finding | Class | Status |
|---|---|---|---|---|
| 1 | TL-P-1 | read query panics the server, `checker.rs:485:83` (and `:493:83`) | engine defect | **confirmed**, critical |
| 1b | TL-P-8 | read query panics the server, `immediate_executor.rs:318:51`, index out of bounds | engine defect | **confirmed**, high |
| 2 | TL-P-9 | ordinary function calls with equal arguments are evaluated every time; cost grows exponentially with nesting | performance, **optimisation opportunity** | reproduced on a generic schema; mechanism supported by the engine source |
| 2b | TL-P-6 | memory kept after a query: allocator retention of the execution peak | resource | **explained**; not a leak |
| 2c | TL-P-10 | a function body narrows its argument type and the caller silently loses rows | suspected defect or documentation gap | reproduced; needs clarification |
| 3 | TL-P-5 | one composed-negation query allocates ~1.3 GB on ~20 attestations | resource | reproduced; needs clarification |
| 4 | TL-P-7 | first execution 5-120× slower than warm (up to 291 s) | performance | reproduced; needs clarification |
| 5 | TL-P-4 | composed functions recomputed per use; no sharing or tabling apparent | performance | explained by TL-P-9 |
| 6-15 | TL-1..TL-9, TL-P-2, TL-P-3 | lists, cycle-safe value recursion, composite keys, struct literals, math built-ins, scoping messages | language limitations, documentation | re-verified on 3.14.1; TL-3 corrected (string `+` and `^ 0.5` exist); TL-7 by design |

**Memory after compilation: the four cases separated** (handover §3.5, reproduction in `repro/TL-P-6/heap/`).

| Case | Finding |
|---|---|
| allocator retention | **confirmed**: 769 MB resident with 26.8 MB live; 13-29 MB resident after the allocator is told to trim |
| compilation caching | present and bounded: about 0.9 MB per plan, levelling off after 100 plans (400 tested) |
| unbounded growth | not found in sequential use: 25 schema changes, 500 repeats, 25 database cycles |
| memory leak | none confirmed |

The practical risk is the peak itself. Each run needs it, cached or not, and 8 parallel clients OOM-killed a 2.5 GB
server. Allocator settings did not help.

**TL-P-1.**
- Minimal reproduction: one entity, one datetime attribute, one function whose body contains a negation inside a
  disjunction, one instance. The query consumes the function and also negates the same function.
- Observed: 40 of 100 first executions on a freshly loaded database panic; 0 of 100 once the query has answered in
  that server process; 1 of 8 after a restart. Independently rechecked in this review: 9 of 20.
- Avoidance (empirical, 0 of 800 for each rule across four forms): replace the negation with a count helper compared
  with 0, or write the negated pattern out. Not avoidances: schema function instead of `with fun`, moving
  has-constraints, dropping the disjunction, a warm-up query.
- Earlier suspected causes (`with fun`, has-constraints) withdrawn.
- No backtrace: the image does not set `RUST_BACKTRACE`.

**TL-P-8.** Found by the performance harness. Two evaluations of the same recursive stream function, joined with
`is`, where links are judged by computed functions inside the recursion. 20 names fail for some data; 5 and 10 never
did; stored judgements never fail (0 of 495). Rechecked in this review: 5 of 5. Avoidance: evaluate the closure once
and bind both sides from it.

## 5. Native performance harness (D)

`native/perf/` (REPORT.md is the full record; `run_all.sh` reproduces it). Workloads: the frozen E2 fixtures, the
exp2/exp3 worlds, and DI-9-style sweeps over things, worlds, perspectives, history segments per thing, closure size
and identity-chain length, including branching worlds, multiple perspectives, conflicting evidence and identity
chains. Every native formulation was checked equal to production before timing.

**Overhead.** A trivial HTTP query costs about 1.6 ms; production's cost is dominated by round trips (about 0.7 ms
each, 96 % of reader time in the audit), native's by function evaluation.

**Root causes of the four slow cases** (each isolated by a controlled experiment):

| Case | Audit | Cause | Best formulation | Result |
|---|---|---|---|---|
| question context (exp3) | 2.1 s | `judged` re-evaluates `deciding` up to 6×; `excluded_by` negates over function streams (41-61 % of time); `parts_at` judges each edge in both recursive branches. Unbound over-computation ruled out | F2-rows: one query returning `deciding` rows, 3-line client mapping | 43-44 ms p50 (production 516-528 ms) |
| identity closure (exp2) | 7.7 s | `in_conflict` joins two `component` evaluations and re-judges each link at every recursion step; the recursion itself costs ~7 ms | C-rows: one `deciding`-row query over all same-as links, client union-find | 12-56 ms at 5-40 names |
| PI-10 measurement comparison | ~1.1 s | the `used × used` pair join (10 → 302-705 ms); removing the nested negation changes nothing | N3b | 62 ms (production 138-140 ms) |
| nested negation (TL-P-4) | 1.16 s vs 0.14 s | repetition, not negation as such | count helpers | as above |

**Engine or formulation? Both** (added in LABS-1.081). The same question, data and answer:

| Form | Warm time | Resident memory |
|---|---|---|
| nested functions as written | 145-521 ms | 491-794 MB |
| the same functions with shared calls | 58-67 ms | 91 MB |
| staged query | 9 ms | 49 MB |

Changing the formulation removes the cost. So does letting the engine share calls in the *same* formulation. The
engine source agrees: recursive calls are memoised, others run per row. That only recursive functions are memoised is
our inference, supported by the experiment. This is documented for TypeDB as an optimisation opportunity.

First-execution cost is cited from the handover (TL-P-7), not re-measured; first and warm timings are kept apart.

**Scaling.** Native cost is flat in unrelated data (exponent |e| ≤ 0.15 for things, worlds, perspectives) and grows
with history per content (e 0.3-0.7) and with closure size. Self-join forms grow super-linearly.

**Proposed B1 budgets (warm p95, lab hardware).** Per-call budgets are about 3× the trivial query cost plus the
measured rows-form p95; question budgets are at or below production p50. They were measured with a smaller judgement
library than the harness's (no world lineage or content classes); §9.6 sets B1's own targets.

| Function or question | Budget p95 | Rows form | Once form | Tally form | Audit form |
|---|---|---|---|---|---|
| judgement of one content (≤ 16 history segments) | 15 ms | meets | - | fails at ≥ 3 segments | fails |
| value_at / holds for one thing | 25 ms | meets | - | fails at 16 | fails |
| parts closure (≤ 31 / ≤ 63 nodes) | 60 / 75 ms | meets | fails at 63 | fails | fails (OOM at 63) |
| identity class of one name | 25 ms | meets | - | fails | fails |
| whole identity closure (≤ 40 names) | 150 ms | meets | - | panics (TL-P-8) | fails |
| question context | 100 ms | meets | - | fails | fails |
| PI-10 | 100 ms | meets (N3b) | - | - | fails |
| first execution after a schema change | ≤ 10× warm and ≤ 1 s | meets | meets | meets | fails |

A service must warm every query text after each start or schema change (TL-P-7).

**Materialisation.** One materialised variant was measured and is labelled NEEDS ARCHITECTURAL REVIEW; nothing is
adopted (item 39).

## 6. Python-independent capability matrix (E)

`native/` (README, `functions/uswm-core.tql` and `uswm-spatial.tql`, `questions/*.tql` with `manifest.json`,
`harness/run_all.sh`, `results/matrix.md` and `results.json`). The experimental functions are separate from the
production schema. Orchestration is Python; every semantic computation in the timed path is TypeQL.

Valid timed run: wm-e3-dev, 2026-12-16 11:48-12:49 UTC, 15 repetitions, under the timing lock, no sleep in the
window, one fresh server process per scenario group (23 restarts recorded). The run of 2026-12-15 overlapped
a sleep and is kept as invalid.

| Class | Count | Meaning |
|---|---|---|
| native-complete | 13 | every compared field computed natively and matching |
| native-complete* | 42 | the answer fields match; provenance detail (recorded_at, interval, conflicts, lifted_via) not computed |
| native-partial | 5 | PI-09 (mismatch: a corrected frame edge's old parameters give a second chain; reading parameters from the deciding support timed out or exhausted memory), PI-10 (comparison reasons D-CM-3 and DI-26 not computed), ST-13 (mismatch: the slot-conflict function is not wired into `holds`), CA-01 (timed out at 180 s), CA-02 (server OOM) |

**The four open questions, explained** (`native/discrepancies/README.md`). The table above is the recorded run.

| Question | Cause | Now |
|---|---|---|
| ST-13 | our `holds` function never asked whether the slot had a rival value | matches |
| PI-09 | our edge function read the old parameters of a corrected edge; the first correct version ran out of memory | matches |
| CA-01, CA-02 | repeated evaluation of nested functions: timeout, out of memory | match in 0.7 s and 0.5 s |

With both library gaps closed and calls shared, 60 of 60 match. PI-10 still lacks two comparison reasons (D-CM-3,
DI-26), and the `*` questions still lack provenance detail. Timings of the slowest questions vary between builds of
the library (PI-08 1.1-7.6 s; CA-02 0.5-39 s), so plan choice is not yet predictable.

Coverage: branching worlds (13 BR questions: inheritance, nearest-world precedence, no leakage into the base,
knowledge-at and branch-at limits, two-level chains, restart rule, slot override, stipulated denial), states
(NOT_YET_KNOWN, UNKNOWN, disputed, rejected, superseded, ended and restarted, uncertain validity), evidence
(supporting and conflicting, through identity), temporal validity, contextual identity, structural parts, causal
lifting. SR-01/SR-02 match with the parts closure unrolled to four levels.

**Latency in this harness is the composed-function form, not the rows form:** for example PI-03a 15.9 s, PI-08
238 s, SR-02 27 s, against 13-132 ms in production. The harness demonstrates correctness and expressiveness; the
performance harness (§5) and the discrepancy work (§6, §9.4) show the faster forms.

**Readability.** The function library is about 70 functions, each a small TypeQL rule with explicit world,
perspective, knowledge time and valid time parameters. The judgement chain (`wm_seen` → `wm_accepted` →
`wm_superseded` → `wm_usable` → `wm_verdict` → `wm_deciding`) reads close to the written contracts. The workarounds
(count helpers instead of negation, unrolled recursion, splitting joins into functions) hurt readability and are
listed as engine feedback.

**Additional engine findings** (native/INCIDENTS.md): F-1 negation over composed streams exhausts memory (TL-P-5);
F-2 memory kept after a query (corrected: allocator retention, TL-P-6); F-3 recursion around a judged step exhausts memory; F-4 some inline
joins time out where the same join inside a function answers.

## 7. Semantic and ontology proposals (G)

`docs/stage-e/labs-1080/decisions/`: one file per item with the affected contracts, counterexamples demonstrated by
a script beside it, the proposed rule, behavioural change against the frozen corpus (read-only), migration and open
owner points. Nothing implemented.

| Item | Recommendation | Owner decision needed |
|---|---|---|
| SQ-1 | one canonical ESTABLISHED `describes` rule (at t for `process_steps`, timeless otherwise); 0 frozen E1/E2 answers change | yes: it reverses a DI-39 frozen membership (CC entry) |
| SQ-2 | explicit `At(t)` / `TIMELESS` modes; remove the year-2200 sentinel; 0 of 185 E2 records change | yes |
| SQ-3 | omitted end = `end=None` = until superseded for all 13 writers; "unknown" stated explicitly | yes |
| SQ-4 | one supported generation per release plus an offline upgrader; drop pre-A0 paths (no retained database needs them); write only export format 4 | yes, including per retained database |
| D-1 | role-valued slots as schema (re-parenting works on populated data); event roles as profile functions (role specialisation blocked: `[DEX19]`, `[SVL14]`) | after B1 |
| D-2 | `@card(1..1)` on mandatory attributes and content roles as a new core module; closes a real gap (the library writes a `part-of` with no whole) | yes |
| D-3 | `parts_at` / `frames_linked_at`; rename the old functions `*_recorded_in` with a one-release alias | design approved; implementation in B5 |
| D-4 | exclusive office as a profile function over the native judgement | after B1 and TL-P-1 safety |
| D-5 | keep both keys; the id equals the hash of the key in 2,257 of 2,257 retained propositions; the double `@key` is redundant | later (K1) |
| D-6 | keep criterion 3 frozen; add test-side V-1 (load containment) and V-2 (record-level differential, 2,083 comparisons, 0 mismatches) now, V-3 (native versus Python) with B1 | approve V-1/V-2 |

## 8. Hygiene (F)

`feature/e3-b0-hygiene` (`e4fc36d` code, `63ced6f` gate record). A narrow Ruff configuration (pyflakes rules only,
production code only; run with `uvx ruff@0.17.3 check`, since adding it to the lock file needs network access).
Removed: the duplicate `WorldModel.find`, two unreachable blocks, five unused definitions and 20 unused imports.
Kept: `spatial.boxes_equal` (in the E2 capability inventory) and `spatial.IDENTITY`. No formatting, renaming,
restructuring or typing.

**Merged into main** as `de8ea98` (`--no-ff`), and pushed. Full record: `docs/stage-e/labs-1080/hygiene-gate/`.

Gate (2026-12-15 17:11-18:28 UTC, under the lock, no sleep): E1 267/272 and 272/272, E2 191/192, e2s 29/29 on both
main and the hygiene branch; the four-configuration suite passed (1,983 tests each); 10 of 10 freezes before, after
and again after the merge; Ruff clean.

**Full-answer comparison** (added in LABS-1.081, because the first comparison did not cover the returned answers):

| Set | Identical | Order-only difference | Beyond order |
|---|---|---|---|
| E1 original and revised (272 each), e2s (31) | all | 0 | 0 |
| E2 (229 records) | 218 | 11 | **0** |

The 11 are lists ordered by ids minted at load time. As a control, main compared with itself over three more runs shows
7-9 such differences and none beyond order. So the zero-difference condition holds for content, not for list order.

## 9. B1 implementation proposal (for final authorisation)

### 9.1 Aim and boundary
Deliver the native core judgement library: TypeDB functions that decide, for one statement, whether it holds, for a
given world, perspective, knowledge time and valid time. It sits beside the production reader and replaces nothing.

| In scope | Out of scope |
|---|---|
| world lineage, visibility, acceptance, supersession, usability | `value_at`, parts, spatial, causal and measurement readers (B2-B5) |
| validity at a time, the restart rule, nearest world, the decision | any change to the production schema or production readers |
| status: ASSERTED, STIPULATED, INFERRED, DISPUTED, UNKNOWN, NOT_YET_KNOWN | SQ-1 to SQ-4, D-2, D-6 |
| identity membership, including the rule that a conflicting link blocks a merge, and content classes, because the judgement depends on them | materialised (stored) judgements |
| supporting attestations and alternatives | Stage F |
| slot conflict, only as far as `holds` needs it to say DISPUTED | evaluators, questions, gold, fixtures and thresholds (all frozen) |

**Known gaps to close in B1 or report as not covered:** `holds` answering false because the slot has another value;
attested constraints; evidence detail. None of them may be filled in by Python without being listed in §9.3.

### 9.2 The library
One file per layer. A layer calls only the layers above it. Each function has a short contract naming the approved rule
it implements and the Python it mirrors. The signatures exist in the B0 library and have been exercised there.

| Layer | Functions | Returns |
|---|---|---|
| 1 Lineage | `wm_chain(world, k)`, `wm_seen(attestation, world, k)` | worlds with depth and limits; visibility |
| 2 Acceptance | `wm_accepted`, `wm_superseded`, `wm_usable`, `wm_alternative` | which attestations count for a perspective |
| 3 Time | `wm_inside`, `wm_verdict` | true, false or no verdict at t |
| 4 Identity | `wm_link_judged`, `wm_members`, `wm_class_of` | who counts as the same; which contents are one statement |
| 5 Decision | `wm_items`, `wm_kept`, `wm_deciding`, `wm_judged` | the deciding attestations; holds, does not hold or disputed |
| 6 Answer | `wm_basis_label`, `wm_recorded`, `wm_content_conflicts`, `wm_holds_answer`, `wm_support` | status, truth value, support |

### 9.3 What runs where
**The rule:** if a step needs a world-model rule to get right, it runs in TypeDB. Python may only rearrange results.

| Step | Where | Why |
|---|---|---|
| every function in §9.2 | TypeDB | semantic |
| identity classes, with the conflict block | **TypeDB** | semantic. The B0 performance prototype did this in Python (union-find plus the conflict rule); that is **residual semantic reasoning** and is not accepted |
| turning true/false counts into a status | **TypeDB** | a small rule, but still a rule. The B0 "rows" prototype did it in Python |
| nearest world, restart rule | **TypeDB** | semantic |
| grouping rows by question, sorting lists, converting types, building the answer object, serialising | Python | mechanical |
| choosing the query text, filling in parameters, choosing whether to send the UNKNOWN query | Python | orchestration; listed openly, and removed if one query can answer both |

Every Python step in the B1 adapter is listed in the B1 report as mechanical, orchestration or residual semantic. The
target for the last group is zero.

### 9.4 Two ways to run the same functions
- **Composable form (the architecture).** Callers use `wm_holds_answer` and the others directly. This is the intended
  design and the public surface.
- **Staged form (a speed path for single judgements).** One query applies the layer 1-4 functions and evaluates each
  attestation once. It is generated from one template, not copied by hand, and is tested against the composable form.
  B1 extends it to support and alternatives, and measures whether it is worth keeping.

### 9.5 Workarounds, and the design after an engine correction
None of these changes a contract or a signature. Each is applied by a generator at build time and kept out of the
source functions, so it can be removed in one place.

| Engine issue | Temporary workaround | Intended design once corrected |
|---|---|---|
| TL-P-9, calls not shared | a build step adds the redundant recursive branch to listed functions | plain functions; delete the build step and the staged form if it no longer helps |
| TL-P-1, panic on consume and negate | count helpers in place of negation | direct `not { ... }` |
| TL-P-8, panic on a self-joined recursive stream | evaluate a closure once; no self-join with `is` | natural joins |
| TL-P-10, argument narrowing | every helper has a branch for the other types | a plain body |
| TL-P-3, one variable from two branches | copy values per branch | direct assignment |
| no lists or role parameters | one function per declared slot | slots as schema (D-1), if approved |

**Risk to accept:** the shared-call branch relies on behaviour the TypeDB team has not confirmed. If they advise
against it, the staged form remains, and the composable form waits for the engine.

### 9.6 Steps and gates
| Step | Work | Gate to continue |
|---|---|---|
| 1 | layers 1-3 with contracts and unit cases | zero differences from Python on the reference worlds |
| 2 | layers 4-5, identity with conflicts | the same, plus identity graphs of 5 to 40 names with conflicts |
| 3 | layer 6 and the thin Python adapter | zero differences on every judgement in E1, E2, e2s and the reference worlds, on all compared fields |
| 4 | staged form with support and alternatives; keep or drop | the same zero differences; measured benefit |
| 5 | endurance and crash testing | below |
| 6 | B1 report, then stop for review | - |

**Differential rule.** Python stays as the reference throughout B1. Any difference is investigated and reported,
never waved through. A list whose order is not part of the contract is compared as a set, and the report says so.
No production path is replaced in B1. Zero differences is a condition for proposing that later, not permission to do it.

**Endurance, memory and crash gates** (isolated, capped servers only):

| Test | Pass |
|---|---|
| sustained run: 1 hour or 10,000 judgements in one process, whichever is longer | every answer correct; no panic, timeout or restart |
| memory growth | live heap after warm-up does not trend upwards; resident memory levels off |
| concurrency: 1, 4 and 8 clients | no out-of-memory kill at a 2.5 GB cap; peak reported per client count |
| schema change and database recreation, 25 cycles each | no growth trend |
| fresh databases: 100 first executions of every query text | no panic (TL-P-1 shows itself on first execution) |
| kill the server during a run, then restart | clean recovery and the same answers |

**Speed targets.** These are B1 targets, not frozen evaluation thresholds, which stay untouched.

| Case | Target (warm p95) | Today |
|---|---|---|
| one judgement, ordinary | 25 ms | staged p50 6-23 ms; production p50 7-38 ms |
| one judgement in an identity cluster | 150 ms | staged p50 50-126 ms |
| one judgement on a slot | 150 ms | staged p50 341 ms: **not met** |
| first execution | 1 s | up to 0.9 s |

Missing a speed target does not fail B1, because nothing in production depends on it. It blocks proposing a replacement.

### 9.7 Viability
B1 is viable on TypeDB 3.14.1 without an engine correction. Correctness has been shown on the harness. Not yet shown:
behaviour at larger identity sizes in the shared form, concurrency, longer endurance, and stable plan choice. B1's
gates test each of these.

## 10. Updated workstream sequencing

| Workstream | Change from LABS-1.079 | Effort (rough) |
|---|---|---|
| B1 core judgement | composable functions with shared calls; staged query for `holds`; no client-side semantics | medium |
| B2 readers on the native core, loader removal | unchanged in aim; readers call the B1 functions; starts only with separate approval | medium-large |
| B3 identity | membership with the conflict rule must be native; the fast client union-find is not acceptable; scale to 40 names untested in the shared form; avoid TL-P-8 | medium |
| B4 dynamics and causality | causal questions now answer (CA-01/02 under 1 s), but PI-08 is at 1-8 s: plan stability first | medium-large |
| B5 structure and space | `parts_at2` meets budgets to 31 nodes, fails at 63; PI-09 is now correct but takes 0.2-0.8 s against 9 ms | medium |
| B6 schema constraints | D-1, D-2, D-4 designs ready; after owner decisions | medium |
| B7 conventional refactoring | unchanged; after B2-B6 | as before |
| F1 application consolidation | still fallback only | small-medium |

## 11. Incidents and deviations

1. **Unapproved image pull.** While inspecting the anonymous volume, `docker run alpine` pulled `alpine:latest`
   from Docker Hub without asking. The image was removed afterwards.
2. **Lab server failures.** The lab server was OOM-killed three times (17:24, 17:27, 17:31 UTC) and panicked once (TL-P-1, 17:25) on 2026-12-15 by
   development and smoke queries, before the dev server and caps existed. It was restarted each time (by me, later
   by the performance agent as authorised); no retained data was involved.
3. **Sleep.** `caffeinate -ims` does not prevent lid-closed (clamshell) sleep. Overnight runs on 2026-12-15/16
   overlapped sleep and are kept as invalid records; every affected run was repeated with no sleep in the window.
4. **Agent interruption.** Two agents stopped on a network error overnight and were resumed; interrupted runs were
   marked invalid and repeated.
5. **Load.** The performance reruns of 2026-12-16 ran at a 1-minute load of 3.3-6.5 (other agents' work); those
   records are flagged. Measurements within 60 s of a server restart were rerun.
6. **Ruff not in the lock file** (no network access); it runs via `uvx`.
7. **One handover check** reused a database name of a running batch, so at most one of 100 runs in one batch is
   uncertain (recorded in the handover).
8. **Public visibility.** The handover branch is in the public repository (internal handover, not an issue).
9. **Lab databases.** All `b0-perf-*`, `b0-sem-*` and the handover's databases are deleted. The dev server keeps the
   harness's `b0-pin-*` databases, recreated on each run.

10. **LABS-1.081: a shell error skipped the ZIP privacy check before the handover push.** Run straight afterwards: no
   hits, and the ZIP matches its folder.
11. **LABS-1.081: my own stopped runs.** One soak mode was replaced after a query hit the 300 s timeout. One library
   version returned empty answers (TL-P-10); its 14 mismatches were found by the harness and corrected.

**Servers now.** The three experimental containers (lab, crash, dev) are stopped; their compose file, named volumes and scripts are
kept (the heap-study container was disposable and is removed). The retained server was not changed or restarted.

## 12. Decisions requested

**Needed now**
1. **Final B1 authorisation** in the scope of §9: the native core judgement library, beside production, replacing
   nothing.

**Needed before later workstreams (not for B1)**
2. SQ-1 to SQ-4 and D-2 (§7). B1 is built to today's contracts and implements none of them.
3. D-6: the test-side checks V-1 and V-2. B1's differential gate does not depend on them.
4. When to merge `feature/e3-b0-native` and `feature/typedb-handover`, after your final review.
5. Whether to set a memory cap on the retained server. It has none, and nothing was changed.

**Already decided in LABS-1.081:** hygiene merged; handover ZIP cleared for internal distribution; retained server left
unchanged; idle experimental servers stopped.
