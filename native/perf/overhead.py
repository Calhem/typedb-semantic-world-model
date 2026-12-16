"""LABS-1.080 D: separate fixed per-call overhead (driver, HTTP, transaction) and query planning/compilation from engine
execution.

    uv run --offline python -I native/perf/overhead.py

1. Trivial-query baselines (200 reps each): open+close a read transaction; trivial query in an open transaction;
   trivial query including its own transaction (driver); trivial query over HTTP (one-shot transaction); a one-row
   indexed lookup (driver and HTTP).
2. First-run vs warm (planning/compilation): in a fresh database with the native libraries just defined, the first
   query that uses a function, the same text again, the same shape with other literals, a `given`-parameterised form
   is not available over HTTP so the driver is used; then the effect of a schema change (defining one unrelated
   function) on the next run. Run for a cheap function query (slot_values1) and an expensive one (parts_at).
Writes data/overhead.json.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import lib  # noqa: E402
import gen  # noqa: E402

REPS = 200


def timed(fn, reps=REPS):
    xs = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t0) * 1000)
    return lib.stats(xs)


def main():
    drv = lib.driver()
    http = lib.Http()
    db = "b0-perf-overhead"
    info = gen.build(drv, db, things=20, history=3, idchain=4, parts=15)
    out = {"baselines": {}, "first_vs_warm": {}}
    B = out["baselines"]

    def tx_only():
        with drv.transaction(db, lib.READ):
            pass
    B["driver: open+close read tx"] = timed(tx_only)
    with drv.transaction(db, lib.READ) as tx:
        def q_in_tx():
            list(tx.query("match let $x = 1;").resolve().as_concept_rows())
        B["driver: trivial query in open tx"] = timed(q_in_tx)
    B["driver: trivial query with own tx"] = timed(lambda: lib.native_rows(drv, db, "match let $x = 1;"))
    B["http: trivial query (one-shot tx)"] = timed(lambda: http.query(db, "match let $x = 1;"))
    look = 'match $x isa physical-object, has wm-id "x3";'
    B["driver: one-row wm-id lookup with own tx"] = timed(lambda: lib.native_rows(drv, db, look))
    B["http: one-row wm-id lookup"] = timed(lambda: http.query(db, look))
    st, body, ms, nbytes = http.query(db, look)
    out["http_response_keys"] = sorted(body) if isinstance(body, dict) else str(body)[:200]
    out["http_lookup_bytes"] = nbytes

    # first run vs warm
    lib.define(drv, db, (HERE / "variants" / "audit.tql").read_text())
    lib.define(drv, db, (HERE / "variants" / "tally.tql").read_text())
    H = '$w isa world, has wm-id "w"; $p isa social-object, has wm-id "system";'
    shapes = {
        "slot_values1": lambda x, t: f'match {H} $x isa physical-object, has wm-id "{x}"; '
                                     f'let $pl, $j in slot_values1($x, $w, $p, 9999-01-01T00:00:00Z, {t});',
        "parts_at (audit)": lambda x, t: f'match {H} $x isa physical-object, has wm-id "{x}"; '
                                         f'let $y in parts_at($x, $w, $p, 9999-01-01T00:00:00Z, {t});',
        "same_class (audit)": lambda x, t: f'match {H} $x isa physical-object, has wm-id "{x}"; '
                                           f'let $y in same_class($x, $w, $p, 9999-01-01T00:00:00Z);',
    }
    subj = {"slot_values1": ("x1", "x2"), "parts_at (audit)": ("m0", "m1"), "same_class (audit)": ("a0", "a1")}
    F = out["first_vs_warm"]
    for name, shape in shapes.items():
        a, b = subj[name]
        t1, t2 = "2026-01-01T01:00:00Z", "2026-01-01T05:00:00Z"
        r = {}
        r["1 first run after define"] = lib.native_rows(drv, db, shape(a, t1))[1]
        r["2 same text again"] = lib.native_rows(drv, db, shape(a, t1))[1]
        r["3 same text, 10 more (p50)"] = lib.stats([lib.native_rows(drv, db, shape(a, t1))[1] for _ in range(10)])["p50"]
        r["4 other literals (new text)"] = lib.native_rows(drv, db, shape(b, t2))[1]
        r["5 other literals again"] = lib.native_rows(drv, db, shape(b, t2))[1]
        lib.define(drv, db, f"define fun unrelated_{len(F)}($x: particular) -> {{ particular }}: match $x isa particular;"
                            f" return {{ $x }};")
        r["6 first run after an unrelated schema change"] = lib.native_rows(drv, db, shape(a, t1))[1]
        r["7 again"] = lib.native_rows(drv, db, shape(a, t1))[1]
        F[name] = {k: round(v, 1) for k, v in r.items()}
        lib.log(name, F[name])
    for k, v in B.items():
        lib.log(k, v)
    (HERE / "data" / "overhead.json").write_text(json.dumps(out, indent=1) + "\n")
    lib.drop(drv, db)


def _main_watched():
    load0 = lib.load_average()
    with lib.MemWatch(every=2.0) as mem:
        main()
    lib.log(f"RUN-ENV load_start {load0} load_end {lib.load_average()} server_mem_start_mib {mem.start} "
            f"server_mem_peak_mib {mem.peak}")


if __name__ == "__main__":
    _main_watched()
