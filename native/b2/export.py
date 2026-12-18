"""LABS-1.084 §6: build the schema and function export from fresh disposable databases, and validate it.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 \\
        uv run --offline python native/b2/export.py --image "<typedb image and digest>" --out <dir>

Run it against a throwaway server only: it creates and deletes databases named `b2x-*`.

1. Creates two databases with the production code: the complete core (`CORE_MODULES`), and the core with every
   registered profile. Their schema text is read back from TypeDB, so it is what the production code builds.
2. Generates the B1 library for each: the canonical text, and the build with the TL-P-9 workaround ("shared").
   Layer 6 is generated from each database's own slot records, as it is for every installed database.
3. Validates all four libraries on fresh databases made from the exported schema text alone: the library must define
   without error, list every expected function, and answer a smoke query.
4. Loads three sample worlds with the production loader, exports each (schema text and TypeDB's binary data file),
   imports it again under a new name, installs the canonical library and asks one question of each kind. The query
   texts the client sends are written out as the representative queries, with the answer the production reader gives;
   a native answer that differs fails the export.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "native/b1"), str(ROOT / "native/harness"),
                str(ROOT / "native/b1/harness")]
import library  # noqa: E402
import native_holds  # noqa: E402
from typedb_http import Client, rows  # noqa: E402
from worldmodel import CORE_MODULES, PROFILES, WorldModel, connect  # noqa: E402

HTTP = os.environ.get("NATIVE_HTTP", "http://127.0.0.1:8009")
SAMPLES = ["nx-lineage", "org-offices", "e2-x-slot-1"]
PREFIX = "b2x-"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def funs(text):
    return re.findall(r"^\s*fun (\w+)\(", text, re.M)


def drop_ours(driver):
    for d in driver.databases.all():
        if d.name.startswith(PREFIX):
            d.delete()


def libraries(slots, modules):
    parts = library.build(slots, modules)
    return {"canonical": library.one_text(parts, False), "shared": library.one_text(parts, True)}, parts


def validate(c, schema, text, label):
    """A fresh database from the exported schema text, then the library; every function listed; a smoke query."""
    db = f"{PREFIX}v-{label}"
    c.get("/v1/databases")
    st, b = c._post(f"/v1/databases/{db}", {}, c.token)
    assert st in (200, 201, 204), (label, st, b)
    try:
        st, b, _ = c.query(db, schema, "schema", True)
        assert st == 200, (label, "schema", str(b)[:400])
        st, b, _ = c.query(db, text, "schema", True)
        assert st == 200, (label, "library", str(b)[:400])
        st, listed = c.get(f"/v1/databases/{db}/schema")
        listed = listed if isinstance(listed, str) else listed.decode()
        missing = sorted(set(funs(text)) - set(funs(listed)))
        assert not missing, (label, missing)
        st, b, _ = c.query(db, 'match let $s, $h in wm_status("holds", 0); select $s, $h;')
        assert st == 200 and len(rows(b)) == 1 and rows(b)[0]["h"] == "true", (label, rows(b) if st == 200 else b)
        return {"variant": label, "functions": len(funs(text)), "schema_and_library_defined": True,
                "functions_listed": True, "smoke_query": 'wm_status("holds", 0) gives one row: ' + json.dumps(rows(b)[0], sort_keys=True)}
    finally:
        c._delete(db) if hasattr(c, "_delete") else _delete(c, db)


def _delete(c, db):
    import urllib.request
    r = urllib.request.Request(f"{c.base}/v1/databases/{db}", method="DELETE",
                               headers={"Authorization": f"Bearer {c.token}"})
    urllib.request.urlopen(r, timeout=60).read()


def pick(questions):
    """One question of each kind of answer, asked ones first."""
    order = {"asked": 0, "judged": 1, "generated": 2}
    seen, out = set(), []
    for q in sorted((q for q in questions if "answer" in q), key=lambda q: order[q["source"]]):
        a = q["answer"]
        kind = (a["status"], bool(a["constraint_support"]), bool(a["alternatives"]), a["holds"])
        if kind not in seen:
            seen.add(kind)
            out.append(q)
    return out[:6]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    for d in ("schema", "library/canonical", "library/shared", "samples", "queries"):
        (out / d).mkdir(parents=True)
    driver, c = connect(), Client(HTTP, timeout=300, tx_timeout_ms=120000)
    c.signin()
    drop_ours(driver)
    report = {"validations": [], "samples": []}

    # 1 and 2: schemas and libraries
    built = {}
    for name, profiles in (("core", []), ("complete", sorted(PROFILES))):
        wm = WorldModel.create(f"{PREFIX}{name}", driver=driver, modules=CORE_MODULES)
        for p in profiles:
            wm.install_profile(p)
        schema = driver.databases.get(wm.database).schema()
        (out / f"schema/uswm-{name}.tql").write_text(schema.rstrip() + "\n")
        slots = [(p_, tuple(k), v) for p_, cs in sorted(wm.slots().items()) for k, v in cs]
        modules = sorted(wm.modules())
        texts, parts = libraries(slots, modules)
        for build, text in texts.items():
            (out / f"library/{build}/uswm-b1-{build}-{name}.tql").write_text(text)
        if name == "complete":
            for fname, t in parts:
                (out / f"library/canonical/layers/{fname}").parent.mkdir(exist_ok=True)
                (out / f"library/canonical/layers/{fname}").write_text(t)
        built[name] = {"schema": schema, "texts": texts, "slots": slots, "modules": modules, "profiles": profiles}
        driver.databases.get(wm.database).delete()

    # 3: validation on fresh databases from the exported schema text
    for name, b in built.items():
        for build, text in b["texts"].items():
            r = validate(c, b["schema"], text, f"{name}-{build}")
            report["validations"].append(r)
            print(r, flush=True)

    # 4: sample worlds, exported, re-imported, asked
    from evaluation.loader import load
    n = 0
    for fid in SAMPLES:
        fx = next(p for d in ("benchmark/e1/fixtures", "benchmark/e2/fixtures", "benchmark/e2s/fixtures", "native/fixtures")
                  for p in [ROOT / d / f"{fid}.json"] if p.exists())
        L = load(json.loads(fx.read_text()), driver)
        src = L.wm.database
        sp, dp = out / f"samples/{fid}.schema.tql", out / f"samples/{fid}.typedb"
        driver.databases.get(src).export_to_file(str(sp), str(dp))
        driver.databases.get(src).delete()
        for build in ("canonical", "shared"):
            db = f"{PREFIX}s-{fid}-{build}"
            driver.databases.import_from_file(db, sp.read_text(), str(dp))
            wm = WorldModel.open(db, driver=driver)
            slots = [(p_, tuple(k), v) for p_, cs in sorted(wm.slots().items()) for k, v in cs]
            modules = sorted(wm.modules())
            text = library.one_text(library.build(slots, modules), build == "shared")
            same = text in [b["texts"][build] for b in built.values()]
            st, bd, _ = c.query(db, text, "schema", True)
            assert st == 200, bd
            sent = []

            def ask(t, db=db):
                sent.append(t)
                st, bd, _ = c.query(db, t)
                assert st == 200, (t[:300], str(bd)[:400])
                return rows(bd)
            nat = native_holds.Native(ask, slots, library.scopes_for(modules))
            qs = json.loads((ROOT / f"native/b1/results/questions/{fid}.json").read_text())
            for q in pick(qs):
                sent.clear()
                at = lambda s: datetime.fromisoformat(s) if s else None      # noqa: E731
                got = nat.holds(q["world"], q["type"], q["roles"], at(q["t"]), at(q["as_of"]), q["perspective"])
                want = q["answer"]
                keys = ("status", "holds", "support", "conflicts", "alternatives")
                g = {k: (sorted(got[k]) if isinstance(got[k], list) else got[k]) for k in keys}
                w = {k: (sorted(want[k]) if isinstance(want[k], list) else want[k]) for k in keys}
                assert g == w, (fid, q, g, w)
                if build == "shared":
                    continue
                n += 1
                head = (f"# Sample world: {fid} (samples/{fid}.*). Question: is {q['type']} {json.dumps(q['roles'])} the case\n"
                        f"# in world {q['world']!r} at valid time {q['t']}, for perspective {q['perspective']!r}, known as of "
                        f"{q['as_of'] or 'now'}?\n# Production answer (the comparison baseline): {json.dumps(w)}\n"
                        f"# The native library gives the same. The client sends these {len(sent)} queries in turn; "
                        f"each is one TypeDB read.\n")
                (out / f"queries/{n:02d}-{fid}-{want['status'].lower()}.tql").write_text(
                    head + "\n".join(f"\n# --- query {i + 1} of {len(sent)}\n{t.strip()}\n" for i, t in enumerate(sent)))
                report["samples"].append({"world": fid, "question": {k: q[k] for k in ("type", "roles", "t", "as_of",
                                          "perspective", "world")}, "status": want["status"], "queries": len(sent),
                                          "equal_to_production": True})
            report.setdefault("sample_library_identical_to_export", {})[f"{fid}-{build}"] = same
            driver.databases.get(db).delete()
        report.setdefault("shared_build_equal_on_samples", True)
        print(fid, "ok", flush=True)

    drop_ours(driver)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    files = sorted(p for p in out.rglob("*") if p.is_file())
    manifest = {
        "export": "USWM schema and native B1 function library (LABS-1.084)",
        "experimental": "The B1 library is experimental. It is not part of the production schema, and no production "
                        "reader uses it.",
        "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "typedb": {"server": a.image, "edition": "TypeDB CE 3.14.1",
                   "python_driver_used_to_build": "typedb-driver 3.14.0"},
        "repository": {"name": "typedb-semantic-world-model", "commit": commit,
                       "validated_b1_revision": "1faf463 (branch feature/e3-b1-core)"},
        "core_modules": list(CORE_MODULES), "profiles": sorted(PROFILES),
        "functions": {f"{b}-{n}": len(funs(t)) for n, x in built.items() for b, t in x["texts"].items()},
        "validation": report,
        "files": {str(p.relative_to(out)): sha(p) for p in files},
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: manifest[k] for k in ("functions",)}), n, "sample queries")


if __name__ == "__main__":
    main()
