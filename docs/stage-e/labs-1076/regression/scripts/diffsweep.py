"""Changed answers between two sweep files ({"answers": {key: answer}}), or two snapshots via snap2sweep output.
Usage: diffsweep.py OLD NEW [N examples]"""
import gzip, json, sys, collections
def opn(p): return gzip.open(p, "rt") if p.endswith(".gz") else open(p)
o, n = (json.load(opn(p)) for p in sys.argv[1:3])
o, n = o.get("answers", o), n.get("answers", n)
ch = [k for k in set(o) | set(n) if o.get(k, "<absent>") != n.get(k, "<absent>")]
by = collections.Counter(json.loads(k)[1] if k.startswith("[") else k.split("|")[0] for k in ch)
print(json.dumps({"answers": len(n), "changed": len(ch), "by_reader": by}))
for k in sorted(ch)[: int(sys.argv[3]) if len(sys.argv) > 3 else 0]:
    print(k[:300]); print("  old", json.dumps(o.get(k, "<absent>"), default=str)[:400]); print("  new", json.dumps(n.get(k, "<absent>"), default=str)[:400])
