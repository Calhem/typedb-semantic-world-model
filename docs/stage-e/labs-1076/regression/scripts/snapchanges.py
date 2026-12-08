"""Changed answers of a retained-database snapshot (sweep form) against a baseline, one line each, with an
attribution label from a rule. Usage: snapchanges.py OLD NEW RULE OUT ; RULE in {31a, none}"""
import json, re, sys, collections
o, n = (json.load(open(p)) for p in sys.argv[1:3]); o, n = o.get("answers", o), n.get("answers", n)
norm = lambda v: json.loads(re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(v, sort_keys=True, default=str)))
rule = sys.argv[3]; lines, counts = [], collections.Counter()
for k in sorted(set(o) | set(n)):
    a, b = o.get(k, "<absent>"), n.get(k, "<absent>")
    if a == b: continue
    kk = json.loads(k); reader = kk[1]
    label = "UNEXPLAINED"
    if norm(a) == norm(b): label = "build-id"
    elif rule == "31a" and reader == "holds":
        q = json.loads(kk[3]); typ = q[0]
        # D-HO-2: several contents of a parameterised type addressed without parameters: combined, not load order
        if typ in ("has-quality", "positioned-in", "frame-transform"):
            label = "31-A D-HO-2 combined records (parameterised content, GAP-SPATIAL-8)"
    counts[label] += 1
    lines.append(f"{label} | {kk[0]} {reader} {kk[2]} {kk[3]} | old {a.get('status') if isinstance(a, dict) else a} {a.get('holds') if isinstance(a, dict) else ''} {len(a.get('support', [])) if isinstance(a, dict) else ''} | new {b.get('status') if isinstance(b, dict) else b} {b.get('holds') if isinstance(b, dict) else ''} {len(b.get('support', [])) if isinstance(b, dict) else ''}")
open(sys.argv[4], "w").write(json.dumps({"answers": len(n), "changed": len(lines), "counts": counts}) + "\n" + "\n".join(lines) + "\n")
print(json.dumps({"answers": len(n), "changed": len(lines), "counts": counts}))
sys.exit(1 if counts.get("UNEXPLAINED") else 0)
