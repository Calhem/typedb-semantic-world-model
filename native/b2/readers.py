"""The native core readers (E3-B2). One place for the query templates and for arranging rows into production's
answer types. Every step here is classified, as B1's client is:
- input check: the same refusals as production, raised before any query;
- mechanical: query text, sorting ids, converting values into production's dataclasses;
- orchestration: which query to send next.
No rule of the world model lives here; each reader's module section lists its steps. Readers are added one increment
at a time (B2.1 onwards); a reader that is not defined here cannot be switched on (switch.py)."""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "b1")]
import library  # noqa: E402
import native_holds  # noqa: E402

from native.b2.transport import DriverTransport  # noqa: E402

RETAINED = "127.0.0.1:1735"           # the retained server: the library is never installed there


def metadata(ask):
    """(modules, slots) of a database, read by two queries: what the library build needs (mechanical)."""
    modules = sorted({r["n"] for r in ask("match $m isa schema-module, has module-name $n;")})
    found = {}
    for r in ask("""match $s isa functional-slot, has slot-id $id, has slot-predicate $p, has value-role $v,
        has slot-role $k;"""):
        found.setdefault(r["id"], (r["p"], r["v"], set()))[2].add(r["k"])
    slots = sorted((p, tuple(sorted(k)), v) for p, v, k in found.values())
    return modules, slots


class NativeReaders:
    """The native readers of one WorldModel's database. `build`: "canonical" (the default; the build the gates use) or
    "shared" (TL-P-9 workaround; measured only, see G7)."""

    def __init__(self, wm, build=None):
        self.wm = wm
        self.build = build or os.environ.get("WM_NATIVE_BUILD", "canonical")
        if self.build not in ("canonical", "shared"):
            raise ValueError(f"WM_NATIVE_BUILD must be canonical or shared, not {self.build!r}")
        self.transport = DriverTransport(wm.driver, wm.database)
        self._client = None

    # ---- the library ----------------------------------------------------------------------------------------------
    def library_text(self):
        modules, slots = metadata(self.transport.ask)
        if "core-0.4-a0" not in modules:
            raise native_holds.Unsupported("the database predates propositions with ids (core-0.4-a0)")
        return library.one_text(library.build(slots, modules), self.build == "shared"), modules, slots

    def installed(self):
        return set(re.findall(r"^\s*fun (wm_\w+)\(", self.wm.driver.databases.get(self.wm.database).schema(), re.M))

    def install(self):
        """Define the library in the database (a schema write). Refused on the retained server. An earlier version is
        undefined first, by the names the schema lists."""
        if os.environ.get("WM_TYPEDB_ADDRESS", RETAINED) == RETAINED:
            raise SystemExit("refusing to install the native library on the retained server (set WM_TYPEDB_ADDRESS)")
        from typedb.driver import TransactionType
        text, _, _ = self.library_text()
        old = sorted(self.installed())
        with self.wm.driver.transaction(self.wm.database, TransactionType.SCHEMA) as tx:
            if old:
                tx.query("undefine " + " ".join(f"fun {n};" for n in old)).resolve()
            tx.query(text).resolve()
            tx.commit()
        self._client = None

    def client(self):
        """B1's client over the driver transport (built once per object: it reads the role lattice once)."""
        if self._client is None:
            modules, slots = metadata(self.transport.ask)
            self._client = native_holds.Native(self.transport.ask, slots, library.scopes_for(modules))
        return self._client
