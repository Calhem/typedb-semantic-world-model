"""E3-A Python-independent execution pilot: run TypeQL query files through TypeDB's HTTP API (127.0.0.1:8006).

Standard library only: no TypeDB driver, no `worldmodel` import, no post-processing beyond reading answer rows.

    python3 -I http_run.py --manifest manifest.json --out results.json [--reps 15] queries/*.tql

Each .tql file starts with comment lines `# scenario: <id>` (the database is looked up in the manifest) and optionally
`# define: <file>` naming a function file loaded first, in a SCHEMA transaction, into that disposable database
(candidate functions under test; never into retained databases). A file may hold several queries separated by a line
`# ---`; each is one HTTP round trip (a one-shot read transaction). Records the raw answers (once) and the latency of
each query (median and p95 over --reps runs after one warm-up).
"""
import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = __import__("os").environ.get("WM_E3A_HTTP", "http://127.0.0.1:8006")   # private server: http://127.0.0.1:18006


def post(path, body, token=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def signin():
    st, raw = post("/v1/signin", {"username": "admin", "password": "password"})
    assert st == 200, raw
    return json.loads(raw)["token"]


def query(token, db, text, kind="read", commit=False):
    t0 = time.perf_counter()
    st, raw = post("/v1/query", {"databaseName": db, "transactionType": kind, "query": text, "commit": commit,
                                 "queryOptions": {"includeInstanceTypes": True}}, token)
    return st, raw, (time.perf_counter() - t0) * 1000


def simplify(answer):
    """Answer rows as {var: value or iid/label} (for reading; the raw answer is kept as well)."""
    if not isinstance(answer, dict) or "data" not in answer:
        return answer
    out = {}
    for k, v in answer["data"].items():
        if v is None:
            out[k] = None
        elif "value" in v:
            out[k] = v["value"]
        elif "label" in v:
            out[k] = v["label"]
        else:
            out[k] = v.get("iid")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("files", nargs="+", type=Path)
    a = ap.parse_args()
    manifest = json.loads(a.manifest.read_text())
    token = signin()
    results = json.loads(a.out.read_text()) if a.out.exists() else {}
    defined = set()
    for f in a.files:
        text = f.read_text()
        head = {line[2:].split(":", 1)[0].strip(): line[2:].split(":", 1)[1].strip()
                for line in text.splitlines() if line.startswith("# ") and ":" in line and
                line[2:].split(":", 1)[0].strip() in ("scenario", "define")}
        db = manifest[head["scenario"]]["database"]
        assert db.startswith("wm-e3a-perf-"), db
        for dfile in head.get("define", "").split():
            if (db, dfile) in defined:
                continue
            st, raw, ms = query(token, db, (f.parent / dfile).read_text(), "schema", True)
            print(f"define {dfile} into {db}: HTTP {st} {raw[:400]!r}", flush=True)
            defined.add((db, dfile))
        # knowledge-time marks are recorded by the loader's deterministic clock; {{mark:NAME}} is replaced by the
        # manifest's value (text substitution of a constant, before sending; nothing is computed in Python)
        for name, iso in manifest[head["scenario"]]["marks"].items():
            text = text.replace("{{mark:%s}}" % name, iso)
        parts = [p.strip() for p in text.split("\n# ---") if p.strip()]
        per = []
        for i, part in enumerate(parts):
            st, raw, ms = query(token, db, part)
            body = json.loads(raw) if raw[:1] in (b"{", b"[") else {"text": raw.decode(errors="replace")}
            times = []
            if st == 200:
                for _ in range(a.reps):
                    _, _, ms = query(token, db, part)
                    times.append(ms)
                times.sort()
            ans = body.get("answers") if isinstance(body, dict) else None
            per.append({"part": i, "http": st, "answerType": body.get("answerType") if isinstance(body, dict) else None,
                        "rows": [simplify(x) for x in ans] if isinstance(ans, list) else None,
                        "error": None if st == 200 else body,
                        "median_ms": round(statistics.median(times), 2) if times else None,
                        "p95_ms": round(times[int(round(0.95 * (len(times) - 1)))], 2) if times else None,
                        "bytes": len(raw)})
            print(f"{f.name}[{i}] HTTP {st} rows={len(ans) if isinstance(ans, list) else '-'} "
                  f"median={per[-1]['median_ms']} ms", flush=True)
            if st != 200:
                print("   ", json.dumps(body)[:600], flush=True)
        results[f.name] = {"scenario": head["scenario"], "database": db, "queries": per,
                           "round_trips": len(parts),
                           "total_median_ms": round(sum(p["median_ms"] or 0 for p in per), 2)}
    a.out.write_text(json.dumps(results, indent=1, default=str) + "\n")


if __name__ == "__main__":
    sys.exit(main())
