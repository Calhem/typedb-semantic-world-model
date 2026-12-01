"""DI-33 compatibility probe (LABS-1.071 items 70-72): can an implementation that does not support `instant` detect and
refuse it, in the database and in an export? Disposable: the database (wm-probe-di33-compat-*) is created here and
dropped at the end; the repository is not changed; production code is used read-only from <checkout>.

    uv run --offline python -I di33_compat_probe.py <checkout> > compat-probe.out.json

1. The implementation at <checkout> (which predates DI-33) opens a database carrying the recorded module
   core-0.4-e-instant and an `instant` record: does anything detect it, and what does the record mean to it?
2. A recorded-module gate (prototype, in this probe only): refuse a database recording a module the implementation
   does not know, before reading anything.
3. Exports: a format-3 document and a document declaring a new format, each through the existing validator (the
   only in-repo consumer), standing for a format-3 consumer.
"""
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from worldmodel import CORE_MODULES, WorldModel, connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402
from worldmodel.semantics import in_interval, verdict  # noqa: E402
from worldmodel.schema_export import validate as V  # noqa: E402
import worldmodel.model as M  # noqa: E402

KNOWN = dict(M.MODULES)                       # what this implementation knows, before the probe registers anything
MODULE_FILE = Path(__file__).resolve().parent / "core-0.4-e-instant.tql"
T = datetime(2026, 11, 3, 9, tzinfo=timezone.utc)
out = {}


class IncompatibleDatabase(Exception):
    pass


def gate(wm, known):
    """Prototype: refuse before reading when the database records a module this implementation does not know."""
    unknown = sorted(set(wm.modules()) - set(known))
    if unknown:
        raise IncompatibleDatabase(f"database {wm.database!r} records module(s) {unknown} that this implementation "
                                   f"does not support (known: {sorted(known)}); nothing was read")


driver = connect()
name = f"wm-probe-di33-compat-{uuid.uuid4().hex[:8]}"
try:
    wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES)
    w = wm.create_world("actual", id="w")
    for kind, n in (("physical-object", "bar"), ("place", "p1")):
        wm.add_entity(kind, n, id=n)
    wm.attest(w, "located-at", {"located": "bar", "place": "p1"}, start=T, end=T, id="a-instant")
    M.MODULES["core-0.4-e-instant"] = ("0.4.0-e-instant", [str(MODULE_FILE)])      # the upgrade, this process only
    wm.install_module("core-0.4-e-instant")
    with wm._writing() as tx:
        # the intended representation (LABS-1.069 §3, M1): end removed, end basis "instant"
        q.run(tx, """match $a isa attestation, has wm-id "a-instant", has end-basis $eb, has valid-to-earliest $te;
            delete has $eb of $a; has $te of $a; insert $a has end-basis "instant";""")
        q.run(tx, """match $a isa attestation, has wm-id "a-instant", has valid-to-latest $tl; delete has $tl of $a;""")
    del M.MODULES["core-0.4-e-instant"]                                            # back to the old implementation

    old = WorldModel.open(name, driver=driver)                                     # the pre-DI-33 implementation
    rec = old.visible(w)["a-instant"]
    held = old.holds(w, "located-at", {"located": "bar", "place": "p1"}, T)
    out["1 pre-DI-33 implementation on an instant database"] = {
        "opened": True, "recorded_modules": sorted(old.modules()),
        "unknown_module_detected": False,
        "end_basis_read": rec.end_basis, "end_read": str(rec.end),
        "in_interval_at_the_instant": in_interval(rec, T), "verdict_at_the_instant": verdict(rec, T),
        "in_interval_after": in_interval(rec, T + timedelta(hours=1)),
        "holds_at_the_instant": str(getattr(held, "status", held)),
        "reading": "no error and no warning; see the values above for what the record means to this implementation",
    }
    try:
        gate(old, KNOWN)
        out["2 recorded-module gate"] = {"refused": False}
    except IncompatibleDatabase as e:
        out["2 recorded-module gate"] = {"refused": True, "error": str(e)}
    out["2 recorded-module gate"]["applies_to"] = ("implementations that ship the gate; one released before it "
                                                   "cannot be made to refuse (section 1 is what it does)")

    fmt3 = {"format": "wm-schema-export/3"}
    fmt4 = {"format": "wm-schema-export/4"}
    out["3 exports through the existing validator"] = {
        "format_3_document_format_field_errors": [e for e in V.validate(fmt3) if e.startswith("$.format")],
        "new_format_document_format_field_errors": [e for e in V.validate(fmt4) if e.startswith("$.format")],
        "reading": "a format-3 consumer checks `format` and the generic schema only, so a format-3 export of an "
                   "upgraded database is accepted (LABS-1.069 schema probe: it builds and validates) with an "
                   "undefined fourth value; a document declaring a new format is refused at `format`",
    }
finally:
    if driver.databases.contains(name):
        driver.databases.get(name).delete()
    driver.close()
print(json.dumps(out, indent=1, default=str))
