# Native USWM semantics in TypeDB (experimental harness, LABS-1.080 E3-B0)

This directory shows USWM reader semantics run by TypeDB alone. A question's answer comes from TypeQL text that is
sent over TypeDB's HTTP API and evaluated by a library of TypeQL functions. No `worldmodel` code is involved in
answering. Python appears in two places only:
1. it loads the fixture data, using the unchanged worldmodel loader;
2. it runs the frozen production reader on the same databases, to give expected answers and comparison timings.

The library is experimental and kept apart from the production schema (`<repo>/schema/` is untouched).
Semantics are binding:
- `<repo>/benchmark/e2/spec/reader-contracts.md`
- `<repo>/docs/readers/`
- `<repo>/src/worldmodel/semantics.py` and `model.py` (the reference implementation)

Results: `results/matrix.md` (generated) and `results/results.json`, from the timed run of 2026-12-16 11:48-12:49 UTC
on wm-e3-dev under the timing lock, 15 repetitions (3 for parts slower than 10 s), no Sleep in the window. An earlier
run that overlapped Sleep is kept, marked invalid, in `results/invalid-2026-12-15/`. Server incidents, the TL-P-1 panic and the findings
F-1 to F-4 for the TypeDB handover are in `INCIDENTS.md`, with reproductions in `repro/`.

## Layout

| Path | What |
|---|---|
| `functions/uswm-core.tql` | The native function library (about 60 functions in layers 1-9). Each has a header: signature, responsibility, the Python it mirrors (path:line) and its limits. |
| `functions/uswm-spatial.tql` | Frame transforms: the judged edge, rigid-transform composition, and an unrolled three-edge path. |
| `questions/<id>.tql` | One file per question. Parts are separated by `# ---`; each part is one read query, so one round trip. `{{mark:name}}` stands for a knowledge-time mark that the build records. |
| `questions/questions-source.json` | The question list: id, area, fixture, reader call, answer shape, contract, E2 gold step. |
| `questions/manifest.json` | Generated from the source, plus hand fields. For each question: file, functions (direct and closure), round trips, server-lifetime group, classification, missing part. |
| `fixtures/nx-lineage.json` | A synthetic fixture for branching and state cases the corpus lacks (see below). Its expected answers come from the frozen production reader. |
| `harness/` | `generate.py` (templating), `build.py` (databases and the Python reader), `typedb_http.py` (standard-library HTTP client), `run_native.py` (native answers and timings), `compare.py` (matrix), `run_all.sh` (the one command). |
| `repro/` | The query texts behind the incidents (TL-P-1 panic, out-of-memory kills). |

## Running it

You need: the lab-style TypeDB 3.14.1 servers in `<repo>/environments/e3-lab.compose.yaml`, `uv` with the project
environment for the build step, and `python3` (standard library only) for everything else.

```sh
# Development or a validation pass (no timings worth reporting):
REPS=0 RESTART_CMD='~/.docker/bin/docker restart wm-e3-dev' sh native/harness/run_all.sh

# The timed run (holds the machine-wide timing lock; run from the main clone that holds the lock tool):
cd <main clone> && uv run --offline python scripts/wm_exclusive.py --label b0-pin -- caffeinate -ims \
  env REPS=15 RESTART_CMD='~/.docker/bin/docker restart wm-e3-dev' sh <repo>/native/harness/run_all.sh
pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -5   # a run overlapping a Sleep is invalid
```

Each run recreates its databases, so nothing has to exist beforehand:
- `build.py` drops every `b0-pin-*` database on the target server and loads one database per fixture, with a fresh
  random suffix.
- Those databases are left in place afterwards, so a run can be inspected. Delete them with
  `build.py --drop-only`, or let the next run replace them.

Environment variables (`run_all.sh` header):
- `WM_TYPEDB_ADDRESS` (driver, default `127.0.0.1:1738`)
- `NATIVE_HTTP` (default `http://127.0.0.1:8009`)
- `REPS`
- `RESTART_CMD`
- `NATIVE_GROUPS`

### One server process per group (F-2)

**Corrected in LABS-1.081:** the memory is an execution peak kept by the allocator, not plan memory. See
`discrepancies/README.md`, which also has a library that needs no restarts. The measurements below stand.

(Original reading, superseded:) TypeDB 3.14.1 keeps the memory it uses to compile a query plan. Neither a schema commit nor deleting the database
returns it. Compiling the composed functions is expensive. Measured on the dev server with a 1.5 GB cap, using the
cgroup `memory.stat` `anon` figure (INCIDENTS.md I-7 and F-2):
- the first `wm_holds_answer` query: about +500 MB;
- the first parts query: about +400 MB;
- a different constant in an already compiled query: no growth;
- one fixture's 25 questions: 1.35 GB;
- deleting that database: 1.34 GB afterwards.

So the manifest puts every question in a group: one fixture and answer shape, and each causes question alone.
`run_all.sh` runs `RESTART_CMD` before each group so that every group starts on a fresh server process. The restarts
are listed in `results/run-log.jsonl` and at the end of the matrix.

Without `RESTART_CMD`, the server needs room for every group at once: at least several GB, which was not measured.

## What the harness demonstrates

Every function and question is listed in the manifest. The library covers the reader contracts with TypeDB doing the
reasoning:
- **World lineage.** `wm_chain` / `wm_chain_up` walk a branching chain recursively, carrying depth, the branch-at
  limit and the knowledge-at limit. A branching is followed only if it was recorded by the running knowledge limit.
  Mirrors `model.py` `_world_chain`.
- **Visibility.** `wm_seen`, `wm_usable`.
- **Acceptance and supersession at a knowledge time.** `wm_acceptance`, `wm_superseded`.
- **Interval verdicts.** `wm_inside` / `wm_verdict` give the half-open, uncertain-window and timeless rules.
- **decide().** Restart rule (`wm_kept`), nearest-world precedence (`wm_near`, `wm_deciding`) and dispute
  (`wm_judged`).
- **Answer statuses.** STIPULATED, ASSERTED or INFERRED come from the deciding support (`wm_basis_label`).
  UNKNOWN is told apart from NOT_YET_KNOWN by whether the content exists (`wm_recorded`, plus a NOT_YET_KNOWN part
  for content that does not exist).
- **Alternatives.** `wm_alternative`.
- **Identity.** Links are judged per stated name, timelessly, with world precedence (`wm_link_judged`). Closure over
  established links runs per perspective, and a conflict blocks it (`wm_members`, `wm_identity_blocked`).
- **Other readers.** A declared functional slot with nearer-world override and conflicts (`wm_located_*`); temporal
  ordering (`wm_before_answer`); causal claims with lifting, claim labels and applicability (`wm_cause_claims`,
  `wm_claim_label`, `wm_claim_applies`); epistemic parts (`wm_parts`); frame transforms (`wm_tf_*`).

The 20 pilot questions are kept, under the ids PI-01 to PI-10 with their sub-letters. Forty more were added:
- branching worlds (BR-01..13), which removes the pilot's single-world caveat;
- answer states (ST-01..14): NOT_YET_KNOWN, UNKNOWN, rejected, superseded, uncertain validity, disputed;
- evidence (EV), temporal validity (TV), contextual identity (CI), structural parts (SR) and causal relations (CA).

`nx-lineage` is the one synthetic fixture. The corpus has a single variant per scenario, with no two-level chains, no
knowledge-at limit that hides base records, and no restart in a base world. nx-lineage has a three-level lineage
(w, v1 at T10, v2 at T13), each with a knowledge-at mark.

### Classes

- **native-complete**: every answer field the reader returns for that question type is computed natively and matches.
- **native-complete\***: the fields the matrix compares are computed natively and match. Provenance fields are not
  computed (evidence detail, `lifted_via`, search metadata); `compare.py` lists them per shape under `not computed`.
- **native-partial**: an answer field is not computed natively, or a client step decides part of the answer. The
  matrix names the missing part.
- **unsupported**: no native answer. The evidence is a TL limitation or an incident.

Client reductions, which `compare.py` names per shape, are reading rows only. Examples: the union of a part's rows,
and taking the one answer row from part 0 or part 1.

## Readability and composability (assessment)

**What composes cleanly.** The library reads like the contracts once it is layered:
- chain, then visibility, then acceptance, then verdict, then decide, then answer;
- each layer is a function with typed concept arguments and value results, called with `let ... in f(...)`;
- recursion is natural for the world chain and for identity closure;
- the same `wm_judged` serves holds, slots, identity-free causal links and transforms;
- stream functions compose like relations, single-return functions like values;
- question files stay short: the holds template is about five lines per part.

**What needed workarounds** (TL ids from `<repo>/docs/stage-e/labs-1079/audit/typedb-limitations.md`):
- No negation over composed function streams (F-1). Writing `wm_judged` as "an assertion and no denial at the nearest
  depth" with `not { let ... in f(...) }` exhausted memory on a 20-attestation database (I-1, I-2; F-1; `repro/`).
  The same pattern in the first slot template panicked the server (TL-P-1, `checker.rs:493:83`, I-4).
  Every such test is now an aggregate in its own single-return function, then a comparison:
  - `return count(...)` for "is there a denial";
  - `return min(...)` for "nearest depth", "worst status".
  This is the main design rule of the library. It is also the avoidance that the TypeDB handover gives for TL-P-1,
  whose minimal trigger is a function negated in the same query that consumes it. The library and the question
  files contain no function call inside a `not { }`:
  - `wm_before` uses `wm_n_unordered` compared with 0;
  - the NOT_YET_KNOWN parts count the content in a pipeline stage (`reduce $n = count($c); match $n == 0;`), which
    yields 0 for an empty match.
  The remaining `not { }` blocks are written-out patterns over stored data, such as acceptances, identity-link roles
  and condition records. It reads less directly than the contract ("count of denials at the
  minimum depth equals 0"), but it composes.
- Composition only through functions (F-4). A join written inline in the calling query was planned badly enough to time
  out at 60 s, while the same join inside a function answered in 0.1 to 2.6 s: `wm_support`, `wm_cause_occurrences`.
  Reading attributes inside the function rather than in the caller fixed the identity-cycle timeouts (ST-14, EV-02).
- No recursion over composed judgements (F-3). A recursive frame path that calls the judged edge was killed for
  out-of-memory on a fresh server (I-9). The path is unrolled to three edges. Lists cannot be function arguments
  (TL-P-2), so there is no visited set and no complete/truncated metadata.
- Datetime min and max are not available (TL-1, CEX12); `wm_tmin` instead.
- An attribute cannot be passed as a value argument (REP35); copy it with `let $v = $attr;`. Likewise, a function
  must copy before returning an attribute as a value (FIN4).
- A value variable cannot be assigned in two disjunction branches from function calls (CEX7, CEX18). Assign
  branch-local variables, then copy.
- There is no root `thing` type (INF2), so "any player" needs an inline disjunction (`wm_class_of`).
- Role names cannot be function parameters (TL-2), so each declared slot gets its own functions; one slot
  (`located-at`) is written.
- Composed functions need a large memory peak, which the allocator keeps (F-2, corrected). For this library, this is the operational limit: a full run needs a fresh server per group.
- TL-P-1 (the `checker.rs` unreachable-code panic) was hit once, by the first slot template (I-4). PI-05b, which
  panicked in the pilot, answers with this library.

## Not covered

- Provenance detail (`lifted_via`, `links_considered`, evidence intervals).
- The spatial search metadata.
- Measurement-comparison reasons (D-CM-3) and denials in force (DI-26).
- Value comparison through a place's identity class in slots.
- Slots other than `located-at`.

Each of these is named as a missing part in the manifest where it affects a question.
