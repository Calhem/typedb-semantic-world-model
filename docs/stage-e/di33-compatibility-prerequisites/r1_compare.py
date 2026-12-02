"""LABS-1.072: compare two E2 runs record by record and attribute every difference (offline; reads results.json and
raw.jsonl only).

    python3 -I r1_compare.py BEFORE_DIR AFTER_DIR [--json OUT]

For each question in either run: whether its scoring (correct, failures, probe result, returned value, evidence,
fabricated derivations, wrong fields, conformance) and its raw answers (every step's answer, cited evidence and
derivations, on both paths) are identical. Generated attestation ids are compared through each run's fixture-level
names (names.json); timings, traces and wall-clock values are not compared. Differences are listed per question.
"""
import json
import sys
from pathlib import Path

SCORE_KEYS = ("class", "correct", "failures", "probe", "passed", "returned", "evidence", "fabricated", "wrong_fields",
              "conformance", "agreement", "completed")
STEP_KEYS = ("answer", "cited", "derivations", "error", "params")


def load(d):
    d = Path(d)
    res = {r["id"]: r for r in json.loads((d / "results.json").read_text())["results"]}
    names = json.loads((d / "names.json").read_text())
    raw = {}
    for line in (d / "raw.jsonl").read_text().splitlines():
        x = json.loads(line)
        raw[x["id"]] = x
    return res, raw, names


def by_name(x, names):
    if isinstance(x, str):
        return names.get(x, x)
    if isinstance(x, list):
        return [by_name(v, names) for v in x]
    if isinstance(x, dict):
        return {by_name(k, names) if k.startswith("att:") else k: by_name(v, names) for k, v in x.items()}
    return x


def path_view(p, names):
    if not p or "run" not in p:
        return {"no-run": sorted((p or {}).keys())}
    r = p["run"]
    return {"steps": [{k: by_name(s.get(k), names) for k in STEP_KEYS} for s in r["steps"]],
            "error": by_name((r.get("error") or {}).get("message"), names),
            "plan_error": by_name((r.get("plan_error") or {}).get("message"), names)}


def main(a, b, out=None):
    ra, wa, na = load(a)
    rb, wb, nb = load(b)
    diffs, same = [], 0
    for qid in sorted(set(ra) | set(rb)):
        if qid not in ra or qid not in rb:
            diffs.append({"id": qid, "only_in": "after" if qid in rb else "before"})
            continue
        x, y = ra[qid], rb[qid]
        sc = x["scenario"] if "scenario" in x else None
        nx = (na.get(sc) or {}).get("names", {})
        ny = (nb.get(sc) or {}).get("names", {})
        d = {}
        for k in SCORE_KEYS:
            if by_name(x.get(k), nx) != by_name(y.get(k), ny):
                d[k] = {"before": x.get(k), "after": y.get(k)}
        for side in ("selective", "full"):
            if path_view(wa.get(qid, {}).get(side), nx) != path_view(wb.get(qid, {}).get(side), ny):
                d[f"raw_{side}"] = "differs"
        if d:
            diffs.append({"id": qid, **d})
        else:
            same += 1
    rep = {"before": str(a), "after": str(b), "questions": len(set(ra) | set(rb)), "identical": same,
           "different": len(diffs), "differences": diffs}
    if out:
        Path(out).write_text(json.dumps(rep, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in rep.items() if k != "differences"}))
    for x in diffs:
        print(" ", x["id"], sorted(k for k in x if k != "id"))


if __name__ == "__main__":
    args = sys.argv[1:]
    out = None
    if "--json" in args:
        out = args[args.index("--json") + 1]
        del args[args.index("--json"):args.index("--json") + 2]
    main(*args, out=out)
