"""LABS-1.076 boundary attribution (with the DI-30 30-a rule: unit and range restored from `stated`): OLD and NEW sweep-layout answers (snap2sweep). Every changed answer is normalised
(build ids att:<16 hex>) and stripped of the programme's additive fields where they are new (absent at the same place in OLD); one that is then equal is attributed to
those fields. A residual change is listed with its reader and the differing paths, for individual attribution.
Usage: attr_1076.py OLD NEW OUT"""
import json, re, sys, collections
ADD = {"value_sides": "DI-27 27-B", "polarity": "DI-26", "disputed_by": "DI-26", "denials": "DI-26",
       "window": "DI-34", "stated": "DI-30 30-a", "time": "DI-30 30-b"}
o, n = (json.load(open(p)) for p in sys.argv[1:3]); o, n = o.get("answers", o), n.get("answers", n)
bid = lambda s: re.sub(r'att:[0-9a-f]{16}', 'att:*', s)
def strip(a, b, seen):
    """b without the programme's additive keys that are new relative to a (absent at the same place in a)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = {}
        st = b.get("stated")
        if "stated" not in a and isinstance(st, dict) and a.get("unit") == st.get("unit") \
                and list(a.get("range") or []) == list(st.get("range") or []) and "unit" in b:
            # DI-30 30-a: a converted range is explained only if `stated` records exactly the old unit and range
            seen.add("si-conversion"); b = {**b, "unit": a.get("unit"), "range": a.get("range")}
        for k, x in b.items():
            if k in ADD and k not in a:
                seen.add(k); continue
            out[k] = strip(a.get(k), x, seen) if k in a else x
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [strip(x, y, seen) for x, y in zip(a, b)]
    return b
def paths(a, b, p=""):
    if type(a) is not type(b): return [p or "."]
    if isinstance(a, dict):
        return [q for k in sorted(set(a) | set(b)) for q in paths(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{p}.{k}")]
    if isinstance(a, list):
        if len(a) != len(b): return [p + "[len]"]
        return [q for i, (x, y) in enumerate(zip(a, b)) for q in paths(x, y, f"{p}[]")]
    return [] if a == b else [p or "."]
c, residual = collections.Counter(), []
for k in sorted(set(o) | set(n)):
    a, b = o.get(k, "<absent>"), n.get(k, "<absent>")
    if a == b: continue
    reader = json.loads(k)[1]
    if bid(json.dumps(a, sort_keys=True, default=str)) == bid(json.dumps(b, sort_keys=True, default=str)):
        c[("build-id", reader)] += 1; continue
    seen = set()
    sa = json.loads(bid(json.dumps(a, default=str))); sb = strip(sa, json.loads(bid(json.dumps(b, default=str))), seen)
    if sa == sb:
        c[("additive " + "+".join(sorted(seen)), reader)] += 1; continue
    ps = sorted(set(paths(sa, sb)))
    c[("RESIDUAL", reader)] += 1; residual.append({"key": k, "paths": ps[:12]})
out = {"answers": len(n), "changed": sum(c.values()), "counts": {" / ".join(k): v for k, v in sorted(c.items())},
       "residual": len(residual)}
open(sys.argv[3], "w").write(json.dumps(out, indent=1) + "\n" + "\n".join(json.dumps(r) for r in residual) + "\n")
print(json.dumps(out))
