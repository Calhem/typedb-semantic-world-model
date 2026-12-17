"""Where the server's memory goes. Needs the throwaway server with the heap probe of the TypeDB handover
(docs/typedb-engineering/handover/repro/TL-P-6/heap: heapprobe.c, start.sh; container wm-e3-heap).

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1739 NATIVE_HTTP=http://127.0.0.1:8010 CONTAINER=wm-e3-heap [B1_BUILD=shared] \\
        uv run --offline python native/b1/harness/memory.py [--minutes 60]

Four figures, in MB, at every step:
- live:     allocated and not freed, by glibc's own count (mallinfo2). Anything that leaks shows here.
- kept:     freed by the server but kept by the allocator for reuse. Harmless, and reused by the next query.
- resident: what the container is charged for (cgroup anon): live, most of kept, and memory glibc does not manage.
- trimmed:  resident after malloc_trim(0), which hands `kept` back: the floor the server could return to.
Writes results/memory-<build>.json."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
ROOT = B1.parents[1]
sys.path[:0] = [str(B1 / "harness"), str(B1), str(ROOT), str(ROOT / "src")]
import databases  # noqa: E402
import differential as DF  # noqa: E402
import stability as ST  # noqa: E402

WORLDS = "nx-lineage,e2-x-slot-1,nx-random-1,nx-random-2,nx-identity-10,org-offices,conf-location,id-4,x-reorg,temp-6,world-nested"


def heap(trim=False):
    cmd = ("unset LD_PRELOAD; rm -f /tmp/heap.out; touch /tmp/heap.%s; i=0; while [ ! -f /tmp/heap.out ] && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); "
           "done; cat /tmp/heap.out; grep '^anon ' /sys/fs/cgroup/memory.stat") % ("trim" if trim else "stat")
    o = ST.docker("exec", ST.BOX, "sh", "-c", cmd)
    last = [x for x in o.splitlines() if "in_use=" in x][-1]
    mb = lambda k, s: round(int(re.search(k + r"[= ](\d+)", s)[1]) / 1e6, 1)                  # noqa: E731
    first = o.splitlines()[0]
    return {"live": mb("in_use", first), "kept": mb("free_kept", first), **({"trimmed": mb("anon", o)} if trim else {"resident": mb("anon", o)}),
            **({"live_after_trim": mb("in_use", last)} if trim else {})}


def main():
    databases.guard()
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=60)
    a = ap.parse_args()
    out = {"build": os.environ.get("B1_BUILD", "canonical"), "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "before": ST.state(), "steps": []}

    def rec(step, trim=False, **kw):
        r = {"step": step, **kw, **heap()}
        if trim:
            r.update(heap(True))
        out["steps"].append(r)
        print(json.dumps(r), flush=True)
        return r
    ids = WORLDS.split(",")
    rec("server started", True)
    dbs, qs = ST.prepare(ids)
    rec("worlds loaded, production answers recorded", True, databases=len(ids))
    c, ns, wrong = ST.client(), {}, 0
    for i in ids:
        DF.install(c, dbs[i])
        ns[i] = DF.native(c, dbs[i])
    rec("library installed in every database", True)

    # 1. the memory one question needs, by kind: resident after one run that starts from a trimmed heap
    peaks = []
    for i in ids:
        for q in ST.pick(qs[i]):
            wrong += ST.wrong(ns[i], q)                       # first execution: plan compiled
            t = heap(True)
            wrong += ST.wrong(ns[i], q)
            h = heap()
            peaks.append({"fixture": i, "type": q["type"], "kind": ST.kind(q), "needs": round(h["resident"] - t["trimmed"], 1), "left_live": round(h["live"] - t["live_after_trim"], 2)})
    out["peak_per_question"] = sorted(peaks, key=lambda p: -p["needs"])
    print("largest", out["peak_per_question"][:3], flush=True)
    rec("every kind of question asked twice", True, kinds=len(peaks))

    # 2. one question text, many times: growth that follows the number of executions
    i, q = ids[0], qs[ids[0]][0]
    for n in (500, 500, 1000, 2000):
        for _ in range(n):
            wrong += ST.wrong(ns[i], q)
        rec("one question repeated", True, more=n)

    # 3. many question texts: growth that follows the number of different queries (parse, translation and plan caches)
    todo, seen = [(i, q) for i in ids for q in qs[i]], 0
    for i, q in todo:
        wrong += ST.wrong(ns[i], q)
        seen += 1
        if seen % 150 == 0 or seen == len(todo):
            rec("new question texts", True, texts=seen)

    # 4. the whole mix over and over: a leak would raise live memory from pass to pass
    t0, wall, done, n = time.monotonic(), time.time(), 0, 0
    while time.monotonic() - t0 < a.minutes * 60:
        for i, q in todo:
            wrong += ST.wrong(ns[i], q)
            done += 1
        n += 1
        rec("whole mix again", n % 5 == 0, passes=n, judgements=done, seconds=round(time.monotonic() - t0))
    rec("end of the long run", True, judgements=done)
    from worldmodel import connect
    drv = connect()
    for i in ids:
        drv.databases.get(dbs[i]["database"]).delete()
    time.sleep(5)
    rec("every database deleted", True)
    out.update(judgements=done, wrong=wrong, slept_s=round(time.time() - wall - (time.monotonic() - t0)), after=ST.state(), panics=ST.panics(out["start"]),
               end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    (B1 / f"results/memory-{out['build']}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("steps", "peak_per_question")}))


if __name__ == "__main__":
    main()
