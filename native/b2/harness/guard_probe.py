"""Can the native connection guard accept an incomplete answer? And how exposed is production's read path?
(LABS-1.085, owner decision of 2026-12-21, point 3.)

On a DISPOSABLE experimental server it builds a database `r10g` (one entity type, N instances) and reads a two-way
cross product (N x N rows) while interrupting the read in one of several ways:

    driver-close   another thread closes the driver (R-10)
    tx-close       another thread closes the read transaction
    tx-timeout     the transaction's own timeout (TransactionOptions) runs out during the read
    server-stop    the server is stopped (docker stop: a graceful shutdown)
    server-kill    the server is killed (docker kill)

Each read goes through one of three paths:
    native            native.b2.transport.DriverTransport.ask (with the guard), unchanged
    native-unguarded  the same with the guard switched off, to show what the guard itself catches
    production        `with driver.transaction(db, READ) as tx: typeql.rows(tx, ...)`, exactly as
                      WorldModel._reading reads, unchanged (no guard)

A trial is SILENT if it returned fewer rows than the full answer without raising. The guard passes if the native path
has no silent trial. Production's silent trials measure its exposure; production code is not changed.

    CONTAINER=wm-b2-mem WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:src \
        python3 -I native/b2/expserver.py guard wm-b2-mem --restarts yes -- uv run --offline python native/b2/harness/guard_probe.py [--n 200] [--trials 10] [--out NAME]
"""
import argparse
import json
import os
import random
import subprocess
import sys
import threading
import time

from typedb.driver import TransactionOptions, TransactionType

from native.b2.transport import DriverTransport
from worldmodel import connect, typeql

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.environ["CONTAINER"]
ADDRESS = os.environ["WM_TYPEDB_ADDRESS"]
DOCKER = os.path.expanduser("~/.docker/bin/docker")
DB = "r10g"
Q = "match $a isa item, has code $i; $b isa item, has code $j; select $i, $j;"
PATHS = ("native", "native-unguarded", "production")
MODES = ("driver-close", "tx-close", "tx-timeout", "server-stop", "server-kill")
assert BOX.startswith(("wm-b2-", "wm-e3-")), "a disposable experimental server only"


def wait():
    for _ in range(240):
        try:
            d = connect(ADDRESS)
            d.databases.all()
            return d
        except Exception:      # noqa: BLE001 - server starting
            time.sleep(0.5)
    raise SystemExit("server not reachable")


def restart():
    """Start the server again only through the launcher (memory budget and one-at-a-time checks)."""
    out = subprocess.run([sys.executable, "-I", os.path.join(HERE, "..", "expserver.py"), "start", BOX, "--gib", "2.5",
                          "--port", ADDRESS.rsplit(":", 1)[1]], capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f"restart refused: {out.stderr.strip()}")
    wait().close()


def setup(n):
    d = wait()
    if d.databases.contains(DB):
        d.databases.get(DB).delete()
    d.databases.create(DB)
    with d.transaction(DB, TransactionType.SCHEMA) as tx:
        tx.query("define entity item, owns code; attribute code, value integer;").resolve()
        tx.commit()
    with d.transaction(DB, TransactionType.WRITE) as tx:
        tx.query("insert " + " ".join(f"$x{i} isa item, has code {i};" for i in range(n))).resolve()
        tx.commit()
    d.close()


def trial(path, mode, delay, timeout_ms):
    d = wait()
    opened = []
    options = TransactionOptions(transaction_timeout_millis=timeout_ms) if mode == "tx-timeout" else None
    real = d.transaction

    def transaction(db, kind, opts=None):          # records the read transaction so a timer can close it
        tx = real(db, kind, options) if options else real(db, kind)
        opened.append(tx)
        return tx

    d.transaction = transaction
    act = {"driver-close": d.close,
           "tx-close": lambda: opened and opened[0].close(),
           "tx-timeout": lambda: None, "none": lambda: None,
           "server-stop": lambda: subprocess.run([DOCKER, "stop", "-t", "10", BOX], capture_output=True),
           "server-kill": lambda: subprocess.run([DOCKER, "kill", BOX], capture_output=True)}[mode]
    timer = threading.Timer(delay, act)        # (the measured time includes connecting, so interrupts err early)
    timer.start()
    rows, err = None, None
    try:
        if path == "native":
            rows = len(DriverTransport(d, DB).ask(Q))
        elif path == "native-unguarded":           # the same transport with the guard switched off
            t = DriverTransport(d, DB)
            t._complete = lambda: None
            rows = len(t.ask(Q))
        else:                                       # exactly WorldModel._reading + typeql.rows
            with d.transaction(DB, TransactionType.READ) as tx:
                rows = len(typeql.rows(tx, Q))
    except Exception as e:      # noqa: BLE001 - the point of the test
        err = f"{type(e).__name__}: {str(e).strip().splitlines()[0][:90]}"
    timer.join()
    try:
        d.close()
    except Exception:      # noqa: BLE001
        pass
    if mode.startswith("server"):
        time.sleep(1)
        restart()
    return rows, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--trials", type=int, default=10)
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--out", default="guard-probe")
    a = ap.parse_args()
    setup(a.n)
    full = a.n * a.n
    read_ms = {}
    for path in PATHS:        # each path's own uninterrupted read time sets its interrupt times
        times = []
        for _ in range(3):
            t0 = time.perf_counter()
            rows, err = trial(path, "none", 0, None)
            assert rows == full and err is None
            times.append((time.perf_counter() - t0) * 1e3)
        read_ms[path] = sorted(times)[1]
    rng = random.Random(1085)
    out = {"server": BOX, "rows_full": full, "uninterrupted_ms": {k: round(v) for k, v in read_ms.items()}, "trials": [], "summary": {}}
    for mode in a.modes.split(","):
        for path in PATHS:
            counts = {"complete": 0, "raised": 0, "refused-by-guard": 0, "silent": 0}
            for _ in range(a.trials):
                delay = rng.uniform(0.1, 0.9) * read_ms[path] / 1e3
                timeout = max(1, int(rng.uniform(0.2, 0.8) * read_ms[path]))
                rows, err = trial(path, mode, delay, timeout)
                kind = ("refused-by-guard" if err.startswith("Interrupted") else "raised") if err else ("complete" if rows == full else "silent")
                counts[kind] += 1
                out["trials"].append({"mode": mode, "path": path, "delay_ms": round(delay * 1e3),
                                      "timeout_ms": timeout if mode == "tx-timeout" else None,
                                      "rows": rows, "error": err, "kind": kind})
                print(mode, path, kind, rows, err, flush=True)
            out["summary"][f"{mode}/{path}"] = counts
    d = wait()
    d.databases.get(DB).delete()
    d.close()
    out["guard_passes"] = all(v["silent"] == 0 for k, v in out["summary"].items() if k.endswith("/native"))
    with open(os.path.join(HERE, "..", "results", f"{a.out}.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out["summary"], indent=1), "\nguard passes:", out["guard_passes"])


if __name__ == "__main__":
    main()
