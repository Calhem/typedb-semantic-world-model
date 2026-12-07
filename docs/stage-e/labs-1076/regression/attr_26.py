"""Attribute snapshot/sweep changes to DI-26: with the additive keys `polarity`, `disputed_by` and `denials` removed
(and build ids normalised) every changed answer must equal its baseline; non-empty `disputed_by` / `denials` and any
status change are listed. Usage: attr_26.py OLD NEW OUT"""
import json, re, sys, collections
ADD = {"polarity", "disputed_by", "denials"}
o, n = (json.load(open(p)) for p in sys.argv[1:3]); o, n = o.get("answers", o), n.get("answers", n)
def strip(v):
    if isinstance(v, dict): return {k: strip(x) for k, x in v.items() if k not in ADD}
    if isinstance(v, list): return [strip(x) for x in v]
    return v
norm = lambda v: re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(strip(v), sort_keys=True, default=str))
c, lines = collections.Counter(), []
for k in sorted(set(o) | set(n)):
    a, b = o.get(k), n.get(k)
    if a == b: continue
    reader = json.loads(k)[1]
    if norm(a) != norm(b): c[("UNEXPLAINED", reader)] += 1; lines.append("UNEXPLAINED " + k); continue
    if re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(a, sort_keys=True, default=str)) == \
            re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(b, sort_keys=True, default=str)):
        c[("build-id", reader)] += 1; continue
    nonempty = isinstance(b, dict) and (b.get("denials") or any(m.get("disputed_by") for m in b.get("measurements", [])))
    lab = "26 additive fields, denial listed" if nonempty else "26 additive fields (polarity; empty denials/disputed_by)"
    c[(lab, reader)] += 1
    if nonempty: lines.append(f"{lab} | {k} | status {b.get('status')} | denials {[(d['attestation'], d['denies']) for d in b['denials']]}")
open(sys.argv[3], "w").write(json.dumps({"answers": len(n), "changed": sum(c.values()), "counts": {" / ".join(k): v for k, v in c.items()}}, indent=1) + "\n" + "\n".join(lines) + "\n")
