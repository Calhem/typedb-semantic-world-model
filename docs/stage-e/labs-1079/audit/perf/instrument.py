"""E3-A performance audit (LABS-1.079, tag perf): run the E2 class-H questions on the selective path, in process, with
the TypeDB driver instrumented at runtime (no production code changed).

    cd <WT> && uv run --offline python -I <OUT>/perf/instrument.py --root <OUT>/perf/rev-<rev> --out <file.jsonl>
        [--rounds 5] [--count] [--scenarios a,b] [--keep]

For each scenario: load the fixture with the unchanged loader into a disposable database named wm-e3a-perf-<...>,
warm up (one pass over its questions, discarded), optionally one counting pass (--count: per query call site, rows,
an approximate payload size, repeated identical queries), then --rounds timing passes. Each plan step records:
reader time (the harness's own step timer), database time (query send + resolve + streaming every answer, plus
transaction open/close), query and transaction counts. Python time = reader time - database time.

Instrumentation points (all runtime wrappers):
- worldmodel.typeql.rows / documents / run: every library query goes through run() (src/worldmodel/typeql.py:53);
  rows()/documents() materialise the answer stream, so their wall time is the full round trip including streaming.
- WorldModel.driver is replaced by a proxy whose transaction() is timed, and whose transactions time __exit__ (close).
- evaluation.e2.plan.reader: each step's Reader.call is wrapped to snapshot the counters per step.
"""
import argparse
import dataclasses
import hashlib
import json
import sys
import time
from pathlib import Path

pc = time.perf_counter


class C:
    db = 0.0
    nq = 0
    ntx = 0
    rows = 0
    size = 0
    depth = 0
    detail = False
    calls = None      # list of call records in --count mode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--scenarios", default="")
    ap.add_argument("--questions", default="", help="comma-separated question ids (default all class H)")
    ap.add_argument("--depth", type=int, default=4, help="worldmodel frames recorded per call site (--count)")
    a = ap.parse_args()
    root = a.root.resolve()
    sys.path[:0] = [str(root), str(root / "src")]
    import evaluation.loader as loader
    loader.PREFIX = "wm-e3a-perf-"
    import worldmodel.typeql as q
    import evaluation.e2.plan as plan
    from evaluation.e2.check import read_fixtures, read_questions
    from evaluation.e2.names import fixture_names

    assert str(Path(q.__file__).resolve()).startswith(str(root)), q.__file__

    orig_run, orig_rows, orig_docs = q.run, q.rows, q.documents

    def caller():
        f = sys._getframe(2)
        chain = []
        while f is not None and len(chain) < a.depth:
            fn = f.f_code.co_filename
            if "/worldmodel/" in fn and not fn.endswith("typeql.py"):
                chain.append(f"{Path(fn).stem}.{f.f_code.co_name}:{f.f_lineno}")
            f = f.f_back
        return " < ".join(chain)

    def size_rows(rs):
        n = 0
        for r in rs:
            for col in r.column_names():
                try:
                    c = r.get(col)
                except Exception:
                    c = None
                if c is not None:
                    n += len(str(c))
        return n

    def record(kind, body, params, t, nrows, sz):
        if C.detail:
            key = hashlib.md5((body + "|" + repr(params)).encode()).hexdigest()[:12]
            C.calls.append({"kind": kind, "site": caller(), "ms": round(t * 1000, 3), "rows": nrows, "size": sz,
                            "key": key, "text": " ".join(body.split())[:160],
                            "batch": len(params) if isinstance(params, list) else 1})

    def run(tx, body, params=None):
        if C.depth:
            return orig_run(tx, body, params)
        t0 = pc()
        r = orig_run(tx, body, params)
        dt = pc() - t0
        C.db += dt
        C.nq += 1
        record("run", body, params, dt, None, None)
        return r

    def mk(orig_kind):
        def wrapped(tx, body, params=None):
            C.depth += 1
            t0 = pc()
            try:
                out = orig_run(tx, body, params)
                out = list(out.as_concept_rows() if orig_kind == "rows" else out.as_concept_documents())
            finally:
                C.depth -= 1
            dt = pc() - t0
            C.db += dt
            C.nq += 1
            C.rows += len(out)
            sz = None
            if C.detail:
                sz = size_rows(out) if orig_kind == "rows" else len(json.dumps(out, default=str))
                C.size += sz
            record(orig_kind, body, params, dt, len(out), sz)
            return out
        return wrapped

    q.run, q.rows, q.documents = run, mk("rows"), mk("documents")

    class TxP:
        def __init__(s, tx):
            s._tx = tx

        def __getattr__(s, n):
            return getattr(s._tx, n)

        def __enter__(s):
            return s

        def __exit__(s, *e):
            t0 = pc()
            r = s._tx.__exit__(*e)
            C.db += pc() - t0
            return r

        def commit(s):
            t0 = pc()
            r = s._tx.commit()
            C.db += pc() - t0
            return r

        def close(s):
            t0 = pc()
            r = s._tx.close()
            C.db += pc() - t0
            return r

    class DrvP:
        def __init__(s, d):
            s._d = d

        def __getattr__(s, n):
            return getattr(s._d, n)

        def transaction(s, *args, **kw):
            t0 = pc()
            tx = s._d.transaction(*args, **kw)
            C.db += pc() - t0
            C.ntx += 1
            return TxP(tx)

    steps_out = []
    orig_reader = plan.reader

    def reader(name, extra=None):
        r = orig_reader(name, extra)

        def call(wm, p, _c=r.call):
            s = (C.db, C.nq, C.ntx, C.rows, C.size, len(C.calls or []))
            t0 = pc()
            try:
                return _c(wm, p)
            finally:
                steps_out.append({"reader": name, "wall_ms": (pc() - t0) * 1000, "db_ms": (C.db - s[0]) * 1000,
                                  "queries": C.nq - s[1], "tx": C.ntx - s[2], "rows": C.rows - s[3],
                                  "size": C.size - s[4] if C.detail else None,
                                  "calls": (C.calls[s[5]:] if C.detail else None)})
        return dataclasses.replace(r, call=call)

    plan.reader = reader

    fixtures = read_fixtures(root / "benchmark/e2/fixtures")
    qs = [q_ for _, _, q_ in read_questions(sorted((root / "benchmark/e2/questions").glob("*.jsonl")))]
    qs = [x for x in qs if x["class"] == "H" and x["plan"]]
    if a.questions:
        want = set(a.questions.split(","))
        qs = [x for x in qs if x["id"] in want]
    scen = sorted({x["scenario"] for x in qs})
    if a.scenarios:
        scen = [s for s in scen if s in a.scenarios.split(",")]
    out = a.out.open("w")
    created = []
    for sid in scen:
        t0 = pc()
        L = loader.load(fixtures[sid])
        created.append(L.wm.database)
        load_ms = (pc() - t0) * 1000
        names, _, _ = fixture_names(L, fixtures[sid])
        L.wm.driver = DrvP(L.wm.driver)
        mine = [x for x in qs if x["scenario"] == sid]

        def one(question, phase, rnd):
            steps_out.clear()
            t1 = pc()
            res = plan.run_plan(L, question, True, None, names)
            wall = (pc() - t1) * 1000
            rec = {"id": question["id"], "scenario": sid, "phase": phase, "round": rnd, "plan_ms": res["ms"],
                   "wall_ms": round(wall, 2), "error": res.get("error") or res.get("plan_error"),
                   "steps": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()}
                             for s in steps_out]}
            out.write(json.dumps(rec, default=str) + "\n")

        try:
            for x in mine:
                one(x, "warmup", 0)
            if a.count:
                C.detail, C.calls = True, []
                for x in mine:
                    C.calls = []
                    one(x, "count", 0)
                C.detail, C.calls = False, None
            for rnd in range(1, a.rounds + 1):
                for x in mine:
                    one(x, "time", rnd)
            out.flush()
        finally:
            L.wm.driver = L.wm.driver._d
            loader.drop(L)
        print(f"{sid}: load {load_ms:.0f} ms, {len(mine)} questions, database {L.wm.database} dropped", flush=True)
    out.close()
    print("created and dropped:", ", ".join(created))


if __name__ == "__main__":
    main()
