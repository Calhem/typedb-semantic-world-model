"""B2.0: B1's client over the driver transport, against production run live on the same database, side by side.

    WM_TYPEDB_ADDRESS=127.0.0.1:1738 uv run --offline python native/b2/harness/transport_check.py [--limit N] FIXTURE ...

For every recorded holds question of each fixture: production's holds (live) and the native answer, each through
its own byte-counting proxy. Compares status, holds, support, conflicts and alternatives exactly, and records per
question the requests, bytes sent and received, and time of each side. The first question of each fixture is cold for
the native side's compiled functions only if the library was just installed (recorded as such).
Writes native/b2/results/transport-<name>.json."""
import argparse
import json
import sys
import time

from common import RESULTS, databases, guard, params, pct, questions

from native.b2.byteproxy import ByteProxy
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect

FIELDS = ("status", "holds", "support", "conflicts", "alternatives")


def production_view(a):
    return {"status": a.status.value, "holds": a.holds, "support": sorted(a.support),
            "conflicts": sorted(a.conflicts), "alternatives": sorted(a.alternatives)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--install", action="store_true", help="(re)install the library first")
    ap.add_argument("--out", default="b2.0")
    a = ap.parse_args()
    host, port = guard().split(":")
    dbs = databases()
    rows, diffs, errors = [], [], []
    with ByteProxy(host, int(port)) as pp, ByteProxy(host, int(port)) as pn:
        prod_driver, nat_driver = connect(f"127.0.0.1:{pp.port}"), connect(f"127.0.0.1:{pn.port}")
        for fx in a.fixtures:
            db = dbs[fx]["database"]
            prod, nat = WorldModel(prod_driver, db), NativeReaders(WorldModel(nat_driver, db))
            if a.install or not nat.installed():
                nat.install()
            client = nat.client()
            for i, q in enumerate(questions(fx)[:a.limit]):
                rec = {"fixture": fx, "i": i}
                q0, pp_ = prod.stats["queries"], pp.reset()
                t0 = time.perf_counter()
                want = production_view(prod.holds(*params(q, production=True)))
                rec["production"] = {"ms": round((time.perf_counter() - t0) * 1000, 2),
                                     "requests": prod.stats["queries"] - q0, "sent": pp.sent, "received": pp.received}
                r0 = client.round_trips
                pn.reset()
                t0 = time.perf_counter()
                try:
                    got = client.holds(*params(q))
                except native_holds_errors as e:
                    errors.append({"fixture": fx, "i": i, "error": f"{type(e).__name__}: {e}"})
                    continue
                rec["native"] = {"ms": round((time.perf_counter() - t0) * 1000, 2),
                                 "requests": client.round_trips - r0, "sent": pn.sent, "received": pn.received}
                d = {k: [got[k], want[k]] for k in FIELDS if got[k] != want[k]}
                rec["same_as_recorded_b1_answer"] = all(got[k] == q["answer"][k] for k in FIELDS)
                if d:
                    diffs.append({"fixture": fx, "i": i, "native_vs_production": d})
                rows.append(rec)
            print(fx, len([r for r in rows if r["fixture"] == fx]), "questions", flush=True)

    def stats(side, k):
        xs = [r[side][k] for r in rows]
        return {"p50": pct(xs, .5), "p95": pct(xs, .95), "max": pct(xs, 1), "total": round(sum(xs), 1)}
    summary = {"questions": len(rows), "different": len(diffs), "errors": len(errors),
               "not_as_recorded": sum(not r["same_as_recorded_b1_answer"] for r in rows),
               **{side: {k: stats(side, k) for k in ("ms", "requests", "sent", "received")}
                  for side in ("production", "native")}}
    print(json.dumps(summary, indent=1))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"transport-{a.out}.json").write_text(json.dumps(
        {"summary": summary, "fixtures": a.fixtures, "different": diffs, "errors": errors, "rows": rows}, indent=1) + "\n")
    return bool(diffs or errors)


native_holds_errors = (__import__("native_holds").Unsupported,)

if __name__ == "__main__":
    sys.exit(main())
