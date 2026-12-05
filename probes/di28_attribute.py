"""DI-28 (LABS-1.074): attribute every changed answer between a DI-33 baseline output and a DI-28 output of the same
database, field by field, to the approved correction. Anything that does not match a rule is UNEXPECTED.

    python -I probes/di28_attribute.py OLD.json NEW.json --db NAME [--checkout DIR] [--json OUT]   # a snapshot
    python -I probes/di28_attribute.py OLD.json NEW.json --sweep [--json OUT]                      # the causal sweep

Snapshot outputs (`probes/pre_e_b_snapshot.py`) are keyed [world, T, reader, id] or [world, "changes", id]. Link
states are read from the database with the DI-28 code (`describes_link`, `_established_occurrences`): reading only.
Causal sweep outputs (`probes/di28_causal_sweep.py`) record the link states themselves.

Rules (each is part of the approved correction):
- causes_of
  - D-CO-2 citation: `lifted_via` {description, occurrence} becomes a list whose first item is the same effect-side
    link, every item established and with support (and a cause-side item per established link of a description cause).
  - D-CO-1 / D-CO-3 lift withdrawn: a lifted entry is gone and, in the new code's context, its bridge link is not
    established, or its cause is a description with no established link.
  - D-CO-3 occurrences: `cause_occurrences` / `occurrences` lose an occurrence whose link is not established (and gain
    none); `applies` follows from the new `occurrences` by the stated rule; statuses of kept occurrences are unchanged.
- effects_of: SD-CAU-9 adds `occurrence_status` and `applies` (the rule holds); nothing else changes.
- changes: each explanation (and each `claimed_events` item) gains `occurrence_status` and `applies`; its
  `occurrences` may lose ones whose link is not established at t2; nothing else changes.
- any other reader: no change allowed.
"""

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ADDED = ("occurrence_status", "applies")


def applies_rule(statuses):
    v = set(statuses.values())
    return False if "denied" in v else None if "disputed" in v else True


class DbLinks:
    """Link states from a database, with the DI-28 code of `checkout` (reading only)."""

    def __init__(self, db, checkout):
        sys.path.insert(0, str(Path(checkout) / "src"))
        from worldmodel import WorldModel
        from worldmodel.dynamics import _Memo
        self.wm, self._Memo, self.cache = WorldModel.open(db), _Memo, {}

    @staticmethod
    def _t(T):
        return datetime.fromisoformat(T)

    def state(self, ctx, d, o):
        w, T, as_of, p = ctx
        k = ("s", w, T, d, o, as_of, p)
        if k not in self.cache:
            self.cache[k] = self.wm.describes_link(w, d, o, self._t(T), as_of=as_of, perspective=p)["state"]
        return self.cache[k]

    def established(self, ctx, d):
        w, T, as_of, p = ctx
        k = ("e", w, T, d, as_of, p)
        if k not in self.cache:
            memo = self._Memo(self.wm, w, as_of, p)
            self.cache[k] = set(self.wm._established_occurrences(w, d, self._t(T), as_of, p, memo))
        return self.cache[k]


class SweepLinks:
    """Link states recorded by the causal sweep: links[ctx_key][description][occurrence] = state."""

    def __init__(self, links):
        self.links = links

    def state(self, ctx, d, o):
        return self.links.get(json.dumps(ctx), {}).get(d, {}).get(o, "missing")

    def established(self, ctx, d):
        return {o for o, s in self.links.get(json.dumps(ctx), {}).get(d, {}).items() if s == "established"}


def attribute_causes(old, new, ctx, links, why):
    """old, new: causes_of answers (lists). Appends (category, detail) to `why`; returns False on anything unexplained."""
    ok = True
    o = {(e["cause"], e["effect"]): e for e in old}
    n = {(e["cause"], e["effect"]): e for e in new}
    for k in sorted(set(o) - set(n)):
        e = o[k]
        if not e.get("lifted"):
            why.append(("UNEXPECTED: direct entry removed", k)); ok = False; continue
        via = e["lifted_via"]
        bridge = links.state(ctx, via["description"], via["occurrence"])
        cause_is_desc = e.get("cause_occurrences") != [e["cause"]]       # an occurrence cause lists itself
        if bridge != "established":
            why.append((f"D-CO-3 lift withdrawn: bridge link {bridge}", k))
        elif cause_is_desc and not links.established(ctx, e["cause"]):
            why.append(("D-CO-1 lift withdrawn: cause description has no established link", k))
        else:
            why.append(("UNEXPECTED: lift withdrawn with established links", k)); ok = False
    for k in sorted(set(n) - set(o)):
        why.append(("UNEXPECTED: entry added", k)); ok = False
    for k in sorted(set(o) & set(n)):
        a, b = o[k], n[k]
        for f in sorted(set(a) | set(b)):
            if a.get(f) == b.get(f):
                continue
            if f == "lifted_via":
                va, vb = a[f], b[f]
                cause_is_occ = b.get("cause_occurrences") == [b["cause"]]
                good = (isinstance(va, dict) and isinstance(vb, list) and bool(vb)
                        and (vb[0]["side"], vb[0]["description"], vb[0]["occurrence"]) ==
                        ("effect", va["description"], va["occurrence"])
                        and all(x["state"] == "established" and x["support"] for x in vb)
                        and [x["occurrence"] for x in vb[1:] if x["side"] == "cause"] ==
                        ([] if cause_is_occ else sorted(links.established(ctx, b["cause"])))
                        and len(vb) == 1 + (0 if cause_is_occ else len(links.established(ctx, b["cause"]))))
                why.append(("D-CO-2 citation" if good else "UNEXPECTED: lifted_via", k))
                ok &= bool(good)
            elif f in ("cause_occurrences",):
                gone = set(a[f] or []) - set(b[f] or [])
                good = set(b[f] or []) <= set(a[f] or []) and all(
                    links.state(ctx, b["cause"], x) != "established" for x in gone)
                why.append(("D-CO-3 cause occurrences" if good else "UNEXPECTED: cause_occurrences", k))
                ok &= good
            elif f == "occurrences":
                oa, ob = a[f] or {}, b[f] or {}
                good = set(ob) <= set(oa) and all(oa[x] == ob[x] for x in ob)
                why.append(("D-CO-3 occurrences" if good else "UNEXPECTED: occurrences", k))
                ok &= good
            elif f == "applies":
                good = b[f] == applies_rule(b.get("occurrences") or {})
                why.append(("applies follows the occurrences" if good else "UNEXPECTED: applies", k))
                ok &= good
            else:
                why.append((f"UNEXPECTED: field {f}", k)); ok = False
    return ok


def strip_added(x):
    return {k: v for k, v in x.items() if k not in ADDED}


def attribute_effects(old, new, why):
    ok = len(old) == len(new)
    for a, b in zip(old, new):
        good = (strip_added(b) == a and set(ADDED) <= set(b)
                and b["applies"] == applies_rule(b["occurrence_status"]))
        why.append(("SD-CAU-9 fields added" if good else "UNEXPECTED: effects_of entry", b.get("outcome_id")))
        ok &= good
    if len(old) != len(new):
        why.append(("UNEXPECTED: effects_of entries", (len(old), len(new))))
    return ok


def attribute_explanation(a, b, ctx2, links, event_key, why):
    """One `changes` explanation (or claimed_events item): the two added fields; `occurrences` may lose unestablished
    ones; nothing else."""
    if not (set(ADDED) <= set(b)) or b["applies"] != applies_rule(b["occurrence_status"]) \
            or set(b["occurrence_status"]) != set(b.get("occurrences") or []):
        why.append(("UNEXPECTED: explanation fields", b.get(event_key))); return False
    bb = strip_added(b)
    if bb == a:
        why.append(("SD-CAU-9 fields added", b.get(event_key))); return True
    rest_a = {k: v for k, v in a.items() if k != "occurrences"}
    rest_b = {k: v for k, v in bb.items() if k != "occurrences"}
    gone = set(a.get("occurrences") or []) - set(bb.get("occurrences") or [])
    good = (rest_a == rest_b and set(bb.get("occurrences") or []) <= set(a.get("occurrences") or [])
            and all(links.state(ctx2, b[event_key], o) != "established" for o in gone))
    why.append(("SD-CAU-9 fields added; D-CO-3 explanation occurrences" if good else "UNEXPECTED: explanation",
                b.get(event_key)))
    return good


def attribute_changes(old, new, ctx2, links, why):
    if set(old) != set(new):
        why.append(("UNEXPECTED: changes keys", None)); return False
    ok = True
    for f in old:
        if f in ("transitions", "began", "ended"):
            if len(old[f]) != len(new[f]):
                why.append((f"UNEXPECTED: changes {f} count", None)); ok = False; continue
            for a, b in zip(old[f], new[f]):
                sub = "explanations" if f == "transitions" else "claimed_events"
                ra = {k: v for k, v in a.items() if k != sub}
                rb = {k: v for k, v in b.items() if k != sub}
                if ra != rb or len(a[sub]) != len(b[sub]):
                    why.append((f"UNEXPECTED: changes {f} item", None)); ok = False; continue
                for x, y in zip(a[sub], b[sub]):
                    ok &= attribute_explanation(x, y, ctx2, links, "event", why)
        elif old[f] != new[f]:
            why.append((f"UNEXPECTED: changes field {f}", None)); ok = False
    return ok


def attribute(old_answers, new_answers, links, ctx_of):
    """ctx_of(key list, new answer) -> (reader, ctx) where ctx = [world, T, as_of, perspective]."""
    cats, unexpected, changed = Counter(), [], 0
    for key in sorted(set(old_answers) | set(new_answers)):
        a, b = old_answers.get(key), new_answers.get(key)
        if a == b:
            continue
        changed += 1
        reader, ctx = ctx_of(json.loads(key), b)
        why = []
        if a is None or b is None:
            ok = False
            why.append(("UNEXPECTED: answer missing on one side", key))
        elif isinstance(a, dict) and "error" in a or isinstance(b, dict) and "error" in b:
            ok = False
            why.append(("UNEXPECTED: error", key))
        elif reader == "causes_of":
            ok = attribute_causes(a, b, ctx, links, why)
        elif reader == "effects_of":
            ok = attribute_effects(a, b, why)
        elif reader == "changes":
            ok = attribute_changes(a, b, ctx, links, why)
        else:
            ok = False
            why.append((f"UNEXPECTED: {reader} changed", key))
        for c, _ in why:
            cats[c] += 1
        if not ok:
            unexpected.append({"key": key, "why": [(c, str(d)) for c, d in why if c.startswith("UNEXPECTED")]})
    return {"answers": len(set(old_answers) | set(new_answers)), "changed_answers": changed,
            "fields_by_category": dict(sorted(cats.items())),
            "unexpected_total": len(unexpected), "unexpected": unexpected[:50]}


def snapshot_ctx(key, new):
    if key[1] == "changes":
        return "changes", [key[0], new["to"] if isinstance(new, dict) and "to" in new else None, None, "system"]
    return key[2].split("@")[0], [key[0], key[1], None, "system"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--db")
    ap.add_argument("--checkout", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    old, new = json.loads(Path(a.old).read_text()), json.loads(Path(a.new).read_text())
    if a.sweep:
        res = attribute(old["answers"], new["answers"], SweepLinks(new["links"]),
                        lambda k, _: (k[1], [k[0]] + k[2]))   # sweep keys: [fixture, reader, ctx, id]
    else:
        res = attribute(old["answers"], new["answers"], DbLinks(a.db, a.checkout), snapshot_ctx)
    out = json.dumps(res, indent=1, default=str)
    if a.json:
        Path(a.json).write_text(out)
    print(json.dumps({k: v for k, v in res.items() if k != "unexpected"}, indent=1))
    for u in res["unexpected"][:10]:
        print("UNEXPECTED", u)


if __name__ == "__main__":
    main()
