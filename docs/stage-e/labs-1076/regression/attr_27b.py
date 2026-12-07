"""Attribute snapshot/sweep changes to DI-27 27-B: removing every `value_sides` key (and normalising build ids)
must make old and new equal; non-empty value_sides are listed. Usage: attr_27b.py OLD NEW OUT"""
import json, re, sys, collections
o, n = (json.load(open(p)) for p in sys.argv[1:3]); o, n = o.get("answers", o), n.get("answers", n)
def strip(v):
    if isinstance(v, dict): return {k: strip(x) for k, x in v.items() if k != "value_sides"}
    if isinstance(v, list): return [strip(x) for x in v]
    return v
def sides(v, acc):
    if isinstance(v, dict):
        if v.get("value_sides"): acc.append((v.get("status"), v["value_sides"], v.get("support")))
        for x in v.values(): sides(x, acc)
    elif isinstance(v, list):
        for x in v: sides(x, acc)
norm = lambda v: re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(strip(v), sort_keys=True, default=str))
c, lines = collections.Counter(), []
for k in sorted(set(o) | set(n)):
    a, b = o.get(k), n.get(k)
    if a == b: continue
    reader = json.loads(k)[1]
    if norm(a) != norm(b): c["UNEXPLAINED"] += 1; lines.append("UNEXPLAINED " + k); continue
    acc = []; sides(b, acc)
    lab = "27-B value_sides (non-empty)" if acc else "27-B value_sides [] (additive)"
    if strip(a) != strip(b): lab += " + build-id"
    c[(lab, reader)] += 1
    if acc:
        lines.append(f"{lab} | {k} | {json.dumps(acc, default=str)[:400]}")
open(sys.argv[3], "w").write(json.dumps({"answers": len(n), "changed": sum(c.values()), "counts": {" / ".join(k) if isinstance(k, tuple) else k: v for k, v in c.items()}}, indent=1) + "\n" + "\n".join(lines) + "\n")
