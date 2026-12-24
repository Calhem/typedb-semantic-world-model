"""B2 stress gates (G5 concurrency and memory, G6 recovery, G8 first runs) for the native readers finished so far, on an
experimental server inside the memory budget. Every native answer is compared with production's answer to the same
call, computed live on the same database before the run (whole answers, as in the differential harnesses).

    WM_TYPEDB_ADDRESS=127.0.0.1:<port> CONTAINER=<experimental container> PYTHONPATH=. \\
        uv run --offline python native/b2/harness/stress.py MODE --out NAME [--n N] [--minutes M] FIXTURE ...

MODE  concurrency  1, 2, 4 and 8 clients (threads, one driver each), N native calls in all per level; the server is
                   restarted before each level; peak resident memory sampled every 0.5 s
      soak         one client, M minutes; resident memory sampled every 10 s
      kill         the server is killed N times while answering, started again, and must give the same answers
      first        the server restarted N times; the first call of each reader timed, then 5 warm repeats
Refuses the retained server and its container. Writes native/b2/results/stress-NAME.json."""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time

import dataclasses

from common import RESULTS, databases, engine_errors, guard, params, pct, questions

import b21_differential as D
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect

DOCKER = os.path.expanduser("~/.docker/bin/docker")
BOX = os.environ.get("CONTAINER", "")
if not BOX.startswith(("wm-e3-", "wm-b2-")):
    raise SystemExit("set CONTAINER to an experimental container (wm-e3-* or wm-b2-*); never the retained server")


def docker(*a):
    return subprocess.run([DOCKER, *a], capture_output=True, text=True).stdout.strip()


def state():
    return docker("inspect", BOX, "--format", "{{.State.Status}} oom={{.State.OOMKilled}} exit={{.State.ExitCode}}")


def memory():
    """Resident (anonymous) memory of the server's container in MB; None when it is down."""
    m = re.search(r"^anon (\d+)", docker("exec", BOX, "cat", "/sys/fs/cgroup/memory.stat"), re.M)
    return round(int(m[1]) / 1e6) if m else None


def wait_ready(address):
    for _ in range(240):
        time.sleep(0.5)
        try:
            d = connect(address)
            d.databases.all()
            return d
        except Exception:      # noqa: BLE001 - not ready yet
            pass
    raise SystemExit("server did not come back")


# The readers with a native version: how production and native are called for one planned call, and how an answer is
# normalised for comparison. Later increments add theirs here.
def _holds_norm(x, c):
    return json.loads(json.dumps(dataclasses.asdict(x), default=repr))


READERS = {
    "visible": (lambda m, c: m.visible(c["world"], c["as_of"], c["perspective"]),
                lambda m, c: m.visible(c["world"], c["as_of"], c["perspective"]), lambda x, c: D.norm_visible(x)),
    "identity": (lambda m, c: m.identity(c["world"], c["as_of"], c["perspective"]),
                 lambda m, c: m.identity(c["world"], c["as_of"], c["perspective"]),
                 lambda i, c: D.norm_identity(i, c["names"])),
    "holds": (lambda m, c: m.holds(*params(c["q"], production=True)), lambda m, c: m.holds(*params(c["q"])), _holds_norm),
    "judgement": (lambda m, c: m.judgement(*params(c["q"], production=True)),
                  lambda m, c: m.judgement(*params(c["q"], production=True)), lambda x, c: _judgement_norm(x)),
}
PER_FIXTURE = {"holds": 60, "judgement": 60}


def _b23(name):
    """A B2.3 reader, called as b23_differential calls it: the whole answer, or the refusal (part of the answer)."""
    def call(m, c):
        from b23_differential import args, run
        a, kw = args(c["q"])
        return run(lambda: getattr(m, name)(*a, **kw))
    return call, call, lambda x, c: x


B23 = ("value_at", "value_of", "facts_about", "history")
for _n in B23:
    READERS[_n] = _b23(_n)
    PER_FIXTURE[_n] = 30


def _judgement_norm(x):
    from b22_differential import norm_judgement
    return norm_judgement(x)       # recorded questions per fixture for question-based readers


def plan(fixtures, address, max_asof=3, only=None):
    """Every (reader, call, production's normalised answer) to replay; `only`: just these readers."""
    dbs, out = databases(), []
    drv = connect(address)
    from typedb.driver import TransactionType
    for fx in fixtures:
        db = dbs[fx]["database"]
        prod = WorldModel(drv, db)
        worlds, persp, times = D.contexts(drv, db, max_asof)
        with drv.transaction(db, TransactionType.READ) as tx:
            names = sorted({r.get("i").get_value() for r in tx.query(
                "match $c isa same-as (same: $x); $x has wm-id $i;").resolve().as_concept_rows()})
        calls = [("visible", {"world": w, "perspective": p, "as_of": k}) for w in worlds for p in persp for k in times]
        calls += [("identity", {"world": w, "perspective": p, "as_of": k, "names": names})
                  for w in worlds for p in persp for k in times]
        qs = questions(fx)
        step = max(1, len(qs) // PER_FIXTURE["holds"])
        calls += [(r, {"q": q}) for r in ("holds", "judgement") for q in qs[::step][:PER_FIXTURE[r]]]
        f23 = RESULTS / "questions-b23" / f"{fx}.json"          # B2.3's question set (b23_questions.py)
        q23 = json.loads(f23.read_text()) if f23.exists() else []
        for r in B23:
            mine = [q for q in q23 if q["reader"] == r]
            calls += [(r, {"q": q}) for q in mine[::max(1, len(mine) // PER_FIXTURE[r])][:PER_FIXTURE[r]]]
        for r, c in calls:
            c = {**c, "fixture": fx, "db": db}
            if r not in READERS or (only is not None and r not in only):
                continue
            prod_call, _, norm = READERS[r]
            out.append((r, c, json.dumps(norm(prod_call(prod, c), c), sort_keys=True, default=str)))
    return out


def native_call(nats, r, c):
    _, call, norm = READERS[r]
    return json.dumps(norm(call(nats[c["db"]], c), c), sort_keys=True, default=str)


def natives(driver, todo):
    return {db: NativeReaders(WorldModel(driver, db)) for db in {c["db"] for _, c, _ in todo}}


def concurrency(a, todo, address, rec):
    for clients in (1, 2, 4, 8):
        docker("restart", BOX)
        wait_ready(address)
        out, peak, stop, lock = [], [0], threading.Event(), threading.Lock()

        def work(k):
            nats = natives(connect(address), todo)
            for j in range(a.n // clients):
                r, c, want = todo[(k * 37 + j) % len(todo)]
                s = time.perf_counter()
                try:
                    bad = native_call(nats, r, c) != want
                    with lock:
                        out.append((bad, (time.perf_counter() - s) * 1000, r))
                except Exception as e:      # noqa: BLE001 - recorded, never hidden
                    with lock:
                        out.append((f"{type(e).__name__}: {str(e)[:120]}", None, r))
                    return

        def watch():
            while not stop.is_set():
                peak[0] = max(peak[0], memory() or 0)
                time.sleep(0.5)
        w = threading.Thread(target=watch)
        w.start()
        s = time.time()
        ts = [threading.Thread(target=work, args=(k,)) for k in range(clients)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        took = time.time() - s
        stop.set()
        w.join()
        ms = [m for _, m, _ in out if m is not None]
        r = {"calls": len(out), "wrong": sum(x is True for x, _, _ in out), "failed": [x for x, m, _ in out if m is None],
             "per_second": round(len(ms) / took, 2), "p50_ms": pct(ms, .5), "p95_ms": pct(ms, .95), "max_ms": pct(ms, 1),
             "peak_mb": peak[0], "state": state()}
        rec[f"{clients} clients"] = r
        print(clients, "clients", r, flush=True)


def soak(a, todo, address, rec):
    nats = natives(connect(address), todo)
    mem, n, bad, ms = [], 0, 0, []
    end, nxt = time.time() + a.minutes * 60, 0
    while time.time() < end:
        if time.time() >= nxt:
            mem.append([round(a.minutes * 60 - (end - time.time())), memory()])
            nxt = time.time() + 10
        r, c, want = todo[n % len(todo)]
        s = time.perf_counter()
        bad += native_call(nats, r, c) != want
        ms.append((time.perf_counter() - s) * 1000)
        n += 1
    rec.update(calls=n, wrong=bad, p50_ms=pct(ms, .5), p95_ms=pct(ms, .95), memory=mem, state=state())
    print({k: v for k, v in rec.items() if k != "memory"}, mem[:3], mem[-3:], flush=True)


def kill(a, todo, address, rec):
    rec.update(kills=0, interrupted=0, answered_before=0, wrong_before=0, wrong_after=0, checked_after=0, not_killed=[],
               wrong_calls=[])

    def wrong(nats, r, c, want, when):
        got = native_call(nats, r, c)
        if got != want and len(rec["wrong_calls"]) < 20:
            rec["wrong_calls"].append({"when": when, "kill": k, "reader": r, "fixture": c["fixture"], "question": c.get("q"),
                                       "want": want[:600], "got": got[:600]})
        return got != want

    for k in range(a.n):
        nats = natives(connect(address), todo)
        threading.Timer(1.5 + k % 3 * 0.4, lambda: docker("kill", BOX)).start()
        try:
            for j in range(10 ** 6):
                r, c, want = todo[(k * 101 + j) % len(todo)]
                rec["wrong_before"] += wrong(nats, r, c, want, "before")
                rec["answered_before"] += 1
        except engine_errors() as e:      # the kill interrupts the call; anything else ends the check
            rec["interrupted"] += 1
            rec.setdefault("errors", []).append(f"{type(e).__name__}: {str(e)[:100]}")
        rec["kills"] += 1
        time.sleep(1)
        if "exit=137" not in state() or "oom=true" in state():      # it stopped by itself, or never stopped
            rec["not_killed"].append(state())
        docker("start", BOX)
        nats = natives(wait_ready(address), todo)
        for r, c, want in todo[k % 5::max(1, len(todo) // 40)]:
            rec["wrong_after"] += wrong(nats, r, c, want, "after")
            rec["checked_after"] += 1
        print(rec, state(), flush=True)
    rec["state"] = state()


def first(a, todo, address, rec):
    rows = rec["runs"] = []
    for run in range(a.n):
        docker("restart", BOX)
        nats = natives(wait_ready(address), todo)
        for reader in sorted({x[0] for x in todo}):
            r, c, want = max((x for x in todo if x[0] == reader), key=lambda x: len(x[2]))      # the largest answer
            times, bad = [], 0
            for _ in range(6):
                s = time.perf_counter()
                bad += native_call(nats, r, c) != want
                times.append(round((time.perf_counter() - s) * 1000, 1))
            rows.append({"run": run, "reader": reader, "fixture": c["fixture"], "first_ms": times[0], "warm_ms": times[1:],
                         "wrong": bad})
            print(rows[-1], flush=True)
    rec["state"] = state()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("concurrency", "soak", "kill", "first"))
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--readers", default=",".join(READERS), help="comma-separated subset of the native readers")
    ap.add_argument("--minutes", type=float, default=60)
    a = ap.parse_args()
    address = guard()
    rec = {"mode": a.mode, "fixtures": a.fixtures, "container": BOX, "build": os.environ.get("WM_NATIVE_BUILD", "canonical"),
           "state_before": state(), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    keep = set(a.readers.split(","))
    todo = [x for x in plan(a.fixtures, address, only=keep) if x[0] in keep]
    rec["calls_planned"] = len(todo)
    # Install the build the record names. Until 2026-12-22 this ran whatever was installed last: the kill and first-run
    # records of B2.2 judgement say "canonical" but ran on the shared build that memcompare had left behind.
    drv = connect(address)
    for db in sorted({c["db"] for _, c, _ in todo}):
        NativeReaders(WorldModel(drv, db), build=rec["build"]).install()
    drv.close()
    {"concurrency": concurrency, "soak": soak, "kill": kill, "first": first}[a.mode](a, todo, address, rec)
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rec["state_after"] = state()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"stress-{a.out}.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    # the exit status says whether anything was wrong or missing; the record alone used to (incident of 2026-12-22)
    levels = [x for x in rec.values() if isinstance(x, dict) and "failed" in x]
    return int(bool(rec.get("wrong") or rec.get("wrong_before") or rec.get("wrong_after") or rec.get("not_killed") or not todo
                    or any(x["wrong"] for x in rec.get("runs", [])) or any(x["wrong"] or x["failed"] for x in levels)))


if __name__ == "__main__":
    sys.exit(main())
