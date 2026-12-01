"""DI-25 (LABS-1.070): a spatial sweep of the reference databases, supplementing the 106,752-answer reference set.

The reference snapshot (pre_e_b_snapshot.py) calls `poses` and complete `transform_between` searches but never
`where`, and never a truncated search, so it cannot show a DI-25 change. This sweep reads the same kept databases
with the same enumeration (worlds, time grid, attester perspectives, an earlier knowledge time):

- `where(world, thing, frame, t)` for every positioned thing and every frame, for the system perspective, each
  attester's perspective, and the earlier knowledge time;
- `transform_between(world, f1, f2, t, limit)` for every ordered frame pair and limit in (None, 1, 2, 3), so that
  truncated searches are exercised (C2).

Nothing is written. Compare two sweeps (two code versions on the same database) with --compare.

    uv run --offline python -I probes/di25_spatial_sweep.py <checkout> --db <database> --out FILE [--times 5]
    uv run --offline python -I probes/di25_spatial_sweep.py <checkout> --compare BEFORE AFTER
"""

import argparse
import dataclasses
import enum
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--db")
ap.add_argument("--out")
ap.add_argument("--times", type=int, default=5)
ap.add_argument("--compare", nargs=2)
a = ap.parse_args()


def classify(before, after):
    """Attribute every changed answer field to the DI-25 semantics, or mark it unexpected."""
    old, new = json.loads(Path(before).read_text())["answers"], json.loads(Path(after).read_text())["answers"]
    assert old.keys() == new.keys(), "different sweeps"
    counts, examples, unexpected = Counter(), defaultdict(list), []
    by_reader = Counter()
    for k in old:
        x, y = old[k], new[k]
        if x == y:
            continue
        reader = json.loads(k)[2]
        by_reader[reader] += 1
        kinds = set()
        if reader == "transform_between":
            if (x.get("status"), y.get("status")) == ("UNKNOWN", "DISPUTED") and x["search"]["truncated"] \
                    and y["transform"] is None and x["transform"] is not None \
                    and any(s["disputed"] for s in y["chain"]) \
                    and {kk: v for kk, v in x.items() if kk not in ("status", "transform", "reason")} == \
                    {kk: v for kk, v in y.items() if kk not in ("status", "transform", "reason")}:
                kinds = {"C2 status UNKNOWN -> DISPUTED (truncated, disputed transform reached)",
                         "C2 transform suppressed"}
        else:                                                    # where
            ok = True
            if len(x["candidates"]) != len(y["candidates"]):
                ok = False
            for c, d in zip(x["candidates"], y["candidates"]):
                if c == d:
                    continue
                diff = {kk for kk in set(c) | set(d) if c.get(kk) != d.get(kk)}
                premise = d.get("reason") == "the position premise is disputed" or (
                    d["status"] == "DISPUTED" and d["rule"] is None and not d["direct"])
                if premise and diff <= {"status", "rule", "reason"} and d["status"] == "DISPUTED":
                    kinds.add(f"C1 candidate status {c['status']} -> DISPUTED (disputed position premise)")
                    if c.get("rule") and not d.get("rule"):
                        kinds.add("C1 derivation suppressed (rule -> None)" + ("" if d.get("x") is not None else
                                                                             ", no position"))
                elif diff <= {"status", "reason", "x", "y", "z", "orientation"} and c["status"] == "UNKNOWN" \
                        and d["status"] == "DISPUTED" and d.get("x") is None and any(s["disputed"] for s in d["chain"]):
                    kinds.add("C2 candidate UNKNOWN -> DISPUTED, transform (position) suppressed")
                else:
                    ok = False
            rest = {kk for kk in set(x) | set(y) if kk != "candidates" and x.get(kk) != y.get(kk)}
            if rest - {"status"}:
                ok = False
            elif "status" in rest:
                if y["status"] == "DISPUTED" and kinds:
                    kinds.add(f"answer status {x['status']} -> DISPUTED")
                else:
                    ok = False
            if not ok:
                kinds = set()
        if not kinds:
            unexpected.append(k)
        for kind in kinds:
            counts[kind] += 1
            if len(examples[kind]) < 3:
                examples[kind].append(k)
    print(json.dumps({"answers": len(old), "changed": sum(by_reader.values()), "changed_by_reader": by_reader,
                      "attributed": counts, "examples": examples, "unexpected": unexpected}, indent=1))


if a.compare:
    classify(*a.compare)
    sys.exit(0)

sys.path.insert(0, str(Path(a.checkout).resolve() / "src"))
from worldmodel import WorldModel, connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402


def norm(x):
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {f.name: norm(getattr(x, f.name)) for f in dataclasses.fields(x)}
    if isinstance(x, enum.Enum):
        return x.name
    if isinstance(x, (datetime, date)):
        return x.isoformat()
    if isinstance(x, dict):
        return {str(k): norm(v) for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))}
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted((norm(v) for v in x), key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(x, (str, int, float, bool)) or x is None:
        return x
    if hasattr(x, "__dict__"):
        return {k: norm(v) for k, v in sorted(vars(x).items()) if not k.startswith("_")}
    return repr(x)


driver = connect()
wm = WorldModel(driver, a.db, selective=os.environ.get("WM_SELECTIVE", "1") != "0")
out, t0 = {}, time.perf_counter()


def call(key, fn, *args, **kw):
    try:
        out[json.dumps(key)] = norm(fn(*args, **kw))
    except Exception as e:
        out[json.dumps(key)] = {"error": f"{type(e).__name__}: {e}"}


with wm._reading() as tx:
    worlds = sorted({q.opt(r, "id") for r in q.rows(tx, "match $w isa world, has wm-id $id;")})
for w in worlds:
    atts = wm.visible(w)
    ids = sorted({x for at in atts.values() for v in at.roles.values() for x in v})
    with wm._reading() as tx:
        kinds = wm._kinds_of(tx, ids)
    bounds = sorted({x for at in atts.values() for win in (at.start, at.end) if win is not None
                     for x in (win.earliest, win.latest) if x is not None})
    near = sorted({b for x in bounds for b in (x, x - timedelta(seconds=1))})
    times = sorted({near[round(i * (len(near) - 1) / max(1, a.times - 1))] for i in range(a.times)}) if near else []
    attesters = sorted({at.attester for at in atts.values()} - {"system"})
    knowledge = sorted({at.recorded_at for at in atts.values() if at.recorded_at is not None})
    early = knowledge[len(knowledge) // 2] if knowledge else None
    frames = [x for x in ids if kinds.get(x) and wm.is_a(kinds[x], "spatial-frame")]
    positioned = sorted({p for at in atts.values() if wm.is_a(at.ctype, "positioned-in")
                         for p in at.roles.get("positioned", [])})
    for t in times:
        T = t.isoformat()
        for thing in positioned:
            for f in frames:
                call((w, T, "where", thing, f), wm.where, w, thing, f, t)
                for p in attesters:
                    call((w, T, "where", thing, f, "@" + p), wm.where, w, thing, f, t, perspective=p)
                if early is not None:
                    call((w, T, "where", thing, f, "@as_of"), wm.where, w, thing, f, t, as_of=early)
        for f1 in frames:
            for f2 in frames:
                if f1 != f2:
                    for limit in (None, 1, 2, 3):
                        call((w, T, "transform_between", f1, f2, str(limit)), wm.transform_between, w, f1, f2, t,
                             limit=limit)
    print(f"{w}: {len(positioned)} positioned, {len(frames)} frames, {len(times)} times", file=sys.stderr, flush=True)

Path(a.out).write_text(json.dumps({"database": a.db, "worlds": worlds, "times": a.times, "calls": len(out),
                                   "seconds": round(time.perf_counter() - t0, 1), "answers": out},
                                  indent=0, sort_keys=True))
print(f"{len(out)} answers in {time.perf_counter() - t0:.0f} s -> {a.out}", file=sys.stderr)
driver.close()
