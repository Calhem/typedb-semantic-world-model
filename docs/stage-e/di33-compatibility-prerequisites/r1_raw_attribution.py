"""LABS-1.072, second stage after r1_compare.py (offline; reads raw.jsonl and names.json only).

    python3 -I r1_raw_attribution.py BEFORE_DIR AFTER_DIR COMPARISON_JSON   (the r1_compare.py --json output)

For each question r1_compare reports as raw-different: rename the attestation ids through each run's fixture name map
(ids the map does not cover: by order of first appearance within the question), drop timings, and compare again. If
still different, compare with every list sorted and every unordered pair {a, b} oriented (smaller name first, with a
"(X vs Y)" reason mirrored), and the positional `entries` index dropped. That separates the same items in another
order from a different answer; anything left is listed as still different.
"""
import json, re, sys
ATT = re.compile(r"^att:[0-9a-f]{16}$")
DROP = {"trace", "ms", "wall_ms", "latency_ms", "load_ms"}
def load(d):
    raw = {}
    for l in open(d + "/raw.jsonl"):
        x = json.loads(l); raw[x["id"]] = x
    return raw, json.load(open(d + "/names.json"))
VS = re.compile(r"^([^(]*\()(.*) vs (.*)(\))$")
def orient(d):
    """An unordered pair {a, b, ...}: put the smaller name first, mirroring a "(X vs Y)" reason with it."""
    if not (isinstance(d.get("a"), str) and isinstance(d.get("b"), str)) or d["a"] <= d["b"]:
        return d
    d = {**d, "a": d["b"], "b": d["a"]}
    if isinstance(d.get("reason"), str):
        m = VS.match(d["reason"])
        if m: d["reason"] = m.group(1) + m.group(3) + " vs " + m.group(2) + m.group(4)
    return d
def unordered(x):
    if isinstance(x, list): return sorted((unordered(v) for v in x), key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(x, dict): return orient({k: unordered(v) for k, v in x.items() if k != "entries"})
    return x
def canon(x, names, seen):
    if isinstance(x, str) and ATT.match(x):
        if x in names: return names[x]
        return seen.setdefault(x, "gen#%d" % len(seen))
    if isinstance(x, list): return [canon(v, names, seen) for v in x]
    if isinstance(x, dict):
        return {canon(k, names, seen): canon(v, names, seen) for k, v in x.items() if k not in DROP}
    return x
a, b, cmpf = sys.argv[1:4]
ra, na = load(a); rb, nb = load(b)
diff = json.load(open(cmpf))["differences"]
unmapped = same = 0; still = []; order = []
for x in diff:
    i = x["id"]
    if i not in ra or i not in rb: continue
    sa = na.get(ra[i]["scenario"], {}).get("names", {}); sb = nb.get(rb[i]["scenario"], {}).get("names", {})
    ca = canon({k: ra[i].get(k) for k in ("selective", "full")}, sa, {})
    cb = canon({k: rb[i].get(k) for k in ("selective", "full")}, sb, {})
    if ca == cb: same += 1
    elif unordered(ca) == unordered(cb): order.append(i)
    else: still.append(i)
print(json.dumps({"raw_different": sum(1 for x in diff if x["id"] in ra and x["id"] in rb), "identical_after_renaming": same, "same_items_other_order": order, "still_different": still}))
