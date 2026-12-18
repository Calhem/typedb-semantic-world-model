"""LABS-1.084 §4: database requests and rows per representative reader, production against the B1 native path.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 \\
        uv run --offline python native/b2/roundtrips.py --out native/b2/results/roundtrips.json

Throwaway server only (databases `b2r-*`). For each of the 60 B0 questions that names a production reader, the
reader is called once after a warm-up, counting queries (every `typeql.run`), transactions and rows returned to
Python (by `typeql.rows` and `typeql.documents`; a caller that iterates `run` itself is counted as a query only).
For every `holds` question the B1 native path (canonical library) is asked the same question, after a warm-up, counting
HTTP queries, rows and response bytes; like production, its one-off schema lookups at start are not counted. Counts do not depend on timing, so one call is enough.
"""
import argparse
import json
import os
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "native/b1"), str(ROOT / "native/harness")]
import build as B0  # noqa: E402  (fixture() and python_call(): the B0 harness's way of calling production readers)
import library  # noqa: E402
import native_holds  # noqa: E402
from typedb_http import Client, rows  # noqa: E402

HTTP = os.environ.get("NATIVE_HTTP", "http://127.0.0.1:8009")


class N:
    queries = transactions = rows = 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    import evaluation.loader as loader
    import worldmodel.typeql as q
    from worldmodel import WorldModel
    from evaluation.e2.plan import coerce

    loader.PREFIX = "b2r-"
    orun, orows, odocs = q.run, q.rows, q.documents

    def run(tx, body, params=None):
        N.queries += 1
        return orun(tx, body, params)

    def rows_(tx, body, params=None):
        r = list(run(tx, body, params).as_concept_rows())
        N.rows += len(r)
        return r

    def docs(tx, body, params=None):
        r = list(run(tx, body, params).as_concept_documents())
        N.rows += len(r)
        return r
    q.run, q.rows, q.documents = run, rows_, docs

    driver = loader.connect()
    for d in driver.databases.all():
        if d.name.startswith("b2r-"):
            d.delete()
    c = Client(HTTP, timeout=300, tx_timeout_ms=120000)
    manifest = json.loads((ROOT / "native/questions/manifest.json").read_text())["questions"]
    out, loaded = {"questions": {}}, {}
    for x in manifest:
        if not x.get("reader"):
            continue
        sid = x["fixture"]
        if sid not in loaded:
            fx, _ = B0.fixture(sid)
            L = loader.load(fx, driver=driver)
            wm = L.wm
            slots = [(p_, tuple(k), v) for p_, cs in sorted(wm.slots().items()) for k, v in cs]
            modules = sorted(wm.modules())
            st, b, _ = c.query(wm.database, library.one_text(library.build(slots, modules), False), "schema", True)
            assert st == 200, b
            loaded[sid] = (L, slots, modules)
        L, slots, modules = loaded[sid]
        wm, drv = L.wm, L.wm.driver

        class Drv:
            def __getattr__(s, n):
                return getattr(drv, n)

            def transaction(s, *args, **kw):
                N.transactions += 1
                return drv.transaction(*args, **kw)
        wm.driver = Drv()
        rec = {"reader": x["reader"], "area": x["area"], "b0_native_round_trips": x.get("round_trips")}
        try:
            call = B0.python_call(L, wm, x["reader"], x["params"])
            call()
            before = (N.queries, N.transactions, N.rows)
            call()
            rec["production"] = {"queries": N.queries - before[0], "transactions": N.transactions - before[1],
                                 "rows_to_python": N.rows - before[2]}
        except Exception as e:                                   # recorded, never hidden
            rec["production"] = {"error": f"{type(e).__name__}: {e}"[:300]}
        finally:
            wm.driver = drv
        if x["reader"] == "holds":
            stats = {"queries": 0, "rows_to_python": 0, "bytes": 0}

            def ask(t, db=wm.database):
                st, b, _ = c.query(db, t)
                assert st == 200, (t[:200], str(b)[:300])
                r = rows(b)
                stats["queries"] += 1
                stats["rows_to_python"] += len(r)
                stats["bytes"] += len(json.dumps(b))
                return r
            p = coerce(L, x["params"])
            nat = native_holds.Native(ask, slots, library.scopes_for(modules))
            at = p.get("t")
            nat.holds(p["world"], p["type"], p["roles"], at, p.get("as_of"), p.get("perspective", "system"))  # warm-up
            stats.update(queries=0, rows_to_python=0, bytes=0)       # the client's one-off schema lookups excluded
            nat.holds(p["world"], p["type"], p["roles"], at, p.get("as_of"), p.get("perspective", "system"))
            rec["b1_native"] = stats
        out["questions"][x["id"]] = rec
        print(x["id"], json.dumps(rec)[:220], flush=True)
    for d in driver.databases.all():
        if d.name.startswith("b2r-"):
            d.delete()
    by = defaultdict(list)
    for r in out["questions"].values():
        by[r["reader"]].append(r)
    summary = {}
    for reader, rs in sorted(by.items()):
        pr = [r["production"] for r in rs if "queries" in r["production"]]
        s = {"questions": len(rs),
             "production_queries": [min(p["queries"] for p in pr), statistics.median(p["queries"] for p in pr),
                                    max(p["queries"] for p in pr)] if pr else None,
             "production_transactions_median": statistics.median(p["transactions"] for p in pr) if pr else None,
             "production_rows_median": statistics.median(p["rows_to_python"] for p in pr) if pr else None,
             "b0_native_round_trips": sorted({r["b0_native_round_trips"] for r in rs})}
        nat = [r["b1_native"] for r in rs if "b1_native" in r]
        if nat:
            s["b1_native_queries"] = [min(n["queries"] for n in nat), statistics.median(n["queries"] for n in nat),
                                      max(n["queries"] for n in nat)]
            s["b1_native_rows_median"] = statistics.median(n["rows_to_python"] for n in nat)
            s["b1_native_bytes_median"] = statistics.median(n["bytes"] for n in nat)
        summary[reader] = s
    out["summary"] = summary
    out["made"] = datetime.now().astimezone().isoformat(timespec="seconds")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
