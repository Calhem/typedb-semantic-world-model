"""Narrow compatibility test of the original and the corrected export on another TypeDB version. Records, fixes nothing.

    cd <repo> && uv run --offline python native/compat/check_version.py --http http://127.0.0.1:8011 \\
        --grpc 127.0.0.1:1740 --original <LABS-1.084 export> --corrected <compatibility export> --out <json>

Run it against a disposable server only: it creates and deletes databases named `cv-*`.
1. Each schema text (core and complete), original and corrected, defined on a fresh database: the outcome is recorded.
2. On each corrected schema that defines, each of the four libraries: recorded.
3. Each sample: its corrected schema and data file imported with the Python driver; where that and the library work,
   every representative query run and every sample question asked natively, compared with the production answer."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "native/b1"), str(ROOT / "native/harness")]
import library  # noqa: E402
import native_holds  # noqa: E402
from typedb_http import Client, rows  # noqa: E402

PREFIX = "cv-"


def message(b):
    m = b.get("message") if isinstance(b, dict) else str(b)
    return " ".join(str(m).split())[:600]


def fresh(c, db):
    st, b = c._post(f"/v1/databases/{db}", {}, c.token)
    return st in (200, 201, 204), (st, b)


def drop(c, db):
    import urllib.request
    try:
        r = urllib.request.Request(f"{c.base}/v1/databases/{db}", method="DELETE",
                                   headers={"Authorization": f"Bearer {c.token}"})
        urllib.request.urlopen(r, timeout=60).read()
    except Exception:                                    # noqa: BLE001
        pass


def define(c, db, text):
    st, b, _ = c.query(db, text, "schema", True)
    return {"ok": st == 200, "error": None if st == 200 else message(b)}


def main():
    ap = argparse.ArgumentParser()
    for a in ("--http", "--grpc", "--original", "--corrected", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    orig, corr = Path(a.original), Path(a.corrected)
    c = Client(a.http, timeout=300, tx_timeout_ms=120000)
    c.signin()
    st, version = c.get("/v1/version")
    out = {"server": version, "when": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "schemas": [], "libraries": [], "samples": []}

    for name in ("core", "complete"):
        for form, base in (("original", orig), ("corrected", corr)):
            db = f"{PREFIX}{name}-{form}"
            drop(c, db)
            ok, why = fresh(c, db)
            assert ok, why
            r = define(c, db, (base / f"schema/uswm-{name}.tql").read_text())
            out["schemas"].append({"schema": name, "form": form, **r})
            print(name, form, r["ok"], (r["error"] or "")[:160], flush=True)
            if form == "corrected" and r["ok"]:
                for build in ("canonical", "shared"):
                    lib = (corr / f"library/{build}/uswm-b1-{build}-{name}.tql").read_text()
                    db2 = f"{PREFIX}{name}-{build}"
                    drop(c, db2)
                    fresh(c, db2)
                    define(c, db2, (corr / f"schema/uswm-{name}.tql").read_text())
                    r2 = define(c, db2, lib)
                    if r2["ok"]:
                        st, b, _ = c.query(db2, 'match let $s, $h in wm_status("holds", 0); select $s, $h;')
                        r2["smoke_query"] = rows(b) if st == 200 else message(b)
                    out["libraries"].append({"schema": name, "build": build, **r2})
                    print(" ", build, r2["ok"], (r2["error"] or "")[:160], flush=True)
                    drop(c, db2)
            drop(c, db)

    # 3: samples
    manifest = json.loads((corr / "MANIFEST.json").read_text())
    try:
        from worldmodel import connect                  # the production connection, to this server
        driver = connect(a.grpc)
    except Exception as e:                               # noqa: BLE001
        driver, out["driver"] = None, f"the Python driver (3.14.0) could not connect: {' '.join(str(e).split())[:300]}"
    for fid in sorted({s["world"] for s in manifest["validation"]["samples"]}):
        entry = {"world": fid}
        out["samples"].append(entry)
        db = f"{PREFIX}s-{fid}"
        drop(c, db)
        if driver is None:
            entry["import"] = "not attempted: no driver connection"
            continue
        try:
            driver.databases.import_from_file(db, (corr / f"samples/{fid}.schema.tql").read_text(),
                                              str(corr / f"samples/{fid}.typedb"))
            entry["import"] = "ok"
        except Exception as e:                           # noqa: BLE001
            entry["import"] = "refused: " + " ".join(str(e).split())[:500]
            print(fid, entry["import"][:200], flush=True)
            continue
        st, b, _ = c.query(db, "match $s isa schema-module, has module-name $n; select $n;")
        modules = sorted({r["n"] for r in rows(b)}) if st == 200 else []
        st, b, _ = c.query(db, """match $f isa functional-slot, has slot-id $id, has slot-predicate $p, has value-role $v,
            has slot-role $r; select $id, $p, $v, $r;""")          # as WorldModel.slots reads them
        found = {}
        for r in rows(b) if st == 200 else []:
            found.setdefault(r["id"], (r["p"], r["v"], set()))[2].add(r["r"])
        slots = sorted((p, tuple(sorted(k)), v) for p, v, k in found.values())
        lib = library.one_text(library.build(slots, modules), False)
        r = define(c, db, lib)
        entry["library"] = r
        if not r["ok"]:
            print(fid, "library refused", r["error"][:160], flush=True)
            drop(c, db)
            continue

        def ask(t):
            st, b, _ = c.query(db, t)
            if st != 200:
                raise RuntimeError(message(b))
            return rows(b)
        nat = native_holds.Native(ask, slots, library.scopes_for(modules))
        entry["questions"] = []
        for i, s in enumerate(manifest["validation"]["samples"]):
            if s["world"] != fid:
                continue
            q, name = s["question"], sorted((corr / "queries").glob(f"{i + 1:02d}-*.tql"))[0]
            want = json.loads(re.search(r"^# Production answer \(the comparison baseline\): (.*)$", name.read_text(), re.M)[1])
            at = lambda x: datetime.fromisoformat(x) if x else None      # noqa: E731
            try:
                got = nat.holds(q["world"], q["type"], q["roles"], at(q["t"]), at(q["as_of"]), q["perspective"])
                g = {k: (sorted(got[k]) if isinstance(got[k], list) else got[k]) for k in want}
                entry["questions"].append({"file": name.name, "equal_to_production": g == want,
                                           **({} if g == want else {"got": g, "want": want})})
            except Exception as e:                       # noqa: BLE001
                entry["questions"].append({"file": name.name, "error": " ".join(str(e).split())[:400]})
        print(fid, "questions", [x.get("equal_to_production", x.get("error", "")[:80]) for x in entry["questions"]], flush=True)
        drop(c, db)
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
