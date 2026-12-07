"""Convert a reference snapshot (probes/pre_e_b_snapshot.py: keys [world, t, reader[@perspective|@as_of], *subject])
into the sweep layout used by attr_part.py (keys [database, reader, [world, t, as_of, perspective], subject]). A
one-part subject stays a string; a longer one is a list."""
import json, sys
src, db, out = sys.argv[1:4]
d = json.load(open(src))
ans = {}
for k, v in d["answers"].items():
    j = json.loads(k)
    if j[1][:1].isdigit(): w, t, r, *s = j          # timed readers
    else: (w, r, *s), t = j, None                   # readers without t (changes, agency_report)
    base, _, suf = r.partition("@")
    as_of, persp = ("as_of", "system") if suf == "as_of" else (None, suf or "system")
    key = json.dumps([db, base, [w, t, as_of, persp], s[0] if len(s) == 1 else (s or None)])
    assert key not in ans, key
    ans[key] = v
json.dump({"answers": ans}, open(out, "w"))
print(len(ans))
