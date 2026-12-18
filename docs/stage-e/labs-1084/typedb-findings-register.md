# Register of TypeDB engineering findings (LABS-1.084 §2)

Kept current from LABS-1.084 onwards. Engine: TypeDB CE 3.14.1
(`typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`). The detailed write-ups,
reproductions and results are in the TypeDB handover (branch `feature/typedb-handover`, revision 5,
`docs/typedb-engineering/handover/TYPEDB-HANDOVER.md`) and in the B1 review (`docs/stage-e/stage-e3-b1-review.md`, branch
`feature/e3-b1-core`).

## How to read this register
Every finding has one **class**:

| Class | Meaning |
|---|---|
| **Confirmed defect** | the engine does something wrong, shown by a standalone reproduction |
| **Suspected defect** | reproduced, but it may be intended; TypeDB has not answered |
| **Observed limitation** | measured behaviour that limits what we can build or how fast; no claim that it is wrong |
| **Language limitation** | something TypeQL 3.14.1 cannot express |
| **Optimisation opportunity** | correct behaviour that costs far more than it needs to |

The **Explanation** column separates what is established from what is only suspected. An explanation marked
*suspected* is a working hypothesis, not a finding, and nothing in this project's plans depends on it being true.

## New in LABS-1.083 and LABS-1.084

| Id | Finding | Class | Evidence | Explanation | Impact on B2 |
|---|---|---|---|---|---|
| R-1 | **Unexplained server termination.** After eight plain-build clients had taken the server to 2,491 of 2,560 MB, further causal questions on the same server took 7-33 s and the server then stopped. No panic was logged. Repeating the whole sequence did not stop it (peak 2.65 GB). | Observed, **cause probable, not confirmed** | 1 occurrence in 2 attempts; `native/b1/results/incidents/`. **New (LABS-1.085):** Docker's VM log records a kernel out-of-memory kill at 21:21:56 UTC on 2026-12-17, inside the window in which this server stopped (after the concurrency run ended at 21:19:39, before the restart at 21:28:21) | *Probable:* the server was killed for memory at its 2.5 GB limit. **Established:** an out-of-memory kill happened in the VM at that time. **Not established:** that the process killed was this server, because the VM log does not name the container and the container's own exit record was lost when it was restarted. Not an engine crash: no panic was logged | Gates must run on capped servers, record each exit status and stay within the memory budget (`docs/stage-e/labs-1085/incident-2026-12-17-oom.md`) |
| R-2 | **First-run latency varies widely.** The same causal question on the same data, each run on a freshly restarted, otherwise idle server: 0.5 to 88 s (shared build); the plain build hit the 60 s limit in 1 of 3 runs. Every answer that came back was correct. Earlier: PI-08 1.1-7.6 s and CA-02 0.5-39 s between builds of the B0 library | Observed, **cause unknown** | B1 review §7; handover §3.11 | *Suspected:* the plan chosen at compilation differs between runs. The run-to-run variation of TL-P-1 and of the private crash is consistent with that, but it is not shown | Blocks adoption of causal and part readers until explained or bounded |
| R-3 | **Memory under concurrency.** The plain build at 8 clients: 13-21 judgements per second and a peak of 2.49-2.54 GB on a 2.5 GB cap, against 138 per second and 1.15 GB for the shared build. Earlier library: 8 clients OOM-killed a 2.5 GB server | Observed limitation | B1 review §6.3; handover §3.4 | *Established:* each query's peak (TL-P-5) is needed at the same moment by every client; allocator retention (TL-P-6) holds freed memory. *Suspected:* the plain build's larger peak comes from repeated evaluation (TL-P-9) | Sets the memory gate and server sizing; the plain build is not deployable at 8 clients on 2.5 GB |
| R-4 | **Large identity groups.** Groups of 40 names: p50 312 ms, p95 914 ms, max 1.6 s (shared build); production is similar (p50 290 ms). 20 and more names miss the 150 ms target in both | Observed limitation | B1 review §6.1 | *Established:* cost grows with the closure. Not a defect | Identity readers limited to groups up to 10 names until faster |
| R-5 | **Function results are optimised only for recursive functions.** The fast B1 build relies on adding a redundant self-recursive branch to 5 functions so that the engine keeps their results | Optimisation opportunity (TL-P-9); **dependence on undocumented behaviour** | handover §3.8, §3.10, §3.11 | *Established:* non-recursive calls are re-evaluated (generic reproduction). *Not confirmed by TypeDB:* that the recursion trick is safe to rely on | The shared build may not be used in production until TypeDB confirms it, or the engine shares calls itself |
| R-6 | **Where a stage ends changes the cost by up to 150 times.** A function call in the same `match` stage as the records it selects made the engine read every record of the type (2,400-attestation world: 1,950 ms against 13 ms after splitting). | Observed limitation | handover §3.10 point 3, §3.11 | *Suspected:* the plan evaluates the call before the lookups narrow it. **No generic reproduction** (two attempts failed) | House rule in the library: one costly call per stage; gate on scale worlds |
| R-7 | **Multi-stage function bodies.** A function body can be a whole pipeline (`match ... reduce ... sort ... limit ... match ... return`). This is what made the library tractable (3.5 times faster on a generic example) | Positive; **needs confirmation that it is supported** | handover §3.11, `repro/pipelines/` | - | B2 depends on it; confirmation is a precondition for production |
| R-8 | **A second crash, security-sensitive.** A deliberately broken query stops the server (34 of 34 attempts). Found by a test, not by the library | **Confirmed defect** | confidential package for TypeDB only; **no detail in this repository** | Reported privately | None for the library, which never writes that query |
| I-1 | **The retained server was killed for memory by my experiments (2026-12-17, 14:36:44 UTC).** It has no memory limit; my test servers' limits added up to more than the Docker VM's memory | **Incident, not an engine finding** | container record `OOMKilled=true`, exit 137; VM log out-of-memory event at 14:36:43 | **Established:** the kill, its time, and that the experiments' limits (8.5 GB at 13:47) exceeded the VM (7.75 GB). *Probable:* the VM as a whole ran out, and the kernel chose the retained server. Restarted 2026-12-18 with approval: no data or log file changed except the storage engine's text logs, and all read-only checks matched their baselines (`docs/stage-e/labs-1085/incident-2026-12-17-oom.md`) | Memory budget for all experiments (`native/b2/membudget.py`) |

## New in LABS-1.085 (B2 increments)

| Id | Finding | Class | Evidence | Explanation | Impact on B2 |
|---|---|---|---|---|---|
| R-9 | **Nested fetch subqueries cost far more than the same work as flat rows.** Native `identity` asked each name's reach, members and conflicts as fetch subqueries per name: 1.3 s on `nx-identity-10`. The same functions as two flat queries (rows tagged by kind): 0.18 s, same answers | Optimisation opportunity | `docs/stage-e/labs-1085/b2.1.md`, "Optimisations that only whole readers allow" | *Suspected, not confirmed:* each fetch subquery is evaluated as its own query, so recursive results are not shared between rows | Readers use flat row queries for function results; fetch only for record details |
| R-6 (B2.1) | **R-6 again, in a whole reader.** In one stage, native `visible` called `wm_visible` once per record: 430 ms for 78 records. With a second `match` stage: 21 ms. Every part alone was at most 16 ms | Optimisation opportunity (planner) | `b2.1.md` | *Established* by the measurement; the plan itself was not inspected | One costly call per stage, record details in a later stage |
| R-3 (B2.2a) | **Memory under concurrency, native `holds`, canonical build.** 1.5 GB limit, 5 worlds: peak 628 / 827 / 1,333 MB at 1 / 2 / 4 clients, all answers right; at 8 clients the server passed 1.5 GB within 5 s and was killed for memory (exit 137, `OOMKilled`). `visible` and `identity` peaked at 543 MB at 8 clients on the same server | Observed limitation (as R-3) | `docs/stage-e/labs-1085/b2.2.md`; `native/b2/results/stress-b2.2-concurrency.json`; `incidents/2026-12-18-dev-oom/` | *Established:* the kill and the memory curve. *Suspected, not confirmed:* TL-P-9 multiplies working memory per query | B2 stopped for review (standing rule: any memory kill stops work) |
| R-4 (B2.1) | **Large identity groups, native `identity`.** `nx-identity-10`: canonical p50 664 ms, max 1.8 s; shared p50 189 ms, max 379 ms; production p50 11 ms | Observed limitation (as R-4) | `native/b2/results/b21-b2.1-*.json` | *Established:* repeated evaluation of `wm_link_state` (TL-P-9) | Registered under the amended experimental gate; does not block |

## Earlier findings, still open

| Id | Finding | Class | Explanation | How B1 avoids it |
|---|---|---|---|---|
| TL-P-1 | a read query panics the server (`checker.rs:485:83` and `:493:83`) when a function is consumed and also negated; 40% of first executions on a fresh database | **Confirmed defect** (critical) | *Established:* standalone reproduction. Exact plan variant not located | counts instead of negation; readers call a helper, never the judgement function inline in a disjunction |
| TL-P-8 | a recursive function evaluated twice in one conjunction and joined with `is` panics the server (`immediate_executor.rs:318:51`) | **Confirmed defect** (high) | *Established:* standalone reproduction, 5 of 5 | each closure evaluated once, no self-join with `is` |
| TL-P-10 | a function body narrows its declared argument type, and the caller silently loses rows | **Suspected defect** or documentation (medium: silent omission) | *Established:* reproduction. Intent unknown | a branch for "any other type" wherever types are told apart; per-rule row comparison in every gate |
| TL-P-9 | non-recursive calls with equal arguments are evaluated every time; cost grows as calls per function to the power of the depth | Optimisation opportunity (high) | *Established:* generic reproduction; mechanism supported by the source | R-5; one costly call per stage; multi-stage bodies |
| TL-P-5 | one query over composed negations allocates about 1.3 GB on about 20 attestations | Observed limitation | *Established:* a consequence of TL-P-9 | as TL-P-9 |
| TL-P-6 | memory kept after a query | Observed limitation | *Established:* allocator retention of the peak, not memory in use. No leak found; **absence of a leak is not claimed** | size servers for peak plus retention |
| TL-P-7 | first execution 5 to 120 times slower than a warm one | Observed limitation | *Suspected:* compilation and plan cost. See also R-2 | warm-up in gates; first-run targets measured separately |
| TL-P-4 | composed functions cost about 10 times the sum of their parts | Observed limitation | *Established:* explained by TL-P-9 | as TL-P-9 |
| TL-P-3 | CEX7 when two branches assign one variable from function calls | Suspected defect or limitation | intent unknown | a copy per branch |
| TL-9 | REP44 for branch-local names reused with recursion or nested negation; CEX18 for a second assignment | Suspected defect or documentation | intent unknown | distinct names; carry values through `select` |
| TL-P-2, TL-5 | no list values and no list parameters | Language limitation | - | one function per slot (layer 6 generated) |
| TL-2 | a type or role cannot be a function argument | Language limitation | probably by design | layer 6 generated from a template |
| TL-4 | value-carrying recursion over cycles does not terminate | Language limitation | by design? | recursion over entities only |
| TL-6 | no composite keys, no uniqueness of role players | Language limitation | roadmap? | keys checked by the writer |
| TL-1 | scalar `min`/`max` reject datetime-tz | Language limitation | - | `wm_tmin` |
| TL-3 | no `erf`, `atan2` or trigonometry | Language limitation | - | measurement and spatial maths stay in Python (B2 proposal §3) |
| TL-8 | struct-valued attributes definable, no insert literal | Documentation gap | - | not used |
| TL-7 | `@card` counts stored instances | Intended | - | - |
| - | no server-side timing or query plans over HTTP | Observed limitation | - | timings measured at the client |

## Questions open with TypeDB, in priority order
1. Are TL-P-1, TL-P-8 and the private crash known, and are fixes planned?
2. Is it safe to rely on a redundant recursive branch to keep a function's results (R-5)? Could non-recursive calls be
   shared by the engine, automatically or by annotation?
3. Are multi-stage function bodies supported and stable (R-7)? Will the planner keep stage boundaries (R-6)?
4. Is plan choice expected to differ between compilations of the same query (R-2)? Can a plan be inspected or fixed?
5. Can one query's memory be limited, so that it fails and not the server (R-1, R-3)?
6. Is the argument narrowing of TL-P-10 intended?
