"""DI-33 schema probe (LABS-1.069): can the core `end-basis` value constraint be extended with "instant" safely on
TypeDB 3.14.1? Disposable: every database is created here (wm-probe-di33-*) and dropped at the end. Nothing in the
repository is changed; production code is used read-only from <checkout>.

    uv run --offline python -I di33_schema_probe.py <checkout> > di33-schema-probe.json

For each candidate transition statement, on a fresh database built with the full core modules and one attestation of
every end basis (stated, unknown, until-superseded, an equal-ended stated interval, a measurement and an account at
an instant), the probe records:
- whether the transition is accepted, and the error if not;
- that every existing record keeps its end basis and interval (before/after comparison);
- that "instant" can then be written, and an undeclared value is still refused;
- whether applying the transition a second time is accepted (repeated upgrade);
- whether reverting to the three values is refused while an "instant" record exists (rollback safety);
- whether the schema export (format 3) still builds and validates, and what attribution says about end-basis;
- how the existing readers treat an "instant" record (no crash; their verdict).
"""
import json
import sys
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from worldmodel import CORE_MODULES, WorldModel, connect  # noqa: E402
from worldmodel.semantics import verdict  # noqa: E402
from worldmodel import typeql as q  # noqa: E402
import worldmodel.model as M  # noqa: E402

MODULE_FILE = Path(__file__).resolve().parent / "core-0.4-e-instant.tql"
M.MODULES["core-0.4-e-instant"] = ("0.4.0-e-instant", [str(MODULE_FILE)])   # registered in this process only

THREE = '"stated", "unknown", "until-superseded"'
FOUR = '"stated", "unknown", "until-superseded", "instant"'
CANDIDATES = {
    "define-values": f"define attribute end-basis value string @values({FOUR});",
    "redefine-values": f"redefine attribute end-basis value string @values({FOUR});",
    "redefine-annotation-only": f"redefine attribute end-basis @values({FOUR});",
    "module-redefine": "MODULE",          # the same redefine, installed as a recorded core module
}


def T(d, h=9):
    return datetime(2026, 11, d, h, tzinfo=timezone.utc)


def build(driver, name):
    wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES, replace=True)
    w = wm.create_world("actual", id="w")
    for kind, n in (("physical-object", "bar"), ("place", "p1"), ("category", "measurement")):
        wm.add_entity(kind, n, id=n)
    wm.define_unit("kilogram", "mass", id="kilogram")
    wm.define_quality_kind("mass", dimension="mass", id="mass")
    ids = {
        "stated": wm.attest(w, "located-at", {"located": "bar", "place": "p1"}, start=T(1), end=T(3), id="a-stated"),
        "unknown": wm.attest(w, "located-at", {"located": "bar", "place": "p1"}, start=T(4), id="a-unknown"),
        "until": wm.attest(w, "located-at", {"located": "bar", "place": "p1"}, start=T(5), until_superseded=True,
                           id="a-until"),
        "equal": wm.attest(w, "located-at", {"located": "bar", "place": "p1"}, start=T(6), end=T(6), id="a-equal"),
    }
    m = wm.measure(w, "bar", "mass", 2.5, "kilogram", 0.01, start=T(7), id="m-instant")
    ids["measure-content"] = m["content"]
    ids["account-instant"] = None
    return wm, w, ids


def rows(wm):
    with wm._reading() as tx:
        out = q.rows(tx, """match $a isa attestation, has wm-id $id, has end-basis $eb;
            try { $a has valid-from-earliest $fe; }; try { $a has valid-to-earliest $te; };""")
    return sorted((q.opt(r, "id"), q.opt(r, "eb"), str(q.opt(r, "fe")), str(q.opt(r, "te"))) for r in out)


def schema_tx(wm, text):
    try:
        with wm.driver.transaction(wm.database, __import__("typedb.driver", fromlist=["TransactionType"])
                                    .TransactionType.SCHEMA) as tx:
            tx.query(text).resolve()
            tx.commit()
        return "accepted"
    except Exception as e:
        return f"refused: {type(e).__name__}: {' '.join(str(e).split())[:300]}"


def write_tx(wm, text):
    try:
        from typedb.driver import TransactionType
        with wm.driver.transaction(wm.database, TransactionType.WRITE) as tx:
            tx.query(text).resolve()
            tx.commit()
        return "accepted"
    except Exception as e:
        return f"refused: {type(e).__name__}: {' '.join(str(e).split())[:300]}"


def main():
    driver = connect()
    report = {"typedb": "3.14.1 (wm-typedb)", "candidates": {}}
    made = []
    try:
        for label, stmt in CANDIDATES.items():
            name = f"wm-probe-di33-{label}-{uuid.uuid4().hex[:6]}"
            made.append(name)
            r = {"statement": stmt}
            try:
                wm, w, ids = build(driver, name)
                before = rows(wm)
                r["records_before"] = len(before)
                if stmt == "MODULE":
                    try:
                        from worldmodel.model import atomic_schema  # noqa: F401
                        wm.install_module_schema = None
                        with wm.driver.transaction(wm.database, __import__("typedb.driver", fromlist=["x"])
                                                   .TransactionType.SCHEMA) as tx:
                            tx.query(MODULE_FILE.read_text()).resolve()
                            q.run(tx, "insert $m isa schema-module, has module-name == $n, has module-version == $v;",
                                  {"n": "core-0.4-e-instant", "v": "0.4.0-e-instant"})
                            tx.commit()
                        r["transition"] = "accepted"
                    except Exception as e:
                        r["transition"] = f"refused: {type(e).__name__}: {' '.join(str(e).split())[:300]}"
                    stmt = CANDIDATES["redefine-values"]
                else:
                    r["transition"] = schema_tx(wm, stmt)
                after = rows(wm)
                r["records_preserved"] = before == after
                if r["transition"] == "accepted":
                    r["write_instant_on_existing"] = write_tx(wm, """match $a isa attestation, has wm-id "a-equal",
                        has end-basis $eb; delete has $eb of $a; insert $a has end-basis "instant";""")
                    r["write_undeclared_value"] = write_tx(wm, """match $a isa attestation, has wm-id "a-unknown",
                        has end-basis $eb; delete has $eb of $a; insert $a has end-basis "bogus";""")
                    r["repeat_transition"] = schema_tx(wm, stmt)
                    r["records_after_repeat_unchanged_except_migrated"] = [x for x in rows(wm) if x not in after]
                    r["rollback_to_three_values_with_instant_present"] = schema_tx(
                        wm, f"redefine attribute end-basis value string @values({THREE});")
                    wm._reset_caches()
                    vis = wm.visible(w)
                    a = vis.get("a-equal")
                    r["existing_reader_on_instant_record"] = {
                        "end_basis": getattr(a, "end_basis", None),
                        "verdict_at_start": verdict(a, T(6)) if a else None,
                        "verdict_after": verdict(a, T(8)) if a else None}
                    try:
                        from worldmodel.schema_export.export import build_export
                        from worldmodel.schema_export.validate import validate
                        doc = build_export(driver, name)[0]
                        errs = validate(doc)
                        eb = [t for t in json.dumps(doc["schema"]).split("end-basis")[1:2]]
                        r["export"] = {"built": True, "validation_errors": errs[:5] if errs else [],
                                       "end_basis_values_in_export": "instant" in json.dumps(doc["schema"]),
                                       "attribution_status": doc.get("attribution", {}).get("status") or
                                       doc.get("attribution", {}).get("verified")}
                        att = json.dumps(doc.get("attribution", {}))
                        r["export"]["attribution_mentions_end_basis"] = "end-basis" in att
                        r["export"]["attribution_keys"] = sorted(doc.get("attribution", {}))
                        r["export"]["attribution_summary"] = {k: v for k, v in doc.get("attribution", {}).items()
                                                              if not isinstance(v, (list, dict))}
                        r["export"]["end_basis_attribution"] = [
                            x for x in json.dumps(doc.get("attribution", {})).split('"')
                            if "end-basis" in x][:5]
                        r["export"]["format"] = doc.get("format")
                        A = doc.get("attribution", {})
                        r["export"]["attribution_verification"] = A.get("verification")
                        r["export"]["attribution_problems"] = [x for x in (A.get("problems") or [])][:6]
                        r["export"]["attribution_unresolved"] = [x for x in (A.get("unresolved") or [])
                                                                 if "end-basis" in json.dumps(x)][:6]
                        r["export"]["end_basis_fact_attribution"] = {k: v for k, v in (A.get("facts") or {}).items()
                                                                    if "end-basis" in k} if isinstance(A.get("facts"), dict) else None
                    except Exception as e:
                        r["export"] = {"built": False, "error": f"{type(e).__name__}: {' '.join(str(e).split())[:400]}"}
            except Exception as e:
                r["error"] = f"{type(e).__name__}: {e}"
                r["trace"] = traceback.format_exc(limit=3)[-800:]
            report["candidates"][label] = r
    finally:
        for name in made:
            if driver.databases.contains(name):
                driver.databases.get(name).delete()
        report["dropped"] = made
        driver.close()
    print(json.dumps(report, indent=1, default=str))


if __name__ == "__main__":
    main()
