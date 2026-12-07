"""INFRA-1 (LABS-1.076): execution-specific ownership of test databases, and run locks.

Each test execution (a pytest session) is a **run** with its own id and namespace, `wm-test-r<12 hex>-`. The run keeps
a **ledger**: a JSON file that records every database the run creates through its driver. A run may delete a database
only if all three hold (`deletable`):
- the name is in the run's own namespace;
- the name is in the run's own ledger (it created it);
- the name is not protected (retained, reference, evaluation, migration and benchmark databases never are deletable).
A prefix match alone is never proof of ownership, and nothing deletes a database whose owner is uncertain: databases
of other runs, of runs that are gone, and old-style `wm-test-<hex>` names are reported, never deleted.

A run that is alive holds an exclusive lock on its own ledger's lock file, so liveness does not depend on process ids
(the operating system releases the lock when the process ends, however it ends). An interrupted run leaves its ledger;
`scripts/wm_test_runs.py` lists such stale runs and deletes their databases on explicit request only.

**Run locks** (per TypeDB server address): test sessions take the server lock **shared**, so test executions may
overlap; benchmarks, gates and performance validation take it **exclusive** (`scripts/wm_exclusive.py`), so they run
alone, as before. Processes started inside an exclusive run inherit it through `WM_RUN_LOCK_TOKEN`.

State lives in `WM_TEST_STATE_DIR` (default `~/.cache/worldmodel-test-runs`), outside the repository."""

import fcntl
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

PREFIX = "wm-test-"
NAMESPACE = re.compile(r"^wm-test-r[0-9a-f]{12}-")
PROTECTED = re.compile(r"^(wm-probe-|wm-reference-|wm-eval-|wm-copy-|wm-bench-|wm-e2-|wm-e1-)")
TOKEN_ENV = "WM_RUN_LOCK_TOKEN"


def state_dir():
    d = Path(os.environ.get("WM_TEST_STATE_DIR") or Path.home() / ".cache" / "worldmodel-test-runs")
    d.mkdir(parents=True, exist_ok=True)
    return d


def server_address():
    return os.environ.get("WM_TYPEDB_ADDRESS", "127.0.0.1:1735")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slug(address):
    return re.sub(r"[^0-9A-Za-z]+", "_", address)


def deletable(name, run_id, ledger_databases):
    """The ownership rule: own namespace, own ledger, not protected. All three are required."""
    return (name.startswith(f"{PREFIX}r{run_id}-") and NAMESPACE.match(name) is not None
            and name in ledger_databases and PROTECTED.match(name) is None)


# ---- the server lock ---------------------------------------------------------------------------------------------------
class LockRefused(RuntimeError):
    pass


class ServerLock:
    """Shared (test sessions) or exclusive (benchmarks, gates) advisory lock for one TypeDB server address."""

    def __init__(self, mode, address=None, label=""):
        assert mode in ("shared", "exclusive")
        self.mode, self.address, self.label = mode, address or server_address(), label
        self.path = state_dir() / f"server-{_slug(self.address)}.lock"
        self.holder_path = state_dir() / f"server-{_slug(self.address)}.holder.json"
        self.fd = None
        self.token = None

    def acquire(self):
        inherited = os.environ.get(TOKEN_ENV)
        if inherited and self._holder().get("token") == inherited:
            self.token = inherited                         # inside an exclusive run: already held by our parent
            return self
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        flag = fcntl.LOCK_SH if self.mode == "shared" else fcntl.LOCK_EX
        try:
            fcntl.flock(self.fd, flag | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(self.fd)
            self.fd = None
            h = self._holder()
            who = (f"an exclusive run ({h.get('label') or '?'}, pid {h.get('pid')}, since {h.get('started')})"
                   if self.mode == "shared" and h else "running test sessions" if self.mode == "exclusive"
                   else "another exclusive run")
            raise LockRefused(f"TypeDB server {self.address} is locked by {who}; refusing to start a "
                              f"{self.mode} run")
        if self.mode == "exclusive":
            self.token = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"
            self.holder_path.write_text(json.dumps({"token": self.token, "pid": os.getpid(), "label": self.label,
                                                    "started": _now(), "address": self.address}))
        return self

    def _holder(self):
        try:
            return json.loads(self.holder_path.read_text())
        except (OSError, ValueError):
            return {}

    def release(self):
        if self.fd is not None:
            if self.mode == "exclusive":
                self.holder_path.unlink(missing_ok=True)
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            self.fd = None


# ---- runs and ledgers --------------------------------------------------------------------------------------------------
class Run:
    """One test execution: its id, namespace, ledger and liveness lock."""

    def __init__(self, address=None, command=None):
        self.id = uuid.uuid4().hex[:12]
        self.namespace = f"{PREFIX}r{self.id}-"
        self.address = address or server_address()
        self.ledger = state_dir() / f"run-{self.id}.json"
        self._alive_fd = os.open(state_dir() / f"run-{self.id}.lock", os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(self._alive_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.record = {"run": self.id, "namespace": self.namespace, "address": self.address, "pid": os.getpid(),
                       "started": _now(), "command": (command or " ".join(sys.argv))[:300], "databases": [],
                       "cleanup_failed": {}, "finished": None}
        self._save()

    def _save(self):
        tmp = self.ledger.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.record, indent=1))
        tmp.replace(self.ledger)

    def name(self, tag=""):
        """A fresh database name in this run's namespace (recorded when the database is created)."""
        return f"{self.namespace}{tag}{uuid.uuid4().hex[:10]}"

    def record_created(self, name):
        if name not in self.record["databases"]:
            self.record["databases"].append(name)
            self._save()

    def owns(self, name):
        return deletable(name, self.id, self.record["databases"])

    def teardown(self, driver):
        """Delete this run's remaining databases (only those `deletable`); report everything else. Never raises."""
        report = {"deleted": [], "failed": {}, "recorded_not_deletable": [], "foreign": []}
        try:
            existing = {db.name for db in driver.databases.all()}
        except Exception as e:                              # the server is unreachable: keep the ledger for later
            report["failed"]["<list>"] = repr(e)
            self.record["cleanup_failed"] = report["failed"]
            self._save()
            return report
        for name in self.record["databases"]:
            if name not in existing:
                continue
            if not self.owns(name):
                report["recorded_not_deletable"].append(name)
                continue
            try:
                driver.databases.get(name).delete()
                report["deleted"].append(name)
            except Exception as e:                          # e.g. in use: recorded, the next database is still tried
                report["failed"][name] = repr(e)
        report["foreign"] = sorted(n for n in existing if n.startswith(PREFIX) and not n.startswith(self.namespace))
        self.record["cleanup_failed"] = report["failed"]
        self.record["finished"] = _now()
        self._save()
        return report

    def close(self, report):
        """Remove the ledger when nothing of the run is left; otherwise keep it for `wm_test_runs.py`."""
        if not report["failed"] and not report["recorded_not_deletable"]:
            self.ledger.unlink(missing_ok=True)
            (state_dir() / f"run-{self.id}.lock").unlink(missing_ok=True)
        fcntl.flock(self._alive_fd, fcntl.LOCK_UN)
        os.close(self._alive_fd)


def run_alive(run_id):
    """True while the run's process holds its liveness lock (released by the system when the process ends)."""
    p = state_dir() / f"run-{run_id}.lock"
    if not p.exists():
        return False
    fd = os.open(p, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    finally:
        os.close(fd)
    return False


def ledgers():
    out = []
    for p in sorted(state_dir().glob("run-*.json")):
        try:
            out.append(json.loads(p.read_text()))
        except (OSError, ValueError):
            out.append({"run": p.stem[4:], "unreadable": True, "databases": []})
    return out


# ---- the recording driver ----------------------------------------------------------------------------------------------
class _RecordingDatabases:
    def __init__(self, inner, run):
        self._inner, self._run = inner, run

    def create(self, name):
        self._run.record_created(name)                     # recorded first: an interrupted create is still owned
        return self._inner.create(name)

    def __getattr__(self, attr):
        return getattr(self._inner, attr)


class RecordingDriver:
    """The session driver: every database created through it is recorded in the run's ledger."""

    def __init__(self, inner, run):
        self._inner, self._run = inner, run
        self.databases = _RecordingDatabases(inner.databases, run)

    def __getattr__(self, attr):
        return getattr(self._inner, attr)


CURRENT = {"run": None}


def db_name(tag=""):
    """A fresh database name in the current test run's namespace."""
    run = CURRENT["run"]
    if run is None:
        raise RuntimeError("no test run: db_name() is for the pytest session (tests/conftest.py)")
    return run.name(tag)


def namespace():
    return CURRENT["run"].namespace
