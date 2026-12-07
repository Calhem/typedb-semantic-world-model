"""DI-36 boundary: every usable_accounts list added at the boundary (attr_part.py rule set `di36`) is checked against
the admissible accounts recomputed here from the stored accounts (positive and usable for the perspective at as_of;
SD-CAU-10), independently of the library's `_admissible_accounts`. effects_of: the subject event's accounts;
process_steps: the accounts of the step's `descriptions`. A list must hold exactly those attestations, so an empty list
is right only where there is no admissible account. Read-only.

    python -I empty_accounts_check.py CHECKOUT ATTR.json NEW_SNAPSHOT.json DB"""
import json, sys
from datetime import datetime
from pathlib import Path
CO = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(CO / "src"), str(CO)]
from worldmodel import WorldModel, connect  # noqa: E402
from worldmodel.semantics import usable  # noqa: E402
rows = json.load(open(sys.argv[2]))["rows"]
new = json.load(open(sys.argv[3]))["answers"]
wm = WorldModel(connect(), sys.argv[4])
empty, nonempty, bad, empties = 0, 0, [], {}
for r in rows:
    reader, (w, t, as_of, p), subj = r["answer"][1], r["answer"][2], r["answer"][3]
    ans = new[json.dumps(r["answer"])]
    ao = None if as_of is None else datetime.fromisoformat(as_of)
    loaded = list(wm._load(w, ao, types=["event"], perspective=p).values())
    for path, x, y in r["fields"]:
        i = int(path[1:path.index("]")])
        evs = [subj] if reader == "effects_of" else ans[i]["descriptions"]
        want = {a.id for a in loaded if a.content in evs and a.polarity and usable(a, p, ao)}
        got = {a["attestation"] for a in ans[i]["usable_accounts"]}
        if got != want:
            bad.append([r["answer"], path, sorted(got), sorted(want)])
        if not got:
            empty += 1
            for ev in evs:
                empties.setdefault(f"{reader} {ev} @ {w}", sorted({f"{a.attester}/{a.stance}" for a in loaded
                                                                  if a.content == ev}) or ["no account in this world"])
        else:
            nonempty += 1
print(json.dumps({"lists": empty + nonempty, "non_empty": nonempty, "empty": empty, "differing": len(bad),
                  "differences": bad, "empty_lists_stored_accounts": empties}, indent=1))
sys.exit(1 if bad else 0)
