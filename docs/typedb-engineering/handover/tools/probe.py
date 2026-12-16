"""Run a probe file against a fresh database and print every response verbatim (standard library, HTTP API).

    python3 -I probe.py --url http://127.0.0.1:8000 [--database probe-db] [--keep] probe.tqlx

A probe file is a sequence of steps, each introduced by a header line:
    ### <label> | <schema|write|read> [commit]
followed by the TypeQL text of that step. Steps run in order, each in its own transaction (one HTTP request).
The database is created first and deleted at the end unless --keep. Output: per step, HTTP status, elapsed ms and
the response body (answers shortened to their values).
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, cell  # noqa: E402


def steps(text):
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("### "):
            label, _, spec = line[4:].partition("|")
            parts = spec.split()
            cur = {"label": label.strip(), "kind": parts[0], "commit": "commit" in parts[1:], "text": []}
            out.append(cur)
        elif cur is not None:
            cur["text"].append(line)
    for s in out:
        s["text"] = "\n".join(s["text"]).strip() + "\n"
    return out


def show(st, body, limit):
    if st != 200:
        return body
    d = json.loads(body)
    if d.get("answerType") == "conceptRows":
        rows = [{k: cell(v) for k, v in a["data"].items()} for a in d["answers"]]
        return f"{len(rows)} rows: " + json.dumps(rows[:limit], default=str) + (" ..." if len(rows) > limit else "")
    if d.get("answerType") == "conceptDocuments":
        return f"{len(d['answers'])} documents: " + json.dumps(d["answers"][:limit])
    return body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--database", default="probe-db")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--rows", type=int, default=12)
    ap.add_argument("probe")
    a = ap.parse_args()
    s = Server(a.url)
    s.signin()
    print("server:", s.version()[1])
    if a.database in (s.databases() or []):
        s.delete_database(a.database)
    s.create_database(a.database)
    try:
        for step in steps(open(a.probe).read()):
            t0 = time.perf_counter()
            st, body = s.query(a.database, step["kind"], step["text"], commit=step["commit"])
            ms = (time.perf_counter() - t0) * 1000
            print(f"--- {step['label']} ({step['kind']}{', commit' if step['commit'] else ''}): "
                  f"HTTP {st}, {ms:.1f} ms")
            for line in step["text"].rstrip().splitlines():
                print("    > " + line)
            print("    " + show(st, body, a.rows).replace("\\n", "\n    "))
            if st is None:
                print("SERVER NOT ANSWERING; stopping")
                return 2
    finally:
        if not a.keep and s.alive():
            s.delete_database(a.database)
    return 0


if __name__ == "__main__":
    sys.exit(main())
