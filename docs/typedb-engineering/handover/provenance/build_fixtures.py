"""PROVENANCE ONLY (needs the USWM repository; the TypeDB team does not need to run this).

Builds the synthetic benchmark fixture databases exactly as the audit's python_reference.py did (unchanged E2 loader,
public writer functions), then defines the pilot function library and exports each database with the TypeDB
driver's export (schema + binary data file). The package's TypeQL data files are made from these databases by
dump_typeql.py (standard library, HTTP).

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1737 uv run --offline python -I <handover>/provenance/build_fixtures.py \
        --prefix b0-tlp- --functions <repo>/docs/stage-e/labs-1079/audit/py-independent/queries/functions.tql \
        --export-dir <handover>/repro/TL-P-1/fixture-export e2-x-core-1 [more scenarios]
Prints one JSON line per scenario: {"scenario", "database", "marks", "names"}.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+")
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--functions", action="append", default=[])
    ap.add_argument("--export-dir", type=Path)
    a = ap.parse_args()
    assert a.prefix.startswith("b0-tlp")
    import evaluation.loader as loader
    loader.PREFIX = a.prefix
    from evaluation.e2.check import read_fixtures
    from evaluation.e2.names import fixture_names
    from typedb.driver import TransactionType
    fixtures = read_fixtures(ROOT / "benchmark/e2/fixtures")
    for sid in a.scenarios:
        if sid.endswith(".json"):              # a fixture file (e.g. native/fixtures/nx-lineage.json)
            fx = json.loads(Path(sid).read_text())
            sid = fx["id"]
            fixtures[sid] = fx
        L = loader.load(fixtures[sid])
        names, _, _ = fixture_names(L, fixtures[sid])
        drv, db = L.wm.driver, L.wm.database
        for f in a.functions:
            with drv.transaction(db, TransactionType.SCHEMA) as tx:
                tx.query(Path(f).read_text()).resolve()
                tx.commit()
        if a.export_dir:
            d = a.export_dir / sid
            d.mkdir(parents=True, exist_ok=True)
            for p in (d / "schema.tql", d / "data.typedb"):
                p.unlink(missing_ok=True)
            drv.databases.get(db).export_to_file(str(d / "schema.tql"), str(d / "data.typedb"))
        print(json.dumps({"scenario": sid, "database": db, "names": names,
                          "marks": {k: v.isoformat() for k, v in L.marks.items()}}), flush=True)


if __name__ == "__main__":
    main()
