"""DI-32/DI-38 (LABS-1.071): attribute every changed answer field between two answer sets to K1-K7, or mark it unexpected.

Works on any two files with an "answers" map keyed by json.dumps((world, t, reader, ...)): the 106,752-answer
reference snapshots (probes/pre_e_b_snapshot.py), the spatial sweeps (probes/di25_spatial_sweep.py) and the identity
sweep (probes/di32_identity_sweep.py). Nothing is masked: an authorised change is counted under its category, never
hidden. Categories (LABS-1.071 item 48):

- additive reporting fields: `chain_tolerance` (1e-9) and `basis` (None, or the identity convention) added;
- identity status corrections: transform_between(f, f) status None -> INFERRED (K1);
- convention and derivation corrections: the identity's `rule` frame-transform/v1 -> None (K2);
- visibility corrections: identity of a frame with no visible record -> NOT_YET_KNOWN (K3); a completed no-chain
  search with no visible frame-transform -> NOT_YET_KNOWN (K4);
- compatibility-label corrections: `where` judgement compatible -> None when a candidate is position-less or
  unverified, or a statement is incomparable (K7);
- unexpected: anything else.

    uv run --offline python -I probes/di32_attribute.py BEFORE AFTER [--fresh] [--json OUT]

--fresh: the two files are fresh builds of the reference world, so generated attestation ids and wall-clock record
times differ by construction; those (and only those) are canonicalised first, as for the DI-25 fresh comparison:
generated ids, recorded and first-recorded times, the two build dates' wall-clock times (acceptance times), list order
and compare_measurements' symmetric reason sides.
"""

import argparse
import importlib.util
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

RULE = "frame-transform/v1"
BASIS = {"convention": "frame-identity"}
ADDITIVE, IDENTITY, CONVENTION, VISIBILITY, LABEL, UNEXPECTED = (
    "additive reporting fields", "identity status corrections", "convention and derivation corrections",
    "visibility corrections", "compatibility-label corrections", "unexpected")

ap = argparse.ArgumentParser()
ap.add_argument("before")
ap.add_argument("after")
ap.add_argument("--fresh", action="store_true")
ap.add_argument("--json")
a = ap.parse_args()

ATT = re.compile(r"att:[0-9a-f]{16}")
# the two fresh builds' wall-clock times (DI-25 built on 2026-12-01, DI-32 on 2026-12-02); fixture times are earlier
BUILD = re.compile(r"2026-12-0[12]T[0-9:.]+\+00:00")


def _symmetric_reason():
    spec = importlib.util.spec_from_file_location("cc", Path(__file__).resolve().parent.parent / "scripts" / "e2_correction_compare.py")
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)
    return cc.symmetric_reason


SYMMETRIC = _symmetric_reason()


def fresh(v, key=None):
    if isinstance(v, dict):
        return {k: ("*" if k in ("recorded_at", "first_recorded") else fresh(x, k)) for k, x in v.items()}
    if isinstance(v, list):
        return sorted((fresh(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(v, str):
        v = BUILD.sub("<build-time>", ATT.sub("att:*", v))
        return SYMMETRIC(v) if key == "reason" else v
    return v


def transform_between(src, tgt, x, y):
    kinds, ok = Counter(), True
    for k in set(y) - set(x):
        if k == "chain_tolerance" and y[k] == 1e-9:
            kinds[f"{ADDITIVE}: chain_tolerance"] += 1
        elif k == "basis" and y[k] is None:
            kinds[f"{ADDITIVE}: basis None"] += 1
        elif k == "basis" and y[k] == BASIS and src == tgt and y.get("status") == "INFERRED":
            kinds[f"{ADDITIVE}: basis frame-identity convention"] += 1
        else:
            ok = False
    if set(x) - set(y):
        ok = False
    changed = {k for k in set(x) & set(y) if x[k] != y[k]}
    if src == tgt:
        if y.get("status") == "INFERRED" and x.get("status") is None:
            kinds[f"{IDENTITY}: status None -> INFERRED (K1)"] += 1
            changed.discard("status")
        elif y.get("status") == "NOT_YET_KNOWN" and x.get("status") is None and y.get("transform") is None:
            kinds[f"{VISIBILITY}: identity of a frame with no visible record -> NOT_YET_KNOWN (K3)"] += 1
            changed -= {"status", "transform", "frames", "reason"}
        if x.get("rule") == RULE and y.get("rule") is None:
            kinds[f"{CONVENTION}: identity rule frame-transform/v1 -> None (K2)"] += 1
            changed.discard("rule")
    elif (x.get("status"), y.get("status")) == ("UNKNOWN", "NOT_YET_KNOWN") and x.get("transform") is None \
            and y.get("transform") is None and not y.get("chain") and (y.get("search") or {}).get("complete") \
            and not (y.get("search") or {}).get("truncated"):
        kinds[f"{VISIBILITY}: no chain, no visible frame-transform -> NOT_YET_KNOWN (K4)"] += 1
        changed -= {"status", "reason"}
    return kinds, ok and not changed


def where(x, y):
    kinds, ok = Counter(), True
    for k in set(y) - set(x):
        if k == "chain_tolerance" and y[k] == 1e-9:
            kinds[f"{ADDITIVE}: chain_tolerance"] += 1
        else:
            ok = False
    if set(x) - set(y):
        ok = False
    changed = {k for k in set(x) & set(y) if x[k] != y[k]}
    if "judgement" in changed and (x["judgement"], y["judgement"]) == ("compatible", None):
        cs = y["candidates"]
        why = [w for w, hit in (("position-less candidate", any(c["x"] is None for c in cs)),
                                ("unverified candidate", any(not c["verified"] for c in cs)),
                                ("incomparable statement", bool(y.get("incomparable")))) if hit]
        if why and not y["conflicts"]:
            kinds[f"{LABEL}: compatible -> None ({', '.join(why)}) (K7)"] += 1
            changed.discard("judgement")
    return kinds, ok and not changed


old, new = json.loads(Path(a.before).read_text())["answers"], json.loads(Path(a.after).read_text())["answers"]
assert old.keys() == new.keys(), "the two files answer different questions"
counts, by_category, examples, unexpected, by_reader = Counter(), Counter(), defaultdict(list), [], Counter()
changed_answers = 0
for k in sorted(old):
    x, y = old[k], new[k]
    if a.fresh:
        x, y = fresh(x), fresh(y)
    if x == y:
        continue
    changed_answers += 1
    key = json.loads(k)
    reader = key[2] if len(key) > 2 else key[-1]
    by_reader[reader] += 1
    if not (isinstance(x, dict) and isinstance(y, dict)) or "error" in x or "error" in y:
        kinds, ok = Counter(), False
    elif reader == "transform_between":
        kinds, ok = transform_between(key[3], key[4], x, y)
    elif reader == "where":
        kinds, ok = where(x, y)
    else:
        kinds, ok = Counter(), False
    if not ok:
        unexpected.append(k)
        counts[UNEXPECTED] += 1
        by_category[UNEXPECTED] += 1
        continue
    for kind, n in kinds.items():
        counts[kind] += n
        if len(examples[kind]) < 3:
            examples[kind].append(k)
    for cat in {kind.split(":")[0] for kind in kinds}:
        by_category[cat] += 1
out = {"before": Path(a.before).name, "after": Path(a.after).name, "fresh": a.fresh, "answers": len(old),
       "changed_answers": changed_answers, "changed_by_reader": by_reader,
       "answers_by_category": {c: by_category.get(c, 0) for c in (ADDITIVE, IDENTITY, CONVENTION, VISIBILITY,
                                                                  LABEL, UNEXPECTED)},
       "field_changes": dict(sorted(counts.items())), "examples": examples, "unexpected": unexpected[:50],
       "unexpected_total": len(unexpected)}
text = json.dumps(out, indent=1)
print(text)
if a.json:
    Path(a.json).write_text(text)
