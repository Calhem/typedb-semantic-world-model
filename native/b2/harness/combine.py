"""Combine per-batch differential results (b22-*.json) into one compressed record with a single summary.

    python3 -I native/b2/harness/combine.py OUT.json.gz canonical=b22-a-1.json,b22-a-2.json shared=b22-b-1.json

Each NAME=FILES group becomes one section: every call, every difference, and a summary (calls, differences, refusals,
outcomes, worlds, and p50/p95/max of time, requests and bytes on each side over the answered calls). The per-batch
files are deleted afterwards only if --delete is given."""
import gzip
import json
import os
import sys

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def section(files):
    calls, diffs = [], []
    for f in files:
        d = json.load(open(os.path.join(RESULTS, f)))
        calls += d["calls"]
        diffs += d["different"]
    ok = [c for c in calls if c["outcome"] != "refused"]
    summary = {"files": files, "calls": len(calls), "different": len(diffs),
               "refused": sum(c["outcome"] == "refused" for c in calls),
               "fixtures": len({c["fixture"] for c in calls}),
               "outcomes": {o: sum(c["outcome"] == o for c in calls) for o in sorted({c["outcome"] for c in calls})}}
    for side in ("production", "native"):
        summary[side] = {k: {"p50": pct([c[side][k] for c in ok], .5), "p95": pct([c[side][k] for c in ok], .95),
                             "max": pct([c[side][k] for c in ok], 1)} for k in ("ms", "requests", "sent", "received")}
    return {"summary": summary, "different": diffs, "calls": calls}


def main(argv):
    out, groups = argv[0], [a for a in argv[1:] if "=" in a]
    data = {name: section(files.split(",")) for name, files in (g.split("=", 1) for g in groups)}
    with gzip.open(os.path.join(RESULTS, out), "wt") as f:
        json.dump(data, f, default=str)
    for name, d in data.items():
        print(name, json.dumps(d["summary"], indent=1))
    if "--delete" in argv:
        for d in data.values():
            for f in d["summary"]["files"]:
                os.remove(os.path.join(RESULTS, f))


if __name__ == "__main__":
    main(sys.argv[1:])
