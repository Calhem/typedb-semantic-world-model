"""LABS-1.075 per-part sweep attribution. Compares two causal sweeps (DI-28 probes/di28_causal_sweep.py output) answer by
answer and field by field. Attestation ids written without a fixture id are random per build (model.py: uuid), so they
are normalised to `att:*` first; an answer that differs only by such ids is `build-id`. Every other change must match a
rule of the part, or it is UNEXPLAINED (the gate fails)."""
import json, re, sys, gzip

def opn(p):
    return gzip.open(p, "rt") if p.endswith(".gz") else open(p)

def walk(x, y, p=""):
    if type(x) != type(y):
        yield p, x, y; return
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y), key=str):
            if k not in x or k not in y:
                yield f"{p}.{k}", x.get(k, "<absent>"), y.get(k, "<absent>")
            else:
                yield from walk(x[k], y[k], f"{p}.{k}")
    elif isinstance(x, list):
        if len(x) != len(y):
            yield p + "[len]", len(x), len(y); return
        for i, (u, v) in enumerate(zip(x, y)):
            yield from walk(u, v, f"{p}[{i}]")
    elif x != y:
        yield p, x, y

norm = lambda v: json.loads(re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(v, sort_keys=True, default=str)))

# rules: (part, name, predicate(key, diffs)) -> True when every field difference of the answer is explained
RULES = {
    "35a": [("SD-CAU-7 timeless causal claim judgement",
             lambda k, d: k[1] == "causes_of" and all(re.fullmatch(r"\[\d+\]\.(judgement|status)", p) for p, _, _ in d))],
    "35b": [("SD-CAU-1 effects_of transitions field added (additive)",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.transitions", p) for p, _, _ in d)),
            ("SD-CAU-1/6 accepted_change from world-state transitions",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.(transitions|state\.accepted_change)", p)
                                                       for p, _, _ in d) and _supported(k, d))],
}

def _supported(k, d):
    """every changed accepted_change agrees with the new transitions of the same entry: True iff one is a timing-consistent
    world-state transition and complete by t (the sweep key's t)"""
    trs = {p.split("]")[0]: y for p, x, y in d if p.endswith(".transitions")}
    for p, x, y in d:
        if p.endswith("accepted_change"):
            tr = trs.get(p.split("]")[0])
            if tr is None or not isinstance(tr, list):
                return False
            t = k[2][1].replace(" ", "T")
            ok = any(r["category"] == "world-state" and r["timing"] == "consistent"
                     and str(r["window"][1]).replace(" ", "T") <= t for r in tr)
            if bool(y) != ok and y is not None:
                return False
    return True

def main(old, new, part, out):
    a, b = json.load(opn(old))["answers"], json.load(opn(new))["answers"]
    assert set(a) == set(b), "answer sets differ"
    rows, counts = [], {}
    for key in sorted(a):
        if json.dumps(a[key], sort_keys=True, default=str) == json.dumps(b[key], sort_keys=True, default=str):
            continue
        k = json.loads(key)
        if norm(a[key]) == norm(b[key]):
            cls = "build-id (random attestation ids, not a semantic change)"; diffs = []
        else:
            diffs = list(walk(norm(a[key]), norm(b[key])))
            cls = next((n for n, f in RULES.get(part, []) if f(k, diffs)), "UNEXPLAINED")
        counts[cls] = counts.get(cls, 0) + 1
        rows.append({"answer": k, "attribution": cls, "fields": [[p, x, y] for p, x, y in diffs]})
    res = {"old": old.split("/")[-1], "new": new.split("/")[-1], "part": part, "answers": len(a),
           "changed": len(rows), "counts": counts, "rows": rows}
    json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("answers", "changed", "counts")}))
    return 1 if "UNEXPLAINED" in counts else 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
