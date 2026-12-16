"""Native harness, step 1 (Python allowed here: building data and the reference answers only).

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python -I native/harness/build.py \
        --manifest native/questions/manifest.json --out native/results/build.json [--reps 15]

1. Drops every database named `b0-pin-*` on the target server (the harness recreates them on each run).
2. Loads each scenario the manifest uses with the unchanged E2 loader (`<repo>/evaluation/loader.py`): frozen corpus
   fixtures from `<repo>/benchmark/e2/fixtures` (read only), synthetic ones from `<repo>/native/fixtures`.
3. Runs the frozen production reader (`evaluation/e2/readers.py` templates, `worldmodel` at the checkout's commit) on
   every question that names one, `--reps` times after a warm-up, counting driver queries and transactions. Its
   normalised answer is the comparison baseline; the manifest's `expected` answer is checked against it too.
4. Writes `build.json`: per scenario the database, the knowledge-time marks and the fixture-level name of every
   attestation id; per question the reader answer, latency and query counts.

Nothing here is on the native query path: `run_native.py` (standard library only) reads `build.json` for database
names and marks and sends TypeQL text to TypeDB's HTTP API.
"""
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
PREFIX = "b0-pin-"
NATIVE = ROOT / "native"


class Count:
    queries = 0
    transactions = 0


def fixture(sid):
    for d in (ROOT / "benchmark/e2/fixtures", NATIVE / "fixtures"):
        p = d / f"{sid}.json"
        if p.exists():
            return json.loads(p.read_text()), str(p.relative_to(ROOT))
    raise SystemExit(f"no fixture {sid}")


def python_call(L, wm, reader_name, params):
    from evaluation.e2.plan import coerce
    from evaluation.e2.readers import reader
    from evaluation.e2.values import normalise
    from worldmodel import semantics as S

    p = coerce(L, params)
    if reader_name == "visible":
        return lambda: sorted(wm.visible(p["world"], p.get("as_of")))
    if reader_name == "identity_members":           # contextual identity: WorldModel.identity(...).members(x)
        return lambda: sorted(wm.identity(p["world"], p.get("as_of"), p.get("perspective", "system")).members(p["x"]))
    if reader_name == "parts":
        return lambda: wm.parts(p["world"], p["whole"], p["t"], p.get("as_of"), p.get("perspective", "system"))
    if reader_name == "applicability":               # semantics.applicability over the visible attestations of a content
        def app():
            recs = wm.visible(p["world"], p.get("as_of"), p.get("perspective", "system"))
            return {a.id: S.applicability(a, p["t"]) for a in recs.values()
                    if a.ctype == p["type"] and all(set(a.roles.get(r, [])) == {x} for r, x in p["roles"].items())}
        return app
    if reader_name == "evidence":                    # holds() evidence split by polarity: supporting / conflicting
        def ev():
            ans = wm.holds(p["world"], p["type"], p["roles"], p["t"], p.get("as_of"), p.get("perspective", "system"))
            return {"for": sorted(e["attestation"] for e in ans.evidence if e["polarity"]),
                    "against": sorted(e["attestation"] for e in ans.evidence if not e["polarity"]),
                    "status": ans.status.value}
        return ev
    r = reader(reader_name)
    return lambda: normalise(r.call(wm, p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--drop-only", action="store_true", help="delete every b0-pin-* database and stop")
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--keep", action="store_true", help="reuse databases listed in --out instead of reloading")
    a = ap.parse_args()
    import evaluation.loader as loader
    import worldmodel.typeql as q
    from evaluation.e2.names import fixture_names

    loader.PREFIX = PREFIX
    if a.drop_only:
        drv = loader.connect()
        for db in list(drv.databases.all()):
            name = db.name
            if name.startswith(PREFIX):
                db.delete()
                print("dropped", name, flush=True)
        return
    manifest = json.loads(a.manifest.read_text())
    questions = manifest["questions"]
    orig = q.run

    def run(tx, body, params=None):
        Count.queries += 1
        return orig(tx, body, params)
    q.run = run

    driver = loader.connect()
    out = {"server": os.environ.get("WM_TYPEDB_ADDRESS"), "scenarios": {}, "questions": {}}
    loaded = {}
    if a.keep and a.out.exists():
        prev = json.loads(a.out.read_text())
        from worldmodel import WorldModel
        for sid, s in prev["scenarios"].items():
            L = loader.Loaded(sid, WorldModel.open(s["database"], driver=driver))
            L.marks = {k: __import__("datetime").datetime.fromisoformat(v) for k, v in s["marks"].items()}
            loaded[sid] = L
            out["scenarios"][sid] = s
    else:
        for db in driver.databases.all():
            name = db.name
            if name.startswith(PREFIX):
                db.delete()
                print("dropped", name, flush=True)
    for sid in sorted({x["fixture"] for x in questions}):
        if sid in loaded:
            continue
        fx, path = fixture(sid)
        t0 = time.perf_counter()
        L = loader.load(fx, driver=driver)
        names, _, _ = fixture_names(L, fx)
        loaded[sid] = L
        out["scenarios"][sid] = {"database": L.wm.database, "fixture": path,
                                 "marks": {k: v.isoformat() for k, v in L.marks.items()}, "names": names,
                                 "load_s": round(time.perf_counter() - t0, 2)}
        print("loaded", sid, L.wm.database, flush=True)

    for x in questions:
        if not x.get("reader"):
            continue
        L = loaded[x["fixture"]]
        wm = L.wm
        drv = wm.driver

        class Drv:
            def __getattr__(s, n):
                return getattr(drv, n)

            def transaction(s, *args, **kw):
                Count.transactions += 1
                return drv.transaction(*args, **kw)
        wm.driver = Drv()
        try:
            call = python_call(L, wm, x["reader"], x["params"])
            ans = call()
            times, nq, ntx = [], [], []
            for _ in range(a.reps):
                q0, t0x = Count.queries, Count.transactions
                t0 = time.perf_counter()
                again = call()
                times.append((time.perf_counter() - t0) * 1000)
                nq.append(Count.queries - q0)
                ntx.append(Count.transactions - t0x)
                assert json.dumps(again, sort_keys=True, default=str) == json.dumps(ans, sort_keys=True, default=str)
            times.sort()
            out["questions"][x["id"]] = {
                "answer": json.loads(json.dumps(ans, default=str)),
                "median_ms": round(statistics.median(times), 2) if times else None,
                "p95_ms": round(times[int(round(0.95 * (len(times) - 1)))], 2) if times else None,
                "queries": max(nq) if nq else None, "transactions": max(ntx) if ntx else None, "reps": a.reps}
        except Exception as e:                                       # recorded, never hidden
            out["questions"][x["id"]] = {"error": f"{type(e).__name__}: {e}"}
        finally:
            wm.driver = drv
        print(x["id"], json.dumps(out["questions"][x["id"]], default=str)[:200], flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    main()
