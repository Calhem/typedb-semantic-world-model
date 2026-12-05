"""Convert a reference snapshot (probes/pre_e_b_snapshot.py: keys [world, t, reader, subject]) into the sweep layout
used by attr_part.py (keys [database, reader, [world, t, as_of, perspective], subject])."""
import json, sys
src, db, out = sys.argv[1:4]
d = json.load(open(src))
ans = {json.dumps([db, r, [w, t, None, "system"], s]): v
       for k, v in d["answers"].items() for w, t, r, s in [json.loads(k)]}
json.dump({"answers": ans}, open(out, "w"))
print(len(ans))
