"""DI-33 (LABS-1.073 items 66 and 82): make a disposable, exact copy of a retained database and migrate the copy.

The retained database is only read (an export in a read transaction); the copy is imported under a new name that must
start with `wm-copy-`, so this script can never write to, migrate or drop a retained database. The plan comes from the
per-record classification (docs/stage-e/di33-instant/classification/classification.json): only records classified as
demonstrably intended instants without an owner decision are migrated; ambiguous and owner-decided records are left as
they are. Each entry's evidence digest and justification are computed from the entry as classified (naming the
retained database), then the entry is pointed at the copy.

    uv run --offline python -I probes/di33_copy_migrate.py SOURCE COPY [--copy-only] [--drop] [--json OUT]
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from typedb.driver import TransactionType  # noqa: E402

from worldmodel import WorldModel  # noqa: E402
from worldmodel import migration as M  # noqa: E402
from worldmodel.model import connect  # noqa: E402

CLASSIFICATION = ROOT / "docs/stage-e/di33-instant/classification/classification.json"

ap = argparse.ArgumentParser()
ap.add_argument("source")
ap.add_argument("copy")
ap.add_argument("--copy-only", action="store_true", help="copy, do not migrate (an unmigrated control copy)")
ap.add_argument("--drop", action="store_true", help="drop the copy and stop")
ap.add_argument("--json")
a = ap.parse_args()
if not a.copy.startswith("wm-copy-"):
    sys.exit("the copy's name must start with wm-copy- (retained databases are never written)")

driver = connect()
if a.drop:
    if driver.databases.contains(a.copy):
        driver.databases.get(a.copy).delete()
    print(json.dumps({"dropped": a.copy}))
    sys.exit(0)
if driver.databases.contains(a.copy):
    sys.exit(f"{a.copy} exists: drop it first (--drop)")

t0 = time.time()
with tempfile.TemporaryDirectory() as d:
    schema_path, data_path = Path(d) / "schema.tql", Path(d) / "data.typedb"
    driver.databases.get(a.source).export_to_file(str(schema_path), str(data_path))
    driver.databases.import_from_file(a.copy, schema_path.read_text(), str(data_path))
copied = time.time() - t0


def count(db, q):
    with driver.transaction(db, TransactionType.READ) as tx:
        return len(list(tx.query(q).resolve().as_concept_rows()))


same = {q: (count(a.source, q), count(a.copy, q)) for q in
        ("match $x isa attestation;", "match entity $t; $x isa! $t;", "match relation $t; $x isa! $t;",
         "match attribute $t; $x isa! $t;")}
out = {"source": a.source, "copy": a.copy, "copy_seconds": round(copied, 2), "counts_source_copy": same,
       "identical_counts": all(x == y for x, y in same.values())}
if not out["identical_counts"]:
    print(json.dumps(out, indent=1))
    sys.exit("the copy differs from the source")

if not a.copy_only:
    entries = json.loads(CLASSIFICATION.read_text())["records"]
    mine = [{**e, "evidence_digest": M.evidence_digest(e), "justification": M.justification(e), "database": a.copy}
            for e in entries if e["database"] == a.source]
    plan = M.plan(mine, a.copy)
    report = M.migrate(WorldModel(driver, a.copy), plan)
    out.update(classified=len(mine), targets=[t.attestation for t in plan.targets], plan_digest=plan.digest,
               report=report, verify=M.verify(driver, a.copy, expected_run_digest=report.get("run_digest")),
               compatibility=WorldModel.open(a.copy, driver=driver).compatibility().state)
text = json.dumps(out, indent=1, default=str)
print(text)
if a.json:
    Path(a.json).write_text(text)
