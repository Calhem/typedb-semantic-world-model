"""Field-level differences between two sweep files, grouped by (reader, normalised path).
Usage: fielddiff.py OLD NEW [examples]"""
import gzip, json, re, sys, collections
def opn(p): return gzip.open(p, "rt") if p.endswith(".gz") else open(p)
o, n = (json.load(opn(p)) for p in sys.argv[1:3]); o, n = o.get("answers", o), n.get("answers", n)
def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b): walk(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, f"{path}[{i}]", out)
    elif a != b: out.append((path, a, b))
groups, ex = collections.Counter(), {}
for k in set(o) | set(n):
    if o.get(k) == n.get(k): continue
    d = []; walk(o.get(k, "<absent>"), n.get(k, "<absent>"), "", d)
    reader = json.loads(k)[1] if k.startswith("[") else "?"
    for p, a, b in d:
        g = (reader, re.sub(r"\[\d+\]", "[]", p)); groups[g] += 1; ex.setdefault(g, (k, a, b))
for g, c in groups.most_common():
    k, a, b = ex[g]; print(c, g); print("   eg", k[:160]); print("   old", json.dumps(a, default=str)[:300]); print("   new", json.dumps(b, default=str)[:300])
