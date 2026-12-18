"""B2.1: native `visible` and `identity` against production run live on the same database (G1), with requests, bytes
and time per call for each side.

    WM_TYPEDB_ADDRESS=127.0.0.1:1738 PYTHONPATH=. uv run --offline python native/b2/harness/b21_differential.py \\
        [--out NAME] [--install] [--max-asof N] FIXTURE ...

Contexts: every world; the system perspective, every acceptance holder and every attester; knowledge times: now, and
up to N recorded-at instants of the database (spread over its history). Compared:
- visible: the whole dict, every AttestationRecord field. The order of `acceptances` and `superseded_by` is the order
  production's queries happen to return, not part of the contract, so both sides are sorted before comparing.
- identity (full): judged links, links, conflicts, proposed (as a set: listing order), and members, reach, canonical
  and report of every name in a same-as content; identity(ids=[x]) (production's selective path) for every such name:
  members, reach and report of x.
Writes native/b2/results/b21-<NAME>.json."""
import argparse
import dataclasses
import json
import sys
import time

from common import RESULTS, databases, guard, pct

from native.b2.byteproxy import ByteProxy
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect
from typedb.driver import TransactionType


def contexts(driver, db, max_asof):
    with driver.transaction(db, TransactionType.READ) as tx:
        q = lambda s: [r for r in tx.query(s).resolve().as_concept_rows()]       # noqa: E731
        worlds = sorted({r.get("i").get_value() for r in q("match $w isa world, has wm-id $i;")})
        persp = {"system"} | {r.get("i").get_value() for r in q(
            "match { $x isa acceptance (holder: $h); } or { $x isa attestation (attester: $h); }; $h has wm-id $i;")}
        recs = sorted({r.get("r").get_value().datetime_without_nanos for r in q(
            "match $a isa attestation, has recorded-at $r;")})
    step = max(1, len(recs) // max_asof) if recs else 1
    times = [None] + [t.astimezone(__import__("datetime").timezone.utc) for t in recs[::step][:max_asof]]
    return worlds, sorted(persp), times


def norm_visible(v):
    out = {}
    for aid, r in v.items():
        d = dataclasses.asdict(r)
        d["acceptances"] = sorted(map(repr, d["acceptances"]))
        d["superseded_by"] = sorted(map(repr, d["superseded_by"]))
        out[aid] = d
    return out


def norm_identity(i, names):
    return {"judged": dict(sorted(((" ".join(k), list(v)) for k, v in i.judged.items()))),
            "links": i.links, "conflicts": i.conflicts, "proposed": sorted(map(list, i.proposed)),
            "names": {x: {"members": list(i.members(x)), "reach": list(i.reach(x)), "canonical": i.canonical(x),
                          "report": i.report(x)} for x in names}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--out", default="b2.1")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--max-asof", type=int, default=3)
    ap.add_argument("--skip-selective", action="store_true")
    a = ap.parse_args()
    host, port = guard().split(":")
    dbs = databases()
    calls, diffs, errors = [], [], []
    nat_build = None
    with ByteProxy(host, int(port)) as pp, ByteProxy(host, int(port)) as pn:
        prod_driver, nat_driver = connect(f"127.0.0.1:{pp.port}"), connect(f"127.0.0.1:{pn.port}")
        for fx in a.fixtures:
            db = dbs[fx]["database"]
            prod, nat = WorldModel(prod_driver, db), NativeReaders(WorldModel(nat_driver, db))
            if a.install:
                nat.install()
            nat.lattice()
            nat_build = nat.build
            worlds, persp, times = contexts(prod_driver, db, a.max_asof)
            with prod_driver.transaction(db, TransactionType.READ) as tx:
                names = sorted({r.get("i").get_value() for r in tx.query(
                    "match $c isa same-as (same: $x); $x has wm-id $i;").resolve().as_concept_rows()})
            n0 = len(calls)
            for w in worlds:
                for p in persp:
                    for k in times:
                        ctx = {"fixture": fx, "world": w, "perspective": p, "as_of": k.isoformat() if k else None}
                        for reader, run_p, run_n, norm in (
                                ("visible", lambda: prod.visible(w, k, p), lambda: nat.visible(w, k, p), norm_visible),
                                ("identity", lambda: prod.identity(w, k, p), lambda: nat.identity(w, k, p),
                                 lambda i: norm_identity(i, names))):
                            rec = {**ctx, "reader": reader}
                            q0, r0 = prod.stats["queries"], nat.transport.requests
                            pp.reset(); pn.reset()
                            t0 = time.perf_counter(); want = norm(run_p()); t1 = time.perf_counter()
                            rec["size"] = len(want) if reader == "visible" else {
                                "judged": len(want["judged"]), "conflicts": len(want["conflicts"]),
                                "proposed": len(want["proposed"]), "merged_names": sum(len(v["members"]) > 1 for v in want["names"].values())}
                            rec["production"] = {"ms": round((t1 - t0) * 1000, 2), "requests": prod.stats["queries"] - q0,
                                                 "sent": pp.sent, "received": pp.received}
                            try:
                                t0 = time.perf_counter(); got = norm(run_n()); t1 = time.perf_counter()
                            except Exception as e:       # noqa: BLE001 - recorded, and a reason to stop
                                errors.append({**rec, "error": f"{type(e).__name__}: {str(e)[:800]}"})
                                continue
                            rec["native"] = {"ms": round((t1 - t0) * 1000, 2), "requests": nat.transport.requests - r0,
                                             "sent": pn.sent, "received": pn.received}
                            if got != want:
                                keys = sorted(set(got) | set(want))
                                diff = {kk: [got.get(kk), want.get(kk)] for kk in keys if got.get(kk) != want.get(kk)}
                                diffs.append({**rec, "native_vs_production": json.loads(json.dumps(diff, default=str))})
                            calls.append(rec)
                        if not a.skip_selective and k is None:
                            ni = nat.identity(w, k, p)
                            for x in names:
                                pi = prod.identity(w, k, p, ids=[x])
                                if (pi.members(x), pi.reach(x), pi.report(x)) != (ni.members(x), ni.reach(x), ni.report(x)):
                                    diffs.append({**ctx, "reader": "identity(ids)", "name": x})
            print(fx, len(calls) - n0, "calls,", len(diffs), "different,", len(errors), "errors so far", flush=True)

    summary = {"calls": len(calls), "different": len(diffs), "errors": len(errors)}
    for reader in ("visible", "identity"):
        mine = [c for c in calls if c["reader"] == reader]
        summary[reader] = {side: {k: {"p50": pct([c[side][k] for c in mine], .5), "p95": pct([c[side][k] for c in mine], .95),
                                      "max": pct([c[side][k] for c in mine], 1)} for k in ("ms", "requests", "sent", "received")}
                           for side in ("production", "native")} | {"calls": len(mine)}
    print(json.dumps(summary, indent=1))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"b21-{a.out}.json").write_text(json.dumps({"summary": summary, "fixtures": a.fixtures, "build": nat_build, "max_asof": a.max_asof,
                                                           "different": diffs[:200], "errors": errors[:50], "calls": calls}, indent=1, default=str) + "\n")
    return bool(diffs or errors)


if __name__ == "__main__":
    sys.exit(main())
