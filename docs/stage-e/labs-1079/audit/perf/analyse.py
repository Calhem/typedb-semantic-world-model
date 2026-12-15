"""Summarise the instrumented E2 runs (perf/data/set*-<rev>.jsonl) into perf/summary.json and perf/summary.txt.

    python3 -I analyse.py <OUT>/perf/data

Per revision: per question the median over timing rounds (both sets) of the plan's reader time; p50/p95/max over
questions (nearest-rank on sorted medians, and linear interpolation as in the DI-29 A/B); per family; DB vs Python
time; query/transaction/row counts (deterministic, from the timing rounds); and from the counting pass the payload
proxy, duplicate identical queries, and queries by call site.
"""
import collections
import json
import statistics
import sys
from pathlib import Path

REVS = ["7ade247", "f42c87d", "7249684"]


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def fam(qid):
    return qid.split("-")[0]          # X-1xx (XI scenarios) count in X, as in the E2 records


def main():
    d = Path(sys.argv[1])
    per = {}
    for rev in REVS:
        timing = collections.defaultdict(list)
        counts = {}
        detail = {}
        errors = set()
        for f in sorted(d.glob(f"set*-{rev}.jsonl")):
            for line in f.open():
                r = json.loads(line)
                if r["error"]:
                    errors.add(r["id"])
                if r["phase"] == "time":
                    db = sum(s["db_ms"] for s in r["steps"])
                    timing[r["id"]].append((r["plan_ms"], db))
                    counts[r["id"]] = {
                        "queries": sum(s["queries"] for s in r["steps"]), "tx": sum(s["tx"] for s in r["steps"]),
                        "rows": sum(s["rows"] for s in r["steps"]),
                        "steps": [(s["reader"], s["queries"], s["tx"], s["rows"]) for s in r["steps"]]}
                elif r["phase"] == "count":
                    calls = [c for s in r["steps"] for c in (s["calls"] or [])]
                    keys = collections.Counter(c["key"] for c in calls)
                    sites = collections.Counter(c["site"].split(" < ")[0] for c in calls)
                    detail[r["id"]] = {"size": sum(s["size"] or 0 for s in r["steps"]),
                                       "duplicates": sum(v - 1 for v in keys.values()),
                                       "distinct": len(keys), "calls": len(calls),
                                       "sites": dict(sites.most_common(12)),
                                       "dup_sites": dict(collections.Counter(
                                           c["site"].split(" < ")[0] for c in calls
                                           if keys[c["key"]] > 1).most_common(8)),
                                       "chains": dict(collections.Counter(
                                           " < ".join(c["site"].split(" < ")[:4]) for c in calls).most_common(6))}
        q = {}
        for qid, xs in timing.items():
            q[qid] = {"ms": statistics.median(x[0] for x in xs), "db_ms": statistics.median(x[1] for x in xs),
                      "n": len(xs), **counts[qid], **detail.get(qid, {})}
        meds = [v["ms"] for v in q.values()]
        fams = collections.defaultdict(list)
        for qid, v in q.items():
            fams[fam(qid)].append(v["ms"])
        per[rev] = {"questions": q, "errors": sorted(errors),
                    "n": len(q), "p50": pct(meds, 0.5), "p95": pct(meds, 0.95), "max": max(meds) if meds else None,
                    "families": {f: {"n": len(v), "p50": pct(v, 0.5), "p95": pct(v, 0.95)} for f, v in sorted(fams.items())},
                    "total_queries": sum(v["queries"] for v in q.values()),
                    "total_tx": sum(v["tx"] for v in q.values()),
                    "total_rows": sum(v["rows"] for v in q.values()),
                    "total_ms": sum(v["ms"] for v in q.values()),
                    "total_db_ms": sum(v["db_ms"] for v in q.values()),
                    "total_size": sum(v.get("size", 0) for v in q.values()),
                    "total_dups": sum(v.get("duplicates", 0) for v in q.values()),
                    "total_calls": sum(v.get("calls", 0) for v in q.values())}
    (d.parent / "summary.json").write_text(json.dumps(per, indent=1, default=str) + "\n")
    lines = []
    for rev in REVS:
        if rev not in per or not per[rev]["n"]:
            continue
        p = per[rev]
        lines.append(f"{rev}: n={p['n']} p50={p['p50']:.1f} p95={p['p95']:.1f} max={p['max']:.0f} ms; "
                     f"queries={p['total_queries']} tx={p['total_tx']} rows={p['total_rows']} "
                     f"payload~{p['total_size']} chars, duplicate queries {p['total_dups']}/{p['total_calls']}; "
                     f"reader time {p['total_ms']:.0f} ms of which DB {p['total_db_ms']:.0f} ms "
                     f"({100 * p['total_db_ms'] / p['total_ms']:.0f} %); errors {p['errors']}")
        for f, v in p["families"].items():
            lines.append(f"   {f:3} n={v['n']:3} p50={v['p50']:.0f} p95={v['p95']:.0f}")
    (d.parent / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
