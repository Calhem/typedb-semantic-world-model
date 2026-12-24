"""B2.3: native value_at and value_of (--reader value), facts_about (--reader facts) or history (--reader history)
against production run live on the same database (G1): the whole answer, evidence included, field by field; refusals
must be the same refusals. Requests, bytes and time per call on each side.

    WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:native/b2/harness uv run --offline python \\
        native/b2/harness/b23_differential.py --reader value [--out NAME] [--install] FIXTURE ...

Questions: native/b2/results/questions-b23/<fixture>.json (b23_questions.py). Writes native/b2/results/b23-<NAME>.json."""
import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime

from common import RESULTS, databases, engine_errors, guard, pct

from native.b2.byteproxy import ByteProxy
from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect
from worldmodel.semantics import TIMELESS

QUESTIONS = RESULTS / "questions-b23"
READERS = {"value": ("value_at", "value_of"), "facts": ("facts_about",), "history": ("history",)}


def args(q):
    """The question as production's arguments (a timeless question with production's TIMELESS marker)."""
    at = lambda s: datetime.fromisoformat(s) if s else None      # noqa: E731
    t = TIMELESS if q.get("timeless") else at(q.get("t"))
    ctx = dict(as_of=at(q.get("as_of")), perspective=q.get("perspective") or "system")
    r = q["reader"]
    if r == "value_at":
        extra = {k: q[k] for k in ("key_role", "value_role") if q.get(k)}
        return (q["world"], q["type"], q["subject"], t), {**ctx, **extra}
    if r == "value_of":
        return (q["world"], q["type"], q["key"], t), ctx
    if r == "facts_about":
        return (q["world"], q["subject"], t), ctx
    return (q["world"], q["subject"]), {"type": q.get("type"), **ctx}


def norm(x):
    return json.loads(json.dumps(dataclasses.asdict(x) if dataclasses.is_dataclass(x) else x, default=repr))


def run(fn):
    try:
        return ("answer", norm(fn()))
    except engine_errors():
        raise
    except Exception as e:      # noqa: BLE001 - a refusal is part of the answer
        return ("refused", type(e).__name__, str(e))


def outcome(r, reader):
    if r[0] == "refused":
        return "refused"
    if reader in ("value_at", "value_of"):
        return r[1]["status"]
    return "empty" if not r[1] else "some"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixtures", nargs="+")
    ap.add_argument("--reader", required=True, choices=sorted(READERS))
    ap.add_argument("--out", default="b2.3")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    host, port = guard().split(":")
    dbs = databases()
    calls, diffs, build = [], [], None
    with ByteProxy(host, int(port)) as pp, ByteProxy(host, int(port)) as pn:
        prod_driver, nat_driver = connect(f"127.0.0.1:{pp.port}"), connect(f"127.0.0.1:{pn.port}")
        for fx in a.fixtures:
            f = QUESTIONS / f"{fx}.json"
            if not f.exists():
                print(fx, "no questions", flush=True)
                continue
            db = dbs[fx]["database"]
            prod, nat = WorldModel(prod_driver, db), NativeReaders(WorldModel(nat_driver, db))
            build = nat.build
            if a.install:
                nat.install()
            nat.client()
            n0 = len(calls)
            todo = [q for q in json.loads(f.read_text()) if q["reader"] in READERS[a.reader]][:a.limit]
            for q in todo:
                pos, kw = args(q)
                rec = {"fixture": fx, "source": q["source"], "reader": q["reader"], "question": q}
                q0, r0 = prod.stats["queries"], nat.transport.requests
                pp.reset(); pn.reset()
                t0 = time.perf_counter(); want = run(lambda: getattr(prod, q["reader"])(*pos, **kw)); t1 = time.perf_counter()
                rec["production"] = {"ms": round((t1 - t0) * 1000, 2), "requests": prod.stats["queries"] - q0,
                                     "sent": pp.sent, "received": pp.received}
                t0 = time.perf_counter(); got = run(lambda: getattr(nat, q["reader"])(*pos, **kw)); t1 = time.perf_counter()
                rec["native"] = {"ms": round((t1 - t0) * 1000, 2), "requests": nat.transport.requests - r0,
                                 "sent": pn.sent, "received": pn.received}
                rec["outcome"] = outcome(want, q["reader"])
                if got != want:
                    diffs.append({**rec, "native_answer": got, "production_answer": want})
                calls.append(rec)
            print(fx, len(calls) - n0, "questions,", len(diffs), "different so far", flush=True)
    summary = {"reader": a.reader, "calls": len(calls), "different": len(diffs), "build": build,
               "outcomes": {o: sum(c["outcome"] == o for c in calls) for o in sorted({c["outcome"] for c in calls})}}
    ok = [c for c in calls if c["outcome"] != "refused"]
    for side in ("production", "native"):
        summary[side] = {k: {"p50": pct([c[side][k] for c in ok], .5), "p95": pct([c[side][k] for c in ok], .95),
                             "max": pct([c[side][k] for c in ok], 1)} for k in ("ms", "requests", "sent", "received")}
    print(json.dumps(summary, indent=1))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"b23-{a.out}.json").write_text(json.dumps({"summary": summary, "fixtures": a.fixtures,
                                                           "different": diffs[:100], "calls": calls}, indent=1,
                                                          default=str) + "\n")
    return bool(diffs)


if __name__ == "__main__":
    sys.exit(main())
