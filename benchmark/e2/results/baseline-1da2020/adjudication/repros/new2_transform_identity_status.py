import sys
sys.path[:0] = ['.', 'src']
from evaluation.loader import load, drop, T
fx = {"id": "adj-sf-identity", "profiles": [], "steps": [
    {"op": "entity", "kind": "spatial-frame", "id": "fr-a"},
    {"op": "entity", "kind": "spatial-frame", "id": "fr-b"},
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "relate_frames", "id": "ab", "world": "w", "parent": "fr-a", "child": "fr-b",
     "translation": [1.0, 0.0, 0.0], "rotation": [1.0, 0.0, 0.0, 0.0], "start": "T1", "until_superseded": True}]}
L = load(fx)
try:
    r = L.wm.transform_between("w", "fr-a", "fr-a", T("T5"))
    print("status:", repr(r["status"]), "rule:", r["rule"], "transform:", r["transform"], "chain:", r["chain"])
finally:
    drop(L)
