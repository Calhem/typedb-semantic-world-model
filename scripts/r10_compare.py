"""R-10 production guard: does the corrected production give exactly the answers of unchanged production when nothing
is interrupted? Runs holds and judgement for every recorded question of the given worlds twice, once with each code
tree's `src`, in separate processes, and compares the answers as JSON.

    python3 -I scripts/r10_compare.py --baseline <main checkout> --worlds <databases.json> --questions <dir> FIXTURE ...

Needs a disposable server with the worlds loaded (WM_TYPEDB_ADDRESS). Writes nothing to the databases."""
import argparse
import json
import os
import subprocess
import sys

CHILD = r'''
import dataclasses, json, sys, time
sys.path.insert(0, sys.argv[1] + "/src")
from worldmodel import WorldModel, connect
from worldmodel.semantics import TIMELESS
from datetime import datetime
dbs, qdir, fixtures = json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4:]
d = connect(); out = {}
def dt(x): return datetime.fromisoformat(x) if x else None
for fx in fixtures:
    m = WorldModel(d, dbs[fx]["database"])
    for i, q in enumerate(json.load(open(f"{qdir}/{fx}.json"))):
        t = TIMELESS if q.get("timeless") else dt(q["t"])
        a = (q["world"], q["type"], q["roles"], t, dt(q["as_of"]), q["perspective"])
        for reader in ("holds", "judgement"):
            try:
                r = getattr(m, reader)(*a)
                v = json.dumps(dataclasses.asdict(r), default=repr, sort_keys=True)
            except Exception as e:
                v = "refused " + type(e).__name__ + ": " + str(e)
            out[f"{fx}/{i}/{reader}"] = v
json.dump(out, sys.stdout)
'''

ap = argparse.ArgumentParser()
ap.add_argument("--baseline", required=True)
ap.add_argument("--worlds", required=True)
ap.add_argument("--questions", required=True)
ap.add_argument("fixtures", nargs="+")
a = ap.parse_args()
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
runs = {}
for name, tree in (("baseline", a.baseline), ("corrected", here)):
    # the same hash seed in both runs, so that sets print in the same order (only the answers may differ)
    p = subprocess.run([sys.executable, "-c", CHILD, tree, a.worlds, a.questions, *a.fixtures],
                       capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": "0"})
    if p.returncode:
        raise SystemExit(p.stderr[-2000:])
    runs[name] = json.loads(p.stdout)
b, c = runs["baseline"], runs["corrected"]
diff = sorted(k for k in b if b[k] != c.get(k)) + sorted(set(c) - set(b))
print(json.dumps({"answers": len(b), "different": len(diff), "first_differences": diff[:10],
                  "refused": sum(v.startswith("refused") for v in b.values())}, indent=1))
sys.exit(1 if diff else 0)
