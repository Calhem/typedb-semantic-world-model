"""DI-35 / DI-36 (LABS-1.075 item 110): the causal sweep extended with the readers DI-28's sweep does not call and with
temporal cases. `probes/di28_causal_sweep.py` calls `causes_of` and `effects_of`; this one calls, in the same contexts:

- `explain` on the outcome of every effect claim, at a spread of valid times;
- `changes` on every player of those outcomes, over each window between consecutive spread times, a window before
  the first, and an empty window (t1 = t2);
- `before` on every ordered pair of descriptions, and `interval` on every description (both are valid-time free, so
  they are called once per world, knowledge-time mark and perspective).

    python -I probes/di35_temporal_sweep.py CHECKOUT --out OUT.json [--paths selective,full]

The fixtures are every E2 and supplemental fixture that states an account or an effect claim (accounts are what the
temporal readers order). Disposable databases (wm-eval-*) only, each dropped afterwards. An error is recorded as an
answer. `CHECKOUT` may be any revision: only readers that exist since Stage B are called, so a sweep of an earlier
revision is comparable with a later one answer by answer.
"""

import argparse
import json
import sys
import time
from datetime import timedelta
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--out", required=True)
ap.add_argument("--paths", default="selective,full")
a = ap.parse_args()
CO = Path(a.checkout).resolve()
sys.path[:0] = [str(CO / "src"), str(CO)]

from evaluation.loader import T, drop, load  # noqa: E402
from evaluation.e2.values import normalise  # noqa: E402

DESC_OPS = ("account", "record_event", "act_in_office", "replace_part", "take_sample")
MAX_DESCS, MAX_SUBJECTS = 10, 6


def fixtures():
    out = []
    for d in ("benchmark/e2/fixtures", "benchmark/e2s/fixtures"):
        for p in sorted((CO / d).glob("*.json")):
            fx = json.loads(p.read_text())
            if any(s.get("op") in DESC_OPS + ("claim_effect",) for s in fx["steps"]):
                out.append(fx)
    return out


def times_of(fx):
    specs = set()
    for s in fx["steps"]:
        for k in ("start", "end", "at", "branch_at"):
            v = s.get(k)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and x.startswith("T"):
                    specs.add(x)
    ts = sorted({T(x) for x in specs} | {T("T15"), T("T20")})
    if len(ts) > 6:
        ts = sorted({ts[round(i * (len(ts) - 1) / 5)] for i in range(6)})
    return ts


def iso(x):
    return x.isoformat() if x is not None else None


def call(f):
    try:
        return normalise(f())
    except Exception as e:                                 # an error is an answer too
        return {"error": f"{type(e).__name__}: {e}"}


answers, agree = {}, {"compared": 0, "different": []}
paths = a.paths.split(",")
t0 = time.perf_counter()
for fx in fixtures():
    steps = fx["steps"]
    worlds = [s["id"] for s in steps if s.get("op") == "world"]
    descs = sorted({s["id"] for s in steps if s.get("op") in DESC_OPS})[:MAX_DESCS]
    outcomes = []
    for s in steps:
        if s.get("op") == "claim_effect":
            o = (s["type"], json.dumps(s["roles"], sort_keys=True))
            if o not in outcomes:
                outcomes.append(o)
    subjects = sorted({x for _, r in outcomes for v in json.loads(r).values()
                       for x in (v if isinstance(v, list) else [v])})[:MAX_SUBJECTS]
    persps = ["system"] + sorted({s["attester"] for s in steps if s.get("attester") not in (None, "system")})[:3]
    ts = times_of(fx)
    windows = ([(ts[0] - timedelta(days=1), ts[0])] + [(ts[i - 1], ts[i]) for i in range(1, len(ts))]
               + [(ts[len(ts) // 2], ts[len(ts) // 2])])
    L = load(fx)
    try:
        wm = L.wm
        marks = [None] + sorted(L.marks.values())
        for w in worlds:
            for as_of in marks:
                for p in persps:
                    kw = {"as_of": as_of, "perspective": p}
                    per_path = {}
                    for path in paths:
                        wm.selective = path == "selective"
                        got = {}
                        ctx = [w, None, iso(as_of), p]
                        for d in descs:
                            got[json.dumps([fx["id"], "interval", ctx, d])] = call(
                                lambda: wm.interval(w, d, **kw)[:2] if wm.interval(w, d, **kw) else None)
                            for e in descs:
                                if e != d:
                                    got[json.dumps([fx["id"], "before", ctx, [d, e]])] = call(
                                        lambda: wm.before(w, d, e, **kw))
                        for t in ts:
                            ctx = [w, iso(t), iso(as_of), p]
                            for typ, roles in outcomes:
                                got[json.dumps([fx["id"], "explain", ctx, [typ, json.loads(roles)]])] = call(
                                    lambda: wm.explain(w, typ, json.loads(roles), t, **kw))
                        for t1, t2 in windows:
                            ctx = [w, [iso(t1), iso(t2)], iso(as_of), p]
                            for x in subjects:
                                got[json.dumps([fx["id"], "changes", ctx, x])] = call(
                                    lambda: wm.changes(w, x, t1, t2, **kw))
                        per_path[path] = got
                    first = per_path[paths[0]]
                    answers.update(first)
                    for other in paths[1:]:
                        for k, v in first.items():
                            agree["compared"] += 1
                            if per_path[other][k] != v:
                                agree["different"].append(k)
                    wm.selective = True
    finally:
        drop(L)
    print(f"{fx['id']}: {len(answers)} answers so far, {time.perf_counter() - t0:.0f} s", file=sys.stderr, flush=True)

agree["different"] = agree["different"][:50]
Path(a.out).write_text(json.dumps({"checkout": str(CO.name), "paths": paths, "answers": answers,
                                   "path_agreement": agree}, indent=0, sort_keys=True, default=str))
print(f"{len(answers)} answers, path agreement {agree['compared'] - len(agree['different'])}/{agree['compared']}, "
      f"{time.perf_counter() - t0:.0f} s -> {a.out}", file=sys.stderr)
