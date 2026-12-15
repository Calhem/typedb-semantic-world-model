# E3-A performance audit: DI-39 and DI-29 latency, query volume and consolidation (LABS-1.079, auditor `perf`)

Read-only audit. No production code, schema, data or test was changed. Every database used was a disposable
`wm-e3a-perf-*` copy built by the unchanged E2 loader; all were dropped (list at the end). Paths are relative to the
repository (`<repo>` = the audited checkout, production code identical to `7249684`).

## 1. Summary

- **The measurements reproduce the recorded A/B.** In-process reader time, six timing rounds per revision over all
  192 scored E2 questions (selective path): p95 **310 ms (7ade247) → 426 ms (f42c87d, DI-39) → 409 ms (7249684,
  DI-29)**; recorded 317 → 427 and 396 → 410 ms.
- **DI-39's cost is extra round trips, not heavier queries or Python work.** E2 issues 15,885 queries in 4,359
  transactions before DI-39 and **19,855 queries (+25 %) in 5,407 transactions (+24 %)** after. Rows returned grow only
  13 % and the payload 15 %. Python time per question is unchanged in proportion: **96-97 % of reader time is spent
  waiting on TypeDB** at every revision.
- **The engine is not the bottleneck; the access pattern is.** The median library query takes **0.70 ms** end to end
  (p95 1.4-1.7 ms). Questions are slow because one reader call issues hundreds of them: X-007 issues 875 queries in
  280 transactions. **52 % of all queries repeat a query already run, with the same text and parameters, earlier in
  the same question**, and **65 % return no rows**.
- **DI-39 mechanisms** (call-stack attribution, §4):
  - (a) `measurements` judges each activity's describes links through `_description_links`, which loads all of the
    activity's content twice: once timelessly and once at t. The load does not depend on t. Each call also gets a
    fresh memo.
  - (b) `measurement_calibration` (39-B) calls `_admissible_accounts` without a memo once per activity row. Each call
    reloads every event description in the world.
  - (c) `process_steps` calls `_links(occ, "occurrence", t)` per step. That is a full subject `_view` (identity plus
    every attestation about the occurrence, any type) beside the `descriptions()` load that already reads the same
    describes links.
- **DI-29 has no measurable cost.** The query count, transaction count, rows and payload are identical at f42c87d and
  7249684, question by question. Python time per family differs by under 2 ms in total. The recorded +14 ms p95 is
  within the run-to-run spread measured here: identical query streams differ by up to 11 % in median between sets
  (X-007: 1,193 vs 1,065 ms).
- **Consolidation could remove most of the DI-39 cost, and more, without changing an answer.** The two largest
  opportunities are (1) one per-question cache of `_view`/`_load` results, keyed by its real inputs (not t), and
  (2) one query per `_load` level instead of 5-8 follow-ups. Ranked list in §6.

## 2. Protocol

- **Revisions.** `7ade247` (LABS-1.077 start, the parent of the first DI-39 commit `c28c1dc`: verified with
  `git log --format='%h %p' -1 c28c1dc`). `f42c87d` (DI-39 39-B tip; `src/` identical to `c772d43`, the DI-29 A
  baseline: `git diff --stat c772d43 f42c87d -- src` is empty). `7249684` (DI-29 29-G tip, production code of the
  audited checkout). Each was exported with `git archive <rev> src evaluation benchmark/e2/questions
  benchmark/e2/fixtures benchmark/e1/fixtures schema pyproject.toml` into `perf/rev-<rev>/`. `pyproject.toml` and
  `evaluation/` are identical across the three.
- **Runner.** `perf/instrument.py` (runtime instrumentation only):
  - It wraps `worldmodel.typeql.run/rows/documents`. Every library query goes through `run`
    (`<repo>/src/worldmodel/typeql.py:53`), and `rows`/`documents` materialise the answer stream, so their wall time
    is the full round trip including streaming.
  - It proxies `WorldModel.driver`, timing transaction open and close, and wraps each E2 plan step's reader call.
  - It loads each scenario with the unchanged E2 loader, warms up with one pass, runs one counting pass (call sites,
    payload proxy, repeated identical queries), then three timing rounds.
- **Measure.** Reader time is the harness's own step timer, summed over the plan (`plan_ms`), measured in process. It
  excludes the E2 parent's IPC overhead, so absolute values sit slightly below the E2 records. "DB time" is the sum of
  query round trips plus transaction open/close. "Python time" is reader time minus DB time.
- **Rounds.** Two sets: A, B, C with the counting pass (16:04-16:11Z), then C, B, A (16:11-16:17Z). Each set held the
  INFRA-1 exclusive lock and ran under `caffeinate -ims` (`perf/run_all.sh`, `perf/run_set.sh`). The result is six
  timing rounds per revision. The per-question median over the six is taken, then p50/p95/max over the 192 questions
  (linear interpolation, the DI-29 A/B method).
- **Sleep check.** The last Sleep/Wake events were at 14:57Z, before the runs (`perf/data/run_all.log`). The runs are
  valid.
- **Payload proxy.** The total length of `str(concept)` over every returned cell (rows), or of the JSON text (fetch
  documents). It is a relative measure of transfer volume, not bytes on the wire.
- **Call-site attribution.** `perf/data/deep-*.jsonl`: a counting-only rerun of 8 questions at A and B, recording the
  16 innermost library frames of every query. Summary in `perf/deep-attribution.txt`.
- **Errors.** C-029, X-024 and X-025 end with an execution error at all three revisions (the same plans stop early
  everywhere). They are kept in the distribution, as the E2 harness keeps them.

## 3. Results

| | p50 | p95 | max | queries | transactions | rows | payload proxy | repeated queries | reader ms (sum) | DB share |
|---|---|---|---|---|---|---|---|---|---|---|
| 7ade247 | 56.2 | **310.1** | 805 | 15,885 | 4,359 | 24,192 | 6.93 M | 8,495 (53 %) | 17,731 | 96 % |
| f42c87d | 59.6 | **426.3** | 1,193 | 19,855 | 5,407 | 27,366 | 7.94 M | 10,260 (52 %) | 22,722 | 96 % |
| 7249684 | 59.1 | **409.2** | 1,065 | 19,855 | 5,407 | 27,366 | 7.94 M | 10,260 (52 %) | 22,138 | 96 % |

Python time summed over all 192 questions: 663 ms (A), 807 ms (B), 800 ms (C). By family (p95, ms):

| | C | F | M | P | S | X (incl. XI) |
|---|---|---|---|---|---|---|
| 7ade247 | 207 | 60 | 205 | 143 | 23 | 490 |
| f42c87d | 207 | 61 | 292 | 225 | 22 | 621 |
| 7249684 | 208 | 63 | 290 | 223 | 24 | 617 |

As in the records, the increase is all in M, P and X. Largest per-question changes, A / B / C (from
`perf/tables.txt`):

| Question | ms | queries | transactions | rows (A / B) | Python ms |
|---|---|---|---|---|---|
| X-007 | 805 / 1193 / 1065 | 683 / 875 / 875 | 232 / 280 / 280 | 1315 / 1683 | 31 / 43 / 41 |
| X-018 | 260 / 509 / 428 | 244 / 419 / 419 | 50 / 92 / 92 | 278 / 380 | 9 / 15 / 14 |
| X-016 | 253 / 455 / 427 | 238 / 413 / 413 | 49 / 91 / 91 | 270 / 364 | 9 / 14 / 14 |
| M-002 | 309 / 509 / 454 | 269 / 411 / 411 | 99 / 137 / 137 | 298 / 392 | 9 / 14 / 13 |
| X-005 | 510 / 678 / 625 | 394 / 506 / 506 | 133 / 161 / 161 | 779 / 1017 | 18 / 24 / 25 |
| X-006 | 496 / 626 / 626 | 405 / 517 / 517 | 136 / 164 / 164 | 786 / 1024 | 19 / 25 / 25 |
| X-002 | 320 / 426 / 387 | 279 / 356 / 356 | 90 / 111 / 111 | 401 / 443 | 11 / 14 / 13 |
| M-016 | 190 / 295 / 296 | 166 / 254 / 254 | 50 / 74 / 74 | 183 / 235 | 6 / 9 / 9 |

Latency tracks the query count almost linearly: about 1.1-1.2 ms of reader time per query, transaction overhead
included, at every revision.

## 4. DI-39: mechanisms (each measured)

Attribution from the deep call stacks (`perf/deep-attribution.txt`):

| Question (reader) | Queries A → B | Added queries come from | Of the added, repeats of an earlier identical query |
|---|---|---|---|
| X-016 (process_steps) | 238 → 413 (+175) | `_links` → `_contents` | 93 |
| X-007 (measurement_calibration) | 683 → 875 (+192) | `_description_links` +132, `_admissible_accounts` +60 | 124 |
| M-002 (measurements, measurement_calibration) | 269 → 411 (+142) | `_description_links` +132, `_admissible_accounts` +10 | 115 |
| X-005 (measurement_calibration) | 394 → 506 (+112) | `_description_links` +77, `_admissible_accounts` +35 | 49 |
| P-004 (process_steps) | 145 → 215 (+70) | `_links` → `_contents` | 25 |
| M-006 (compare_measurements) | 119 → 185 (+66) | `_description_links` | 39 |
| X-002 (measurements) | 279 → 356 (+77) | `_description_links` | 14 |
| M-015 (measurements) | 200 → 255 (+55) | `_description_links` | 10 |

**Mechanism 1: 39-A in the measurement listings** (`<repo>/src/worldmodel/qualities.py:238-242`).
- Each activity of each record now gets `occurrence_links` from `_description_links(world, act, t, ..., _Memo(...))`,
  with a **new memo per activity**.
- `_description_links` (`<repo>/src/worldmodel/dynamics.py:593-605`) calls `_links` twice, at `TIMELESS` and at `t`.
  Each call is a `_contents(world, act, ("describes",), t, ...)` (`dynamics.py:560-572`).
- `_contents` calls `_view(world, as_of, perspective, None, [subject])` (`<repo>/src/worldmodel/model.py:1948`). That
  is the identity closure plus a load of **every attestation of any type naming the activity**, then a type filter in
  Python (`model.py:1950-1951`). The load does not use `t`, so the two calls issue the same queries.
- The same activity's describes links are also loaded by `occurrences_of` (`dynamics.py:694-700`, its own
  `_load(types=["describes"], subjects=[act])`), so one activity's links are read three times.
- `compare_measurements` and `measurement_calibration` inherit this through `_measurement_entries` /
  `measurements` (`qualities.py:209`, `<repo>/src/worldmodel/laboratory.py:332`).

**Mechanism 2: 39-B in `measurement_calibration`** (`<repo>/src/worldmodel/laboratory.py:340-346`).
- For every (record, activity, instrument) row, `wm._admissible_accounts(world, act["activity"], ...)` runs
  **without a memo**.
- Without a memo it loads every event description in the world, `_load(types=["event"])` (`dynamics.py:194-196`),
  and keeps one in Python.
- The same row already obtained `act["start"]` from `interval()` (`qualities.py:233`), which does the same load. So
  39-B doubles a whole-world event load per row.
- In X-007 this alone adds 60 queries (52.6 → 119.2 ms of DB calls).

**Mechanism 3: 39-A in `process_steps`** (`<repo>/src/worldmodel/dynamics.py:1103-1133`).
- Each step occurrence's `description_links` comes from `_links(world, occ, "occurrence", t, ...)` (line 1129-1131),
  a full subject `_view` of the occurrence: identity plus all its attestations, any type.
- The step already called `self.descriptions(world, occ, ...)` (`<repo>/src/worldmodel/model.py:1776-1783`). That
  loads the occurrence's identity and its describes attestations, type-filtered.
- The memo created at line 1108 is shared within the call, but its `links` key includes `t` and the subject, and each
  occurrence is a new subject, so nothing is reused across steps.

**Mechanism 4: profile readers** (`check_action`, `official_act`, `replacement`, sampling accounts:
`<repo>/src/worldmodel/agency.py:115-136`, `organisation.py:246-254`, `mechanical.py:110-117`,
`laboratory.py:97-103`).
- `_occurrence_entries` (`dynamics.py:607-640`) judges every link at **every admissible start** (39-B). Each start is
  one `_description_links` call, so 2 × `_contents` per start.
- Each status goes through `_status_at` → `occurrence_status` → `exists`.
- The memo caches per (subject, side, t), so each distinct start costs a full reload. These readers are a small part
  of E2 (the X-019/X-020/X-022 office questions: +77 queries each).

**What it is not.**
- Not heavier queries: per-query latency is unchanged (median 0.70 → 0.68 ms) and the largest single query
  *decreased* (55 → 22 ms).
- Not larger transfers: rows +13 %, payload +15 %, against queries +25 %.
- Not Python processing: 663 → 807 ms over 192 questions, under 1 ms per question on average, against +4,991 ms of
  DB time.

## 5. DI-29: mechanism

DI-29 (29-A to 29-G, `c7813c4`, `2a4475c`, `265c882`, `dfdbd81`, `59c36c4`, `20c583f`, `7249684`) adds provenance
fields:
- `sides`, `attestations`, `claim_support`, `support`, `positions`, `constraint_support`, `disputed`, `alternatives`
  and `links_considered`.
- They are built from records the readers already hold. For example, `_links_considered` (`dynamics.py:642-654`)
  reads `memo.links`, filled by the same question's `_links` calls.

Measured:
- **The same 19,855 queries, 5,407 transactions, 27,366 rows and payload at f42c87d and 7249684**, question by
  question.
- Python time per family B → C: C 79.8 → 80.0, F 38.0 → 38.7, S 24.0 → 25.9, M 167.4 → 168.1, P 122.3 → 121.0,
  X 375.9 → 366.5 ms (sums over the family's questions).
- p95 409 ms at C against 426 ms at B: C is faster in this run, with identical query streams, which shows the
  run-to-run spread.

Conclusion: DI-29 is cost-neutral within measurement resolution. The recorded +14 ms (396 → 410) is noise of the
same size as the spread here.

## 5a. Whole-world loading and Python-side filtering (owner priority)

**Method.** `perf/overfetch.py` instruments `WorldModel._load` at runtime, at `7249684`, on the selective path. It
covers all 192 class-H questions on 23 disposable databases, one measured pass after a warm-up. Raw data:
`perf/data/overfetch-7249684.json.gz`. Summary: `perf/overfetch-summary.txt`.

For every load it records:
- the caller;
- the filters;
- the attestations returned;
- the queries, rows, payload proxy and DB time inside the call.

For the two over-wide patterns, it also does two things:
- It counts what the caller actually keeps.
- It **replays the filtered load that already exists in the library**, on the same database and with the same
  counters. The replay's result is discarded, so no answer changes.

Totals:
- `_load` accounts for 17,554 of the 25,670 queries in this pass (68 %).
- The other queries are identity link discovery (`_linked_ids`), `_absent`-style probes outside `_load`, and readers'
  own queries.

| Rank | Call site | What it loads → what the caller uses | Calls (questions) | Queries | Rows / payload | DB ms | Existing filtered alternative (replayed) | Saving |
|---|---|---|---|---|---|---|---|---|
| 1 | `_contents` → `_view(type=None)` (`<repo>/src/worldmodel/model.py:1948`, `_view` `model.py:1377-1388`) | Every attestation of every type naming the subject (and its aliases) → only the requested types (`describes` 430×, `reports`/`produced` 152× each, `calibration-of`, `causes`, …). **2,049 returned, 663 used (32 %)** | 866 (95) | 6,996 | 6,481 / 2.19 M | 5,723 | `_load(types=<requested>, subjects=members)`: 4,058 queries, 2,640 rows, 0.78 M, 3,157 ms, the 663 used returned | **-2,938 queries (-42 %), -64 % payload, -2.6 s (-45 %)** |
| 2 | `_admissible_accounts` without a memo (`<repo>/src/worldmodel/dynamics.py:194-196`) | Every event description in the world → one description's accounts. **2,711 returned, 341 used (13 %)** | 349 (76) | 1,802 | 9,148 / 2.67 M | 1,867 | `_load(types=["event"], contents=[d])` (O-3, already used by scoped memos, `dynamics.py:101-102`): 1,757 queries, 1,194 rows, 0.35 M, 1,348 ms | Per call: **-87 % rows/payload, -28 % DB time, but the same round trips**. Memoised once per question instead (the whole-world load is reusable for every description): **1,802 → 385 queries, 1,867 → 380 ms** |
| 3 | `_frame_edges` (`<repo>/src/worldmodel/physical.py:214`) | Every frame-transform at t → the edges the chain search visits | 43 (42) | 306 | 1,313 / 0.34 M | 322 | None without a new query: the graph search needs the edges it may visit. A native path function (PI-09: one query) or a per-question cache | Needed by semantics (the search reports `edges_in_graph`); cache only |
| 4 | `events()` without a participant (`model.py:1755`) | Every event in the world | 24 (20) | 131 | 626 / 0.19 M | 137 | None: the reader lists every event | Needed (listing reader) |
| 5 | `_Memo.events()` unscoped (`dynamics.py:102`) | Every event in the world, once per memo | 26 (18) | 132 | 407 / 0.13 M | 122 | `contents=` scope (O-3), where the descriptions are known in advance | Small; already once per memo |

Not exercised by E2, but the same pattern:
- `_Memo.occurrences` (`dynamics.py:107-116`) loads every `describes` link in the world. It had zero calls here,
  because E2's memos are scoped or not reached.
- `identity(ids=None)` (`model.py:1314-1316`) loads every same-as link. It is used by `_closure`, `model.py:2046`.
- `_closure` (`model.py:2045`) loads every link of the type. It traverses, so it needs them.
- `account_attestations` (`dynamics.py:214`) is a write-side helper that loads every event to keep one description.

**Ranked by measured cost.**
1. `_contents`' all-type subject load is the largest by far: 6,996 queries and 5.7 s of DB time over E2, 27 % of all
   queries.
   - It is not a whole-world load, but it reads about three times what it keeps.
   - Each call costs 8 queries, against 2 for a one-type subject load: `_load` runs `_absent`, a head and the anchored
     follow-ups per (type, subject) pair, and type None skips the `_absent` short-cut.
   - **Equivalence caveat:** `_view` also feeds the loaded attestations' other players to `_selective_identity`
     (`model.py:1350-1357`). A type-filtered load computes identity for fewer players.
   - The players of the kept records are the same, so answers should not change. But the existing selective-vs-full
     comparison tests must confirm it before adoption. This is an implementation-equivalence check, not a contract
     change.
2. The `_admissible_accounts` whole-world loads come next: 1,802 queries and 1.9 s.
   - They are reached from `process_steps` (115 calls), `measurement_calibration` and `measurements` (82 each),
     `before` (32), `compare_measurements` (25), `effects_of` and `interval`.
   - In X-007 there are 24 whole-world loads returning 148 attestations, to use 24.
   - The `contents=` filter cuts transfer by about 87 % but not round trips. The `_load` skeleton costs about 5
     queries whatever the filter. So **memoising per question is the larger saving (-79 % of these queries)**, and
     both together are best.
3. The remaining whole-world loads (frame edges, event listings) are needed by their readers. They cost under 0.6 s
   over E2.

**The ~5-8 query per-subject load, measured.**
- A one-type, one-subject `_load` takes **2 queries median** (min 2, max 15): `_world_chain` plus `_absent`, when
  `_absent` short-cuts.
- An all-types one-subject load takes **8 median** (max 18).
- Two (type, subject) pairs take 11, three take 16, four take 21.
- So the cost grows linearly at about 5 queries per pair that has content: `_level` head plus 4-6 `_anchored`
  follow-ups (`model.py:1111-1244`).
- The native alternative is one query per pair, or one per load, returning the attestation with its roles,
  acceptances and supersessions. That is item 3 of §6, with its DI-9 caveat.

**Writes: one query per id.**
- `_kinds_of` (`model.py:781-795`) issues one `match $x has wm-id == $id; $x isa! $t; ...` per role-player id.
- While the fixtures were loading, 556 `attest` calls issued 2,994 queries (median 6 per call, max 12). Of these,
  **1,231 (41 %) were `_kinds_of` lookups**, one per id, taking 785 ms.
- A single query with the ids as a list parameter, or a disjunction of ids, would make it 1 per call. Estimate: -675
  queries on these fixtures, about -0.4 s.
- Similar per-id loops exist in `physical.names` (`physical.py:203-206`, a convenience reader) and `_linked_ids`
  (chunks of 50, `model.py:1342-1345`, already batched).

**Native alternatives (schema functions).**
- The pilot functions in `py-independent/queries/functions.tql` compute "usable", "verdict at t" and "accounts of a
  description" in the database: `wm_usable`, `wm_verdict`, `wm_accounts($d, w, p, k)`.
- With them, items 1 and 2 become one round trip each, in place of 5-8.
  - PI-07 (`before`, two descriptions' accounts) runs in 1 query and about 5 ms, against the reader's 10 queries and
    14-15 ms.
  - PI-08 (`causes_of` with lifting) runs in 1 query and about 75 ms, against 128 queries, 40 transactions and
    147 ms.
- But the function form also showed **expensive and fragile cases**:
  - PI-10's comparison took about 1 s in TypeDB, against the reader's 140 ms.
  - TL-P-1 is a server panic.
- So schema functions are the right destination for usable/verdict/accounts, and filtered loads plus per-question
  memoisation are the safe short-term change.

## 6. Consolidation opportunities, ranked by measured saving

Savings are counted on E2 at 7249684. Each preserves every answer, because it changes only how often the same records
are read. None changes a judgement, so none needs an owner semantic decision.

1. **Per-question cache of subject loads, keyed by their real inputs.**
   - Key: `_view`/`_load` by (world, as_of, perspective, types, subjects, at, contents). `t` is not part of the
     `_contents` load.
   - **10,260 of 19,855 queries (52 %) repeat an identical earlier query in the same question.** Their measured
     round-trip time is 8.3 s of the 16.6 s of query time in the counting pass.
   - The DI-39 paths alone account for 469 of the repeats among their 889 added queries on the 8 attributed questions.
   - Precedent: `_Memo` already does this for world-wide event and describes loads (LABS-1.012,
     `dynamics.py:78-116`).
   - The risk is limited to cache scope: one read operation, as `_Memo` already guarantees.
2. **Share one memo per reader call** in `measurements` (`qualities.py:242` creates one per activity) and pass it to
   `_admissible_accounts` in `measurement_calibration` (`laboratory.py:344`), as `occurrence_status` and
   `_events_claiming` already do (`dynamics.py:672-679`).
   - This removes mechanism 2 entirely: whole-world event loads drop from one per row to one per question. That is
     -60 queries on X-007 and -35 on X-005.
   - It also removes the second `_links` load in `_description_links`, if `_links` memoises on (subject, side) and
     judges at each t from the same records: about -50 % of mechanism 1.
3. **One query per `_load` level instead of 5-8.**
   - `_level` (`model.py:1111-1194`) runs a head `fetch`, then separate anchored follow-ups (`_anchored`,
     `model.py:1231-1244`) for parameters, roles, acceptances, supersession pairs, supersession attributes and the
     successors' acceptances.
   - Every level also runs `_world_chain` (`model.py:1067-1081`) and an `_absent` probe (`model.py:1295-1310`).
   - By call site, `_anchored` + `_world_chain` + `_absent` + `_level` make **17,518 of 19,855 queries** (`_anchored`
     9,410; `_world_chain` 3,623; `_absent` 2,345; `_level` 2,140), and 65 % of all queries return no rows.
   - A TypeQL 3 `fetch` with nested subqueries can return an attestation with its roles, acceptances and
     supersessions in one round trip. This must be measured against the documented reasons for the split: DI-9 F2/F6
     found single-query forms whose cost grew with database-wide relation counts (`model.py:1196-1203`,
     `docs/stage-e/stage-e-di9-optimisation.md`).
   - At about 0.7 ms per round trip, folding 6 queries into 1 saves about 3.5 ms per level if the combined query is
     not slower. That must be shown per form on the DI-9 scaling databases before adoption.
4. **Cache `_world_chain` per (world, as_of) per question.**
   - It is re-asked for every `_load` (3,623 queries, 2.7 s), and the answer can change only with a branching write.
   - It is cacheable for the same scope as `_Memo`.
4b. **Type-filter `_contents`' subject load** (§5a rank 1). Measured -2,938 queries, -2.6 s and -64 % payload over E2.
   It needs the selective-vs-full equivalence tests because of `_selective_identity`'s player set.
4c. **Filter and memoise `_admissible_accounts`** (§5a rank 2). Measured: memoised per question, 1,802 → 385 queries;
   `contents=` cuts payload by 87 %.
4d. **Batch `_kinds_of` on writes** (§5a). This is 41 % of write-path queries, one per id.
5. **Drop the duplicated describes reads in `process_steps`.** Derive `description_links` from the one subject load
   that `descriptions()` already performs, or from `memo.occurrences`. This is -175 queries on X-016/X-017/X-018.
6. **Move "visible describes links of X, judged at t" into a TypeQL function.**
   - The pilot in `py-independent-matrix.md` shows `wm_link_established` (usable, verdict at t, undisputed, identity
     members) computed in one round trip: PI-08 runs in 1 query against the reader's 128 queries and 40 transactions.
   - This is the long-term form of items 1, 2 and 5. Latency must be checked per question, because the function
     library pays its own execution cost (§7).

Items 1, 2, 4 and 5 are application changes with no semantic content. Item 3 needs the DI-9 scaling protocol. Item 6
is E3-B work.

## 7. Database engine against application

Measured engine costs:
- **Per-query latency.** The median library query is 0.70 ms through the Python driver, p95 1.4-1.7 ms, including
  network and driver overhead and answer streaming (`perf/data/set1-*.jsonl`, counting pass). The largest single
  query was 22-108 ms.
- **Transactions.** Transaction open and close are the remainder of DB time: about (17,068 - 14,236) ms / 4,359 ≈
  0.65 ms per transaction at 7ade247. This is approximate, because it compares a timing pass with the counting pass.
- **HTTP pilot queries** (`py-independent/http-results.json`): one-shot read transactions of the candidate function
  library take 2-25 ms each, including transaction open. Recursive identity and link functions are the expensive
  ones.

The split:
- **Application:** about 96 % of reader time is waiting on round trips that the access pattern multiplies:
  - about 400-900 queries per slow question;
  - 52 % repeats;
  - 65 % empty answers, mostly the `_absent` probes, empty anchored follow-ups and empty `_world_chain` lookups by
    design;
  - one transaction per `_load`.
- **Engine:** the DI-9 records already document 3.14.1 planner behaviour that forced the multi-query `_level` form
  (single-query supersession lookups growing with database-wide relation counts, F6). This audit did not re-measure
  those forms. They are the constraint on consolidation item 3.
- **New engine defect found by this audit:** a query-local `with fun` combined with the pilot's function library made
  TypeDB 3.14.1 panic and exit ("internal error: entered unreachable code" at `executor/instruction/checker.rs:485:83`).
  This is TL-P-1 in `py-independent-matrix.md`, with its reproduction. It is not a performance limitation, but it
  bears on moving logic into functions.

## 8. Files

- `perf/instrument.py`: the runtime-instrumented runner.
- `perf/run_set.sh`, `perf/run_all.sh`, `perf/locked.sh`: the protocol, lock and caffeinate.
- `perf/analyse.py`: summary tables.
- `perf/rev-<rev>/`: the `git archive` exports.
- `perf/data/set{1,2}-<rev>.jsonl`: raw per-question, per-step records. Set 1 includes the counting pass, with every
  query's call site, rows, payload proxy, text prefix and a parameter hash.
- `perf/data/deep-<rev>.jsonl`, `perf/deep-attribution.txt`: the 16-frame call-site attribution.
- `perf/summary.json`, `perf/summary.txt`, `perf/tables.txt`: the derived figures.
- `perf/data/run_all.log`: the run log with timestamps and the sleep check.
- `perf/overfetch.py`, `perf/run_overfetch.sh`, `perf/data/overfetch-7249684.json.gz`, `perf/overfetch-summary.txt`,
  `perf/data/run_overfetch.log`: the whole-world and over-wide load measurement (§5a; run 16:39-16:41Z, no sleep).

Disposable databases created and dropped by these runs: listed per run in `perf/data/run_all.log` (every
`wm-e3a-perf-<scenario>-<hex>`, 23 per revision run, 5 per deep run and 23 for the overfetch run (listed in
`perf/data/run_overfetch.log`), each dropped by the loader at the end of its scenario). The pilot's databases are listed in `py-independent-matrix.md` §6.
