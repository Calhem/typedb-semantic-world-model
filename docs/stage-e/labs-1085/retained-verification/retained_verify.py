"""Read-only verification of the retained TypeDB server (127.0.0.1:1735) after the 2026-12-18 restart.

Only read transactions; no function definitions, no `with fun`, nothing written. For every database:
  - the production compatibility gate (worldmodel.compatibility.assess) and, where the modules are library modules,
    library_schema_differences between the stored schema text and the library's expected schema;
  - schema text sha256 and an instance census (instances per concrete entity/relation/attribute type);
and, for the reference worlds, the raw TypeQL queries recorded in docs/core-0.4/*-output.md, re-run and compared
row for row with the rows recorded there.

  uv run --offline python -I retained_verify.py <checkout> <out.json>
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT / "src")]
from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB  # noqa: E402
from worldmodel import compatibility as compat  # noqa: E402
from worldmodel import typeql as q  # noqa: E402

d = TypeDB.driver("127.0.0.1:1735", Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
R = TransactionType.READ
out = {"databases": {}, "recorded_queries": []}

for db in sorted(x.name for x in d.databases.all()):
    schema = d.databases.get(db).schema()
    rec = {"schema_sha256": hashlib.sha256(schema.encode()).hexdigest(), "schema_lines": schema.count("\n")}
    with d.transaction(db, R) as tx:
        a = compat.assess(tx, db, schema)
        rec["gate"] = {"state": a.state, "readable": a.readable, "opaque_verified": a.opaque_verified,
                       "problems": a.problems, "modules": a.modules}
        try:
            rec["library_schema_differences"] = compat.library_schema_differences(schema, dict(a.modules))
        except Exception as e:  # noqa: BLE001
            rec["library_schema_differences"] = f"not applicable: {type(e).__name__}: {str(e)[:160]}"
        census = {}
        for kind in ("entity", "relation", "attribute"):
            for r in tx.query(f"match {kind} $t;").resolve().as_concept_rows():
                t = r.get("t").get_label()
                try:
                    n = list(tx.query(f"match $x isa! {t}; reduce $n = count;").resolve().as_concept_rows())
                except Exception as e:  # noqa: BLE001 - an abstract type has no direct instances
                    if "INF11" not in str(e):
                        raise
                    continue
                c = n[0].get("n").get_integer() if n else 0
                if c:
                    census[t] = c
        rec["census"] = census
        rec["instances"] = sum(census.values())
    out["databases"][db] = rec

BLOCK = re.compile(r"### (?P<label>[^\n]+)\n```\n(?P<query>.*?)\n```\n(?P<rows>(?:  [^\n]*\n?)*)", re.S)
names = set(out["databases"])
for f in sorted((ROOT / "docs/core-0.4").glob("*-output.md")):
    text = f.read_text()
    m = re.search(r"database '([^']+)'", text.splitlines()[0])
    db = m.group(1) if m else None
    for b in BLOCK.finditer(text):
        query = b.group("query").strip()
        if not query.startswith("match"):
            continue
        want = [line[2:] for line in b.group("rows").splitlines() if line.startswith("  ")]
        entry = {"file": f.name, "database": db, "label": b.group("label"), "recorded_rows": len(want)}
        if db not in names:
            entry["result"] = "database not on the server"
        else:
            with d.transaction(db, R) as tx:
                got = sorted(json.dumps(x, sort_keys=True) for x in q.documents(tx, query))
            entry["rows_now"] = len(got)
            entry["result"] = "identical" if got == sorted(want) else "different"
            if got != sorted(want):
                entry["only_recorded"] = sorted(set(want) - set(got))[:5]
                entry["only_now"] = sorted(set(got) - set(want))[:5]
        out["recorded_queries"].append(entry)

Path(sys.argv[2]).write_text(json.dumps(out, indent=1, default=str) + "\n")
s = out["recorded_queries"]
print({k: sum(1 for e in s if e["result"] == k) for k in {e["result"] for e in s}})
for db, r in out["databases"].items():
    print(db, r["gate"]["state"], "opaque" if r["gate"]["opaque_verified"] else "", r["instances"],
          "schema-diff:" + (str(len(r["library_schema_differences"])) if isinstance(r["library_schema_differences"], list) else r["library_schema_differences"][:70]))
