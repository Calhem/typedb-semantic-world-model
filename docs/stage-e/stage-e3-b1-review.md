# Stage E3-B1 review: the native core judgement library (LABS-1.083)

Status: **B1 is complete and ready for architectural review.** 2026-12-17. Branch `feature/e3-b1-core`, from
`feature/e3-b0-native` (`5938b81`), not merged. B2 has not started. No production path, schema, retained database,
evaluator, question, gold answer, fixture or threshold was changed.

## 1. Summary
- **TypeDB makes every judgement, and agrees with production every time.** 8,477 of 8,477 judgements over 78 worlds,
  evidence included; all 60 B0 questions; all 21 gold answers; 497 edge questions.
- **No record is silently lost.** Each of 17 rules was also compared on its own over every record: 144,083 rows, none
  missing, extra or different.
- **The library no longer needs artificial self-recursion.** The plain text is complete and correct. The workaround for
  TypeDB 3.14.1 is an optional build step that makes it faster.
- **Memory is bounded for the tested workload.** In three hours and 296,307 judgements nothing failed. What grew was
  freed memory that the server keeps for reuse, not memory in use. The final library then ran one more hour: memory in use
  stayed level.
- **Validation found two faults, both fixed:** one wrong answer (§4.4) and one slow rule (§6.2).
- **Not ready to replace production.** Some speed targets are missed; the plain build does not cope with eight clients on
  2.5 GB; first-run times of some questions vary widely for an unknown reason; one server stop is unexplained; approvals and
  engine answers are open (§7, §9).

**Recommendation:** accept B1 as the native core, keep production as it is, and approve planning of B2 in the order of §10.

| Question | Answer |
|---|---|
| Is B1 semantically acceptable? | **Yes**: no known difference from production |
| Is it ready to replace `holds` in production? | **No**: see §9 |

## 2. What was built
`native/b1/`: 77 functions in seven layers for a database with the organisation profile. Every function, its inputs, what
it decides, what it calls and who calls it: [b1-functions.md](labs-1083/b1-functions.md), generated from the library text.

| Layer | Functions | Decides | Calls layers |
|---|---|---|---|
| 1 Lineage and visibility | 3 | which worlds and records are visible; branch points; knowledge time | - |
| 2 Acceptance and supersession | 5 | accepted, rejected, retracted, unreviewed, superseded, usable | 1 |
| 3 Valid time | 4 | before, during, after or uncertain; what an attestation says at a time | - |
| 4 Identity | 5 | links, groups, and that a conflicting link blocks a merge | 2 |
| 5 Decision | 9 | which contents are one statement; restarts; the nearest world; the decision, its basis and support | 2, 3, 4 |
| 6 Single-value constraints | 38 | one value per slot; attested constraints. Generated from one template, because a function cannot take a type or role (TL-2) | 4, 5, 7 |
| 7 Answer | 13 | status, truth value, citations, alternatives, and which case an answer rests on | 1 to 6 |

Layers 6 and 7 call each other: "does the slot hold another value?" needs finished judgements of the slot's contents. The
calls between functions form no cycle.

**Two builds of one text**
- **Plain** (the canonical text): two recursive functions, `wm_chain` and `wm_reach`, because a chain of worlds and a group
  of names are recursive by nature. Nothing else calls itself.
- **Shared:** `library.py --shared` adds a redundant recursive branch to 5 functions, so that TypeDB 3.14.1 keeps their
  results (TL-P-9). It adds no answers. It is removed by deleting one function when the engine shares calls.

## 3. Architecture checks

| Requirement | Result |
|---|---|
| Reusable, composable functions | yes: 77 functions, each with a stated rule and the Python it mirrors. Other readers were built on them unchanged (§4.2) |
| Every substantive decision in TypeDB | **yes, now including the order of the fallback cases.** The last Python step that held a rule is gone |
| Conflict, identity and evidence selection not in Python | yes: layers 4 to 7 |
| No artificial self-recursion in the canonical text | yes |
| Existing contracts and production paths unchanged | yes: `git diff 5938b81 -- src schema benchmark tests evaluation` is empty |

**What Python still does** (`native_holds.py`)

| Step | Class |
|---|---|
| building the question text, escaping names and times, sorting ids, building the answer | mechanical |
| checking that a type exists and its mandatory roles are given | input check, as in production |
| grouping evidence rows by attestation | mechanical |
| not sending a query that can add nothing | orchestration |

- **Skipping is not a decision.** The whole comparison was repeated with every query sent for every question: the same
  8,477 answers. TypeDB's `wm_outcome` says what the answer rests on.
- **The question text** asks for exact players, identity names and stated link names. The template is in Python; the rule
  runs in TypeDB.
- **One declaration is copied.** Slots are read from the database. The one attested constraint exists only in the Python
  profile, so `library.py` repeats it. Moving it into the database is an ontology decision, and is not proposed here.

## 4. Correctness
### 4.1 Coverage of the required rules
Each rule was compared with the production function it mirrors, over all records at once. A missing row, an extra row and
a different value were counted separately. This is the direct test for silently lost rows (TL-P-10).

| Required | Where | Rows compared | Missing, extra or different |
|---|---|---|---|
| World lineage and knowledge limits | layer 1 | 638 | 0 |
| Visibility (branch point, knowledge time) | layer 1 | 8,917 | 0 |
| Acceptance, rejection, retraction | layer 2 | 8,917 | 0 |
| Accepted or not | layer 2 | 8,917 | 0 |
| Supersession | layer 2 | 8,917 | 0 |
| Attestation usability | layer 2 | 4,749 | 0 |
| Valid-time interval | layer 3 | 6,532 | 0 |
| Verdict and polarity | layer 3 | 6,648 | 0 |
| Timeless verdict | layer 3 | 8,917 | 0 |
| Temporal uncertainty | layer 3 | 6,638 | 0 |
| Identity groups, with conflicts | layer 4 | 24,164 | 0 |
| Identity reach | layer 4 | 26,462 | 0 |
| Which contents are one statement | layer 5 | 10,532 | 0 |
| Deciding level, restarts, status basis | layer 5 | 3,345 | 0 |
| Support (evidence selection) | layer 5 | 3,679 | 0 |
| Judgement under constraints | layer 7 | 3,345 | 0 |
| Unreviewed alternatives | layer 7 | 2,766 | 0 |

- 84 worlds, 504 contexts (world, perspective, knowledge time, valid time) on the shared build.
- The plain build gives the same over 82 worlds and 97,879 rows. The groups of 20 and 40 names were left out to save time;
  their whole answers are in §4.2.

### 4.2 Coverage of the B1 requirements

| Requirement | Evidence | Result |
|---|---|---|
| Reference worlds, E1, E2, e2s | 8,477 judgements, 78 worlds; two of them have no judgement question | 0 different, 0 errors, both builds |
| 60 B0 native harness questions | `harness60.py` | 60 of 60, both builds |
| 21 independent gold answers | same run | 21 of 21, both builds |
| Full evidence and provenance | support, conflicts, alternatives, each evidence entry, attested constraints | compared in all 8,477 |
| Empty results | 2,384 "nothing recorded" | equal |
| Unsupported types and roles, missing roles | 154 edge questions, 31 of them asked of a more general type | both refuse |
| Subtypes and supertypes | 36 edge questions | 5 equal, 31 refused by both; only 5 test a real answer |
| Conflicting evidence | 250 disputed answers: 86 slot and 34 constraint conflicts | equal |
| Uncertain intervals | 131 answers cite an uncertain start or end | equal |
| Branching worlds | 1,923 questions in a branched world | equal |
| Silent row omission | §4.1 | none |
| Frozen evaluation contracts and thresholds | all 10 freeze checks | unchanged |

**About the 60 questions.** 49 use B1 functions directly. The other 11 belong to later stages (parts, causes, measurements):
the B0 reader functions run on top of the B1 core. That shows the core can carry them; it does not deliver B2 to B5.

### 4.3 The 8,477 comparisons
| Source of worlds | Worlds | Asked by the evaluation | Judged inside other readers | Generated | Total |
|---|---|---|---|---|---|
| E1 | 30 | 88 | 219 | 2285 | 2592 |
| E2 | 24 | 79 | 654 | 2326 | 3059 |
| e2s | 10 | 9 | 53 | 664 | 726 |
| reference (nx) | 14 | 0 | 0 | 2100 | 2100 |
| **Total** | 78 | 176 | 926 | 7375 | 8477 |

| Rule exercised | Comparisons |
|---|---|
| asked in a branched world | 1,923 |
| knowledge time in the past | 3,518 |
| a perspective other than the system | 2,921 |
| timeless question | 384 |
| identity link asked about | 1,230 |
| world that holds identity links | 3,177 |
| cites a denial or an ended claim (answer: no) | 513 |
| conflicting evidence (disputed) | 250 |
| conflict: one value per slot | 86 |
| conflict: attested constraint | 34 |
| unreviewed alternatives listed | 1,752 |
| cites a claim whose source replaced it | 28 |
| cites an uncertain start or end | 131 |
| cites evidence from a base world | 498 |
| several attestations cited | 359 |
| nothing recorded (empty result) | 2,384 |
| recorded but undecided | 2,434 |

| Answer | Comparisons |
|---|---|
| ASSERTED | 3,138 |
| UNKNOWN | 2,434 |
| NOT_YET_KNOWN | 2,384 |
| DISPUTED | 250 |
| STIPULATED | 159 |
| INFERRED | 112 |

One comparison can exercise several rules. By type of statement: `native/b1/results/breakdown.json`.

**25 recorded questions are not compared, because production gives no answer to them.**
- 3 are deliberate refusals.
- **22 are a production fault:** `holds` asked without a time fails with a `TypeError` for types that have an attested
  constraint. The native library answers them, but nothing independent confirms those answers. Reported, not fixed.

### 4.4 Faults found during validation
1. **A wrong answer.** "Is the crate at X?", where X is recorded nowhere and the crate is known to be in the yard, gave
   "not yet known" instead of "no". None of the 8,477 comparisons covered it. The new edge questions did. Fixed.
2. **The per-rule test was itself wrong at first:** it reported 45 extra answers for statements that only another world
   stores. Production gives the native answer. The test now covers them (20 such statements).

**Are the questions good enough?** 19 rules were broken on purpose, one at a time. The comparison noticed 18. The last, "a
replacement counts only once visible", cannot differ, because production writes a replacement and its claim together.

## 5. Memory and endurance
**The three-hour run** (shared build, 2.5 GB server, 11 worlds, 1,327 questions in rotation): 296,307 judgements, 0 wrong, no
crash, no restart, and the Mac stayed awake. It ran the library of `262fdc0`, from before the two fixes. Other work ran beside
it, so its times are not used here. The final library was then run for another hour (below).

| Minutes | 5-80 | 90 | 100 | 125 | 140 | 180 |
|---|---|---|---|---|---|---|
| Resident memory, MB | 1,000-1,050 | 1,055 | 1,190 | 1,233 | 1,324 | 1,331 |

**What grew?** A server with a memory probe separates memory in use from memory kept for reuse (shared build, final library):

| Step | In use | Kept for reuse | Process (resident) |
|---|---|---|---|
| empty server | 6 MB | 6 | 8 |
| 11 databases with data | 204 | 12 | 153 |
| library installed in all 11 | 242 | 103 | 275 |
| 74 kinds of question, each asked twice | 315 | 95 | 330 |
| one question 4,000 times more | 315 | 105 | 332 |
| 1,327 different question texts | 661 | 78 | 682 |
| all of them 85 more times (one hour, 112,795 judgements, 0 wrong) | **658** | **254** | **973** |
| every database deleted | 9 | 904 | 786 |

Peak extra memory for one question: median 14 MB and at most 67 MB (shared); median 148 MB and at most 207 MB (plain). The
plain build ran the same steps with 10,616 judgements in 20 minutes: 645 MB in use, 491 kept, 1,107 resident.

`In use` and `kept` come from the allocator; `resident` is measured by the operating system. They do not add up exactly.

**Reading**
- **Repeating questions adds nothing in use.** In the hour, memory in use stayed between 651 and 668 MB, with no trend.
- **New questions add compiled plans,** which the server caches. It stopped growing once every question text had been seen.
  Whether the cache has a limit for unbounded new texts was not tested.
- **The slow climb is kept memory.** The program has freed it; the allocator holds on to it. It was still creeping up slowly at
  the end of the hour, and not all of it can be handed back: after an explicit request to release it, the process held 685 MB
  after 10 rounds and 839 MB at the end, 836-846 MB from round 50 on.
- **Deleting the databases returns memory in use to about 9 MB**, close to the 6 MB of a fresh server.

**Plan for:** in this test, about 60 MB in use per busy database. Allow up to about the same again kept for reuse, plus the peak of
each query running at the same moment.

**Limits.** This is bounded-duration evidence for this workload. **It does not prove that there is no leak.** Not tested: days
of use, hundreds of open databases, or much larger worlds. On a 1.5 GB server the plain build was stopped for memory after
about 40 worlds were loaded and dropped (§7), before the fix of §6.2. That case was not repeated without restarts.

## 6. Speed
### 6.1 Results
Each question ran 30 times, alone, on the same data for both. Native is the shared build. Times in ms; "typical" is the median
of the questions' own medians.

| Questions | Typical, native / production | Slowest p95, native / production | Slowest single run, native | Questions over target, native / production |
|---|---|---|---|---|
| 37 ordinary facts | **14 / 19** | 60 / 100 | 193 | **10 / 18** |
| 38 ordinary slots | 25 / 21 | 113 / 144 | 246 | **0 / 0** |
| 9, groups of 5 names | 44 / 52 | 210 / 208 | 332 | 1 / 1 |
| 9, groups of 10 | 96 / 81 | 191 / 178 | 259 | 1 / 3 |
| 8, groups of 20 | 78 / 120 | 328 / 300 | 483 | 3 / 5 |
| 7, groups of 40 | 312 / 290 | 914 / 865 | 1,637 | 4 / 5 |

**The plain build is about four times slower:** typical fact 64 ms, typical slot 100 ms; 34 of 37 facts and 14 of 38 slots miss
the target. It was not timed on groups of 20 and 40.

- **First use** compiles the query. The first run of an ordinary question typically takes 80-95 ms and at most 421 ms (shared); 150-250 ms and at most
  583 ms (plain).
- **Database requests:** 2 to 4 per question, against 6 to 777 in production.
- **Targets** (B0 review §9.6, p95): 25 ms for facts, 150 ms for the rest. A miss does not fail B1; it blocks adoption.

### 6.2 Scale
| What grows | Sizes | Slowest median, ms | Slowest p95, ms | Over target |
|---|---|---|---|---|
| depth of worlds | 2 / 4 / 8 / 12 | 36 / 65 / 67 / 131 | 38 / 80 / 182 / 138 | 1 question, at depth 8 |
| perspectives | 2 / 8 / 24 | 41 / 39 / 48 | 45 / 42 / 51 | 0 |
| statements | 200 / 800 / 2,400 | 39 / 34 / 52 | 51 / 44 / 92 | 0 |

**Data size was a real problem, now fixed.** With 2,400 statements a disputed slot took 2 seconds, because TypeDB read every
attestation. One rule of writing fixed it: a function call gets a stage of its own, apart from the records it selects. The
slowest of those questions now takes 52 ms in the median. Causal questions on the plain build went from about 130 s to about 4 s in one
run, but later runs varied widely (§7).

### 6.3 Parallel clients
Six worlds, 1,600 judgements at each level, server limited to 2.5 GB. No answer was wrong.

| Clients at once | Shared: judgements per second | p50 / p95 / max, ms | Peak memory, MB | Plain: judgements per second | p50 / p95 / max, ms | Peak memory, MB |
|---|---|---|---|---|---|---|
| 1 | 35 | 19 / 88 / 217 | 643 | 9 | 81 / 257 / 1,181 | 969 |
| 2 | 63 | 20 / 98 / 272 | 707 | 18 | 82 / 266 / 1,268 | 1,131 |
| 4 | 99 | 22 / 101 / 248 | 898 | 26 | 91 / 398 / 1,912 | 1,488 |
| 8 | 138 | 34 / 120 / 452 | 1,150 | **13** | **418 / 1,618 / 4,592** | **2,491** |

- **The shared build scales:** four times the throughput with eight clients.
- **The plain build runs out of room at eight clients.** It came within 70 MB of the 2.5 GB limit and slowed down. A repeat
  gave 21 judgements per second and a peak of 2,538 MB.
- **After that run the server stopped** while answering further questions without a restart. No panic was logged and the
  repeat did not stop it, so the cause is not confirmed; memory is the likely one (§7).

## 7. Stability
All on the final library, server limited to 2.5 GB, no wrong answer in any of them:

| Test | Shared | Plain |
|---|---|---|
| first execution of each question on fresh databases | 748 over 100 databases | 300 over 40 |
| library reinstalled, then database recreated | 100 + 100 cycles | 100 + 100 |
| server killed during a question | 10 of 10 recovered | 10 of 10 (repeated, see below) |
| 1, 2, 4 and 8 clients | completed | completed; slow at 8 |
| TypeDB panics | 0 | 0 |

- **One server stop.** After the plain build's eight-client test, the same server (at 2.49 GB) was asked the causal questions
  again. They took 7 to 33 seconds, and then the server stopped. Its log has no panic, and the record of how it ended was lost
  when it was restarted. Repeating the whole sequence did not stop it, although memory rose to 2.65 GB. **Probable cause:
  out of memory. Not confirmed.**
- **Times of the first run vary a great deal.** Three causal questions from later stages (PI-08, CA-01, CA-02), each run three
  times on a freshly restarted, otherwise idle server, took from 0.5 to 88 seconds (shared). The plain build hit the 60-second
  limit in one of the three runs. Every answer that came back was correct. We do not know why; a different query plan at each
  compilation is a guess, not checked. It is in the TypeDB handover.

**Runs that failed, were invalid or ended in a crash are all kept:**
[incidents](../../native/b1/results/incidents/README.md). They include four out-of-memory kills, one TypeDB panic (TL-P-1)
and three soaks made invalid by the Mac sleeping.

**A separate TypeDB crash** was found with a deliberately broken query, not by the library. It is documented in a private
package for the TypeDB team, and no detail of it is in this repository.

## 8. What depends on TypeDB

| Engine item | What B1 does now | After a correction |
|---|---|---|
| TL-P-9, calls not shared | optional shared build, 5 functions | delete `share()`; one build |
| TL-P-1, panic | counts instead of negated calls; alternatives asked separately; readers call a helper, never the judgement function inline in an `or` | direct negation, fewer queries |
| TL-P-10, silent narrowing | a branch for "any other type" wherever types are told apart | plain bodies |
| TL-P-3, one variable from two branches | a copy per branch | direct assignment |
| TL-2, no type or role argument | layer 6 generated | one generic function |
| call placement | one costly call per stage | the planner decides |
| TL-P-6, memory kept after use | size the server for it | lower headroom |
| first-run time varies between compilations (new, not explained) | none; measured and reported | predictable first runs |

**Multi-stage function bodies** are the most useful discovery. One body can judge each record once, count both sides, keep the
nearest world and name the result. The static call tree of one answer fell from about 25,000
calls to about 6,200 in the plain build and 150 in the shared build. Examples, a runnable generic comparison
and open questions are in the TypeDB handover, §3.11 (branch `feature/typedb-handover`). TypeDB has not confirmed that these
bodies or the shared build's recursion are supported behaviour.

## 9. Readiness for production adoption
Nothing is proposed for adoption now. Eligible means: correct, and within its speed target where one applies.

| Functions | State | Blocked by |
|---|---|---|
| Layers 1 to 3 | **eligible**, as building blocks | approval |
| Layer 4, identity | eligible up to 10 names | speed above that |
| Layer 5, decision | eligible for ordinary worlds | some facts above 25 ms (production misses it too) |
| Layer 6, slots | eligible for ordinary worlds | - |
| Layer 6, attested constraints | **blocked** | the constraint is declared only in Python |
| Readers of later stages on this core (parts, causes) | **blocked** | first-run times vary up to 180 times (§7) |
| Layer 7, full `holds` | **blocked** | everything above; the timeless questions without a production answer; the evaluation suites have not run through the native path |
| Shared build | **blocked** | TypeDB's answer on whether the recursion is safe to rely on |

## 10. Proposed order for B2 (not started)
1. **Decide** the open questions below, and get TypeDB's answers on multi-stage bodies and shared calls.
2. **`value_at` and `value_of`** on `wm_slot_*_asked`, which already holds their decisions.
3. **Listing readers** (contents, history, open conflicts) on layers 1, 2 and 7.
4. **`holds` behind a switch, off by default,** running beside production and comparing; then the evaluation suites through it.
5. **Remove the Python loader** only after that comparison is clean and you approve.

Every step keeps the B1 gates: no difference in whole answers, per-rule comparison, broken-rule check, memory split. Parts,
space, causes and measurement stay in B3 to B5.

## 11. Open issues and deviations
**Open**
1. Speed targets missed for some facts and for groups of 20 names or more. The largest group in the evaluation has 6.
   The plain build is about four times slower than the shared one and does not cope with eight clients on 2.5 GB.
2. First-run times of the same question vary by up to 180 times, cause unknown. One server stop is unexplained (§7).
3. Several single-value slots applying to one question are refused. No installed model has this case.
4. A slot declared after installation needs the library to be generated again.
5. Roles that hold a set of players, when two of the asked names are the same thing, are not tested.
6. The 22 production `TypeError` questions.
7. SQ-1 to SQ-4, and where attested constraints are declared: separate decisions, untouched.

**Deviations**
1. LABS-1.082 and LABS-1.082-A did not reach the working session. LABS-1.083 restates the B1 objective, and this review
   follows it.
2. The three-hour run used the library from before the two fixes; the final text ran for one hour.
3. The plain build was compared one world at a time on a freshly started server.
4. The Mac's other work was not controlled. Ordinary question times varied between runs by up to about a fifth; the first runs
   of causal questions varied far more, for a reason not found (§7).
5. Three attempts at measurements were repeated: two because of a fault in the test, one because the Mac slept (§7).

**Decision requested:** accept B1 as the native core and authorise planning of B2, or ask for changes first.
