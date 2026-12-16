"""Does a database on which the trigger has ANSWERED stay safe across a server restart?

    python3 -I restart_test.py --url URL --restart-cmd "docker start NAME" --schema s.tql --data d.tql --query q.tql \
        --cycles 10

1. Database A: load, then run the trigger until it answers once (restarting after panics).
2. Each cycle: panic the server deliberately with a fresh database B (load + trigger, up to 6 attempts), restart it,
   then run the trigger ONCE on A (no reload) and record the outcome. Also re-run on A a second time.
Standard library only; for disposable servers.
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server  # noqa: E402
from run_repro import setup  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--restart-cmd", required=True)
    ap.add_argument("--schema", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--query", required=True)
    ap.add_argument("--cycles", type=int, default=10)
    ap.add_argument("--prefix", default="tlp-restart")
    a = ap.parse_args()
    s = Server(a.url)
    s.wait_ready(10)
    q = open(a.query).read()
    A, B = f"{a.prefix}-a", f"{a.prefix}-b"

    def restart():
        subprocess.run(a.restart_cmd, shell=True, capture_output=True)
        assert s.wait_ready(90), "server did not come back"

    def run(db):
        st, body = s.query(db, "read", q)
        if st is None:
            time.sleep(1)
            if not s.alive():
                restart()
                return "died"
            return "transport-error"
        return "answered" if st == 200 else f"error {st}"

    setup(s, A, [a.schema], [a.data])
    warm = []
    while True:
        r = run(A)
        warm.append(r)
        if r == "answered":
            break
        if len(warm) > 10:
            print("A never answered:", warm)
            return 1
    print(json.dumps({"A warm-up outcomes": warm}))
    results = []
    for c in range(a.cycles):
        crashed = False
        for _ in range(6):
            setup(s, B, [a.schema], [a.data])
            if run(B) == "died":
                crashed = True
                break
        first, second = run(A), run(A)
        results.append({"cycle": c + 1, "B crashed server": crashed, "A first after restart": first, "A second": second})
        print(json.dumps(results[-1]), flush=True)
    for db in (A, B):
        if s.alive():
            s.delete_database(db)
    print("SUMMARY", json.dumps({
        "cycles_with_restart": sum(r["B crashed server"] for r in results),
        "A_died_first_after_restart": sum(r["A first after restart"] == "died" for r in results if r["B crashed server"]),
        "A_died_second": sum(r["A second"] == "died" for r in results)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
