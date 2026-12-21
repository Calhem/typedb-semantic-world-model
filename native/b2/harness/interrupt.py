"""Interruption check (LABS-1.085): does an answer that comes back while its connection is being closed ever differ
from production's? One client runs planned calls; a timer closes its driver at a random moment during a call. A call
that raises is an honest failure; a call that RETURNS must be right. Records every returned answer that differs.

    WM_TYPEDB_ADDRESS=... CONTAINER=<wm-b2-*|wm-e3-*> PYTHONPATH=.:native/b2/harness \\
        uv run --offline python native/b2/harness/interrupt.py --out NAME [--n N] [--path native|production] FIXTURE ...
"""
import argparse
import json
import random
import sys
import threading
import time

import stress as S
from common import RESULTS, guard
from worldmodel import WorldModel, connect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--path", default="native")
    ap.add_argument("--reader", default="holds")
    a = ap.parse_args()
    address = guard()
    todo = [x for x in S.plan(a.fixtures, address) if x[0] == a.reader]
    rnd = random.Random(1085)
    rec = {"path": a.path, "fixtures": a.fixtures, "interrupted": 0, "raised": 0, "returned": 0, "returned_wrong": [],
           "finished_before_close": 0}
    for i in range(a.n):
        r, c, want = todo[rnd.randrange(len(todo))]
        d = connect(address)
        objs = ({db: WorldModel(d, db) for db in {c["db"]}} if a.path == "production" else S.natives(d, [(r, c, want)]))
        delay = rnd.uniform(0.0, 0.25)
        closed = threading.Event()
        timer = threading.Timer(delay, lambda: (d.close(), closed.set()))
        timer.start()
        s = time.perf_counter()
        try:
            if a.path == "production":
                got = json.dumps(S.READERS[r][2](S.READERS[r][0](objs[c["db"]], c), c), sort_keys=True, default=str)
            else:
                got = S.native_call(objs, r, c)
            ms = (time.perf_counter() - s) * 1000
            timer.join()
            if closed.is_set() and ms < delay * 1000:
                rec["finished_before_close"] += 1
            else:
                rec["returned"] += 1
            if got != want:
                rec["returned_wrong"].append({"call": c, "ms": round(ms, 1), "close_at_ms": round(delay * 1000, 1),
                                              "got": got[:2000], "want": want[:2000]})
                print("WRONG", c["fixture"], c["q"].get("id"), round(ms, 1), round(delay * 1000, 1), flush=True)
        except Exception as e:      # noqa: BLE001 - an honest failure
            timer.join()
            rec["raised"] += 1
            rec.setdefault("errors", {}).setdefault(type(e).__name__ + ": " + str(e)[:80], 0)
            rec["errors"][type(e).__name__ + ": " + str(e)[:80]] += 1
        rec["interrupted"] += 1
    rec["state"] = S.state()
    (RESULTS / f"interrupt-{a.out}.json").write_text(json.dumps(rec, indent=1, default=str) + "\n")
    print({k: (len(v) if k == "returned_wrong" else v) for k, v in rec.items()}, flush=True)


if __name__ == "__main__":
    sys.exit(main())
