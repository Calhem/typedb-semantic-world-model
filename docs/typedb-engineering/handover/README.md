# TypeDB 3.14.1 handover package (USWM native-semantics work)

Start with **`TYPEDB-HANDOVER.md`**. It is self-contained: findings, verbatim errors and logs, measurements,
classification, and observed facts kept apart from suspected causes.

Everything here runs with **Python 3.9+ (standard library only)** against a **disposable** TypeDB 3.14.1 server
over its HTTP API. The exceptions are `tools/import_driver.py` and the scripts in `repro/R-10/`, which need
`typedb-driver` 3.14. Some
reproductions terminate or OOM-kill the server.

```
docker run -d --name tlp1 -p 127.0.0.1:1729:1729 -p 127.0.0.1:8000:8000 [--memory 2g --memory-swap 2g] \
  typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680
```

## Quick start: the server panic (TL-P-1)
```
python3 -I repro-minimal/run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
  --schema repro-minimal/schema.tql --data repro-minimal/data.tql --query repro-minimal/query.tql \
  --runs 30 --fresh-each-run --restart-cmd "docker start tlp1" --log-cmd "docker logs --tail 5 tlp1"
```
Expect about 40% of runs to end with `died`. The server log will show
`panic.location="executor/instruction/checker.rs:485:83"`.

## Contents
| Path | What |
|---|---|
| `TYPEDB-HANDOVER.md` | the report (final) |
| `repro-minimal/` | TL-P-1 minimal schema, data and query, plus the runner (copies of `tools/run_repro.py` and `tools/tdbhttp.py`). `reduction-early/` and `reduction/` hold every reduction step; `avoidance/` holds the equivalent reformulations; `results-*` hold all run logs |
| `repro/TL-P-1/` | full-fixture reproduction (driver export `data.typedb` plus TypeQL `data.tql`), the original pilot queries, logs and its own README |
| `repro/TL-P-1-493/` | the second panic site, `checker.rs:493:83` (value_at template): `schema.tql`, `data.tql`, `query-part0.tql`, `query-part1.tql`, results |
| `repro/TL-P-5/` | memory exhaustion by one query: `schema.tql`, `data.tql`, `query.tql`, memory steps and results |
| `repro/TL-P-6/` | memory retention: BR-01 queries, `steps*.json` for `tools/memory_retention.py`, results |
| `repro/TL-P-6/heap/` | **start here for memory and function cost**: generic reproduction of TL-P-9, heap probe, soaks, results, its own README |
| `repro/TL-P-8/` | second server panic (`immediate_executor.rs:318:51`): `NOTE.md`, `full/` (standalone schema, data, query, reductions), stored-judgement reductions, results. `extract.py` and `make_data.py` used USWM code only to generate the data |
| `repro/pipelines/` | a rule written as small functions and as one multi-stage function body: `pipelines.py`, checked answers and timings (§3.11) |
| `repro/R-10/` | **high priority**: closing the Python driver during a read ends it early without an error. `regression_test.py` (exits 1 while the defect is present), `stream_close.py` (minimal reproduction), verbatim results; all need `typedb-driver` 3.14.0 (§3.13) |
| `repro/TL-P-10/` | a function body narrows its argument type: script and verbatim result (uses `TL-P-6/heap/start.sh`) |
| `repro/TL-1` … `TL-9`, `TL-P-2`, `TL-P-3` | `probe.tqlx` (run with `tools/probe.py`) and `result-3.14.1.txt` (verbatim) |
| `perf/` | `data/<set>/` datasets (schema with functions, data as one insert, counts); `plans/` timing plans (made by `make_plans.py`); `queries/`; `results/` (`timings*.jsonl`, batch outputs); `positive/` queries of the positive findings |
| `tools/` | `tdbhttp.py` (HTTP client), `run_repro.py` (panic runner), `rate.sh` (panic rate on fresh databases), `probe.py`, `perf_run.py`, `memory_retention.py` (cgroup memory per step), `restart_test.py`, `dump_typeql.py` (database → one TypeQL insert), `import_driver.py` |
| `provenance/` | how the datasets were built from the USWM repository (not needed to run anything) |
| `results/` | raw batch outputs and the crash-server log of the minimisation session |
| `work/` | the batch scripts actually run (`batch-*.sh`, `locked.sh`) and working copies |

The `perf` and `memory_retention` tools take the server's memory command as an argument, e.g.
`docker exec tlp1 cat /sys/fs/cgroup/memory.stat`.

All data is synthetic. The only credentials are the local defaults `admin` / `password`.
