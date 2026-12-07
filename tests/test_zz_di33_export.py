"""DI-33 (LABS-1.073): export format 4 (required modules, the instant capability, migration provenance), format 3
kept for databases without the instant module, the lossy downgrade refused, and unsupported formats rejected."""

import pytest
from typedb.driver import TransactionType

from di33_support import LEGACY, MIGRATE, classification, dbs, legacy_world  # noqa: F401  (dbs is a fixture)
from worldmodel import compatibility as C
from worldmodel import migration as M
from worldmodel.model import INSTANT_MODULE
import wm_runs

READ, WRITE = TransactionType.READ, TransactionType.WRITE
# each test chooses its modules (legacy databases without the instant module included), so the core-protection run
# (WM_PROFILES=1) leaves them alone
pytestmark = pytest.mark.own_profiles


def test_format_4_describes_a_migrated_database_and_refuses_format_3(dbs, driver):
    from worldmodel.schema_export.export import as_format, build_export
    from worldmodel.schema_export.parse import SchemaExportError
    from worldmodel.schema_export.validate import consumable, validate
    wm, out = legacy_world(dbs)
    report = M.migrate(wm, M.plan(classification(wm.database, out, ["e1", "e2"]), wm.database))
    doc, _, attr, _ = build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-")
    assert doc["format"] == "wm-schema-export/4" and validate(doc) == [] and consumable(doc) == []
    assert attr.verified                                    # the module replay reproduces core-0.4-e-instant exactly
    assert doc["requires"]["core_modules"][INSTANT_MODULE] == "0.4.0-e-instant"
    assert "instant-end-basis/0.4" in doc["requires"]["capabilities"]
    assert doc["temporal"]["end_basis_values"] == ["stated", "unknown", "until-superseded", "instant"]
    [run] = doc["migration"]["runs"]
    assert run["status"] == "complete" and run["run_digest"] == report["run_digest"]
    assert sorted(m["attestation"] for m in run["migrated"]) == sorted(out["att"][k] for k in ("e1", "e2"))
    for fmt in ("wm-schema-export/3", "wm-schema-export/2"):
        with pytest.raises(SchemaExportError, match="Export in wm-schema-export/4 instead"):
            as_format(doc, fmt)
        with pytest.raises(SchemaExportError, match="cannot represent"):
            build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-", format=fmt)
    tampered = json_copy(doc)
    tampered["migration"]["runs"][0]["migrated"][0]["record_digest"] = "0" * 64
    assert any("run digest or count does not match" in e for e in validate(tampered))
    tampered = json_copy(doc)
    tampered["migration"]["runs"][0]["status"] = "in-progress"
    assert any("is in-progress" in e for e in validate(tampered))


def json_copy(doc):
    import json
    return json.loads(json.dumps(doc))


def test_a_database_without_the_instant_module_still_exports_format_3(dbs, driver):
    from worldmodel.schema_export.export import build_export
    from worldmodel.schema_export.validate import validate
    wm = dbs(LEGACY)
    doc4, _, _, _ = build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-")
    doc3, _, _, _ = build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-", format="wm-schema-export/3")
    assert doc3["format"] == "wm-schema-export/3" and validate(doc3) == []
    assert doc4["temporal"]["instant"] is None and doc4["migration"]["runs"] == []
    assert {k: v for k, v in doc3.items() if k not in ("format", "export")} == \
        {k: v for k, v in doc4.items() if k not in ("format", "export", "requires", "temporal", "migration")}


def test_unsupported_formats_and_required_modules_are_refused(dbs, driver, monkeypatch):
    from worldmodel.schema_export.export import build_export
    from worldmodel.schema_export.parse import SchemaExportError
    from worldmodel.schema_export.validate import consumable, validate
    wm = dbs()
    with pytest.raises(SchemaExportError, match="cannot write format 'wm-schema-export/5'"):
        build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-", format="wm-schema-export/5")
    doc, _, _, _ = build_export(driver, wm.database, prefix=wm_runs.namespace() + "export-")
    future = json_copy(doc)
    future["format"] = "wm-schema-export/5"
    assert validate(future) and consumable(future) == [
        "format 'wm-schema-export/5' is not one this implementation reads (wm-schema-export/1, wm-schema-export/2, "
        "wm-schema-export/3, wm-schema-export/4)"]
    needs = json_copy(doc)
    needs["requires"]["capabilities"].append("geometry/0.5")
    needs["requires"]["core_modules"]["core-0.5-geometry"] = "0.5.0"
    assert consumable(needs) == ["capability 'geometry/0.5' is not provided",
                                 "core module 'core-0.5-geometry' 0.5.0 is not supported"]
    monkeypatch.setattr(C, "PROVIDED", C.PROVIDED - {"instant-end-basis/0.4"})   # an implementation without DI-33
    assert "capability 'instant-end-basis/0.4' is not provided" in consumable(doc)

