"""LABS-1.080 D: recursion cost and memory (parts closure) on the CRASH server: the audit's parts_at exhausted the lab
server's 2.5 GB cap on a 31-node tree (INCIDENTS.md #4).

    B0_PERF_SERVER=crash uv run --offline python -I native/perf/rc_recursion.py [--parts 3 7 15 31 63] [--reps 5]

gen.py worlds (production writers): 10 things, history 3, conflict 0.3, a binary part-of tree of N nodes. Question:
parts(m0) at T1 for system, now. Forms: production wm.parts; parts_at (audit: edge judged by `judged` in both
disjunction branches); parts_at1 (tally judgement, still in both branches); parts_at2 (edge judged once, then branch);
parts_atd (parts_at2 with a depth bound = tree depth); rows (deciding rows for every part-of content, closure in the
client). Server memory sampled every 0.5 s during each form (docker stats; peak minus start reported).
A form that fails (server dies) is recorded and not run at larger sizes; the crash server is restarted.
Writes data/rc_recursion.json.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import lib  # noqa: E402
import gen  # noqa: E402
from compare import closure_from_rows  # noqa: E402

DOCKER = str(Path("~/.docker/bin/docker").expanduser())


def restart_crash():
    assert lib.SERVER == "crash"
    subprocess.run([DOCKER, "start", "wm-e3-crash"], capture_output=True)
    for _ in range(60):
        try:
            lib.driver().databases.all()
            return
        except Exception:
            time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", type=int, nargs="+", default=[3, 7, 15, 31, 63])
    ap.add_argument("--out", default="rc_recursion.json")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--cap-ms", type=float, default=60000)
    a = ap.parse_args()
    assert lib.SERVER == "crash"
    drv = lib.driver()
    db = "b0-perf-rec"
    dead = {}
    out = []
    S = '$w isa world, has wm-id "w"; $p isa social-object, has wm-id "system";'
    K, T = "9999-01-01T00:00:00Z", "2026-01-01T01:00:00Z"
    for n in a.parts:
        info = gen.build(drv, db, things=10, history=3, conflict=0.3, perspectives=0, idchain=0, parts=n)
        for f in ("audit.tql", "tally.tql"):
            lib.define(drv, db, (HERE / "variants" / f).read_text())
        wm = info["wm"]
        depth = int(math.log2(n + 1))
        exp = tuple(sorted(wm.parts("w", "m0", gen.h(1))))
        xs = []
        for _ in range(a.reps):
            t0 = time.perf_counter()
            wm.parts("w", "m0", gen.h(1))
            xs.append((time.perf_counter() - t0) * 1000)
        rec = {"parts": n, "depth": depth, "reached": len(exp), "forms": {"production": {"ms": lib.stats(xs)}}}
        X = '$u isa physical-object, has wm-id "m0";'
        forms = {
            "parts_at (audit)": f"match {S} {X} let $y in parts_at($u, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;",
            "parts_at1 (tally, both branches)": f"match {S} {X} let $y in parts_at1($u, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;",
            "parts_at2 (judged once)": f"match {S} {X} let $y in parts_at2($u, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;",
            "parts_atd (bounded depth)": f"match {S} {X} let $y in parts_atd($u, $w, $p, {K}, {T}, {depth}); $y has wm-id $yid; select $yid;",
            "rows + client closure": f"match {S} $c isa part-of (whole: $u, part: $v); $u has wm-id $uid; $v has wm-id $vid; let $a, $vv in deciding($c, $w, $p, {K}, {T}); select $c, $uid, $vid, $vv;",
        }
        for name, text in forms.items():
            if name in dead:
                rec["forms"][name] = {"skipped": dead[name]}
                continue
            try:
                with lib.MemWatch(0.5) as mem:
                    r, first, _ = lib.native_rows(drv, db, text)
                got = closure_from_rows(r, "m0") if name.startswith("rows") else tuple(sorted({x["yid"] for x in r}))
                xs = []
                if first < a.cap_ms:
                    xs = [lib.native_rows(drv, db, text)[1] for _ in range(a.reps)]
                else:
                    dead[name] = f"first call {first:.0f} ms at {n} parts"
                rec["forms"][name] = {"first_ms": round(first, 1), "ms": lib.stats(xs), "correct": got == exp,
                                      "mem_start_mib": mem.start, "mem_peak_mib": mem.peak,
                                      "mem_growth_mib": round(mem.peak - mem.start, 1) if mem.samples else None}
            except Exception as e:
                rec["forms"][name] = {"failed": " ".join(str(e).split())[:300]}
                dead[name] = f"server failure at {n} parts"
                st = subprocess.run([DOCKER, "inspect", "-f", "{{.State.ExitCode}} {{.State.OOMKilled}}", "wm-e3-crash"],
                                    capture_output=True, text=True).stdout.strip()
                rec["forms"][name]["server_state"] = st
                lib.log(f"  {name} FAILED at {n}: {st}")
                restart_crash()
                rec["forms"][name]["restart_settle_s"] = lib.SETTLE_S
                time.sleep(lib.SETTLE_S)     # no timed measurement within a minute of a restart
                drv = lib.driver()
                info = gen.build(drv, db, things=10, history=3, conflict=0.3, perspectives=0, idchain=0, parts=n)
                for f in ("audit.tql", "tally.tql"):
                    lib.define(drv, db, (HERE / "variants" / f).read_text())
        out.append(rec)
        lib.log(n, {k: (v.get("ms", {}).get("p50"), v.get("mem_growth_mib"), v.get("correct"), v.get("failed", "")[:40])
                    for k, v in rec["forms"].items()})
        (HERE / "data" / a.out).write_text(json.dumps(out, indent=1) + "\n")
    lib.drop(drv, db)


if __name__ == "__main__":
    main()
