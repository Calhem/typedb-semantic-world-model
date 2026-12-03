"""DI-33: list the attestations a database stores as instants (end basis `instant`), with their contents, for
probes/di33_attribute.py --instants. Read only.

    uv run --offline python -I probes/di33_instants.py DATABASE --out FILE
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from typedb.driver import TransactionType  # noqa: E402

from worldmodel.model import connect  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("database")
ap.add_argument("--out", required=True)
a = ap.parse_args()

driver = connect()
rows = []
with driver.transaction(a.database, TransactionType.READ) as tx:
    q = """match $a isa attestation, has wm-id $i, has end-basis "instant"; $a links (content: $c); $c has wm-id $ci;
           fetch { "attestation": $i, "content": $ci };"""
    rows = list(tx.query(q).resolve().as_concept_documents())
out = {"database": a.database, "count": len(rows),
       "instants": sorted({r["attestation"] for r in rows}),
       "contents": sorted({r["content"] for r in rows})}
Path(a.out).write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("database", "count")}))
