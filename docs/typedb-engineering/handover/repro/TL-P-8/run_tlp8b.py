"""TL-P-8 full-form repro without USWM code (crash server, under the timing lock; run_all.sh step `tlp8b`):
1. extract.py --names 20 --seeds 2 --keep: build the failing USWM fixture (names 20, seed 2) and keep it;
2. dump_typeql.py (handover tools): its data as one TypeQL insert -> full/data-20-2.tql; delete the database;
3. run_repro.py: full/schema.tql + full/data-20-2.tql + full/query.tql (bob) 5 runs; fresh-each-run 3 runs;
   the system query 3 runs; the reductions full/schema-f*.tql 3 runs each. Results: full/results.jsonl, full/runs.log."""
import os, subprocess, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent
F = D / "full"
T = Path(os.environ.get("HANDOVER_TOOLS", str(D.parents[2] / "docs/typedb-engineering/handover/tools")))
py = sys.executable
URL, DB = "http://127.0.0.1:8008", "b0-perf-tlp8-full"
RS = f'{os.path.expanduser("~/.docker/bin/docker")} start wm-e3-crash'
LG = f'{os.path.expanduser("~/.docker/bin/docker")} logs --tail 4 wm-e3-crash'
subprocess.run([py, "-I", str(D / "extract.py"), "--names", "20", "--seeds", "2", "--keep", "--no-original"], check=True)
data = F / "data-20-2.tql"
data.write_text(subprocess.run([py, "-I", str(T / "dump_typeql.py"), "--url", URL, "--database", "b0-perf-ident"],
                               capture_output=True, text=True, check=True).stdout)
subprocess.run([py, "-I", "-c", f"import sys; sys.path.insert(0, {str(T)!r}); from tdbhttp import Server; "
                f"s = Server({URL!r}); s.wait_ready(5); s.delete_database('b0-perf-ident')"], check=True)
log = open(F / "runs.log", "a")
def run(label, schema, query, runs, *extra):
    log.write(f"== {label} {time.strftime('%H:%M:%SZ', time.gmtime())}\n"); log.flush()
    p = subprocess.run([py, "-I", str(T / "run_repro.py"), "--url", URL, "--database", DB, "--schema", str(schema),
                        "--data", str(data), "--query", str(query), "--runs", str(runs), "--restart-cmd", RS,
                        "--log-cmd", LG, "--jsonl", str(F / "results.jsonl"), "--quiet", *extra],
                       capture_output=True, text=True)
    log.write(p.stdout[-1500:] + p.stderr[-500:] + "\n"); log.flush()
run("full bob", F / "schema.tql", F / "query.tql", 5)
run("full bob fresh-each-run", F / "schema.tql", F / "query.tql", 3, "--fresh-each-run")
run("full system", F / "schema.tql", F / "query-system.tql", 3)
for v in ("f1-one-call", "f2-no-not", "f3-reach-second", "f4-holds-not-bad"):
    run(f"{v} bob", F / f"schema-{v}.tql", F / "query.tql", 3)
time.sleep(60)   # settle after any restart before the next timed step
