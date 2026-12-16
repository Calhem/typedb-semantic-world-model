"""Time read queries over the HTTP API (Python standard library). One read transaction per query (one request).

    python3 -I perf_run.py --url http://127.0.0.1:8000 --database perf1 --schema schema.tql --data data.tql \
        --plan plan.json --reps 5 [--warmup 1] [--no-setup] [--keep] [--out results.jsonl]

plan.json: {"groups": [{"id": "...", "queries": ["<TypeQL>", ...]}, ...]}. A group is one "question" (several
queries whose times add up). Each pass runs every group once, in plan order; --warmup passes are not recorded.
Prints per group the median of the group total over the recorded passes, and overall the median / p95 / n of
group totals (all passes and groups), with the answer row counts so runs can be checked for consistency.
Client-side wall time per request: includes HTTP, transaction open/close and answer serialisation.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, rows  # noqa: E402
from run_repro import setup  # noqa: E402


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--database", required=True)
    ap.add_argument("--schema", action="append", default=[])
    ap.add_argument("--data", action="append", default=[])
    ap.add_argument("--plan", required=True)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--no-setup", action="store_true")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--restart-cmd", help="during WARM-UP passes only: restart the server after a panic and retry")
    a = ap.parse_args()
    s = Server(a.url, timeout=900)
    s.signin()
    if not a.no_setup:
        setup(s, a.database, a.schema, a.data)
    plan = json.load(open(a.plan))
    out = open(a.out, "a") if a.out else None
    totals, per_group = [], {}
    for p in range(a.warmup + a.reps):
        for g in plan["groups"]:
            t_group, counts = 0.0, []
            for q in g["queries"]:
                for attempt in range(6):
                    t0 = time.perf_counter()
                    st, body = s.query(a.database, "read", q)
                    ms = (time.perf_counter() - t0) * 1000
                    if st is not None or p >= a.warmup or not a.restart_cmd:
                        break
                    time.sleep(1)
                    if s.alive():
                        continue
                    print(f"SERVER DIED during warm-up, group {g['id']} (attempt {attempt + 1}); restarting")
                    if out:
                        out.write(json.dumps({"plan": os.path.basename(a.plan), "group": g["id"], "pass": p,
                                              "warmup_panic": True}) + "\n")
                    subprocess.run(a.restart_cmd, shell=True, capture_output=True)
                    s.wait_ready(90)
                if st != 200:
                    print(f"FAILED group {g['id']}: HTTP {st} {body[:400]}")
                    return 1
                t_group += ms
                counts.append(len(rows(body)))
            rec = {"plan": os.path.basename(a.plan), "group": g["id"], "pass": p, "warmup": p < a.warmup,
                   "ms": round(t_group, 1), "rows": counts}
            if out:
                out.write(json.dumps(rec) + "\n")
            if p >= a.warmup:
                totals.append(t_group)
                per_group.setdefault(g["id"], []).append(t_group)
    for gid, xs in per_group.items():
        print(f"  {gid:40s} median {statistics.median(xs):9.1f} ms  (n={len(xs)})")
    summary = {"plan": os.path.basename(a.plan), "database_size": a.data, "groups": len(per_group),
               "n": len(totals), "median_ms": round(statistics.median(totals), 1),
               "p95_ms": round(pct(totals, 0.95), 1), "min_ms": round(min(totals), 1), "max_ms": round(max(totals), 1)}
    print("SUMMARY", json.dumps(summary))
    if out:
        out.write(json.dumps({"summary": summary}) + "\n")
    if not a.keep:
        s.delete_database(a.database)
    return 0


if __name__ == "__main__":
    sys.exit(main())
