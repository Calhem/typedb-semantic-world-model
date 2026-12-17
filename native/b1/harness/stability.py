"""B1 stability gates on an experimental server. Every answer is compared with the recorded production answer.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1736 NATIVE_HTTP=http://127.0.0.1:8007 CONTAINER=wm-e3-typedb \\
        uv run --offline python native/b1/harness/stability.py MODE [--n N] [--minutes M] [--fixtures ID,ID]

MODE   first        N fresh databases; the first execution of every kind of query text in each (TL-P-1 shows there)
       soak         one process, at least N judgements and M minutes, questions from every fixture given
       concurrency  1, 2, 4 and 8 clients, N judgements each
       churn        N schema changes (library removed and defined again) and N database recreations
       kill         the server is killed while answering, started again, and must give the same answers
       shape        latency: first execution and warm repeats, per kind of question
Writes results/stability-MODE.json. Refuses the retained server (guard in databases.py) and its container."""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
B1 = ROOT / "native/b1"
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(B1), str(B1 / "harness")]
import databases  # noqa: E402
import differential as DF  # noqa: E402
from typedb_http import Client, ServerDown  # noqa: E402

DOCKER = os.path.expanduser("~/.docker/bin/docker")
BOX = os.environ.get("CONTAINER", "wm-e3-typedb")
FIXTURES = "nx-lineage,e2-x-slot-1,e2-f-disputes,id-4,org-acts,e2-m-length-1,e2-s-gantry,e2-xi-cycle-1"


def docker(*a):
    return subprocess.run([DOCKER, *a], capture_output=True, text=True).stdout.strip()


def state():
    return docker("inspect", BOX, "--format", "{{.State.Status}} oom={{.State.OOMKilled}} started={{.State.StartedAt}}")


def memory():
    """Resident (anonymous) memory of the server's container, in MB; None when it is down."""
    m = re.search(r"^anon (\d+)", docker("exec", BOX, "cat", "/sys/fs/cgroup/memory.stat"), re.M)
    return round(int(m[1]) / 1e6) if m else None


def panics(since):
    return sum("panicked at" in x for x in subprocess.run(
        [DOCKER, "logs", "--since", since, BOX], capture_output=True, text=True).stderr.splitlines())


def prepare(ids):
    """Load the fixtures and record the production answers, through the same two scripts as the differential test."""
    for script in ("databases.py", "questions.py"):
        subprocess.run([sys.executable, str(B1 / "harness" / script), *ids], cwd=ROOT, check=True, capture_output=True)
    dbs = {i: x for i, x in json.loads(databases.OUT.read_text()).items() if i in ids}
    qs = {i: [q for q in json.loads((B1 / f"results/questions/{i}.json").read_text()) if "answer" in q] for i in ids}
    return dbs, qs


def client():
    return Client(DF.HTTP, timeout=120, tx_timeout_ms=60000)


def wrong(n, q, detail=False):
    got = n.holds(*DF.params(q))
    return any(got[k] != q["answer"][k] for k in DF.FIELDS) or detail and bool(DF.detail(n, q, got))


def kind(q):
    a = q["answer"]
    return ("slot " if q["type"] in ("located-at", "anchored-to") else "") + a["status"] + \
        (" conflict" if a["conflicts"] else "")


def pick(qs):
    """One question of every kind."""
    out = {}
    for q in qs:
        out.setdefault(kind(q), q)
    return list(out.values())


def first(a, ids, rec):
    runs, bad, down = 0, 0, 0
    dbs, qs = prepare(ids)
    from worldmodel import connect
    for k in range(a.n):
        i = ids[k % len(ids)]
        d2, q2 = (dbs, qs) if k < len(ids) else prepare([i])
        c = client()
        DF.install(c, d2[i])
        n = DF.native(c, d2[i])
        for q in pick(q2[i]):
            runs += 1
            try:
                bad += wrong(n, q, detail=True)      # detail: the evidence and constraint queries too
            except (ServerDown, DF.QueryError) as e:
                down += 1
                rec.setdefault("failures", []).append({"fixture": i, "kind": kind(q), "error": str(e)[:200], "state": state()})
                docker("start", BOX)
                time.sleep(5)
                break
        connect().databases.get(d2[i]["database"]).delete()
        if k % 10 == 9:
            print(k + 1, "databases", runs, "first executions", bad, "wrong", down, "failures", memory(), "MB", flush=True)
    rec.update(databases=a.n, first_executions=runs, wrong=bad, failures_count=down)


def soak(a, ids, rec):
    dbs, qs = prepare(ids)
    c = client()
    ns = {i: DF.native(c, dbs[i]) for i in ids if DF.install(c, dbs[i])}
    todo = [(i, q) for i in ids for q in qs[i]]
    # monotonic() stands still while the Mac sleeps, so the hour is an hour of work; a gap to time() means it slept
    t0, wall, done, bad, times, mem = time.monotonic(), time.time(), 0, 0, [], []
    rec.update(memory=mem, distinct_questions=len(todo))
    while done < a.n or time.monotonic() - t0 < a.minutes * 60:
        i, q = todo[done % len(todo)]
        s = time.perf_counter()
        bad += wrong(ns[i], q)
        times.append((time.perf_counter() - s) * 1000)
        done += 1
        if done % 500 == 0:
            mem.append([done, round(time.monotonic() - t0), memory()])
            print(*mem[-1], "MB wrong", bad, flush=True)
    times.sort()
    slept = round(time.time() - wall - (time.monotonic() - t0))
    rec.update(judgements=done, seconds=round(time.monotonic() - t0), slept_s=slept, valid=slept < 5, wrong=bad,
               ms={p: round(times[int(float(p) * (len(times) - 1))], 1) for p in ("0.5", "0.95", "0.99", "1")})


def concurrency(a, ids, rec):
    dbs, qs = prepare(ids)
    c0 = client()
    for i in ids:
        DF.install(c0, dbs[i])
    todo = [(i, q) for i in ids for q in qs[i]]
    for clients in (1, 2, 4, 8):
        docker("restart", BOX)
        for _ in range(60):                             # a server with open databases can need longer than a fixed wait
            time.sleep(2)
            try:
                client()
                break
            except (ServerDown, RuntimeError):
                pass
        out, peak, stop = [], [0], threading.Event()

        def work(k):
            c = client()
            ns = {i: DF.native(c, dbs[i]) for i in ids}
            for j in range(a.n // clients):
                i, q = todo[(k * 37 + j) % len(todo)]
                s = time.perf_counter()
                try:
                    out.append((wrong(ns[i], q), (time.perf_counter() - s) * 1000))
                except Exception as e:                  # recorded, never hidden
                    out.append((type(e).__name__ + str(e)[:80], None))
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
        ms = sorted(m for _, m in out if m is not None)
        r = {"judgements": len(out), "wrong": sum(x is True for x, _ in out), "failed": [x for x, m in out if m is None],
             "per_second": round(len(ms) / took, 1), "p50_ms": round(ms[len(ms) // 2], 1),
             "p95_ms": round(ms[int(.95 * (len(ms) - 1))], 1), "max_ms": round(ms[-1], 1), "peak_mb": peak[0], "state": state()}
        rec[f"{clients} clients"] = r
        print(clients, "clients", r, flush=True)


def churn(a, ids, rec):
    dbs, qs = prepare(ids)
    i, c, bad, mem = ids[0], client(), 0, []
    rec["memory"] = mem
    for k in range(a.n):
        DF.install(c, dbs[i])
        n = DF.native(c, dbs[i])
        bad += sum(wrong(n, q) for q in pick(qs[i]))
        mem.append(["schema", k + 1, memory()])
    from worldmodel import connect
    for k in range(a.n):
        connect().databases.get(dbs[i]["database"]).delete()
        dbs, qs = prepare([i])
        DF.install(c, dbs[i])
        n = DF.native(c, dbs[i])
        bad += sum(wrong(n, q) for q in pick(qs[i]))
        mem.append(["database", k + 1, memory()])
    print(mem, flush=True)
    rec.update(cycles=a.n, wrong=bad)


def kill(a, ids, rec):
    dbs, qs = prepare(ids)
    c = client()
    for i in ids:
        DF.install(c, dbs[i])
    ns = {i: DF.native(c, dbs[i]) for i in ids}
    todo = [(i, q) for i in ids for q in qs[i]]
    rec.update(kills=0, interrupted=0, wrong_before=0, wrong_after=0)
    for k in range(a.n):
        threading.Timer(1.5 + k % 3 * 0.4, lambda: docker("kill", BOX)).start()
        try:
            for j in range(10 ** 6):
                i, q = todo[(k * 101 + j) % len(todo)]
                rec["wrong_before"] += wrong(ns[i], q)
        except (ServerDown, DF.QueryError):
            rec["interrupted"] += 1
        rec["kills"] += 1
        docker("start", BOX)
        for _ in range(120):
            time.sleep(0.5)
            try:
                c.signin()
                break
            except (ServerDown, RuntimeError):
                pass
        rec["wrong_after"] += sum(wrong(ns[i], q) for i, q in todo[k % 7::len(todo) // 60])
        print(rec, flush=True)


def shape(a, ids, rec):
    dbs, qs = prepare(ids)
    c = client()
    rows = rec["questions"] = []
    from worldmodel import WorldModel, connect
    from worldmodel.semantics import TIMELESS
    import worldmodel.typeql as typeql
    drv, real, sent = connect(), typeql.run, [0]

    def counted(tx, body, params=None):                 # database requests of the production reader
        sent[0] += 1
        return real(tx, body, params)
    typeql.run = counted

    def production(q):
        _, _, _, t, as_of, p = DF.params(q)
        return TIMELESS if q["timeless"] else t, as_of, p
    for i in ids:
        wm = WorldModel.open(dbs[i]["database"], driver=drv)
        DF.install(c, dbs[i])
        n = DF.native(c, dbs[i])
        for q in pick(qs[i]):
            ms = []
            for _ in range(a.n + 1):
                r0, s = n.round_trips, time.perf_counter()
                assert not wrong(n, q), q
                ms.append((time.perf_counter() - s) * 1000)
            warm = sorted(ms[1:])
            prod = []                                    # the unchanged production reader, same question, same server
            for _ in range(a.n + 1):
                s, before = time.perf_counter(), sent[0]
                wm.holds(*DF.params(q)[:3], *production(q))
                prod.append((time.perf_counter() - s) * 1000)
            prod = sorted(prod[1:])
            rows.append({"fixture": i, "type": q["type"], "kind": kind(q), "round_trips": n.round_trips - r0, "production_requests": sent[0] - before,
                         "first_ms": round(ms[0], 1), "max_ms": round(warm[-1], 1), "production_max_ms": round(prod[-1], 1),
                         "p50_ms": round(warm[len(warm) // 2], 1), "p95_ms": round(warm[int(.95 * (len(warm) - 1))], 1),
                         "production_p50_ms": round(prod[len(prod) // 2], 1), "production_p95_ms": round(prod[int(.95 * (len(prod) - 1))], 1)})
            print(rows[-1], flush=True)


def main():
    databases.guard()
    if BOX == "wm-typedb":
        raise SystemExit("never the retained server")
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["first", "soak", "concurrency", "churn", "kill", "shape"])
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--minutes", type=float, default=0)
    ap.add_argument("--fixtures", default=FIXTURES)
    ap.add_argument("--out", help="name of the result file; the default is the mode")
    a = ap.parse_args()
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rec = {"mode": a.mode, "build": os.environ.get("B1_BUILD", "canonical"), "server": BOX, "start": since, "fixtures": a.fixtures.split(","), "before": state()}
    try:
        globals()[a.mode](a, a.fixtures.split(","), rec)
    except Exception as e:
        rec["aborted"] = f"{type(e).__name__}: {str(e)[:400]}"
    rec.update(end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), after=state(), panics=panics(since), memory_end=memory())
    (B1 / f"results/stability-{a.out or a.mode}.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k not in ("memory", "questions")}))


if __name__ == "__main__":
    main()
