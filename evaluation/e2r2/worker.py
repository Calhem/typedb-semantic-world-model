"""Evaluator revision e2-r2: the scenario worker. The frozen `evaluation.e2.worker` (child process, hard budget,
restart after a stop) with one difference: the child runs each plan with the r2 reader templates (readers.READERS),
passed to the frozen `run_plan` as its template table. The frozen self-test readers are added when `selftest` is on,
as in the frozen worker. The parent side (`Worker.ask`, `kill`, `stop`) is the frozen code.
"""

import time
import traceback

from evaluation.e2 import worker as frozen
from evaluation.e2.worker import CTX, _recorded


def child_main(conn, selftest):
    from evaluation.loader import drop, load
    from evaluation.e2.plan import run_plan
    from evaluation.e2r2.readers import READERS
    extra = dict(READERS)
    if selftest:
        from evaluation.e2.selftest import READERS as st
        extra.update(st)
    L = names = None
    try:
        while True:
            msg = conn.recv()
            if msg[0] == "load":
                fixture = msg[1]
                t0 = time.perf_counter()
                try:
                    L = load(fixture)
                    names, restatements, recorded = _recorded(L, fixture)
                    conn.send(("loaded", {"database": L.wm.database, "names": names, "restatements": restatements,
                                          "recorded": sorted(recorded),
                                          "ms": round((time.perf_counter() - t0) * 1000, 1)}))
                except Exception as e:
                    conn.send(("load-error", f"{type(e).__name__}: {' '.join(str(e).split())[:600]}",
                               traceback.format_exc(limit=4)[-1200:]))
            elif msg[0] == "ask":
                _, question, selective = msg
                try:
                    conn.send(("answer", run_plan(L, question, selective, extra, names)))
                except Exception as e:
                    conn.send(("harness-error", f"{type(e).__name__}: {e}", traceback.format_exc(limit=6)[-1500:]))
            elif msg[0] == "stop":
                break
    finally:
        if L is not None:
            try:
                drop(L)
            except Exception:
                pass
        conn.close()


class Worker(frozen.Worker):
    def start(self):
        parent, child = CTX.Pipe()
        self.proc = CTX.Process(target=child_main, args=(child, self.selftest), daemon=True)
        self.proc.start()
        child.close()
        self.conn = parent
        self.conn.send(("load", self.fixture))
        if not self.conn.poll(self.load_limit):
            self.kill()
            raise RuntimeError(f"loading fixture {self.fixture['id']!r} took more than {self.load_limit} s")
        reply = self.conn.recv()
        if reply[0] != "loaded":
            self.kill()
            raise RuntimeError(f"fixture {self.fixture['id']!r} did not load: {reply[1]}")
        info = reply[1]
        self.database, self.names, self.recorded = info["database"], info["names"], set(info["recorded"])
        self.restatements = info["restatements"]
        self.load_ms.append(info["ms"])
