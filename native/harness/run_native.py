"""Native harness, step 2: answer every question with TypeQL alone, through TypeDB's HTTP API.

    python3 -I native/harness/run_native.py --build native/results/build.json --manifest native/questions/manifest.json \
        --out native/results/native.json [--base http://127.0.0.1:8007] [--reps 15] [--only ID ...] [--skip ID ...]

Standard library only; imports nothing from `worldmodel` (the query path is TypeQL text -> HTTP -> answer rows).
For each scenario database it defines the function library (native/functions/*.tql named by the question files) once,
in a schema transaction; then for each question it substitutes the knowledge-time marks recorded by the build
(constants), runs every part as a one-shot read transaction, keeps the answer rows of the first run and times
`--reps` further runs (median, p95). If the server stops answering (a panic or an out-of-memory kill), the question
is recorded as `server-down`, the run stops, and the message says what to do; the harness never restarts servers.
"""
import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from typedb_http import Client, ServerDown, rows  # noqa: E402

NATIVE = Path(__file__).resolve().parents[1]


def header(text, key):
    m = re.search(rf"^# {key}: (.*)$", text, re.M)
    return m.group(1).strip() if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True, type=Path)
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--base", default="http://127.0.0.1:8007")
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--tx-ms", type=int, default=180000)
    ap.add_argument("--slow-ms", type=float, default=10000, help="parts slower than this on the first run are timed "
                    "with --slow-reps repetitions")
    ap.add_argument("--slow-reps", type=int, default=3)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--fixture", nargs="*", help="only questions on these fixtures (one group per server lifetime: "
                                                  "native/README.md, F-2)")
    ap.add_argument("--group", nargs="*", help="only questions of these manifest groups")
    ap.add_argument("--redefine", action="store_true", help="replace a library already defined in the database")
    a = ap.parse_args()
    build = json.loads(a.build.read_text())
    questions = json.loads(a.manifest.read_text())["questions"]
    out = json.loads(a.out.read_text()) if a.out.exists() else {}
    out.setdefault("_runs", []).append({"base": a.base, "reps": a.reps, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                                 time.gmtime())})
    c = Client(a.base, tx_timeout_ms=a.tx_ms)
    defined = set()
    for q in questions:
        if (a.only and q["id"] not in a.only) or q["id"] in a.skip or (a.fixture and q["fixture"] not in a.fixture) \
                or (a.group and q["group"] not in a.group):
            continue
        text = (NATIVE / q["file"]).read_text()
        sc = build["scenarios"][q["fixture"]]
        db = sc["database"]
        assert db.startswith("b0-pin-"), db
        try:
            libs = header(text, "define").split()
            if (db, tuple(libs)) not in defined:
                st, schema = c.get(f"/v1/databases/{db}/schema")
                have = set(re.findall(r"fun (wm_\w+)\(", schema if isinstance(schema, str) else json.dumps(schema)))
                if have and a.redefine:
                    st, body, _ = c.query(db, "undefine " + " ".join(f"fun {n};" for n in sorted(have)), "schema", True)
                    have = set()
                for f in libs:
                    lib = (NATIVE / "functions" / f).read_text()
                    if set(re.findall(r"^fun (wm_\w+)\(", lib, re.M)) <= have:
                        # Already defined in this database: not redefined, because a schema commit drops the
                        # compiled plans without returning their memory (native/INCIDENTS.md F-2).
                        continue
                    stale = sorted(have & set(re.findall(r"^fun (wm_\w+)\(", lib, re.M)))
                    if stale:             # an older version of this file: replace it
                        c.query(db, "undefine " + " ".join(f"fun {n};" for n in stale), "schema", True)
                    st, body, ms = c.query(db, lib, "schema", True)
                    if st != 200:
                        raise SystemExit(f"defining {f} into {db} failed: {json.dumps(body)[:500]}")
                    print(f"{db}: defined {f} ({ms:.0f} ms)", flush=True)
                defined.add((db, tuple(libs)))
            for name, iso in sc["marks"].items():
                text = text.replace("{{mark:%s}}" % name, iso.replace("+00:00", "Z"))
            parts = [p.strip() for p in text.split("\n# ---\n") if p.strip()]
            per = []
            for i, part in enumerate(parts):
                st, body, ms = c.query(db, part)
                times = []
                if st == 200:
                    for _ in range(a.reps if ms < a.slow_ms else min(a.reps, a.slow_reps)):
                        _, _, ms2 = c.query(db, part)
                        times.append(ms2)
                    times.sort()
                per.append({"part": i, "http": st, "rows": rows(body) if st == 200 else None,
                            "error": None if st == 200 else body, "first_ms": round(ms, 2),
                            "reps": len(times), "median_ms": round(statistics.median(times), 2) if times else None,
                            "p95_ms": round(times[int(round(0.95 * (len(times) - 1)))], 2) if times else None})
            rec = {"database": db, "round_trips": len(parts), "parts": per,
                   "median_ms": round(sum(p["median_ms"] or 0 for p in per), 2) if a.reps else None,
                   "p95_ms": round(sum(p["p95_ms"] or 0 for p in per), 2) if a.reps else None,
                   "server": a.base}
        except ServerDown as e:
            out[q["id"]] = {"database": db, "server-down": str(e), "server": a.base}
            a.out.write_text(json.dumps(out, indent=1, default=str) + "\n")
            print(f"{q['id']}: SERVER DOWN ({e}). Stopped. Record it in native/INCIDENTS.md; do not rerun this "
                  f"question on this server.", flush=True)
            return 3
        out[q["id"]] = rec
        print(f"{q['id']:7} rt={rec['round_trips']} http={[p['http'] for p in per]} median={rec['median_ms']} ms",
              flush=True)
        for p in per:
            if p["http"] != 200:
                print("   ", json.dumps(p["error"])[:400], flush=True)
        a.out.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
