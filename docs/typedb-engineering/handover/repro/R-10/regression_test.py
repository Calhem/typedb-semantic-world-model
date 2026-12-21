"""R-10 regression test: an interrupted read must never look complete.

typedb-driver (Python) 3.14.0: when the driver is closed while a result stream is read, iteration can end early
WITHOUT an exception, so the caller takes a partial answer for a complete one. This test fails (exit 1) while that
happens and passes (exit 0) once every interrupted read either returns all rows or raises.

    pip install typedb-driver==3.14.0
    python3 -I regression_test.py --address 127.0.0.1:1729 [--n 200] [--trials 20]

It creates and drops the database `r10reg`. Use a DISPOSABLE server only. Interruptions, each from another thread at
a random point within the uninterrupted read time:

    driver-close   Driver.close()                 (the defect)
    tx-close       Transaction.close()            (control)
    tx-timeout     TransactionOptions(transaction_timeout_millis) shorter than the read   (control)

Every read uses the ordinary pattern `with driver.transaction(db, READ) as tx: list(tx.query(q).resolve()
.as_concept_rows())`. Results with 3.14.0 are in result-regression-3.14.0.txt.
"""
import argparse
import random
import sys
import threading
import time

from typedb.driver import (Credentials, DriverOptions, DriverTlsConfig, TransactionOptions, TransactionType,
                           TypeDB)

ap = argparse.ArgumentParser()
ap.add_argument("--address", default="127.0.0.1:1729")
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--trials", type=int, default=20)
ap.add_argument("--seed", type=int, default=10)
a = ap.parse_args()
DB = "r10reg"
Q = "match $a isa item, has code $i; $b isa item, has code $j; select $i, $j;"


def connect():
    return TypeDB.driver(a.address, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))


def read(mode=None, at=0.0, timeout_ms=None):
    """Rows read and the error raised, if any, with the interruption `mode` fired after `at` seconds."""
    d = connect()
    opts = TransactionOptions(transaction_timeout_millis=timeout_ms) if mode == "tx-timeout" else None
    box = {}
    fire = {"driver-close": d.close, "tx-close": lambda: box["tx"].close(), "tx-timeout": lambda: None}
    timer = threading.Timer(at, fire[mode]) if mode else None
    n, err = 0, None
    try:
        with (d.transaction(DB, TransactionType.READ, opts) if opts else d.transaction(DB, TransactionType.READ)) as tx:
            box["tx"] = tx
            if timer:
                timer.start()
            for _ in tx.query(Q).resolve().as_concept_rows():
                n += 1
    except Exception as e:      # noqa: BLE001 - the point of the test
        err = f"{type(e).__name__}: {str(e).strip().splitlines()[0][:80]}"
    if timer:
        timer.join()
    try:
        d.close()
    except Exception:      # noqa: BLE001
        pass
    return n, err


d = connect()
if d.databases.contains(DB):
    d.databases.get(DB).delete()
d.databases.create(DB)
with d.transaction(DB, TransactionType.SCHEMA) as tx:
    tx.query("define entity item, owns code; attribute code, value integer;").resolve()
    tx.commit()
with d.transaction(DB, TransactionType.WRITE) as tx:
    tx.query("insert " + " ".join(f"$x{i} isa item, has code {i};" for i in range(a.n))).resolve()
    tx.commit()
d.close()
full = a.n * a.n
times = []
for _ in range(3):
    t0 = time.perf_counter()
    assert read() == (full, None)
    times.append(time.perf_counter() - t0)
ms = sorted(times)[1]
print(f"typedb-driver regression R-10: {full} rows, uninterrupted read {ms * 1e3:.0f} ms")
rng = random.Random(a.seed)
silent = 0
for mode in ("driver-close", "tx-close", "tx-timeout"):
    counts = {"complete": 0, "raised": 0, "SILENT": 0}
    for _ in range(a.trials):
        n, err = read(mode, rng.uniform(0.1, 0.9) * ms, max(1, int(rng.uniform(0.2, 0.8) * ms * 1e3)))
        kind = "raised" if err else ("complete" if n == full else "SILENT")
        counts[kind] += 1
        if kind == "SILENT":
            print(f"  {mode}: {n} of {full} rows returned without an error")
    silent += counts["SILENT"]
    print(f"{mode:13} {counts}")
d = connect()
d.databases.get(DB).delete()
d.close()
print("FAIL: interrupted reads returned partial answers without an error" if silent else "PASS")
sys.exit(1 if silent else 0)
