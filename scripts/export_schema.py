"""Export the schema of a TypeDB database (LABS-1.024): schema.tql, schema.json, schema-explorer.html, manifest.json.

    uv run python scripts/export_schema.py <database> [--out DIR] [--require-verified] [--format 4|3|2]
    uv run python scripts/export_schema.py --reference [--out docs/schema]

--format (LABS-1.050, LABS-1.073): `wm-schema-export/4` by default. Formats 3 and 2 are written only where they can
represent the database;
a database with a set-valued event-role constraint is refused (exit 1, nothing written), never downgraded.

--reference builds a temporary database with the full core and every registered profile, in their canonical order,
exports it, and deletes it: this is the committed reference export under docs/schema/.

Exit status: 0 exported; 1 refused (the exporter could not account for the schema exactly, or the format cannot
represent it; nothing is written);
2 exported, but --require-verified was given and the replay did not verify the attribution.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from worldmodel import CORE_MODULES, PROFILES, WorldModel, connect  # noqa: E402
from worldmodel.schema_export import SchemaExportError  # noqa: E402
from worldmodel.schema_export.export import export_to  # noqa: E402

REFERENCE = "wm-schema-reference"


def build_reference(driver, name=REFERENCE):
    """The reference database: the full core, then every registered profile in registration order."""
    wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES)
    for p in PROFILES:
        wm.install_profile(p)
    return wm


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("database", nargs="?")
    ap.add_argument("--reference", action="store_true", help="export a fresh reference database (core + profiles)")
    ap.add_argument("--out", type=Path, help="output directory (default: exports/<database>, or docs/schema)")
    ap.add_argument("--require-verified", action="store_true", help="exit 2 unless the attribution is verified")
    ap.add_argument("--format", choices=("4", "3", "2"), default="4",
                    help="export format (default 4). 3 and 2 only where it can represent the database: refused, nothing "
                         "written, if an event-role constraint is set-valued (LABS-1.050)")
    args = ap.parse_args(argv)
    if bool(args.database) == args.reference:
        ap.error("give a database name, or --reference")
    driver = connect()
    made = None
    try:
        if args.reference:
            if driver.databases.contains(REFERENCE):
                ap.error(f"database {REFERENCE!r} exists; delete it first")
            made = build_reference(driver)
            database, out = REFERENCE, args.out or ROOT / "docs" / "schema"
        else:
            database, out = args.database, args.out or ROOT / "exports" / args.database
        try:
            doc, written, timings = export_to(driver, database, out, format=f"wm-schema-export/{args.format}")
        except SchemaExportError as e:
            print(f"export refused: {e}", file=sys.stderr)
            return 1
        a = doc["attribution"]
        print(f"exported {database} to {out}: {', '.join(written)}")
        print(f"  schema: {doc['schema']['counts']}")
        print(f"  checks: parse exact, query cross-check passed, round trip identical")
        print(f"  attribution: {a['verification']} {a['counts']}")
        for p in a["problems"][:20]:
            print(f"    - {p}")
        print("  time: " + ", ".join(f"{k} {v:.2f} s" for k, v in timings.items()))
        return 2 if args.require_verified and a["verification"] != "verified" else 0
    finally:
        if made is not None:
            driver.databases.get(REFERENCE).delete()


if __name__ == "__main__":
    sys.exit(main())
