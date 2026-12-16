"""TL-P-6: is the server memory used to compile/execute composed-function queries ever released?

    python3 -I memory_retention.py --url URL --database NAME --schema s.tql --data d.tql \
        --mem-cmd "docker exec NAME cat /sys/fs/cgroup/memory.stat" --steps steps.json [--jsonl out.jsonl]

steps.json: a list of steps, each {"label", "do": "query"|"define"|"delete-db"|"create-db"|"idle",
"file" (for query/define), "repeat" (default 1), "seconds" (idle)}. After every step the memory command is run;
the `anon` and `file` lines of cgroup v2 memory.stat (bytes) are recorded with the step's latency and outcome.
A dead server (no HTTP response, then unreachable) stops the sequence and is recorded.
Standard library only; RUN ONLY AGAINST A DISPOSABLE SERVER (the sequence may end in an OOM kill).
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, rows  # noqa: E402


def mem(cmd):
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout
    vals = {}
    for line in out.splitlines():
        k, _, v = line.partition(" ")
        if k in ("anon", "file", "kernel") and v.strip().isdigit():
            vals[k + "_MB"] = round(int(v) / 2**20, 1)
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--database", required=True)
    ap.add_argument("--schema", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--mem-cmd", required=True)
    ap.add_argument("--steps", required=True)
    ap.add_argument("--jsonl")
    a = ap.parse_args()
    base = os.path.dirname(os.path.abspath(a.steps))
    s = Server(a.url, timeout=600)
    s.wait_ready(30)
    out = open(a.jsonl, "a") if a.jsonl else None

    def rec(r):
        r.update(mem(a.mem_cmd))
        r["time"] = time.strftime("%H:%M:%S", time.gmtime())
        print(json.dumps(r), flush=True)
        if out:
            out.write(json.dumps(r) + "\n")
    rec({"step": "server before anything"})
    for step in json.load(open(a.steps)):
        for i in range(step.get("repeat", 1)):
            r = {"step": step["label"] + (f" #{i + 1}" if step.get("repeat", 1) > 1 else "")}
            t0 = time.perf_counter()
            if step["do"] == "create-db":
                if a.database in (s.databases() or []):
                    s.delete_database(a.database)
                for _ in range(10):                      # a just-deleted name may not be reusable at once
                    cst, cbody = s.create_database(a.database)
                    if cst == 200:
                        break
                    r.setdefault("create_retries", []).append(f"{cst} {cbody[:120]}")
                    time.sleep(2)
                st1, b1 = s.query(a.database, "schema", open(a.schema).read(), commit=True)
                st2, b2 = s.query(a.database, "write", open(a.data).read(), commit=True)
                st, body = (st1 if st1 != 200 else st2), (b1 if st1 != 200 else b2)
            elif step["do"] == "delete-db":
                st, body = s.delete_database(a.database)
            elif step["do"] == "idle":
                time.sleep(step["seconds"])
                st, body = 200, ""
            else:
                kind = "schema" if step["do"] == "define" else "read"
                st, body = s.query(a.database, kind, open(os.path.join(base, step["file"])).read(),
                                   commit=True if kind == "schema" else None)
            r["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            if st == 200:
                r["outcome"] = "ok"
                if step["do"] == "query":
                    r["rows"] = len(rows(body))
            elif st is None:
                time.sleep(2)
                r["outcome"] = "SERVER DIED" if not s.alive() else "transport error"
                r["detail"] = body[:200]
            else:
                r["outcome"] = f"HTTP {st}"
                r["detail"] = body[:300]
            rec(r)
            if r["outcome"] == "SERVER DIED":
                return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
