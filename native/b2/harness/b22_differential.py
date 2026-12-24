"""B2.2: native `holds` (or, with --reader judgement, `judgement`) against production run live on the same database (G1): the
whole Answer, evidence and constraint support included, field by field. Requests, bytes and time per call on each side.

    WM_TYPEDB_ADDRESS=127.0.0.1:1738 PYTHONPATH=. uv run --offline python native/b2/harness/b22_differential.py \\
        [--out NAME] [--install] FIXTURE ...

Questions: the recorded question set of each fixture (native/b1/results/questions/<fixture>.json): asked, judged and
generated questions, the edge cases included. Production's refusals (unknown or missing roles) must be the same
refusals natively. Writes native/b2/results/b22-<NAME>.json."""
import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

from common import RESULTS, databases, engine_errors, guard, params, pct, questions

from native.b2.byteproxy import ByteProxy
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "b1/harness"))
import edges as EDGES  # noqa: E402  (B1's edge-case generator)


def norm(x):
    return json.loads(json.dumps(dataclasses.asdict(x) if dataclasses.is_dataclass(x) else x, default=repr))


def norm_judgement(r):
    """A ContentJudgement as comparable data: every field production defines, its claims() and pending, the nested
    constraint judgements likewise; sets that production keeps in hash order (declared rivals) sorted."""
    if r is None:
        return None
    ids = lambda xs: sorted(a.id for a in xs)      # noqa: E731
    return {"key": repr(r.key), "context": repr(r.context), "judgement": r.judgement.name, "reasons": list(r.reasons),
            "value": repr(r.value), "support": ids(r.support), "status": repr(r.status),
            "support_status": repr(r.support_status), "conflicts": ids(r.conflicts), "attestations": ids(r.attestations),
            "claims": r.claims(), "pending": list(r.pending),
            "constraints": [{"kind": c.kind, "type": c.type, "key_roles": list(c.key_roles), "value_role": c.value_role,
                             "key": repr(c.key), "applies": c.applies, "judgement": norm_judgement(c.judgement),
                             "rivals": sorted(repr(x) for x in c.rivals)} for c in r.constraints]}


def run(fn):
    try:
        return ("answer", norm(fn()))
    except engine_errors():
        raise
    except Exception as e:      # noqa: BLE001 - a refusal is part of the answer
        return ("refused", type(e).__name__, str(e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--out", default="b2.2")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--edges", action="store_true", help="add B1's edge cases for the fixtures it uses (edges.WORLDS)")
    ap.add_argument("--reader", default="holds", choices=("holds", "judgement"))
    a = ap.parse_args()
    host, port = guard().split(":")
    dbs = databases()
    calls, diffs, build = [], [], None
    with ByteProxy(host, int(port)) as pp, ByteProxy(host, int(port)) as pn:
        prod_driver, nat_driver = connect(f"127.0.0.1:{pp.port}"), connect(f"127.0.0.1:{pn.port}")
        for fx in a.fixtures:
            db = dbs[fx]["database"]
            prod, nat = WorldModel(prod_driver, db), NativeReaders(WorldModel(nat_driver, db))
            build = nat.build
            if a.install:
                nat.install()
            nat.client()
            n0 = len(calls)
            todo = questions(fx)[:a.limit]
            if a.edges and fx in EDGES.WORLDS:
                w = "w" if fx != "e2-x-lab-1" else sorted({x.world for x in prod.visible("w").values()} or {"w"})[0]
                todo += [{"source": "edge: " + g, "world": w_, "type": ty, "roles": ro, "t": EDGES.T.isoformat(),
                          "as_of": None, "perspective": p_} for g, w_, ty, ro, _, _, p_ in EDGES.cases(prod, w, prod.visible("w"))]
            for q in todo:
                rec = {"fixture": fx, "source": q.get("source"), "type": q["type"], "roles": q["roles"]}
                q0, r0 = prod.stats["queries"], nat.transport.requests
                pp.reset(); pn.reset()
                if a.reader == "holds":
                    ask_p, ask_n = (lambda: prod.holds(*params(q, production=True))), (lambda: nat.holds(*params(q)))
                else:
                    ask_p = lambda: norm_judgement(prod.judgement(*params(q, production=True)))      # noqa: E731
                    ask_n = lambda: norm_judgement(nat.judgement(*params(q, production=True)))       # noqa: E731
                t0 = time.perf_counter(); want = run(ask_p); t1 = time.perf_counter()
                rec["production"] = {"ms": round((t1 - t0) * 1000, 2), "requests": prod.stats["queries"] - q0,
                                     "sent": pp.sent, "received": pp.received}
                t0 = time.perf_counter(); got = run(ask_n); t1 = time.perf_counter()
                rec["native"] = {"ms": round((t1 - t0) * 1000, 2), "requests": nat.transport.requests - r0,
                                 "sent": pn.sent, "received": pn.received}
                rec["outcome"] = want[0] if want[0] == "refused" else want[1]["status" if a.reader == "holds" else "judgement"]
                if got != want:
                    diffs.append({**rec, "native": got, "production": want})
                calls.append(rec)
            print(fx, len(calls) - n0, "questions,", len(diffs), "different so far", flush=True)
    summary = {"calls": len(calls), "different": len(diffs), "build": build,
               "outcomes": {o: sum(c["outcome"] == o for c in calls) for o in sorted({c["outcome"] for c in calls})}}
    ok = [c for c in calls if c["outcome"] != "refused"]
    for side in ("production", "native"):
        summary[side] = {k: {"p50": pct([c[side][k] for c in ok], .5), "p95": pct([c[side][k] for c in ok], .95),
                             "max": pct([c[side][k] for c in ok], 1)} for k in ("ms", "requests", "sent", "received")}
    print(json.dumps(summary, indent=1))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"b22-{a.out}.json").write_text(json.dumps({"summary": summary, "fixtures": a.fixtures,
                                                           "different": diffs[:100], "calls": calls}, indent=1, default=str) + "\n")
    return bool(diffs)


if __name__ == "__main__":
    sys.exit(main())
