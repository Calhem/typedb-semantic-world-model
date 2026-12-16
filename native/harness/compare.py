"""Native harness, step 3: compare the TypeQL-only answers with the frozen production reader and the E2 gold, and
write the capability matrix.

    python3 -I native/harness/compare.py --build native/results/build.json --native native/results/native.json \
        --manifest native/questions/manifest.json --out native/results/results.json --md native/results/matrix.md

Standard library only. Ids are compared by fixture-level name (the build's `names`). Each shape compares the fields
the question's TypeQL computes; fields a shape does not compute are listed under `not computed`. Where the manifest
names a gold step (`gold`: "<question> <step>"), the production reader's answer is also checked against that step's
plain expected fields (status, holds, values, support, alternatives, `[*].cause`).

Native answers are read from rows; the only client work is reading rows into the answer's fields (set union of rows,
picking the one answer row). Every such reduction is named in `reductions` per shape.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REDUCTIONS = {
    "holds": "the answer row is the one row of part 0 or part 1; support/alternatives are the rows' ids",
    "evidence": "as holds; for/against are part 2's rows split by the attestation's stored polarity",
    "value_at": "values and support are the rows' ids; status is DISPUTED when part 1 has a row, else part 0's label",
    "before": "the one row", "records": "rows' ids", "members": "rows' ids", "parts": "rows' ids",
    "applicability": "part 0 rows; part 1's ids without a part 0 row are None",
    "causes": "part 0 rows as entries, joined with parts 1-2 on (cause, effect); part 3 rows per cause", "transform": "rows (expected: one distinct)",
    "compare": "rows as pairs; status DISPUTED when a pair is incompatible (as the pilot)"}
NOT_COMPUTED = {
    "holds": "evidence detail (recorded_at, interval), conflicts, constraint_support",
    "evidence": "evidence detail",
    "value_at": "value_sides, evidence detail",
    "causes": "lifted_via / links_considered provenance (DI-29), claimed_by, attestations, claim status",
    "transform": "chain, frames, search metadata (complete, truncated, edges examined), disputed edges",
    "compare": "valid-time overlap reason (D-CM-3), denials in force (DI-26), records detail"}


def nm(names, x):
    return names.get(x, x) if isinstance(x, str) else x


def gold_step(ref):
    qid, step = ref.split()
    for f in sorted((ROOT / "benchmark/e2/questions").glob("*.jsonl")):
        for line in f.read_text().splitlines():
            q = json.loads(line)
            if q["id"] == qid:
                return next(s for s in q["plan"] if s["step"] == step)
    raise KeyError(ref)


def python_view(shape, ans, names):
    n = lambda x: nm(names, x)                                                  # noqa: E731
    if shape == "holds":
        return {"status": ans["status"], "holds": ans["holds"], "support": sorted(map(n, ans["support"])),
                "alternatives": sorted(map(n, ans["alternatives"]))}
    if shape == "evidence":
        return {"status": ans["status"], "for": sorted(map(n, ans["for"])), "against": sorted(map(n, ans["against"]))}
    if shape == "value_at":
        return {"status": ans["status"], "values": sorted(ans["values"]), "support": sorted(map(n, ans["support"])),
                "alternatives": sorted(map(n, ans["alternatives"]))}
    if shape == "before":
        return {"before": ans["before"]}
    if shape in ("records", "members", "parts"):
        return {"ids": sorted(map(n, ans))}
    if shape == "applicability":
        return {"applicability": {n(k): v for k, v in sorted(ans.items())}}
    if shape == "causes":
        return {"entries": sorted([e["cause"], e["effect"], e["lifted"], e["level"], e["judgement"], e["applies"]]
                                  for e in ans),
                "cause_occurrences": sorted([e["cause"], o] for e in ans for o in e.get("cause_occurrences") or [])}
    if shape == "transform":
        return {"transform": [[round(v, 9) for v in ans["transform"]["q"] + ans["transform"]["t"]]]}
    if shape == "compare":
        return {"pairs": sorted(list(sorted((n(p["a"]), n(p["b"])))) + [p["relation"]] for p in ans["pairs"]),
                "measurements": sorted([n(m["attestation"]), round(m["range"][0], 9), round(m["range"][1], 9)]
                                       for m in ans["measurements"]),
                "status": "DISPUTED" if ans["status"] == "DISPUTED" else "not disputed"}
    raise ValueError(shape)


def native_view(shape, parts, names):
    n = lambda x: nm(names, x)                                                  # noqa: E731
    R = [p["rows"] or [] for p in parts]
    tri = {"true": True, "false": False, "null": None}
    if shape in ("holds", "evidence"):
        ans = R[0] + R[1]
        st = sorted({(r["s"], r["h"]) for r in ans})
        status, holds = (st[0][0], tri[st[0][1]]) if len(st) == 1 else (f"ambiguous {st}", None)
        if shape == "evidence":
            return {"status": status, "for": sorted({n(r["aid"]) for r in R[2] if r["pol"]}),
                    "against": sorted({n(r["aid"]) for r in R[2] if not r["pol"]})}
        return {"status": status, "holds": holds, "support": sorted({n(r["aid"]) for r in R[2]}),
                "alternatives": sorted({n(r["aid"]) for r in R[3]})}
    if shape == "value_at":
        labels = sorted({r["lab"] for r in R[0]})
        status = "DISPUTED" if R[1] else (labels[0] if len(labels) == 1 else f"ambiguous {labels}")
        return {"status": status, "values": sorted({r["vid"] for r in R[0]}),
                "support": sorted({n(r["aid"]) for r in R[0]}), "alternatives": sorted({n(r["aid"]) for r in R[2]})}
    if shape == "before":
        return {"before": tri[R[0][0]["s"]] if R[0] else "no row"}
    if shape in ("records", "members", "parts"):
        key = {"records": "aid", "members": "mid", "parts": "yid"}[shape]
        return {"ids": sorted({n(r[key]) for r in R[0]})}
    if shape == "applicability":
        got = {n(r["aid"]): r["s"] for r in R[0]}
        for r in R[1]:
            got.setdefault(n(r["aid"]), None)
        return {"applicability": dict(sorted(got.items()))}
    if shape == "causes":
        lab = {(r["xid"], r["eid"]): r["lab"] for r in R[1]}
        app = {(r["xid"], r["eid"]): tri[r["app"]] for r in R[2]}
        return {"entries": sorted(map(list, {(r["xid"], r["eid"], r["l"], r["level"], lab.get((r["xid"], r["eid"])),
                                              app.get((r["xid"], r["eid"]))) for r in R[0]})),
                "cause_occurrences": sorted(map(list, {(r["xid"], r["coid"]) for r in R[3]}))}
    if shape == "transform":
        return {"transform": sorted(map(list, {tuple(round(r[k], 9) for k in ("qw", "qx", "qy", "qz", "tx", "ty", "tz"))
                                               for r in R[0]}))}
    if shape == "compare":
        pairs = sorted(map(list, {(n(r["xid"]), n(r["yid"]), r["rel"]) for r in R[0]}))
        pairs = sorted([sorted(p[:2])[0], sorted(p[:2])[1], p[2]] for p in pairs)
        return {"pairs": pairs,
                "measurements": sorted([n(r["xid"]), round(r["lo"], 9), round(r["up"], 9)] for r in R[1]),
                "status": "DISPUTED" if any(p[2] == "incompatible" for p in pairs) else "not disputed"}
    raise ValueError(shape)


def gold_check(ref, pview, shape):
    exp = gold_step(ref).get("expected") or {}
    out = {}
    for k in ("status", "holds", "values", "support", "alternatives"):
        if k in exp and k in pview:
            e, p = exp[k], pview[k]
            out[k] = (sorted(e) == sorted(p)) if isinstance(e, list) else (e == p)
    if "[*].cause" in exp and shape == "causes":
        out["[*].cause"] = sorted(exp["[*].cause"]) == sorted({e[0] for e in pview["entries"]})
    return out


def fmt_ms(x):
    return "-" if x is None else (f"{x:,.0f}" if x >= 100 else f"{x:.1f}")


def main():
    ap = argparse.ArgumentParser()
    for k in ("build", "native", "manifest", "out", "md"):
        ap.add_argument(f"--{k}", required=True, type=Path)
    ap.add_argument("--log", type=Path, help="run_all.sh's run-log.jsonl (server restarts between groups)")
    a = ap.parse_args()
    build = json.loads(a.build.read_text())
    native = json.loads(a.native.read_text())
    man = json.loads(a.manifest.read_text())["questions"]
    res = []
    for q in man:
        if q["fixture"] not in build["scenarios"]:
            continue
        names = build["scenarios"][q["fixture"]]["names"]
        py = build["questions"].get(q["id"], {})
        nat = native.get(q["id"])
        rec = {"id": q["id"], "group": q.get("group"), "area": q["area"], "fixture": q["fixture"], "contract": q["contract"],
               "file": q["file"], "functions": q["functions"], "classification": q.get("classification"),
               "missing": q.get("missing"), "round_trips": q["round_trips"],
               "python": {k: py.get(k) for k in ("median_ms", "p95_ms", "queries", "transactions")},
               "not_computed": NOT_COMPUTED.get(q["shape"]), "reduction": REDUCTIONS[q["shape"]]}
        if "answer" in py:
            pv = python_view(q["shape"], py["answer"], names)
            rec["python_answer"] = pv
            if q.get("gold"):
                rec["gold"] = {"ref": q["gold"], "checks": gold_check(q["gold"], pv, q["shape"])}
        else:
            rec["python_error"] = py.get("error")
        if nat is None:
            rec["result"] = "not run"
        elif "server-down" in nat:
            rec["result"] = "server-down"
            rec["native"] = {"server": nat["server"], "error": nat["server-down"]}
        elif any(p["http"] != 200 for p in nat["parts"]):
            rec["result"] = "error"
            rec["native"] = {"errors": [p["error"] for p in nat["parts"] if p["http"] != 200]}
        else:
            nv = native_view(q["shape"], nat["parts"], names)
            checks = {k: {"native": nv[k], "python": pv[k], "match": nv[k] == pv[k]} for k in pv} if "answer" in py \
                else {}
            rec["checks"] = checks
            rec["result"] = "match" if checks and all(c["match"] for c in checks.values()) else "MISMATCH"
            rec["native"] = {"median_ms": nat.get("median_ms"), "p95_ms": nat.get("p95_ms"),
                             "first_ms": round(sum(p["first_ms"] for p in nat["parts"]), 2),
                             "server": nat.get("server")}
        res.append(rec)
    log = [json.loads(x) for x in a.log.read_text().splitlines()] if a.log and a.log.exists() else []
    a.out.write_text(json.dumps({"results": res, "run_log": log}, indent=1, default=str) + "\n")
    counts = {}
    for r in res:
        cls = r["classification"] or "unclassified"
        if r["result"] in ("server-down", "error", "not run", "MISMATCH") and cls.startswith("native-complete"):
            cls = "native-complete (claimed; " + r["result"] + ")"
        counts[cls] = counts.get(cls, 0) + 1
    lines = ["# Native capability matrix (generated by native/harness/compare.py)", "",
             "Native latency: sum over the question's queries of the median HTTP round trip (one-shot read transaction"
             " each), p95 likewise. Python: the frozen production reader in process through the driver, median, with "
             "driver queries and transactions per call. Gold: the E2 gold step's plain fields checked against the "
             "production reader's answer.", "",
             "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
             "| Q | Area | Fixture | Class | Match | Gold | Native ms median / p95 / round trips | Python ms / queries (tx) "
             "| Missing part or note |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        n = r.get("native") or {}
        g = r.get("gold")
        gs = "-" if not g else (f"{g['ref']}: " + ("ok" if all(g["checks"].values()) else
                                                    "DIFF " + ",".join(k for k, v in g["checks"].items() if not v)))
        p = r["python"]
        lines.append(f"| {r['id']} | {r['area']} | {r['fixture']} | {r['classification']} | {r['result']} | {gs} | "
                     f"{fmt_ms(n.get('median_ms'))} / {fmt_ms(n.get('p95_ms'))} / {r['round_trips']} | "
                     f"{fmt_ms(p.get('median_ms'))} / {p.get('queries')} ({p.get('transactions')}) | "
                     f"{r.get('missing') or ''} |")
    restarts = [e for e in log if e["event"].startswith("server restarted")]
    lines += ["", f"Server restarts during the run: {len(restarts)} (one fresh server process per group; F-2)."]
    lines += [f"- {e['time']} {e['event']}" for e in log if not e["event"].startswith(("group ", "server restarted"))
              or "stopped" in e["event"]]
    a.md.write_text("\n".join(lines) + "\n")
    for r in res:
        bad = {k: v for k, v in (r.get("checks") or {}).items() if not v["match"]}
        print(f"{r['id']:7} {r['result']:11} {json.dumps(bad, default=str)[:300] if bad else ''}")


if __name__ == "__main__":
    main()
