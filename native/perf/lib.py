"""LABS-1.080 D (tag `perf`): shared harness for the native performance measurements.

Only touches databases named `b0-perf-*` on the lab server (127.0.0.1:1736 driver / 8007 HTTP) or, for queries that
may panic the engine, the crash server (1737 / 8008). Never the retained server (1735 / 8006): refused below.

Provides
- driver/HTTP connections (`driver()`, `Http`), database helpers (`fresh`, `drop`, `define`);
- `Counting`: a driver proxy that counts transactions, queries and returned rows of the production library;
- `native_rows(...)`: run one native read query through the driver, returning plain rows, elapsed ms and row count;
- `stats(xs)`: p50 / p95 / max / n.
"""
import json
import os
import re
import statistics
import time
import urllib.error
import urllib.request

SERVERS = {"lab": ("127.0.0.1:1736", "http://127.0.0.1:8007"), "crash": ("127.0.0.1:1737", "http://127.0.0.1:8008")}
SERVER = os.environ.get("B0_PERF_SERVER", "lab")
ADDRESS, HTTP_BASE = SERVERS[SERVER]
assert "1735" not in ADDRESS and "8006" not in HTTP_BASE, "the retained server is never used by this harness"
os.environ["WM_TYPEDB_ADDRESS"] = ADDRESS          # the production library's connect() reads this (default is 1735!)
PREFIX = "b0-perf-"
NAME = re.compile(r"^b0-perf-[0-9a-z-]+$")

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB  # noqa: E402

READ, WRITE, SCHEMA = TransactionType.READ, TransactionType.WRITE, TransactionType.SCHEMA


def driver(address=None):
    return TypeDB.driver(address or ADDRESS, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))


def check_name(name):
    assert NAME.match(name), f"refusing database {name!r}: only b0-perf-* databases are touched"
    return name


def drop(drv, name):
    check_name(name)
    if drv.databases.contains(name):
        drv.databases.get(name).delete()


def drop_all(drv):
    gone = []
    for db in drv.databases.all():
        name = db.name
        if name.startswith(PREFIX):
            db.delete()
            gone.append(name)
    return gone


def define(drv, db, text):
    check_name(db)
    with drv.transaction(db, SCHEMA) as tx:
        tx.query(text).resolve()
        tx.commit()


def try_define(drv, db, text):
    try:
        define(drv, db, text)
        return "ok"
    except Exception as e:  # the observed TypeDB error is the result
        return " ".join(str(e).split())[:600]


def _val(c):
    if c is None:
        return None
    if c.is_type():
        return c.get_label()
    if c.is_attribute() or c.is_value():
        v = c.get_value() if c.is_attribute() else c.get()
        return v if isinstance(v, (str, int, float, bool)) else str(v)
    return c.get_iid()


def native_rows(drv, db, text, keep=True):
    """One read query in its own transaction, timed from opening the transaction to the last row read.
    Returns (rows as dicts of plain values (or None if keep is False), ms, n_rows)."""
    t0 = time.perf_counter()
    with drv.transaction(db, READ) as tx:
        ans = tx.query(text).resolve()
        if ans.is_concept_rows():
            out, n = [], 0
            for r in ans.as_concept_rows():
                n += 1
                if keep:
                    out.append({k: _val(r.get(k)) for k in r.column_names()})
        else:
            docs = list(ans.as_concept_documents())
            out, n = docs, len(docs)
    return (out if keep else None), (time.perf_counter() - t0) * 1000, n


def stats(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "p50": round(statistics.median(xs), 2),
            "p95": round(xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))], 2), "max": round(xs[-1], 2),
            "min": round(xs[0], 2)}


class Http:
    """TypeDB HTTP API (one-shot transactions). Records response bytes."""

    def __init__(self, base=None):
        self.base = base or HTTP_BASE
        assert "8006" not in self.base
        st, raw = self._post("/v1/signin", {"username": "admin", "password": "password"})
        assert st == 200, raw
        self.token = json.loads(raw)["token"]

    def _post(self, path, body, token=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              **({"Authorization": f"Bearer {token}"} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def query(self, db, text, kind="read", commit=False):
        """(status, parsed body or text, ms, bytes)"""
        check_name(db)
        t0 = time.perf_counter()
        st, raw = self._post("/v1/query", {"databaseName": db, "transactionType": kind, "query": text,
                                           "commit": commit}, self.token)
        ms = (time.perf_counter() - t0) * 1000
        try:
            body = json.loads(raw)
        except ValueError:
            body = raw.decode(errors="replace")
        return st, body, ms, len(raw)


class _CountTx:
    def __init__(self, tx, c):
        self._tx, self._c = tx, c

    def query(self, *a, **k):
        self._c.queries += 1
        return _CountPromise(self._tx.query(*a, **k), self._c)

    def __getattr__(self, n):
        return getattr(self._tx, n)

    def __enter__(self):
        self._tx.__enter__()
        return self

    def __exit__(self, *a):
        return self._tx.__exit__(*a)


class _CountPromise:
    def __init__(self, p, c):
        self._p, self._c = p, c

    def resolve(self):
        return _CountAnswer(self._p.resolve(), self._c)


class _CountAnswer:
    def __init__(self, a, c):
        self._a, self._c = a, c

    def as_concept_rows(self):
        for r in self._a.as_concept_rows():
            self._c.rows += 1
            yield r

    def as_concept_documents(self):
        for r in self._a.as_concept_documents():
            self._c.rows += 1
            yield r

    def __getattr__(self, n):
        return getattr(self._a, n)


class Counting:
    """Driver proxy: counts transactions opened, queries sent and answer rows/documents read by the production library.
    Install with `wm.driver = Counting(wm.driver)`."""

    def __init__(self, drv):
        self._drv = drv
        self.tx = self.queries = self.rows = 0

    def transaction(self, *a, **k):
        self.tx += 1
        return _CountTx(self._drv.transaction(*a, **k), self)

    def snapshot(self):
        return self.tx, self.queries, self.rows

    def __getattr__(self, n):
        return getattr(self._drv, n)


def lit(d):
    """A datetime as a TypeQL datetime-tz literal (UTC, microseconds kept)."""
    from datetime import timezone
    d = d.astimezone(timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S") + (f".{d.microsecond:06d}" if d.microsecond else "") + "Z"


def log(*a):
    print(time.strftime("%H:%M:%SZ", time.gmtime()), *a, flush=True)


CONTAINER = {"lab": "wm-e3-typedb", "crash": "wm-e3-crash"}[SERVER]


def _mem_mib():
    import subprocess
    try:
        s = subprocess.run([os.path.expanduser("~/.docker/bin/docker"), "stats", "--no-stream", "--format",
                            "{{.MemUsage}}", CONTAINER], capture_output=True, text=True, timeout=20).stdout
        v = s.split("/")[0].strip()
        num = float(re.match(r"[0-9.]+", v).group())
        return num * {"KiB": 1 / 1024, "MiB": 1, "GiB": 1024}.get(re.sub(r"[0-9. ]", "", v), 1)
    except Exception:
        return None


class MemWatch:
    """Samples the server container's memory (docker stats) in a background thread; `.peak` in MiB."""

    def __init__(self, every=1.0):
        import threading
        self.every, self.samples, self._stop = every, [], threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            m = _mem_mib()
            if m is not None:
                self.samples.append(m)
            self._stop.wait(self.every)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join(timeout=30)

    @property
    def peak(self):
        return round(max(self.samples), 1) if self.samples else None

    @property
    def start(self):
        return round(self.samples[0], 1) if self.samples else None


def load_average():
    return os.getloadavg()


def server_state():
    import subprocess
    return subprocess.run([os.path.expanduser("~/.docker/bin/docker"), "inspect", "-f",
                           "{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} at={{.State.FinishedAt}}",
                           CONTAINER], capture_output=True, text=True).stdout.strip()


def restart_crash_server():
    """Only the crash server is ever restarted by this harness (RULES.md; the lab is restarted by hand, INCIDENTS.md)."""
    import subprocess
    assert CONTAINER == "wm-e3-crash"
    subprocess.run([os.path.expanduser("~/.docker/bin/docker"), "start", "wm-e3-crash"], capture_output=True)
    for _ in range(90):
        try:
            driver().databases.all()
            return True
        except Exception:
            time.sleep(1)
    return False


SETTLE_S = 60
LAST_RESTART = None


def guarded_rows(drv, db, text):
    """native_rows; on a server failure (crash server only): record the container state, restart, return
    (None, None, state, new driver)."""
    try:
        r, ms, n = native_rows(drv, db, text)
        return r, ms, None, drv
    except Exception as e:
        if CONTAINER != "wm-e3-crash":
            raise
        time.sleep(2)
        st = server_state() + " | " + " ".join(str(e).split())[:200]
        log("  SERVER FAILURE:", st)
        restart_crash_server()
        # settle: no timed measurement within SETTLE_S of a restart (coordinator rule, 2026-12-16)
        global LAST_RESTART
        LAST_RESTART = time.time()
        log(f"  restarted; settling {SETTLE_S} s before further timing")
        time.sleep(SETTLE_S)
        return None, None, st, driver()
