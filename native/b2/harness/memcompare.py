"""Comparative concurrency and memory run (LABS-1.085, owner decision 2026-12-21): production, the canonical build
and the shared build under the same workload at 1, 2, 4 and 8 concurrent clients, on a disposable server, with a
monitored stopping threshold below the container's memory limit.

    WM_TYPEDB_ADDRESS=127.0.0.1:<port> CONTAINER=<wm-b2-* container> PYTHONPATH=. \\
        uv run --offline python native/b2/harness/memcompare.py --out NAME [--n N] [--settle S] FIXTURE ...

Workload: the same planned `holds` calls (stress.plan: up to 60 recorded questions per world, production's answer
computed first), the same N calls per level in the same order for every client count and every path. Each answer is
compared with production's planned answer.

Per path and client count: the server is restarted (fresh process, memory released); the clients run; resident
memory is sampled every 0.2 s; then the server is left idle for S seconds and sampled, and the heap probe
(native/b2/heap/heapprobe.c, LD_PRELOAD in the container) reports live heap bytes against freed bytes the allocator
keeps, before and after malloc_trim.

Stopping threshold (never a deliberate out-of-memory kill): above SOFT of the limit the clients stop starting calls
and their connections are closed; above HARD the harness stops the container itself (`docker stop`, a controlled
stop). Either is recorded as `stopped`, and the next level still runs on a restarted server.
Writes native/b2/results/memcompare-NAME.json."""
import argparse
import json
import os
import sys
import threading
import time

import stress as S
from common import RESULTS, guard, pct
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect

SOFT, HARD = 0.80, 0.90
if not S.BOX.startswith("wm-b2-"):
    raise SystemExit("set CONTAINER to a disposable wm-b2-* container with the heap probe")


def cgroup():
    """anon (resident, MB), memory.current (MB) and the limit (MB) of the server's container."""
    o = S.docker("exec", S.BOX, "sh", "-c", "grep '^anon ' /sys/fs/cgroup/memory.stat; cat /sys/fs/cgroup/memory.current "
                 "/sys/fs/cgroup/memory.max")
    p = o.split()
    if len(p) < 4:
        return None
    return {"anon_mb": round(int(p[1]) / 1e6), "current_mb": round(int(p[2]) / 1e6),
            "limit_mb": round(int(p[3]) / 1e6) if p[3].isdigit() else None}


def heap(trim=False):
    """Live heap bytes against freed bytes the allocator keeps (glibc mallinfo2 via the probe), in MB."""
    cmd = ("unset LD_PRELOAD; rm -f /tmp/heap.out; touch /tmp/heap.%s; i=0; while [ ! -f /tmp/heap.out ] && [ $i -lt 100 ];"
           " do sleep 0.1; i=$((i+1)); done; cat /tmp/heap.out") % ("trim" if trim else "stat")
    out = {}
    for line in S.docker("exec", S.BOX, "sh", "-c", cmd).splitlines():
        tag, *kv = line.split()
        d = dict(x.split("=") for x in kv)
        out[tag] = {"live_mb": round(int(d["in_use"]) / 1e6), "kept_free_mb": round(int(d["free_kept"]) / 1e6)}
    return out


def call(path, objs, r, c):
    if path == "production":
        _, _, norm = S.READERS[r]
        return json.dumps(norm(S.READERS[r][0](objs[c["db"]], c), c), sort_keys=True, default=str)
    return S.native_call(objs, r, c)


def objects(path, driver, todo):
    dbs = {c["db"] for _, c, _ in todo}
    if path == "production":
        return {db: WorldModel(driver, db) for db in dbs}
    return {db: NativeReaders(WorldModel(driver, db)) for db in dbs}


def install(build, address, todo):
    os.environ["WM_NATIVE_BUILD"] = build
    drv = connect(address)
    for db in sorted({c["db"] for _, c, _ in todo}):
        NativeReaders(WorldModel(drv, db), build=build).install()
    drv.close()


def level(path, clients, a, todo, address):
    S.docker("restart", S.BOX)
    S.wait_ready(address).close()
    base = cgroup()
    limit = base["limit_mb"]
    out, samples, heaps, lock, wrong = [], [], [], threading.Lock(), []
    stop, done, why = threading.Event(), threading.Event(), []
    drivers = []

    def work(k):
        d = connect(address)
        with lock:
            drivers.append(d)
        objs = objects(path, d, todo)
        for j in range(a.n // clients):
            if stop.is_set():
                return
            r, c, want = todo[(k * 37 + j) % len(todo)]
            s = time.perf_counter()
            try:
                got = call(path, objs, r, c)
                bad = got != want
                with lock:
                    out.append((bad, (time.perf_counter() - s) * 1000))
                    if bad:
                        wrong.append({"fixture": c["fixture"], "question": c.get("q", {}).get("id"),
                                      "after_stop": stop.is_set(), "got": got[:1500], "want": want[:1500]})
            except Exception as e:      # noqa: BLE001 - recorded, never hidden
                with lock:
                    out.append((f"{type(e).__name__}: {str(e)[:120]}", None))
                return

    def watch():
        t0, nh = time.time(), 0
        while not done.is_set():
            m = cgroup()
            if m:
                samples.append([round(time.time() - t0, 1), m["anon_mb"], m["current_mb"]])
                if m["current_mb"] > HARD * limit and "hard" not in why:
                    why.append("hard")
                    stop.set()
                    S.docker("stop", "-t", "5", S.BOX)
                elif m["current_mb"] > SOFT * limit and not stop.is_set():
                    why.append("soft")
                    stop.set()
                    for d in list(drivers):
                        try:
                            d.close()
                        except Exception:      # noqa: BLE001 - closing an interrupted connection
                            pass
                if time.time() - t0 > nh:
                    heaps.append([round(time.time() - t0, 1), heap()])
                    nh += 5
            time.sleep(0.2)
    w = threading.Thread(target=watch)
    w.start()
    s = time.time()
    ts = [threading.Thread(target=work, args=(k,)) for k in range(clients)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    took = time.time() - s
    for d in drivers:
        try:
            d.close()
        except Exception:      # noqa: BLE001
            pass
    after = []
    if "hard" not in why:
        t1 = time.time()
        while time.time() - t1 < a.settle:          # idle: does memory come down, or stay?
            m = cgroup()
            if m:
                after.append([round(time.time() - t1, 1), m["anon_mb"], m["current_mb"]])
            time.sleep(2)
    done.set()
    w.join()
    end_heap = heap(trim=True) if "hard" not in why else None
    if end_heap:
        time.sleep(1)
        end_heap["anon_after_trim_mb"] = (cgroup() or {}).get("anon_mb")
    ms = [m for _, m in out if m is not None]
    st = S.state()
    peak_anon = max((x[1] for x in samples), default=None)
    rec = {"path": path, "clients": clients, "completed": len(ms), "planned": a.n // clients * clients,
           "wrong": sum(x is True for x, _ in out), "wrong_calls": wrong, "failed": [x for x, m in out if m is None][:10],
           "stopped": why[0] if why else None, "seconds": round(took, 1),
           "per_second": round(len(ms) / took, 2) if took else None,
           "p50_ms": pct(ms, .5), "p95_ms": pct(ms, .95), "max_ms": pct(ms, 1),
           "limit_mb": limit, "idle_before_mb": base["anon_mb"], "peak_anon_mb": peak_anon,
           "peak_current_mb": max((x[2] for x in samples), default=None),
           "sustained_anon_mb": pct([x[1] for x in samples[len(samples) // 2:]], .5) if samples else None,
           "after_idle_mb": after[-1][1] if after else None, "after_curve": after,
           "heap_during": heaps, "heap_end": end_heap, "samples": samples, "state": st}
    print(json.dumps({k: v for k, v in rec.items() if k not in ("samples", "after_curve", "heap_during")}), flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--settle", type=int, default=60)
    ap.add_argument("--paths", default="production,canonical,shared")
    ap.add_argument("--clients", default="1,2,4,8")
    ap.add_argument("--reader", default="holds", choices=("holds", "judgement", "value_at", "value_of", "facts_about",
                                                          "history"))
    a = ap.parse_args()
    address = guard()
    todo = [x for x in S.plan(a.fixtures, address, only={a.reader}) if x[0] == a.reader]
    rec = {"fixtures": a.fixtures, "container": S.BOX, "calls_planned": len(todo), "n": a.n, "soft": SOFT, "hard": HARD,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "levels": []}
    f = RESULTS / f"memcompare-{a.out}.json"
    for path in a.paths.split(","):
        if path != "production":
            install(path, address, todo)
        for clients in map(int, a.clients.split(",")):
            rec["levels"].append(level(path, clients, a, todo, address))
            f.write_text(json.dumps(rec, indent=1, default=str) + "\n")      # kept after every level
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    f.write_text(json.dumps(rec, indent=1, default=str) + "\n")
    return int(not todo or any(x["wrong"] or x["failed"] or x["stopped"] for x in rec["levels"]))


if __name__ == "__main__":
    sys.exit(main())
