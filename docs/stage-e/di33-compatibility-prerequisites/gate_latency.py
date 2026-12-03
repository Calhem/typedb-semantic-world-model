"""LABS-1.072: what the compatibility gate costs. Read-only on a kept database (default wm-probe-stage-e).

    uv run --offline python -I gate_latency.py <checkout> [--db NAME] [--reps N]

Reports (1) the time of one assessment (its own read transaction: the type lists and the module records), median and
p95 over N repetitions; (2) how many assessments a sequence of reader operations on one instance causes, counted by
wrapping compatibility.assess: the gate is expected to assess once per instance, never per reader operation; and
(3) the reader time of that sequence with the gate as shipped against the same sequence on an instance whose check is
already satisfied (the per-operation overhead, which should be nil). Timings are indicative (laptop, other load).
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--db", default="wm-probe-stage-e")
ap.add_argument("--reps", type=int, default=50)
a = ap.parse_args()
ROOT = Path(a.checkout).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from typedb.driver import TransactionType  # noqa: E402
from worldmodel import WorldModel, compatibility, connect  # noqa: E402

driver = connect()
try:
    times = []
    for _ in range(a.reps):
        t0 = time.perf_counter()
        with driver.transaction(a.db, TransactionType.READ) as tx:
            state = compatibility.assess(tx, a.db).state
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()

    calls = {"n": 0}
    real = compatibility.assess

    def counted(tx, database):
        calls["n"] += 1
        return real(tx, database)
    compatibility.assess = counted

    def sequence(wm):
        frames = [r for r in ("fr-hall", "fr-gantry", "fr-carriage")]
        worlds = [w for w in ("actual",)]
        n = 0
        t0 = time.perf_counter()
        for _ in range(20):
            for w in worlds:
                for s in frames:
                    for t in frames:
                        try:
                            wm.transform_between(w, s, t, "2026-11-05T12:00:00+00:00")
                        except Exception:
                            pass
                        n += 1
            wm.modules()
            n += 1
        return n, (time.perf_counter() - t0) * 1000

    fresh = WorldModel(driver, a.db)
    ops, gated_ms = sequence(fresh)                     # includes the one assessment of this instance
    assessed = calls["n"]
    ops2, warm_ms = sequence(fresh)                      # the same instance, already checked
    assessed_after = calls["n"] - assessed
    print(json.dumps({"database": a.db, "state": state, "assessment_ms": {
        "median": round(statistics.median(times), 2), "p95": round(times[int(0.95 * (len(times) - 1))], 2),
        "reps": a.reps},
        "reader_operations": ops, "assessments_during_first_sequence": assessed,
        "assessments_during_second_sequence": assessed_after,
        "first_sequence_ms": round(gated_ms, 1), "second_sequence_ms": round(warm_ms, 1)}, indent=1))
finally:
    driver.close()
