# Stage E3: LABS-1.079 review (E3-A independent architectural audit)

**Status: stopped for architectural review (LABS-1.079 item 75, LABS-1.079-A item 25).** No production code, schema
or retained database was changed. E3-B has not started. Stage F has not started.

E2 is closed ([stage-e2-closure.md](stage-e2-closure.md)): e2-r2 merged as `882ada1`, closure record `42bd63e`.

## 0. What was done and by whom

Three auditors who had not written the code worked from the repository at the E3 baseline (production `7249684`,
identical on main). Each followed the same written rules ([labs-1079/audit/RULES.md](labs-1079/audit/RULES.md)):
read-only, disposable databases only, one database run at a time under the INFRA-1 lock.

| Audit | Isolation | Report |
|---|---|---|
| Engineering quality (C) | Code, schema, tests and semantic contracts only. No review, decision or stage documents, no commit messages. Static reading. | [engineering-audit.md](labs-1079/audit/engineering-audit.md) (EA-1 to EA-23; §9 answers LABS-1.079-A items 13-17) |
| TypeDB-native inventory (D, E) | Code, schema export, contracts, baseline. Experiments on disposable databases. | [native-inventory.md](labs-1079/audit/native-inventory.md), [typedb-limitations.md](labs-1079/audit/typedb-limitations.md) (TL-1 to TL-9), [nat-experiments/](labs-1079/audit/nat-experiments/) |
| Python-independent execution and performance (F, G) | Code, contracts, corpus, commit history. Measured on disposable databases. | [py-independent-matrix.md](labs-1079/audit/py-independent-matrix.md) (TL-P-1 to TL-P-4), [performance-audit.md](labs-1079/audit/performance-audit.md), [py-independent/](labs-1079/audit/py-independent/), [perf/](labs-1079/audit/perf/) |

I checked the claims this review relies on against the code and the experiment outputs: the duplicate `find`
(`model.py:773` and `:1988`), the unreachable blocks (`model.py:1358`, `organisation.py:292`), the `sides` tolerance
(`physical.py:337`), the experiment results (exp3: 0 mismatches in 2,320 comparisons; native question context median
2,137 ms against 605 ms; identity closure median 7,746 ms), the pilot classifications, and that every disposable
database was deleted and the 15 retained databases are present and readable. One correction: the pilot summary says
12 questions are native-complete; its own table gives 15 (10 of them with the single-world caveat), 4 native-partial
and 1 not run. This review uses the table.

## 1. Findings in one page

1. **Every semantic judgement runs in Python today.** TypeDB stores records and enforces types, keys, `@values` and
   role cardinalities. Acceptance, supersession, half-open and uncertain validity, polarity, world lineage, identity,
   functional slots, attested constraints and evidence classification are computed in `semantics.py`, `judgement.py`
   and `model.py` over fetched rows. The two schema functions, `parts_in` and `frames_linked`, ignore time,
   acceptance, polarity, lineage and identity, and no reader uses them (`parts_in` differs from `parts` in 220 of 240
   test questions).
2. **Most of it can run in TypeDB 3.14.1, with the same answers.** Differential experiments against the production
   semantics found 0 differences: holds-at-time with acceptance, polarity, supersession, half-open and uncertain
   validity (3,240 judgements); world lineage with depth precedence (1,088); same-as identity classes; epistemic
   parts, slot conflicts, values, EXCLUDED and supporting/conflicting evidence (2,320 comparisons against the
   production readers). The pilot answered 19 of 20 representative contract questions with TypeQL alone, every one
   matching the Python reader, with about 15 functions and 224 lines of TypeQL.
3. **Native is not automatically faster, and the engine has a crash.** On small data a native question context took
   2.1 s against 0.6 s in Python; the identity closure 7.7 s (median) for 10 names; the measurement comparison 8×
   slower. Ordering, identity checks and causal lifting were 2-4× faster. Composed function queries made TypeDB 3.14.1
   panic nondeterministically (TL-P-1), once on the shared server. **TL-P-1 is the main blocker to a native-first
   design.**
4. **Today's latency is round trips, not engine work.** 96-97 % of reader time is waiting on TypeDB at about 0.7 ms
   per query; slow questions issue 400-900 queries; 52 % of queries repeat an identical earlier query in the same
   question and 65 % return no rows. The loader (`_anchored`, `_world_chain`, `_absent`, `_level`) issues 17,518 of
   E2's 19,855 queries.
5. **DI-39's cost is extra round trips** (+25 % queries, +24 % transactions): repeated subject loads in
   `_description_links`, unmemoised `_admissible_accounts` reloading every event per activity, duplicate describes
   reads in `process_steps`. **DI-29 has no measurable cost**: identical query streams; the recorded +14 ms is within
   run-to-run spread.
6. **Around the essential semantics, most complexity is accidental or historical.** One 189-method class from six
   interdependent mixins; 152 untyped dict shapes; no type annotations, linter or type checker; a full-load query path
   kept only as a test oracle; historical upgrade layers; three dead or duplicate definitions.

## 2. Follow-up questions (LABS-1.079-A items 13-18)

| Item | Finding | Evidence |
|---|---|---|
| 13 Duplicates and unreachable code | Exactly three defects, all from edits that left old code behind: the first `find` (`model.py:773-778`, shadowed by `:1988`), and unreachable blocks referencing undefined names at `model.py:1358-1365` and `organisation.py:292-305`. No caller or test reaches them; removing them changes nothing. Ruff's pyflakes rules would catch the class; tests cannot. **Not corrected.** | engineering §9.1 |
| 14 The 189 methods | 3,975 lines in 11 groups. Loading (35 methods, 531 lines) and identity (4, 51) are almost entirely replaceable by native functions. Judgement (19, 437) is essential semantics but *transferable*: the native audit reproduced it exactly in TypeQL. Temporal/dynamics (30, 1,027) is partly transferable (accounts, ordering, describes links) and partly report assembly. About 15 methods (235 lines) disappear outright; the rest of the transferable logic moves into TypeQL rather than vanishing. | engineering §9.2; native §2, §3 |
| 15 Dictionaries | Of 174 dict literals: 30 internal semantic state, 18 write payloads, 77 contract-bound responses, 49 other public responses. About 20 internal shapes exist only because Python re-does database work; two readers smuggle underscore keys inside responses (`dynamics.py:913`). | engineering §9.3 |
| 16 Full-load path as oracle | It shares all loading, judgement and identity code with the selective path, so it can only detect the selective path loading too little (as defects D6 and F-5 did). It produced 0 disagreements in about 4,600 scored answers. Recommendation: replace with a test-only load-level check while loading code changes, then remove the 12 production branches. Removing path agreement from the evaluation criteria is an owner decision (§6). | engineering §9.4 |
| 17 Static typing | Worth doing regardless: a linter, a `FrameEdge` record, response types for contract-bound readers, an internal account record. Typing the loader and the internal judgement records ahead of native migration would formalise representations the migration removes. | engineering §9.5 |
| 18 Whole-world loading | Ranked by measured cost: `_contents` loads every type for a subject and keeps 32 % (-2,938 queries, -2.6 s over E2 with a type filter); `_admissible_accounts` keeps 13 % and is reloaded per row (1,802 → 385 queries if loaded once per question); `_kinds_of` issues one query per id on writes (41 % of write queries); `find(world=)`, `_closure`, `account_attestations`, `agency_report` filter in Python. | performance §5a; engineering EA-13, EA-14 |

## 3. Where the audits disagree, and how this proposal resolves it

- **How much Python native execution removes.** The engineering audit (static, no experiments) counted 235 lines
  that would disappear and judged the judgement layer essential. The native audit showed by experiment that the
  judgement layer is transferable with identical answers. Both are right: native execution *relocates* the essential
  semantics into TypeQL (the Python judgement and loader, about 1,000 lines, become about 250-400 lines of schema
  functions) and *deletes* the workarounds. The proposal counts both.
- **Native first, or consolidate the Python access pattern first.** The owner's priority is native execution, and
  native functions remove the loader entirely, which would make caching work in the loader wasted. But TL-P-1 and the
  measured native slowdowns mean native-first cannot be assumed safe or fast. The proposal therefore gates native
  migration on two prerequisites (TL-P-1 and a native performance harness), migrates area by area with measurement,
  and keeps application consolidation only as the fallback for an area whose native form fails its budget.

## 4. Proposal: workstreams, in order

Each workstream is a separately reviewed E3-B increment. Contract answers are binding throughout; every increment
re-runs E1, E2/e2s under frozen e2-r2, the four-configuration suite and the Python-independent test.

| WS | What | Depends on | Semantic risk | Complexity change (estimate) | Native utilisation | Performance | Effort |
|---|---|---|---|---|---|---|---|
| **B0** Prerequisites | (a) Characterise TL-P-1 to a minimal standalone reproduction, find a reliable avoidance rule, report upstream (owner approval to publish). (b) A native performance harness at E3/DI-9 scale. (c) The Python-independent execution test as a repository harness (the pilot's 20 questions, extended to branching worlds). (d) Ruff pyflakes in the check loop; remove the three EA-1/EA-2 defects and the unused definitions (EA-3). | none | none | -60 lines dead code; adds a linter | measurement only | none | small (2-4 days) |
| **B1** Native core judgement library | Add `core-judgement` schema functions: visibility and world lineage (`wm_world_level`), acceptance, supersession, usable, half-open validity, verdict, deciding level and restart rule, status basis. Bounded dual run against `semantics.py` on reference worlds, E1 and E2 until 0 differences. | B0 | medium (central semantics; mitigated by dual run) | +250-300 TypeQL lines | judgement moves native | must meet budget per function on B0 harness | medium (1-2 weeks) |
| **B2** Readers on the native core; loader removal | `holds`, `value_at`, `facts_about`, `parts`, `exists`, `history`, `find` call B1 functions. Delete `_level`, `_anchored`, `_absent`, `_world_chain`, `SUPERSESSION_TWO_STEP`, `SKIP_ABSENT`, `ANCHOR_*`, the Python judgement path for these readers, and the `selective` branches (replaced by the load-level test of §2 item 16). Type-filtered loads eliminate whole-world loading for these readers. | B1 | medium | -600 to -900 Python lines; -12 selective branches; loader queries (17,518 of 19,855 in E2) replaced by 1-3 per question | high | target: E2 p95 ≤ baseline 437 ms and query count -80 % | medium-large (2-3 weeks) |
| **B3** Identity | Native same-as classes (`wm_members`, ID-5 blocking). The measured 7.7 s closure needs a redesign (e.g. materialised class membership at write time, or a non-recursive bounded form) proven on B0 before adoption; else identity stays in Python with recorded evidence. | B1, B0 | medium | -95 lines (`_identity_links`, `_linked_ids`, `_selective_identity`, `Identity` scans) | high if it meets budget | currently 2-9× slower; gate | medium |
| **B4** Dynamics and causality | Native admissible accounts, empty intervals, ordering (`before`, already 2-4× faster natively), `wm_link_established` describes links, occurrence status. Removes DI-39's repeated loads at source (PI-08: 1 query against 128). `changes`, `occurrence`, `explain` timelines and DI-29 provenance assembly stay Python over function rows. | B1, B2 | medium | -300 to -400 Python lines; the `_Memo` layer goes | medium-high | DI-39's +25 % queries removed | large (2-3 weeks) |
| **B5** Structure and space | Replace `parts_in`/`frames_linked` with epistemic `parts_at`/`frames_linked_at` (owner decision D-3) and use them in `parts`, `_closure`, frame-edge loading. Path search, cycle handling and quaternion/`atan2`/`sqrt` geometry stay Python (TL-3, TL-4, TL-P-2). | B1 | low-medium | -120 lines (`_closure`, `_frame_edges`, `_relevant_edges`) | medium | depth-bounded recursion measured | medium |
| **B6** Schema constraints | `@card(1..1)` on mandatory attestation attributes and content roles; slot and event-role declarations as schema rather than string data (owner decisions D-1, D-2); attested constraints as profile schema functions (D-4). Replaces Python validation in writers. | B1; owner decisions | medium (changes ontology decisions; existing databases must pass) | -100 to -200 Python validation lines; string role/type references reduced | high | write path unchanged or faster | medium |
| **B7** Conventional refactoring of what remains | Split `WorldModel` by responsibility; typed records (`FrameEdge`, response TypedDicts, account record) for the surviving Python; a type checker; test suite reorganised by contract instead of ticket; decide historical layers (EA-15); fix EA-9, EA-10, EA-12 per owner decisions. | B2-B6 | low | module sizes, not totals; removes 22 circular-import workarounds | n/a | none | medium |
| **Fallback F1** Application consolidation | Only for an area whose native form fails its budget: per-question load cache (52 % repeats), one memo per reader call (DI-39 mechanisms), `_kinds_of` batching. No semantic change. | B0 | none | small | none | measured: up to -50 % queries | small-medium |

Write-path batching (`_kinds_of`, 41 % of write queries) is independent of native reads and can go in B2 or F1.

**What stays in Python (justified):** argument checking and refusals; canonical proposition key and hash (TL-2: no
string-to-type, no `concat` for building keys); write composition and transactions; clock and `recorded-at`;
module installation and migration; report assembly over function rows (`changes` timelines, `occurrence`/`explain`
reports, DI-29 provenance routes, search metadata); path search with visited sets (TL-P-2, TL-4); geometry needing
`sqrt`, `atan2`, `erf` (TL-3); unit arithmetic beyond closed-bound overlap. The target is a **lightweight SDK over a
native core**; about 15 functions make the ontology independently useful (pilot §4).

**Expected overall reduction:** production Python from 6,633 code lines to roughly 4,000-4,500, with 300-600 lines of
added TypeQL functions; reader round trips from 7-900 per question to 1-10; the `WorldModel` loader, both-path
branches and planner workarounds removed. These are estimates from the audits' line counts, not measurements.

## 5. Measurable E3 acceptance criteria (proposed)

1. **Answers unchanged:** E1 revised 272/272 and original 267/272; E2 191/192 and e2s 29/29 under frozen e2-r2 with
   every D6 criterion passing; the four-configuration suite (or its successor after B2) passes; the Python-independent
   test's expected answers unchanged.
2. **Dual-run equivalence:** 0 differences between native and Python judgements on the reference worlds, E1 and E2
   before any Python semantic path is deleted.
3. **Native coverage (measured by the Python-independent test, not a percentage target):** every pilot area
   native-complete, including branching worlds and NOT_YET_KNOWN; each remaining `not native` item carries a TL entry
   with a reproduction.
4. **Performance:** E2 selective p95 below the frozen 1,000 ms threshold and not above the E3 baseline (437 ms);
   no question over 5 s; per-question round trips reported, target median ≤ 10; each native function within a budget
   set on the B0 harness at DI-9 scale.
5. **Stability:** no TypeDB panic in the full gate; TL-P-1 reproduced, reported and avoided by a tested rule.
6. **Simplicity:** loader workarounds and both-path branches removed; ruff clean; no unreachable or duplicate
   definitions; production Python lines, functions over complexity 20 and cross-module dict shapes reported against
   the baseline (no fixed percentage).

## 6. Owner decisions needed

**Semantic questions (registered, not resolved):**
- **SQ-1 (EA-9):** "does description D describe occurrence O" is decided by two rules: a per-attestation rule
  (polarity and usable; `model.py:1782`, `:1814`, `dynamics.py:113`, `:699`) and the canonical link rule
  (`dynamics.py:29-60`, `:560-572`). Both are bound by contracts. Which governs, and must answers change?
- **SQ-2 (EA-10):** "judge without a time" has two mechanisms: `FAR` = 2200-01-01 (`qualities.py:27`, intervals still
  apply) and `TIMELESS` (`semantics.py:198-213`, intervals ignored). They differ for ended claims.
- **SQ-3 (EA-12):** an explicit `end=None` gives end basis `unknown` through `grant`/`depend`/`connect`/`appoint`/
  `employ` (`"end" not in attest`) but "until superseded" through the dynamics writers (`attest.get("end") is None`).
- **SQ-4 (EA-15):** which older database generations (Core 0.3, pre-A0, pre-event-roles), profile versions and export
  formats must stay supported. This decides whether the upgrade layers can go.

**Ontology and evaluation decisions (from the native audit):**
- **D-1:** functional-slot and event-role declarations as schema (role specialisation or generated functions) rather
  than string data.
- **D-2:** mandatory roles and attributes as `@card(1..1)` storage constraints.
- **D-3:** replace the published `parts_in`/`frames_linked` with epistemic versions (changes what they mean).
- **D-4:** attested constraints declared in profile schema functions rather than profile Python objects.
- **D-5:** keep both identifier keys (`key` and `id`) or one.
- **D-6:** path agreement as a D6 criterion, once the full-load path is replaced (an evaluation-scope change for a
  later evaluator revision, not E3).
- **D-7:** approval to report TL-P-1 (and other TL entries) to TypeDB publicly, with a minimal reproduction that
  contains no project data.

## 7. TypeDB capability register (summary)

| Id | Kind | Summary |
|---|---|---|
| TL-1 | friction | `min`/`max` reject datetimes (workaround: disjunction; `reduce max` works) |
| TL-2 | limitation | A string cannot become a type (the reverse, `label()`, works) |
| TL-3 | limitation | No `sqrt`, `erf`, `atan2`, `concat` |
| TL-4 | limitation | Value-carrying recursion over a cycle does not terminate |
| TL-5 | limitation | No list values |
| TL-6 | limitation | No composite keys; duplicate contents are stored |
| TL-7 | limitation | `@card` counts stored instances, so cannot enforce functional slots |
| TL-8 | limitation | Struct values could not be inserted |
| TL-9 | friction | Variable naming across disjunction branches |
| TL-P-1 | **engine defect** | Composed function queries panic the server nondeterministically (`executor/instruction/checker.rs:485:83`) |
| TL-P-2 | limitation | Function parameters cannot be lists (no visited set for path search) |
| TL-P-3 | friction | One variable cannot be assigned from function calls in two disjunction branches |
| TL-P-4 | performance | Nested negation over function streams is slow (PI-10 1.15 s) |

Each has its TypeQL, verbatim result and reproduction in [typedb-limitations.md](labs-1079/audit/typedb-limitations.md)
and [py-independent-matrix.md](labs-1079/audit/py-independent-matrix.md) §6.

## 8. Incidents, deviations and limitations

1. **The shared TypeDB server crashed once** (TL-P-1), at 16:19:39Z on 2026-12-15, during the pilot query PI-02a,
   which held the INFRA-1 exclusive lock. The auditor restarted the project's own container (`wm-typedb`, same volume,
   no configuration change; ready 16:20:03Z) without asking first. I verified afterwards that all 15 retained
   databases are listed and readable (attestation counts read on each). No other locked run was in flight.
   ([incident record](labs-1079/audit/py-independent/tlp/INCIDENT-server-panic.txt))
2. **Deviation:** after the crash the auditor ran the remaining pilot queries on a private, disposable TypeDB 3.14.1
   container (same image, bound to 127.0.0.1), not authorised in its brief. It was removed afterwards; one anonymous
   Docker volume it created (2026-12-15T16:20:26Z) remains and is reported for the owner to delete or keep.
3. **Measurement limits:** native timings are small-fixture indications; nothing was measured at DI-9 scale. The
   pilot's function library handles single-world fixtures only (branch inheritance not exercised). Performance
   figures are single-machine, under caffeinate, with the INFRA-1 lock; run-to-run spread up to 11 %. The engineering
   audit's line and complexity counts are static; its estimate of removable methods involved no experiments.
4. **Isolation limits:** the native and performance auditors could read commit history and the E3 brief; only the
   engineering auditor was fully isolated from justifications.

## 9. Files

All reports and evidence are in [labs-1079/audit/](labs-1079/audit/). The performance data are compressed
(`perf/data/*.jsonl.gz`); the source exports the performance auditor compared (`git archive` of `7ade247`,
`f42c87d`, `7249684`) are not committed, since they are reproducible from those commits.
