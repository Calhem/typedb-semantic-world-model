"""Compare the TypeQL-only answers (http-results.json) with the Python readers' answers (expected.json), field by field.

    python3 -I compare.py   (in py-independent/; writes comparison.json and prints a table)

Attestation ids are compared by fixture-level name (manifest names). The fields compared per reader are the ones the
TypeQL files compute. Fields a query does not compute are listed as `not computed` (they decide the classification
together with the matrix's notes, not this script).
"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
E = {e["id"]: e for e in json.loads((H / "expected.json").read_text())}
R = json.loads((H / "http-results.json").read_text())
M = json.loads((H / "manifest.json").read_text())
FILES = {f.split("-")[0] + "-" + f.split("-")[1]: f for f in R}


def nm(scen, x):
    return M[scen]["names"].get(x, x)


def status_from_bases(bases):
    if "stipulation" in bases:
        return "STIPULATED"
    if bases & {"testimony", "observation"}:
        return "ASSERTED"
    return "INFERRED"


def main():
    out = {}
    for qid, e in E.items():
        f = FILES.get(qid)
        if f is None:
            out[qid] = {"file": None, "result": "no query"}
            continue
        r = R[f]
        sc = e["scenario"]
        qs = r["queries"]
        errs = [q["error"] for q in qs if q["http"] != 200]
        rec = {"file": f, "round_trips": r["round_trips"], "native_ms": r["total_median_ms"],
               "python_ms": e["python"]["median_ms"], "python_queries": e["python"]["queries"],
               "python_transactions": e["python"]["transactions"],
               "native_p95_ms": round(sum(q["p95_ms"] or 0 for q in qs), 2), "python_p95_ms": e["python"]["p95_ms"]}
        if errs:
            rec["result"] = "error"
            rec["errors"] = errs
            out[qid] = rec
            continue
        a, checks = e["answer"], {}
        rows = qs[0]["rows"]
        if e["reader"] == "visible":
            got = sorted(nm(sc, x["aid"]) for x in rows)
            checks["records"] = (got, sorted(nm(sc, x) for x in a))
        elif e["reader"] in ("holds", "value_at"):
            # parts: [0] judgement rows, [1] deciding attestations (holds: with basis; value_at: with place),
            # [2] alternatives
            js = {x["j"] for x in rows}
            support = sorted({nm(sc, x["aid"]) for x in qs[1]["rows"]})
            alts = sorted({nm(sc, x["aid"]) for x in qs[2]["rows"]}) if len(qs) > 2 else None
            if e["reader"] == "holds":
                holds = None if (not rows or "disputed" in js) else rows[0]["v"]
                status = ("DISPUTED" if "disputed" in js else
                          status_from_bases({x["bs"] for x in qs[1]["rows"]}) if rows else "NOT_YET_KNOWN or UNKNOWN")
                checks["holds"] = (holds, a["holds"])
                checks["status"] = (status, a["status"] if rows else "NOT_YET_KNOWN or UNKNOWN")
                if not rows and a["status"] not in ("NOT_YET_KNOWN", "UNKNOWN"):
                    checks["status"] = (status, a["status"])
            else:
                values = sorted({x["plid"] for x in rows})
                checks["values"] = (values, sorted(a["values"]))
                checks["slot judgement"] = ("DISPUTED" if "disputed" in js else "not disputed",
                                            "DISPUTED" if a["status"] == "DISPUTED" else "not disputed")
            checks["support"] = (support, sorted(nm(sc, x) for x in a["support"]))
            if alts is not None:
                checks["alternatives"] = (alts, sorted(nm(sc, x) for x in a["alternatives"]))
        elif e["reader"] == "before":
            got = {"true": True, "false": False, "null": None}[rows[0]["ans"]] if rows else "no row"
            checks["before"] = (got, a["before"])
        elif e["reader"] == "causes_of":
            got = sorted({(x["xid"], x["lifted"], x["level"], x["app"]) for x in rows})
            exp = sorted({(c["cause"], c["lifted"], c["level"], c["applies"]) for c in a})
            checks["entries (cause, lifted, level, applies)"] = (got, exp)
            got_occ = sorted({(x["xid"], x["coid"]) for x in rows})
            exp_occ = sorted({(c["cause"], o) for c in a for o in c.get("cause_occurrences", []) or []})
            checks["cause occurrences"] = (got_occ, exp_occ)
        elif e["reader"] == "transform_between":
            ts = sorted({tuple(round(x[k], 9) for k in ("qw", "qx", "qy", "qz", "tx", "ty", "tz")) for x in rows})
            exp = tuple(round(v, 9) for v in a["transform"]["q"] + a["transform"]["t"])
            checks["transform"] = (ts, [exp])
        elif e["reader"] == "compare_measurements":
            pairs = sorted({(nm(sc, x["xid"]), nm(sc, x["yid"]), x["rel"]) for x in rows})
            exp = sorted({tuple(sorted((nm(sc, p["a"]), nm(sc, p["b"])))) + (p["relation"],) for p in a["pairs"]})
            checks["pairs"] = (pairs, exp)
            ms = sorted((nm(sc, x["xid"]), round(x["lo"], 9), round(x["up"], 9)) for x in qs[1]["rows"])
            ems = sorted((nm(sc, m["attestation"]), round(m["range"][0], 9), round(m["range"][1], 9))
                         for m in a["measurements"])
            checks["measurements"] = (ms, ems)
            checks["status"] = ("DISPUTED" if any(p[2] == "incompatible" for p in pairs) else "not disputed",
                                "DISPUTED" if a["status"] == "DISPUTED" else "not disputed")
        rec["checks"] = {k: {"native": v[0], "python": v[1], "match": v[0] == v[1]} for k, v in checks.items()}
        rec["result"] = "match" if all(c["match"] for c in rec["checks"].values()) else "MISMATCH"
        out[qid] = rec
    (H / "comparison.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    for qid, rec in out.items():
        print(f"{qid:7} {rec['result']:9} rt={rec.get('round_trips')} native={rec.get('native_ms')} ms "
              f"python={rec.get('python_ms')} ms ({rec.get('python_queries')} q, {rec.get('python_transactions')} tx)")
        for k, c in (rec.get("checks") or {}).items():
            if not c["match"]:
                print(f"         {k}: native {c['native']} | python {c['python']}")
        for err in rec.get("errors", []):
            print("         error:", json.dumps(err)[:300])


if __name__ == "__main__":
    main()
