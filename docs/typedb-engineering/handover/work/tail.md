## 6. Classification summary, ranked by impact on a native (functions-in-the-database) architecture

| Rank | Id | Item | Class | Status | Severity |
|---|---|---|---|---|---|
| 1 | TL-P-1 | read query panics the server (`checker.rs:485:83`, `:493:83`), nondeterministic on first execution | engine defect | **CONFIRMED defect** (standalone reproduction, 40/100) | critical |
| 2 | TL-P-6 | memory from compiling composed-function queries retained; schema commit recompiles without freeing; database delete does not reliably free | resource problem | reproduced; NEEDS CLARIFICATION (unbounded cache? allocator?) | high |
| 3 | TL-P-5 | one query over composed negations allocates about 1.3 GB on about 20 attestations; OOM kills in combination with TL-P-6; transaction timeout reported not to stop it (unverified here) | resource / performance problem | reproduced (memory); NEEDS CLARIFICATION | high |
| 4 | TL-P-7 | first execution 5-120× slower than warm (up to 291 s) | performance problem | reproduced; NEEDS CLARIFICATION | medium-high |
| 5 | TL-P-4 + exp2/exp3 | composed functions: nested negation 10×, identity closure about 10× the sum of its parts, a question context 3× the Python reader | performance problem | measured; NEEDS CLARIFICATION (sharing or tabling of function calls?) | medium-high |
| 6 | TL-4 | value-carrying recursion over cycles never terminates (no error, no guard) | language limitation | NEEDS CLARIFICATION (by design?) | medium |
| 7 | TL-5, TL-P-2 | no list values and no list parameters (no paths, no visited sets) | language limitation | NEEDS CLARIFICATION (planned?) | medium |
| 8 | TL-6 | no composite keys and no uniqueness of role players | language limitation | NEEDS CLARIFICATION (roadmap) | medium |
| 9 | TL-P-3 | CEX7 when two branches assign one variable from function calls (literals accepted) | suspected engine defect / limitation | NEEDS CLARIFICATION | low-medium |
| 10 | TL-9 | REP44 for branch-local names reused with recursion or nested negation; misleading message | suspected defect / documentation | NEEDS CLARIFICATION | low |
| 11 | TL-8 | struct-valued attributes definable; no insert literal found | documentation gap / not implemented | NEEDS CLARIFICATION | low |
| 12 | TL-1 | scalar `min`/`max` reject datetime-tz (`reduce min` accepts) | language limitation | NEEDS CLARIFICATION | low |
| 13 | TL-3 | no `erf`, `atan2` or trigonometry (string `+` and `^` exist: corrected) | language limitation / documentation gap | NEEDS CLARIFICATION | low |
| 14 | TL-2 | a type cannot be bound from a string (use `label()`) | language limitation (probably by design) | NEEDS CLARIFICATION | low |
| 15 | TL-7 | `@card` counts stored instances | by design | CONFIRMED as intended; no action | informational |

**Questions for the engineers, in priority order.**
1. Is TL-P-1 known? A backtrace with `RUST_BACKTRACE=1` on `repro-minimal/` would locate the plan variant.
2. Is plan or compiled-function memory bounded, and what releases it (TL-P-5..7)?
3. Are function calls with equal arguments shared or tabled within a query (TL-P-4)?
4. What is the intended idiom for "holds unless a deciding fact disagrees"? We currently use count helpers.

## 7. Files and reproduction index
- `README.md`: the package contents.
- `repro-minimal/`: TL-P-1 minimal form (`schema.tql`, `data.tql`, `query.tql`) and its runner (`run_repro.py`,
  `tdbhttp.py`). Also in this directory:
  - the reduction steps (`reduction-early/`, `reduction/`);
  - the avoidance candidates (`avoidance/`);
  - every run log (`results-*.jsonl`, `results-batch-output.txt`).
- `repro/TL-P-1/`: the full fixture reproduction, with the original pilot queries and the server logs.
- `repro/TL-P-1-493/`: the second panic site.
- `repro/TL-P-5/`, `repro/TL-P-6/`: the memory reproductions and measurements.
- `repro/TL-1` … `repro/TL-9`, `repro/TL-P-2`, `repro/TL-P-3`: probes (`probe.tqlx`) with verbatim results
  (`result-3.14.1.txt`).
- `perf/`: datasets (`data/<set>/schema.tql`, `data.tql`, `counts.json`), timing plans (`plans/`), the plan
  generator (`make_plans.py`), results (`results/`) and the positive-finding queries (`positive/`).
- `tools/`: the runners (standard library only): `run_repro.py`, `rate.sh`, `probe.py`, `perf_run.py`,
  `memory_retention.py`, `restart_test.py`, `dump_typeql.py`; and `import_driver.py` (typedb-driver).
- `provenance/`: how the datasets were made from the USWM repository. Not needed to run anything.

**Data.**
- All data is synthetic benchmark or generator data: invented people, places and devices, with no real records.
- No database contents were retained from any non-disposable server.
- The only credentials anywhere are the local defaults `admin` / `password`.
