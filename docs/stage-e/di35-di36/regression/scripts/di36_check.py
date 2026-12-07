"""LABS-1.075 DI-36 attribution check. attr_part.py marks changed sweep answers that match a DI-36 field pattern as
"CHECK ..." candidates; this script confirms each one against the fixture's own accounts (a disposable rebuild at the
NEW checkout) and re-derives both the old and the new answer:

- 36-A `before`: one side's representative is an instant or open account; the old answer is the pre-36-A endpoint
  rule (certainly_before at 442738d) and the new one is occurrence_precedes, both on the representatives.
- 36-B `before`: a side has more than one admissible account; the new answer is precedes_across over all of them, and
  the old one is occurrence_precedes on some pair of representatives.
- 36-C (D-33-D): `before` changed to None, with an empty-interval account on a side, equal to precedes_across; timing
  changed only for events with an empty-interval account, equal to b_time_across over occurrence_start.
- 36-B timing (explain, changes, effects_of): every event whose listing or timing changed has more than one admissible
  account, and every timing in the new answer equals b_time_across over its accounts' starts (effects_of:
  accepted_change is true iff a world-state transition is consistent and complete by t).

Admissible accounts are computed here independently of the library's `_admissible_accounts` (the definition of
SD-CAU-10: positive, usable for the perspective at as_of), so the check does not trust the code under test.

    python -I di36_check.py CHECKOUT OLD_SWEEP NEW_SWEEP ATTR.json OUT.json
"""
import gzip
import json
import sys
from datetime import datetime
from pathlib import Path

CO = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(CO / "src"), str(CO)]
from evaluation.loader import drop, load  # noqa: E402
from worldmodel.semantics import usable, occurrence_precedes  # noqa: E402

try:
    from worldmodel.semantics import b_time_across, precedes_across  # noqa: E402
except ImportError:
    b_time_across = precedes_across = None
from worldmodel.semantics import temporal_kind  # noqa: E402
try:                                    # 36-C: an empty interval gives no occurrence time
    from worldmodel.semantics import occurrence_start  # noqa: E402
except ImportError:
    occurrence_start = lambda a: a.start  # noqa: E731


def has_empty(accs):
    return any(temporal_kind(a) == "empty-interval" for a in accs)


def opn(p):
    return gzip.open(p, "rt") if p.endswith(".gz") else open(p)


OLD, NEW = json.load(opn(sys.argv[2]))["answers"], json.load(opn(sys.argv[3]))["answers"]
ATTR = json.load(open(sys.argv[4]))
FX = {}
for d in ("benchmark/e2/fixtures", "benchmark/e2s/fixtures"):
    for p in sorted((CO / d).glob("*.json")):
        fx = json.loads(p.read_text())
        FX[fx["id"]] = fx


def dt(s):
    return None if s is None else datetime.fromisoformat(s)


def old_cb(a, b):                      # certainly_before at 442738d (the pre-36-A rule), verbatim
    a_end = a.end.latest if a.end is not None else (a.start.latest if a.start else None)
    return a_end is not None and b.start is not None and a_end <= b.start.earliest


def tri(f, a, b):
    return True if f(a, b) else False if f(b, a) else None


def check_before(wm, key, rule):
    fx, _, (w, _, as_of, p), (d, e) = key
    acc = {x: accounts(wm, w, x, dt(as_of), p) for x in (d, e)}
    A, B = acc[d], acc[e]
    old, new = OLD[json.dumps(key)], NEW[json.dumps(key)]
    if not A or not B:
        return False, "a side has no admissible account"
    if rule == "36a":
        trigger = any(x.end_basis != "stated" for x in (A[0], B[0]))
        ok = trigger and old in {tri(old_cb, a, b) for a in A for b in B} and new == tri(occurrence_precedes, A[0], B[0])
        return ok, f"kinds {A[0].end_basis}/{B[0].end_basis}, accounts {len(A)}/{len(B)}"
    if rule == "36c":
        ok = has_empty(A + B) and new is None and new == precedes_across(A, B) and old is not None
        return ok, f"empty {has_empty(A)}/{has_empty(B)}, accounts {len(A)}/{len(B)}"
    trigger = len(A) > 1 or len(B) > 1
    ok = trigger and new == precedes_across(A, B) and old in {tri(occurrence_precedes, a, b) for a in A for b in B}
    return ok, f"accounts {len(A)}/{len(B)}"


def accounts(wm, w, d, as_of, p):
    return sorted((a for a in wm._load(w, as_of, types=["event"], perspective=p).values()
                   if a.content == d and a.polarity and usable(a, p, as_of)), key=lambda a: a.id)


def timing_of(wm, w, ev, as_of, p, early, late):
    return b_time_across([occurrence_start(a) for a in accounts(wm, w, ev, as_of, p)], early, late)


def why_changed(wm, w, ev, as_of, p, rule):
    accs = accounts(wm, w, ev, as_of, p)
    return has_empty(accs) if rule == "36c" else len(accs) >= 2


def check_explain(wm, key, rule="36b"):
    fx, _, (w, t, as_of, p), _ = key
    old, new = OLD[json.dumps(key)], NEW[json.dumps(key)]
    view = lambda ans: {(lst, e["event"]): e.get("timing") for lst in ("initiated_by", "alternatives")
                        for e in ans.get(lst, [])}
    o, n = view(old), view(new)
    for (lst, ev), tm in n.items():
        if tm != timing_of(wm, w, ev, dt(as_of), p, dt(t), dt(t)):
            return False, f"{ev}: timing {tm} is not the across-accounts timing"
    changed = {ev for k in set(o) | set(n) if o.get(k, "-") != n.get(k, "-") for ev in [k[1]]}
    for ev in changed:
        if (k := ("initiated_by", ev)) not in n and ("alternatives", ev) not in n:
            if timing_of(wm, w, ev, dt(as_of), p, dt(t), dt(t)) is not None:
                return False, f"{ev} dropped but not excluded under every account"
        if not why_changed(wm, w, ev, dt(as_of), p, rule):
            return False, f"{ev} changed without {'an empty account' if rule == '36c' else 'several accounts'}"
    return True, f"events {sorted(changed)}"


def check_changes(wm, key, rule="36b"):
    fx, _, (w, _, as_of, p), _ = key
    old, new = OLD[json.dumps(key)], NEW[json.dumps(key)]

    def view(ans):
        out = {}
        for side in ("began", "ended"):
            for i, item in enumerate(ans.get(side, [])):
                for e in item.get("claimed_events", []):
                    out[(side, i, tuple(item["window"]), e["event"])] = e["timing"]
        return out
    o, n = view(old), view(new)
    for (side, i, (early, late), ev), tm in n.items():
        if tm != timing_of(wm, w, ev, dt(as_of), p, dt(early), dt(late)):
            return False, f"{ev}: timing {tm} is not the across-accounts timing"
    for k in set(o) | set(n):
        if o.get(k, "-") != n.get(k, "-") and not why_changed(wm, w, k[3], dt(as_of), p, rule):
            return False, f"{k[3]} changed without the part's trigger"
    return True, "claimed-event timing across accounts"


def check_effects(wm, key, rule="36b"):
    fx, _, (w, t, as_of, p), ev = key
    new = NEW[json.dumps(key)]
    accs = accounts(wm, w, ev, dt(as_of), p)
    for entry in new:
        for tr in entry.get("transitions", []):
            if tr["timing"] != b_time_across([occurrence_start(a) for a in accs], dt(tr["window"][0]), dt(tr["window"][1])):
                return False, "transition timing is not the across-accounts timing"
        if entry.get("state"):
            want = any(tr["category"] == "world-state" and tr["timing"] == "consistent"
                       and dt(tr["window"][1]) <= dt(t) for tr in entry["transitions"])
            if entry["state"]["accepted_change"] != want:
                return False, "accepted_change does not follow the transitions"
        if len(entry.get("usable_accounts", [])) != len(accs):
            return False, "usable_accounts is not every admissible account"
    old = OLD[json.dumps(key)]
    strip = lambda ans: [{k: v for k, v in x.items() if k != "usable_accounts"} for x in ans]
    if strip(old) != strip(new) and not (has_empty(accs) if rule == "36c" else len(accs) >= 2):
        return False, "changed beyond usable_accounts without the part's trigger"
    return True, f"accounts {len(accs)}"


rows = [r for r in ATTR["rows"] if r["attribution"].startswith("CHECK")]
by_fx = {}
for r in rows:
    by_fx.setdefault(r["answer"][0], []).append(r)
res, counts = [], {}
for fx_id, rs in sorted(by_fx.items()):
    L = load(FX[fx_id])
    try:
        for r in rs:
            k, reader = r["answer"], r["answer"][1]
            rule = "36a" if "36-A" in r["attribution"] else "36c" if "36-C" in r["attribution"] else "36b"
            if reader == "before":
                ok, why = check_before(L.wm, k, rule)
            elif reader == "explain":
                ok, why = check_explain(L.wm, k, rule)
            elif reader == "changes":
                ok, why = check_changes(L.wm, k, rule)
            elif reader == "effects_of":
                ok, why = check_effects(L.wm, k, rule)
            else:
                ok, why = False, "no check for this reader"
            verdict = ("confirmed " if ok else "UNEXPLAINED ") + r["attribution"][6:]
            counts[verdict] = counts.get(verdict, 0) + 1
            res.append({"answer": k, "verdict": verdict, "why": why})
    finally:
        drop(L)
json.dump({"checked": len(rows), "counts": counts, "rows": res}, open(sys.argv[5], "w"), indent=1, default=str)
print(json.dumps({"checked": len(rows), "counts": counts}))
sys.exit(1 if any(v.startswith("UNEXPLAINED") for v in counts) else 0)
