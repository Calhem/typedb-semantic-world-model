# Server incidents during the native harness work (LABS-1.080 E3-B0, tag `pin`)

TypeDB 3.14.1, image digest as in `<repo>/environments/e3-lab.compose.yaml`.

| # | Time (UTC) | Server | Kind | Query | Notes |
|---|---|---|---|---|---|
| I-1 | 2026-12-15 17:24:57 | wm-e3-typedb (lab, no memory cap then) | OOM kill (OOMKilled=true, exit 137) | holds for existence(pump-9) in v1 at T14 through `wm_holds_answer` (first library draft: `wm_judged` as a disjunction with negations over `wm_deciding`, itself a negation over `wm_kept`) | db b0-pin-nx-lineage (about 20 attestations). Restarted by the coordinator. |
| I-2 | 2026-12-15 17:27:19 | wm-e3-typedb (lab, 2.5 GB cap) | OOM kill (OOMKilled=true, exit 137) | `native/repro/oom-negation-over-streams.query.tql` with `native/repro/oom-negation-over-streams.tql` (the then `wm_judged`) | Bottom-up probes just before it answered: wm_chain, wm_seen, wm_usable, wm_members, wm_class_of, wm_items (115 ms), wm_kept (161 ms), wm_deciding (273 ms). Only the `wm_judged` layer (each branch consumes `wm_deciding` positively and inside `not`) exhausted memory. transactionTimeoutMillis 15000 did not stop it. Restarted by the coordinator; development moved to wm-e3-dev. |

Finding: composing negation over function streams (a `not { let ... in f(...) }` where f is itself defined by a
negation over another function stream) exhausts memory on a tiny database; the cost is not data size. Workaround
in the library: single-return aggregate helpers (`return count(...)` / `return min(...)`) and comparisons of their
values (`wm_near`, `wm_count`, `wm_judged`, `wm_basis_label`, `wm_holds_answer`, `wm_link_count`).
| I-3 | 2026-12-15 17:31 (approx.) | wm-e3-dev (1.5 GB cap) | OOM kill (OOMKilled=true) | BR-12 (`native/questions/BR-12.tql`, holds existence(occ-fit-1) in v-nofit at T12, e2-x-plant-1), first part with the count-based library | Restarted with `docker start wm-e3-dev` at 17:32:11. Probed layer by layer below. |
| I-3 (cont.) | 2026-12-15 17:33-17:36 | wm-e3-dev | none | BR-12 rerun part by part (1.8 s, 23 ms, 590 ms, 43 ms) and through the harness: all answered, correct | I-3 did not reproduce on a fresh server. The server had answered 10 earlier questions without restart; memory then stood at about 670 MB of 1.5 GB after a few queries, so I-3 is attributed to accumulated memory plus the question, not to BR-12 alone (unconfirmed). |
| I-4 | 2026-12-15 17:33:36 | wm-e3-dev | **panic** (TL-P-1 family; OOMKilled=false): `internal error: entered unreachable code` at `executor/instruction/checker.rs:493:83` (the pilot saw line 485) | BR-11, the first value_at template: a slot-override `not { ... let $jq in wm_judged(...); let $dq = wm_depth(...); $dq < $d; }` inside a disjunction branch, and part 1 repeating it twice | The panic is TL-P-1 (composed function queries with negation and disjunction). Query text kept as `native/repro/tlp1-value-at-negation.tql`. Replaced by the count/min slot functions `wm_located_*` (uswm-core.tql section 6b). Restarted with `docker start wm-e3-dev`. |
| I-5 | 2026-12-15 17:37:06 | wm-e3-dev | OOM kill | BR-02 (nx-lineage), right after BR-01 | Every harness process redefined the library; memory stood at 1.45 GB after BR-01. Not a property of BR-02 (it answers on a fresh server). |
| I-6 | 2026-12-15 17:38:06 | wm-e3-dev | OOM kill | BR-01 part 0 rerun after a redefinition | Memory (cgroup `anon`) 1.47 GB before the query. |
| I-7 | 2026-12-15 17:4x | wm-e3-dev | OOM kill | BR-01 part 0 after a one-function schema commit | Measured sequence on a fresh server (anon, cgroup memory.stat): start 103 MB; BR-01 part 3 x3: 128 MB (stable); part 2 x3: 177 MB (stable); part 0 (wm_holds_answer) first run 673 MB, second run 683 MB; ST-01 part 0 (same template, member-of instead of existence) 899 MB; BR-01 part 0 with another time constant 910 MB (no growth); after a schema commit defining one trivial function 935 MB; BR-01 part 0 again: OOM. |

Finding F-2 (memory retained by query compilation). Compiling a query over the composed functions costs hundreds of
MB the first time a query shape is seen (wm_holds_answer: about 500 MB on a 20-attestation database), the memory is
kept (the cache makes the second run fast: 663 ms -> 166 ms), constants do not add to it, and a schema commit
invalidates the compiled plans without returning the memory, so recompiling after any schema change adds the same
amount again. Consequences for the harness: define the library once per fresh database and never redefine during a
run; run each scenario's questions together; expect the server's memory to grow with the number of distinct query
shapes and databases.
| R-1 | 2026-12-15 17:40:52 | wm-e3-dev | planned restart (not a failure) | - | memory 1.34 GB retained after deleting the database (F-2); restarted to free it |
| R | 17:43:24 | wm-e3-dev | planned restart between groups | after e2-xi-cycle-1 | |
| R | 17:44:29 | wm-e3-dev | planned restart between groups | after e2-c-plant | |
| R | 17:44:34 | wm-e3-dev | planned restart between groups | after e2-s-gantry e2-m-length-1 | |
| I-8 | 2026-12-15 17:44 (between 17:43:26 and 17:44:31) | wm-e3-dev | OOM kill (fresh server; no panic in the log) | PI-08 (e2-c-plant, causes_of), the first question of its group | see the causes notes below |
| I-9 | 2026-12-15 17:45:05 | wm-e3-dev | OOM kill (fresh server, no panic) | PI-09 with the recursive wm_tf_path (native/repro/oom-recursive-tf-path.tql) | wm_judged over all frame transforms alone: +117 MB; wm_tf_edge: no growth; the recursive path: OOM. Replaced by an unrolled three-hop wm_tf_path. |
| R | 2026-12-15 17:46:51 | wm-e3-dev | planned restart | before probing causes (e2-c-plant) | |
| I-10 | 2026-12-15 17:50:45 (approx.) | wm-e3-dev | OOM kill | CA-01 after PI-02d, PI-04b, PI-08 and a --redefine of the library in the same server lifetime (F-2: the redefinition kept the old plans' memory) | causes questions split into four parts; cause occurrences moved into wm_claim_cause_occurrences (inline: TSV17 timeout at 60 s) |
| I-11 | 2026-12-15 17:53:19 (approx.) | wm-e3-dev | OOM kill | PI-08 (four-part causes) after PI-02d and PI-04b in the same server lifetime (anon 766 MB before PI-08) | causes questions run in their own server lifetime |
| R | 2026-12-15 17:55:46 | wm-e3-dev | planned restart | before re-probing PI-08 | |
| I-12 | 2026-12-15 18:05:55 and 18:09:58 | wm-e3-dev | OOM kill (twice; second confirmed OOMKilled=true) | SR-01 as the first question of a fresh server (group nx-lineage/parts) | see the parts notes below |
| I-13 | 2026-12-15 18:10:30 (approx.) | wm-e3-dev | OOM kill | a left-recursive variant of wm_parts (recursive call first, then wm_parts_direct) on nx-lineage; wm_parts_direct alone answered in 0.9 s (+220 MB) | recursion around a judged step exhausts memory in both forms (cf. I-9); wm_parts is unrolled to four levels |
| I-14 | 2026-12-15 18:1x | wm-e3-dev | transaction timeout (TSV17, 180 s), no failure | PI-09 with wm_tf_edge reading parameters through wm_deciding inline | reverted |
| I-15 | 2026-12-15 18:21:04 | wm-e3-dev | OOM kill (fresh server) | PI-09 with `native/repro/oom-tf-params.tql` | reverted; PI-09 stays native-partial (a corrected edge's old parameters give a second transform) |

## Findings for the TypeDB handover

All findings were measured on TypeDB 3.14.1 in the wm-e3-dev container (cgroup v2, memory.max 1.5 GB).
- Memory is the `anon` line of `/sys/fs/cgroup/memory.stat`, read with
  `docker exec wm-e3-dev grep '^anon ' /sys/fs/cgroup/memory.stat`.
- `file` stayed near 6 MB, so the growth is process heap, not page cache.
- `memory.peak` cannot be reset inside the container (read-only file system).

### F-1: negation over composed function streams exhausts memory

Steps:
1. Load `native/fixtures/nx-lineage.json` (about 20 attestations) with `native/harness/build.py`.
2. Define `native/functions/uswm-core.tql`, then `native/repro/oom-negation-over-streams.tql`.
3. Run `native/repro/oom-negation-over-streams.query.tql`.

What happens: the server grows until it is OOM-killed, both under a 2.5 GB cap and uncapped (I-1, I-2).
The layers below answer quickly:
- `wm_kept`: 161 ms
- `wm_deciding_neg`, one negation over `wm_kept`: 273 ms

The pattern that blows up is `wm_judged_neg`: it uses `wm_deciding_neg` both positively and inside `not { }` in each
branch of a three-branch disjunction.

Workaround: replace each negation by a single-return aggregate (`return count(...)`, `return min(...)`) compared
with a literal.

The same family also panicked, TL-P-1 at `executor/instruction/checker.rs:493:83` (the pilot saw 485:83):
- query: `native/repro/tlp1-value-at-negation.tql`, the BR-11 text of the time, on e2-x-plant-1 (I-4);
- shape: a negation over `wm_judged` / `wm_depth` inside a disjunction branch.

### F-2: compiled-plan memory is never returned (WITHDRAWN as explained below; measurements stand)

**Correction, 2026-12-16 (LABS-1.081).** The "Reading" below was wrong. A heap probe showed that this memory is not
held by compiled plans. It is the peak that each execution needs, already freed by the program and kept by the C
allocator. Plans take about 0.9 MB each in a bounded cache. No leak was found. The cause of the peak is repeated
evaluation of nested functions (TL-P-9). With shared calls, all 60 questions ran 8 times in one server process. See
the engineering handover, sections 3.5 and 3.8. Earlier mentions of F-2 in this file should be read that way.


Steps, on a fresh server, nx-lineage database with the library defined:

| Step | anon after |
|---|---|
| server start | 103 MB |
| BR-01 part 3 (alternatives), three runs | 128 MB, 128 MB, 128 MB |
| BR-01 part 2 (support via wm_deciding), three runs | 177, 171, 177 MB |
| BR-01 part 0 (wm_holds_answer), first run (663 ms) | 673 MB |
| the same query, second run (166 ms) | 683 MB |
| the same query with another time constant | no growth (910 MB after the next step) |
| ST-01 part 0 (same template, member-of instead of existence) | 899 MB |
| schema commit defining one trivial function (`wm_zz_probe`) | 935 MB |
| BR-01 part 0 again (recompiled after the schema change) | OOM kill |

Other runs:
- One fixture's 25 questions in one server lifetime (holds, then parts): 587 MB after the first question, a plateau
  of about 940 MB, then 1.35 GB after the two parts questions.
- Deleting that database (`DELETE /v1/databases/<name>`): 1.34 GB three seconds later. Nothing was returned.

Reading: plans are cached per query shape and kept. Constants are parameters. A schema commit invalidates the
plans, but their memory is not freed, and neither is the memory of a deleted database's plans. Only a process
restart frees it.

The harness therefore runs one group per server process (`RESTART_CMD`). The restarts are logged in
`results/run-log.jsonl`.

### F-3: recursion around a judged step exhausts memory

All of these were killed by OOM on a fresh 1.5 GB server:
- a depth-bounded recursive frame path calling `wm_tf_edge`, which calls `wm_judged`: `repro/oom-recursive-tf-path.tql`
  (I-9);
- right-recursive `wm_parts` (I-12);
- left-recursive `wm_parts` (I-13).

The non-recursive steps answer alone: `wm_parts_direct` in 0.9 s (+220 MB), `wm_tf_edge` with no growth. The world
chain (`wm_chain`) and identity closure, which are recursions over stored relations, are unaffected.

Workaround: unroll (three frame edges, four part-of levels).

### F-4: inline joins time out where the same join inside a function answers

Two cases timed out (TSV17) inline but answered when wrapped in a function:

| Case | Inline | Inside a function |
|---|---|---|
| ST-14 and EV-02 support: `wm_deciding` followed by `$a has wm-id ..., has polarity ...` in the calling query | TSV17 after 60 s | `wm_support`: answered |
| PI-08 cause occurrences: `wm_cause_claims` joined with `wm_claim_cause_occurrences` | TSV17 after 60 s; each function alone under 0.3 s | `wm_cause_occurrences`: 2.6 s |

### Note: PI-05b

PI-05b is the pilot's identity-closure question, which panicked three times out of three in the pilot (TL-P-1). With
this library it answered and matched on the dev server. Its text is `native/questions/PI-05b.tql`.

| # | Time (UTC) | Server | Kind | Query | Notes |
|---|---|---|---|---|---|
| I-16 | 2026-12-16 10:2x | wm-e3-dev | transaction timeout (TSV17, 180 s) | CA-02 part 2: claims (wm_cause_claims) joined with wm_claim_applies in the calling query; wm_claim_applies over all claims alone: 11 s | single-stream wm_applies_rank adopted; still times out in the joined query |
| I-17 | 2026-12-16 10:3x | wm-e3-dev | OOM kill (OOMKilled=true, 10:19:43) | CA-02 with the joins wrapped in functions (wm_cause_labels, wm_cause_applies: claims joined with wm_claim_label / wm_claim_applies inside one function) | reverted to the inline parts; CA-02's labels and applies remain resource-limited |
| run | 2026-12-15 18:28 to 2026-12-16 01:15 | wm-e3-dev | timed run invalid (overlapped Clamshell Sleep from 18:54:32) | all | kept in results/invalid-2026-12-15/ |
| I-18 | 2026-12-16 12:3x | wm-e3-dev (timed run) | transaction timeout (TSV17, 180 s) | CA-01 part 2 (claims joined with wm_claim_applies, knowledge time at a mark) | parts 0, 1, 3 answered |
| I-19 | 2026-12-16 12:49:25 | wm-e3-dev (timed run) | OOM kill (OOMKilled=true), fresh server process for the group | CA-02 (four-part causes) | in the 2026-12-15 dev pass (no repetitions) CA-02 answered and matched; with repetitions and the current library it exhausted memory |
| run | 2026-12-16 11:48 to 12:49 | wm-e3-dev | valid timed run (no Sleep/Wake in pmset -g log in the window) | all 60 | results/ |
