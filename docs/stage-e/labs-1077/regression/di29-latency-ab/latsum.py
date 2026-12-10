"""Summarise an alternating latency A/B: per-question median of the rounds (selective latency_ms), then p50/p95 by family.
Usage: latsum.py DIR REVA REVB [check_dir]; check_dir: an earlier A/B to verify the method reproduces its latency.txt."""
import json, statistics, sys, os
D, ra, rb = sys.argv[1:4]
def load(x):
    runs = sorted(r for r in os.listdir(D) if r.startswith(x + "-") and not r.endswith(".log"))
    per = {}
    for r in runs:
        for q in json.load(open(f"{D}/{r}/results.json"))["results"]:
            if q.get("class") == "H":
                per.setdefault(q["id"], (q["family"], []))[1].append(q["latency_ms"])
    return {k: (f, statistics.median(v)) for k, (f, v) in per.items()}
def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)
A, B = load("A"), load("B")
print("E2 (selective path), three alternating rounds each; per-question median of the rounds, then p50/p95 over questions.")
print(f"A = {ra}, B = {rb}")
for name, X in (("A", A), ("B", B)):
    v = [m for _, m in X.values()]
    print(f"{name} all n={len(v)} p50 {pct(v,.5):.1f} p95 {pct(v,.95):.1f} max {max(v):.0f}")
    for fam in "SFMCPX":
        w = [m for f, m in X.values() if f == fam]
        if w: print(f"   {fam} {len(w)} p50 {pct(w,.5):.0f} p95 {pct(w,.95):.0f}")
print("largest changes (median ms A -> B):")
for k in sorted(A, key=lambda k: -(B[k][1] - A[k][1]))[:10]:
    print(f"  {k} {A[k][1]:.0f} -> {B[k][1]:.0f}")
