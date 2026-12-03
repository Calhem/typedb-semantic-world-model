"""DI-33 (LABS-1.073 items 78-83): every changed answer field between two answer sets, attributed or marked unexpected.

Works on any two files with an "answers" map (the 106,752-answer reference snapshots, the spatial and identity sweeps).
Nothing is masked: each changed leaf is listed with its path, and an attributed change is counted under its category.

Categories (DI-33 only; anything else is unexpected):
- `instant representation`: a field that states a record's representation changed from the equal-ended form to the
  instant form for an attestation in `--instants` (a migrated record, or one a fresh build now writes as an instant):
  its end (the start -> None) or its end basis (stated -> instant);
- `instant holds at its time`: an answer at time t that now includes (or is judged from) such an attestation, where t
  is that attestation's start: before DI-33 [s, s) held at no time;
- `instant not carried`: changes() transitions of such an attestation, now reported at its instant only.

In a fresh build the ids are masked, so two content rules apply there:
- `instant holds at its time (fresh)`: evidence at time t gains only items that start exactly at t with no end, and
  `support` grows by the same number. An open-ended item starting at t held at t before DI-33 too, so a newly
  appearing one is an instant (before DI-33 the record was [t, t), which holds at no time);
- `fresh build: pair order`: compare_measurements lists its pairs in attestation-id order, and ids are random
  (uuid4), so two fresh builds can name a pair's operands in either order. The reason text is the same with its two
  operands swapped. Pre-existing and independent of DI-33; never applied to retained or copied databases.

    uv run --offline python -I probes/di33_attribute.py BEFORE AFTER [--instants IDS.json] [--fresh] [--json OUT]

--instants: a JSON list of attestation ids (or a file with {"instants": [...]}) that DI-33 represents as instants in
AFTER. Without it no change can be attributed. --fresh: the files are fresh builds, so generated ids and wall-clock
times are canonicalised first (as probes/di32_attribute.py does).
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("before")
ap.add_argument("after")
ap.add_argument("--instants")
ap.add_argument("--fresh", action="store_true")
ap.add_argument("--json")
ap.add_argument("--examples", type=int, default=5)
a = ap.parse_args()

ATT = re.compile(r"att:[0-9a-f]{16}")
BUILD = re.compile(r"2026-12-0[1-9]T[0-9:.]+\+00:00")      # fresh builds' wall-clock times; fixture times are earlier


def fresh(v, key=None):
    if isinstance(v, dict):
        return {k: ("*" if k in ("recorded_at", "first_recorded") else fresh(x, k)) for k, x in v.items()}
    if isinstance(v, list):
        return sorted((fresh(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(v, str):
        return BUILD.sub("<build-time>", ATT.sub("att:*", v))
    return v


def leaves(x, y, path=""):
    """(path, old, new) for every differing leaf; a list that changes length is one leaf."""
    if isinstance(x, dict) and isinstance(y, dict):
        out = []
        for k in sorted(set(x) | set(y), key=str):
            if k not in x:
                out.append((f"{path}.{k}", "<absent>", y[k]))
            elif k not in y:
                out.append((f"{path}.{k}", x[k], "<absent>"))
            elif x[k] != y[k]:
                out += leaves(x[k], y[k], f"{path}.{k}")
        return out
    if isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
        out = []
        for i, (p, q) in enumerate(zip(x, y)):
            if p != q:
                out += leaves(p, q, f"{path}[{i}]")
        return out
    return [(path, x, y)]


def mentions(v, ids):
    s = json.dumps(v, default=str)
    return {i for i in ids if i in s}


instants = set()
if a.instants:
    raw = json.loads(Path(a.instants).read_text())
    # attestation ids and (from probes/di33_instants.py) their contents: a fresh build's ids are canonicalised, so its
    # instants are recognised by content
    instants = set(raw["instants"] + raw.get("contents", []) if isinstance(raw, dict) else raw)

old = json.loads(Path(a.before).read_text())["answers"]
new = json.loads(Path(a.after).read_text())["answers"]
assert old.keys() == new.keys(), "the two files answer different questions"

SWAP = re.compile(r"^(.*?)\((.*) vs (.*)\)$")


def added_at(key, x, y):
    """The evidence items y adds to x, if all of them start exactly at the answer's time with no end; else None."""
    t = key[1]
    before = [json.dumps(e, sort_keys=True) for e in x.get("evidence", [])]
    added = [e for e in y.get("evidence", []) if json.dumps(e, sort_keys=True) not in before]
    if not added or len(added) != len(y.get("evidence", [])) - len(x.get("evidence", [])):
        return None
    ok = all(e.get("end") is None and (e.get("start") or {}).get("earliest") == t == e["start"].get("latest")
             for e in added)
    return added if ok else None


def fresh_rule(key, generic, p, q, x, y):
    if generic.endswith(".pairs[].reason") and isinstance(p, str) and isinstance(q, str):
        m, n = SWAP.match(p), SWAP.match(q)
        if m and n and m.group(1) == n.group(1) and (m.group(2), m.group(3)) == (n.group(3), n.group(2)):
            return "fresh build: pair order (random ids; pre-existing, not DI-33)"
    if generic in (".evidence", ".support") and isinstance(x, dict) and isinstance(y, dict):
        added = added_at(key, x, y)
        if added and len(y.get("support", [])) - len(x.get("support", [])) == len(added):
            return "instant holds at its time (fresh)"
    return None


by_reader, by_category, paths, examples = Counter(), Counter(), Counter(), defaultdict(list)
unexpected, changed_answers, changed_fields = [], 0, 0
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
    involved = mentions(y, instants) | mentions(x, instants)
    for path, p, q in leaves(x, y):
        changed_fields += 1
        generic = re.sub(r"\[\d+\]", "[]", path)
        paths[(reader, generic)] += 1
        cat = None
        if involved:
            if generic.endswith(".end") and q is None and p is not None:
                cat = "instant representation: end -> none"
            elif generic.endswith("end_basis") and (p, q) == ("stated", "instant"):
                cat = "instant representation: end basis stated -> instant"
            elif generic.endswith(".end_basis") or generic.endswith(".basis"):
                cat = None
            else:
                cat = "instant holds at its time (candidate: check the example)"
        if cat is None and a.fresh:
            cat = fresh_rule(key, generic, p, q, x, y)
        if cat is None:
            cat = "unexpected"
            if len(unexpected) < 200:
                unexpected.append({"answer": k, "path": path, "before": p, "after": q})
        by_category[cat] += 1
        if len(examples[cat]) < a.examples:
            examples[cat].append({"answer": k, "path": path, "before": p, "after": q,
                                  "instants_involved": sorted(involved)})

out = {"before": Path(a.before).name, "after": Path(a.after).name, "fresh": a.fresh, "answers": len(old),
       "changed_answers": changed_answers, "changed_fields": changed_fields, "instants": len(instants),
       "changed_by_reader": dict(by_reader.most_common()),
       "fields_by_category": dict(by_category.most_common()),
       "changed_paths": [{"reader": r, "path": p, "fields": n} for (r, p), n in paths.most_common()],
       "examples": examples, "unexpected_total": by_category.get("unexpected", 0), "unexpected": unexpected}
text = json.dumps(out, indent=1, default=str)
print(json.dumps({k: out[k] for k in ("answers", "changed_answers", "changed_fields", "fields_by_category",
                                      "unexpected_total")}, indent=1))
if a.json:
    Path(a.json).write_text(text)
