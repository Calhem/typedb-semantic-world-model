"""R-10: typedb-driver (Python) 3.14.0. Closing the driver while a result stream is being read ends the read early
WITHOUT an error. Generic: one entity type, N instances, a two-way cross product read as rows.

    pip install typedb-driver==3.14.0
    python3 -I stream_close.py --address 127.0.0.1:1729 [--n 96] [--trials 12] [--kill-cmd "docker kill tlp1"
                                                         --start-cmd "docker start tlp1"]

For each trial it prints the rows read, out of the full count, and whether the read raised an exception. Trial 0
reads without interruption. In the other trials a timer closes the driver after 20-130 ms. With --kill-cmd, it
instead kills the server mid-stream, to compare (it then needs --start-cmd). The database `r10` is created and
dropped. Use a DISPOSABLE server only."""
import argparse
import subprocess
import threading
import time

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB

ap = argparse.ArgumentParser()
ap.add_argument("--address", default="127.0.0.1:1729")
ap.add_argument("--n", type=int, default=96)
ap.add_argument("--trials", type=int, default=12)
ap.add_argument("--kill-cmd")
ap.add_argument("--start-cmd")
a = ap.parse_args()


def connect():
    for _ in range(120):
        try:
            d = TypeDB.driver(a.address, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
            d.databases.all()
            return d
        except Exception:      # noqa: BLE001 - server starting
            time.sleep(0.5)
    raise SystemExit("server not reachable")


d = connect()
if d.databases.contains("r10"):
    d.databases.get("r10").delete()
d.databases.create("r10")
with d.transaction("r10", TransactionType.SCHEMA) as tx:
    tx.query("define entity item, owns code; attribute code, value integer;").resolve()
    tx.commit()
with d.transaction("r10", TransactionType.WRITE) as tx:
    tx.query("insert " + " ".join(f"$x{i} isa item, has code {i};" for i in range(a.n))).resolve()
    tx.commit()
d.close()
Q = "match $a isa item, has code $i; $b isa item, has code $j; select $i, $j;"
full = None
for trial in range(a.trials):
    d = connect()
    tx = d.transaction("r10", TransactionType.READ)
    if trial:
        if a.kill_cmd:
            threading.Timer(0.02 + trial * 0.01, lambda: subprocess.run(a.kill_cmd, shell=True, capture_output=True)).start()
        else:
            threading.Timer(0.02 + trial * 0.01, d.close).start()
    n, err = 0, None
    try:
        for _ in tx.query(Q).resolve().as_concept_rows():
            n += 1
    except Exception as e:      # noqa: BLE001 - the point of the test
        err = f"{type(e).__name__}: {str(e)[:70]}"
    if trial == 0:
        full = n
    print(f"trial {trial}: rows {n} of {full}; raised: {err}", flush=True)
    if a.kill_cmd and trial:
        time.sleep(1)
        subprocess.run(a.start_cmd, shell=True, capture_output=True)
    else:
        try:
            d.close()
        except Exception:      # noqa: BLE001
            pass
    time.sleep(0.3)
d = connect()
d.databases.get("r10").delete()
d.close()
