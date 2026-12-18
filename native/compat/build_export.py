"""The compatibility export: the LABS-1.084 export with has-quality's role `value` as `measured-value`, validated.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 \\
        uv run --offline python native/compat/build_export.py --src <LABS-1.084 export dir> --out <dir>

Run it against a throwaway server only: it creates and deletes databases named `b2c-*`. It changes no source file,
no fixture and no existing database.

1. Copies the export and renames the role in every schema text (the two schemas and the three sample schemas). The
   function libraries and queries do not use the role, and are copied unchanged (checked).
2. Checks every TypeQL file against the reserved words of every TypeDB 3.x release (reserved.py): none may remain.
3. On fresh databases: defines the original and the renamed schema, each with all four libraries (core and complete,
   canonical and shared); every function must be listed and the smoke query answered.
4. Imports each sample twice, with its original and its renamed schema and the same data file, and compares them:
   instances of every type, role players of every role (the renamed role against the old one), and the rows of every
   representative query; then asks each sample question natively on the renamed import, which must give the
   production answer recorded in the query file."""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "native/b1"), str(ROOT / "native/harness"),
                str(ROOT / "native/b2"), str(Path(__file__).resolve().parent)]
import library  # noqa: E402
import native_holds  # noqa: E402
import reserved  # noqa: E402
from export import funs, validate  # noqa: E402
from typedb_http import Client, rows  # noqa: E402
from worldmodel import WorldModel, connect  # noqa: E402

HTTP = os.environ.get("NATIVE_HTTP", "http://127.0.0.1:8009")
PREFIX = "b2c-"
RENAME = "redefine has-quality:value label measured-value;"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def canon(rs):
    return sorted(json.dumps(r, sort_keys=True, default=str) for r in rs)


def census(c, db):
    """Instances per type, and role players per role, by label: the content of a database, independent of names."""
    def q(t):
        st, b, _ = c.query(db, t)
        assert st == 200, (t, str(b)[:300])
        return rows(b)
    types = {r["T"]: r["n"] for r in q("match $x isa! $T; reduce $n = count($x) groupby $T;")}
    roles = {r["R"]: r["n"] for r in q("match $c links ($R: $x); reduce $n = count($x) groupby $R;")}
    return types, roles


def rename_in_typedb(c, schema):
    """The schema text after TypeDB renames the role in a fresh database."""
    db = f"{PREFIX}rename"
    st, b = c._post(f"/v1/databases/{db}", {}, c.token)
    assert st in (200, 201, 204), (st, b)
    try:
        st, b, _ = c.query(db, schema, "schema", True)
        assert st == 200, str(b)[:300]
        st, b, _ = c.query(db, RENAME, "schema", True)
        assert st == 200, str(b)[:300]
        st, text = c.get(f"/v1/databases/{db}/schema")
        return text if isinstance(text, str) else text.decode()
    finally:
        from export import _delete
        _delete(c, db)


def migration_check(c, driver, scratch):
    """Can an existing database move to the new name? A disposable copy of the frozen fixture e2-m-length-1 (it has
    has-quality contents with a `value` player): (a) its exported data into the renamed schema, (b) the rename in
    place. The fixture file is only read."""
    from evaluation.loader import load
    L = load(json.loads((ROOT / "benchmark/e2/fixtures/e2-m-length-1.json").read_text()), driver)
    sp, dp = scratch / "m.schema.tql", scratch / "m.typedb"
    for f in (sp, dp):
        f.unlink(missing_ok=True)
    driver.databases.get(L.wm.database).export_to_file(str(sp), str(dp))
    driver.databases.get(L.wm.database).delete()
    out = {"fixture": "benchmark/e2/fixtures/e2-m-length-1.json (read only)"}
    try:
        driver.databases.import_from_file(f"{PREFIX}m-import", reserved.rename_value_role(sp.read_text()), str(dp))
        out["import_into_renamed_schema"] = "accepted"
    except Exception as e:                                # noqa: BLE001
        out["import_into_renamed_schema"] = "refused: " + " ".join(str(e).split())[:200]
    db = f"{PREFIX}m-inplace"
    driver.databases.import_from_file(db, sp.read_text(), str(dp))
    t0, r0 = census(c, db)
    keys = lambda: sorted(r["k"] for r in rows(c.query(db, "match $c isa has-quality, has proposition-key $k; select $k;")[1]))  # noqa: E731
    k0 = keys()
    st, b, _ = c.query(db, RENAME, "schema", True)
    assert st == 200, b
    t1, r1 = census(c, db)
    moved = {k.replace("has-quality:value", f"has-quality:{reserved.NEW_ROLE}"): v for k, v in r0.items()}
    assert t0 == t1 and moved == r1 and keys() == k0, (t0, t1, r0, r1)
    st, b, _ = c.query(db, f"match $c isa has-quality, links ({reserved.NEW_ROLE}: $v); $v has wm-id $i; select $i;")
    out["rename_in_place"] = {"query": RENAME, "instances": sum(t0.values()), "instances_equal": True,
                              "value_players_moved": r0.get("has-quality:value", 0), "role_players_equal": True,
                              "proposition_keys_unchanged": True, "players_by_new_name": sorted({r["i"] for r in rows(b)})}
    for d in driver.databases.all():
        if d.name.startswith(f"{PREFIX}m-"):
            d.delete()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--image", required=True)
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out, ignore=shutil.ignore_patterns(".DS_Store"))
    report = {"renamed": {}, "reserved_check": {}, "definitions": [], "samples": []}

    driver, c = connect(), Client(HTTP, timeout=300, tx_timeout_ms=120000)
    c.signin()
    for d in driver.databases.all():
        if d.name.startswith(PREFIX):
            d.delete()

    # 1: the rename, in schema texts only. TypeDB renames the role itself (`redefine ... label ...`, TypeQL 3.12.2)
    # and the text is read back, so it is what TypeDB reports; it must hold the same lines as the textual rename
    # (TypeDB lists a relation's roles alphabetically, so only their order may differ).
    for p in sorted(out.rglob("*.tql")):
        rel = str(p.relative_to(out))
        before = p.read_text()
        if rel.startswith(("schema/", "samples/")):
            textual = reserved.rename_value_role(before)
            changed = [(a_, b_) for a_, b_ in zip(before.splitlines(), textual.splitlines()) if a_ != b_]
            assert len(changed) == 2 and len(before.splitlines()) == len(textual.splitlines()), (rel, changed)
            after = rename_in_typedb(c, before)
            assert sorted(after.rstrip().splitlines()) == sorted(textual.rstrip().splitlines()), rel
            p.write_text(after.rstrip() + "\n")
            report["renamed"][rel] = [f"{a_.strip()} -> {b_.strip()}" for a_, b_ in changed]
        else:
            assert "has-quality:value" not in before and not re.search(r"[(,]\s*value\s*:\s*\$", reserved.strip(before)), rel

    # 2: no reserved identifier left, for any TypeDB 3.x
    for p in sorted(out.rglob("*.tql")):
        found = reserved.conflicts(p.read_text())
        assert not any(found.values()), (p, found)
        report["reserved_check"][str(p.relative_to(out))] = {k: "none" for k in found}
    print("rename and reserved-word check ok", flush=True)

    # 3: both schemas, each with all four libraries, on fresh databases
    import export as ex
    ex.PREFIX = PREFIX
    for name in ("core", "complete"):
        for form, base in (("original", src), ("renamed", out)):
            schema = (base / f"schema/uswm-{name}.tql").read_text()
            for build in ("canonical", "shared"):
                text = (out / f"library/{build}/uswm-b1-{build}-{name}.tql").read_text()
                r = validate(c, schema, text, f"{name}-{form}-{build}")
                r["schema"] = form
                report["definitions"].append(r)
                print(r["variant"], "ok", flush=True)

    # 4: samples, imported with each schema, compared
    queries = {}
    for p in sorted((out / "queries").glob("*.tql")):
        fid = re.match(r"\d+-(.*)-[a-z_]+\.tql$", p.name)[1]
        text = p.read_text()
        sent = [s.strip() for s in re.split(r"\n# --- query \d+ of \d+\n", text)[1:]]
        want = json.loads(re.search(r"^# Production answer \(the comparison baseline\): (.*)$", text, re.M)[1])
        queries.setdefault(fid, []).append((p.name, sent, want))
    manifest = json.loads((src / "MANIFEST.json").read_text())
    for fid in sorted(queries):
        data = str(out / f"samples/{fid}.typedb")
        dbs = {}
        for form, base in (("original", src), ("renamed", out)):
            db = dbs[form] = f"{PREFIX}{form}-{fid}"
            driver.databases.import_from_file(db, (base / f"samples/{fid}.schema.tql").read_text(), data)
        t0, r0 = census(c, dbs["original"])
        t1, r1 = census(c, dbs["renamed"])
        moved = {k.replace("has-quality:value", f"has-quality:{reserved.NEW_ROLE}"): v for k, v in r0.items()}
        assert t0 == t1 and moved == r1, (fid, t0, t1, r0, r1)
        wm = WorldModel.open(dbs["original"], driver=driver)
        slots = [(p_, tuple(k), v) for p_, cs in sorted(wm.slots().items()) for k, v in cs]
        modules = sorted(wm.modules())
        entry = {"world": fid, "instances": sum(t0.values()), "types": len(t0), "role_bindings": sum(r0.values()),
                 "has_quality_value_players": r0.get("has-quality:value", 0), "census_equal": True, "queries": []}
        for build in ("canonical", "shared"):
            text = library.one_text(library.build(slots, modules), build == "shared")
            for db in dbs.values():
                st, b, _ = c.query(db, text, "schema", True)
                assert st == 200, (db, str(b)[:300])

            def ask(t, db=dbs["renamed"]):
                st, b, _ = c.query(db, t)
                assert st == 200, (t[:300], str(b)[:300])
                return rows(b)
            nat = native_holds.Native(ask, slots, library.scopes_for(modules))
            for name, sent, want in queries[fid]:
                for t in sent:
                    got = [canon(ask(t, db)) for db in (dbs["original"], dbs["renamed"])]
                    assert got[0] == got[1], (fid, build, name)
                s = manifest["validation"]["samples"][int(name[:2]) - 1]      # queries/NN is the NN-th sample
                assert s["world"] == fid and s["status"] == want["status"], (name, s)
                q = s["question"]
                at = lambda s: datetime.fromisoformat(s) if s else None      # noqa: E731
                ans = nat.holds(q["world"], q["type"], q["roles"], at(q["t"]), at(q["as_of"]), q["perspective"])
                keys = ("status", "holds", "support", "conflicts", "alternatives")
                g = {k: (sorted(ans[k]) if isinstance(ans[k], list) else ans[k]) for k in keys}
                assert g == want, (fid, build, name, g, want)
                entry["queries"].append({"file": name, "build": build, "rows_equal_to_original_schema": True,
                                         "native_answer_equal_to_production": True})
            for db in dbs.values():                       # the next build replaces the library
                st, sch = c.get(f"/v1/databases/{db}/schema")
                old = funs(sch if isinstance(sch, str) else sch.decode())
                st, b, _ = c.query(db, "undefine " + " ".join(f"fun {n};" for n in old), "schema", True)
                assert st == 200, b
        for db in dbs.values():
            driver.databases.get(db).delete()
        report["samples"].append(entry)
        print(fid, "ok", entry["instances"], "instances", len(entry["queries"]), "query checks", flush=True)

    report["migration"] = migration_check(c, driver, out.parent)
    print("migration", report["migration"]["import_into_renamed_schema"][:40], flush=True)
    for d in driver.databases.all():
        if d.name.startswith(PREFIX):
            d.delete()
    m = manifest
    m["export"] = "USWM schema and native B1 function library, compatibility variant (has-quality:measured-value); not the production schema"
    m["made"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    m["compatibility"] = {
        "change": "has-quality's role `value` is exported as `measured-value`: `relates measured-value` and "
                  "`plays has-quality:measured-value`. Nothing else differs from the LABS-1.084 export.",
        "why": "TypeDB 3.0.0 to 3.8.x reserve `value` and reject it as a role name (SYR16). 3.10.0-rc2 onwards accept it.",
        "production_source": "unchanged: the production schema, code, fixtures and databases still name the role `value`. "
                             "A database made by the production code is not compatible with this schema text.",
        "reserved_words_checked": {k: sorted(v) for k, v in reserved.LISTS.items()},
        "validated_on": a.image,
        "built_from": {"export_manifest_made": json.loads((src / "MANIFEST.json").read_text())["made"]},
        "validation": report,
    }
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name == ".DS_Store":
            p.unlink()
    m["files"] = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file() and p.name != "MANIFEST.json"}
    (out / "MANIFEST.json").write_text(json.dumps(m, indent=1) + "\n")
    print("done", len(m["files"]), "files")


if __name__ == "__main__":
    main()
