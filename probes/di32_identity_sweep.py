"""DI-32/DI-38 (LABS-1.071): the identity sweep, supplementing the reference snapshot and the DI-25 spatial sweep.

Neither asks for a frame mapped into itself (the snapshot asks distinct pairs; the sweep asks f1 != f2), so neither can
show K1-K3. This reads the same kept databases with the same enumeration as probes/di25_spatial_sweep.py (worlds,
time grid, attester perspectives, an earlier knowledge time) and asks transform_between(f, f) for every frame, plus
an id that names nothing stored (an absent frame). Nothing is written. Compare two runs with probes/di32_attribute.py.

    uv run --offline python -I probes/di32_identity_sweep.py <checkout> --db <database> --out FILE [--times 5]
"""

import argparse
import dataclasses
import enum
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--db", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--times", type=int, default=5)
a = ap.parse_args()

sys.path.insert(0, str(Path(a.checkout).resolve() / "src"))
from worldmodel import WorldModel, connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402

ABSENT = "no-such-frame-di32"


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
    all_frames = sorted({q.opt(r, "id") for r in q.rows(tx, "match $f isa spatial-frame, has wm-id $id;")})
for w in worlds:
    atts = wm.visible(w)
    bounds = sorted({x for at in atts.values() for win in (at.start, at.end) if win is not None
                     for x in (win.earliest, win.latest) if x is not None})
    near = sorted({b for x in bounds for b in (x, x - timedelta(seconds=1))})
    times = sorted({near[round(i * (len(near) - 1) / max(1, a.times - 1))] for i in range(a.times)}) if near else []
    attesters = sorted({at.attester for at in atts.values()} - {"system"})
    knowledge = sorted({at.recorded_at for at in atts.values() if at.recorded_at is not None})
    early = knowledge[len(knowledge) // 2] if knowledge else None
    for t in times:
        T = t.isoformat()
        for f in all_frames + [ABSENT]:
            call((w, T, "transform_between", f, f), wm.transform_between, w, f, f, t)
            for p in attesters:
                call((w, T, "transform_between", f, f, "@" + p), wm.transform_between, w, f, f, t, perspective=p)
            if early is not None:
                call((w, T, "transform_between", f, f, "@as_of"), wm.transform_between, w, f, f, t, as_of=early)
    print(f"{w}: {len(all_frames)} frames (database-wide), {len(times)} times, {len(attesters)} attesters",
          file=sys.stderr, flush=True)

Path(a.out).write_text(json.dumps({"database": a.db, "worlds": worlds, "times": a.times, "calls": len(out),
                                   "seconds": round(time.perf_counter() - t0, 1), "answers": out},
                                  indent=0, sort_keys=True))
print(f"{len(out)} answers in {time.perf_counter() - t0:.0f} s -> {a.out}", file=sys.stderr)
driver.close()
