import sys, json
sys.path[:0] = [".", "src"]
from evaluation.loader import load, drop
from worldmodel import connect
base = {"id": "repro-cc", "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "occurrence", "id": "o-a"}, {"op": "entity", "kind": "occurrence", "id": "o-b"}]}
out = {}
for label, extra in [("start only", {"start": "T2"}), ("start and end", {"start": "T2", "end": "T4"})]:
    fx = json.loads(json.dumps(base)); fx["id"] += "-" + label.replace(" ", "")
    fx["steps"].append({"op": "claim_cause", "id": "cc", "world": "w", "cause": "o-a", "effect": "o-b", **extra})
    try:
        L = load(fx); out[label] = "loaded"; drop(L)
    except Exception as e:
        out[label] = f"{type(e).__name__}: {e}"
# the same through the public API, without the loader
print(json.dumps(out, indent=1))
