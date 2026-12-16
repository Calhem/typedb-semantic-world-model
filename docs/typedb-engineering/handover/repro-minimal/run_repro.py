"""TL-P-1 reproduction runner (Python 3.9+ standard library only; TypeDB 3.x HTTP API).

RUN ONLY AGAINST A DISPOSABLE SERVER: the defect terminates the server process.

    python3 -I run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
        --schema schema.tql --data data.tql --query query.tql --runs 50 [--restart-cmd "docker start tlp1"] \
        [--log-cmd "docker logs --tail 6 tlp1"] [--fresh-each-run] [--jsonl out.jsonl]

Steps: (1) unless --no-setup, (re)create the database and commit the schema (schema transaction) and the data (write
transaction); (2) send the query --runs times, one read transaction per HTTP request; (3) classify each run:
  answered  HTTP 200 (the answer rows are reduced to a signature so runs can be compared),
  error     HTTP 4xx/5xx with a TypeDB error (the server is still up),
  died      no HTTP response (connection refused/reset/closed) AND the server is then unreachable.
After a death the runner stops, unless --restart-cmd is given: then it runs that command, waits until the server
answers again, (with --log-cmd) records the server's log lines, and continues.
--fresh-each-run recreates the database before every run (tests "first query after schema commit").
Exit code: 0 no death observed, 2 at least one death, 1 setup failure.
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, cell, rows  # noqa: E402


def setup(s, db, schemas, data):
    if db in (s.databases() or []):
        s.delete_database(db)
    st, body = s.create_database(db)
    if st != 200:
        raise RuntimeError(f"create database {db}: {st} {body[:300]}")
    for f in schemas:
        st, body = s.query(db, "schema", open(f).read(), commit=True)
        if st != 200:
            raise RuntimeError(f"schema {f}: {st} {body[:500]}")
    for f in data:
        st, body = s.query(db, "write", open(f).read(), commit=True)
        if st != 200:
            raise RuntimeError(f"data {f}: {st} {body[:500]}")


def signature(body):
    rs = sorted(json.dumps({k: cell(v) for k, v in r.items()}, sort_keys=True, default=str) for r in rows(body))
    return len(rs), hashlib.sha1("\n".join(rs).encode()).hexdigest()[:10]


def sh(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--database", required=True)
    ap.add_argument("--schema", action="append", default=[])
    ap.add_argument("--data", action="append", default=[])
    ap.add_argument("--query", required=True)
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--no-setup", action="store_true")
    ap.add_argument("--fresh-each-run", action="store_true")
    ap.add_argument("--restart-cmd")
    ap.add_argument("--log-cmd")
    ap.add_argument("--jsonl")
    ap.add_argument("--keep", action="store_true", help="keep the database at the end (default: delete if alive)")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--sleep-after-setup", type=float, default=0.0,
                    help="seconds to wait after each (re)load before the trigger")
    ap.add_argument("--pre-query", help="a different read query run once after each (re)load, before the trigger")
    ap.add_argument("--tx-timeout-ms", type=int, help="transactionOptions.transactionTimeoutMillis for the trigger")
    a = ap.parse_args()
    s = Server(a.url)
    if not s.wait_ready(5):
        print(f"server {a.url} not reachable")
        return 1
    query = open(a.query).read()
    log = open(a.jsonl, "a") if a.jsonl else None
    try:
        if not a.no_setup:
            setup(s, a.database, a.schema, a.data)
    except RuntimeError as e:
        print("SETUP FAILED:", e)
        return 1
    counts, sigs, deaths = collections.Counter(), collections.Counter(), []
    first_error = None
    for i in range(1, a.runs + 1):
        if a.fresh_each_run and i > 1:
            setup(s, a.database, a.schema, a.data)
        if a.fresh_each_run or i == 1:
            if a.sleep_after_setup:
                time.sleep(a.sleep_after_setup)
            if a.pre_query:
                pst, pbody = s.query(a.database, "read", open(a.pre_query).read())
                if pst != 200:
                    print("pre-query:", pst, pbody[:200])
        t0 = time.perf_counter()
        st, body = s.query(a.database, "read", query,
                           tx_options={"transactionTimeoutMillis": a.tx_timeout_ms} if a.tx_timeout_ms else None)
        ms = (time.perf_counter() - t0) * 1000
        rec = {"run": i, "query": os.path.basename(a.query), "ms": round(ms, 1), "time": time.strftime("%H:%M:%S")}
        if st == 200:
            n, h = signature(body)
            rec.update(outcome="answered", rows=n, sig=h)
            sigs[(n, h)] += 1
        elif st is not None:
            try:
                code = json.loads(body).get("code")
            except ValueError:
                code = None
            rec.update(outcome="error", http=st, code=code, message=body[:300])
            first_error = first_error or body[:300]
        else:
            time.sleep(1.0)
            rec.update(outcome="died" if not s.alive() else "transport-error", transport=body[:200])
        counts[rec["outcome"]] += 1
        if rec["outcome"] == "died":
            if a.log_cmd:
                rec["server_log"] = sh(a.log_cmd)
            deaths.append(i)
        if not a.quiet or rec["outcome"] != "answered":
            print(json.dumps(rec), flush=True)
        if log:
            log.write(json.dumps(rec) + "\n")
            log.flush()
        if rec["outcome"] == "died":
            if not a.restart_cmd:
                print(f"SERVER DIED on run {i}; no --restart-cmd, stopping")
                break
            sh(a.restart_cmd)
            if not s.wait_ready(90):
                print("server did not come back after restart; stopping")
                break
    total = sum(counts.values())
    summary = {"query": os.path.basename(a.query), "runs": total, **counts,
               "death_rate": round(counts["died"] / total, 3) if total else None,
               "answer_signatures": {f"{n} rows/{h}": c for (n, h), c in sigs.items()}, "died_on_runs": deaths}
    if first_error:
        summary["first_error"] = first_error
    print("SUMMARY", json.dumps(summary))
    if log:
        log.write(json.dumps({"summary": summary}) + "\n")
    if not a.keep and s.alive():
        s.delete_database(a.database)
    return 2 if deaths else 0


if __name__ == "__main__":
    sys.exit(main())
