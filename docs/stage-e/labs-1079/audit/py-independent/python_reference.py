"""E3-A Python-independent execution pilot (LABS-1.079, tag perf): build the reference databases with the Python
library (allowed: only the questions must be answered without it) and record the Python readers' answers, latency and
query counts as the expected answers.

    cd <WT> && uv run --offline python -I <OUT>/py-independent/python_reference.py --out <OUT>/py-independent

Databases are created by the unchanged E2 loader with the prefix wm-e3a-perf- and are KEPT (the TypeQL runs need
them); drop them with drop_databases.py. Writes manifest.json (database per scenario, fixture-level name of every
attestation id, knowledge-time marks) and expected.json (per question step: the reader's normalised answer, median and
p95 reader time over 15 calls after one warm-up, TypeDB queries and transactions per call).
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path.cwd()          # run from WT
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

QUESTIONS = [
    # (id, area, scenario, reader, params)
    ("PI-01", "record lookup", "e2-x-slot-1", "visible", {"world": "w"}),
    ("PI-02a", "judgement at t", "e2-x-core-1", "holds",
     {"world": "w", "type": "classified-as", "roles": {"classified": "pers-bex", "class": "forklift-certified"}, "t": "T10"}),
    ("PI-02b", "judgement at t", "e2-x-core-1", "holds",
     {"world": "w", "type": "classified-as", "roles": {"classified": "pers-arno", "class": "forklift-certified",
                                                       "context": "org-depot"}, "t": "T10"}),
    ("PI-02c", "judgement at t", "e2-x-core-1", "holds",
     {"world": "w", "type": "classified-as", "roles": {"classified": "pers-arno", "class": "forklift-certified"}, "t": "T10"}),
    ("PI-02d", "judgement at t (half-open end)", "e2-c-plant", "holds",
     {"world": "w", "type": "existence", "roles": {"existent": "o-trip"}, "t": "T30"}),
    ("PI-03a", "knowledge time", "e2-xi-chain-1", "holds",
     {"world": "w", "type": "member-of", "roles": {"member": "d1", "group": "fleet-north"}, "t": "T10", "as_of": "@before-denial"}),
    ("PI-03b", "knowledge time", "e2-xi-chain-1", "holds",
     {"world": "w", "type": "member-of", "roles": {"member": "d1", "group": "fleet-north"}, "t": "T10"}),
    ("PI-04a", "perspectives", "e2-xi-chain-1", "holds",
     {"world": "w", "type": "member-of", "roles": {"member": "d1", "group": "fleet-north"}, "t": "T10", "perspective": "fleet-desk"}),
    ("PI-04b", "perspectives", "e2-c-plant", "holds",
     {"world": "w", "type": "describes", "roles": {"description": "a-spike", "occurrence": "o-spike"}, "t": "T15", "perspective": "matcher"}),
    ("PI-05a", "identity (same-as)", "e2-xi-chain-1", "holds",
     {"world": "w", "type": "same-as", "roles": {"same": ["d1", "d4"]}, "t": "T10"}),
    ("PI-05b", "identity (same-as)", "e2-xi-chain-1", "holds",
     {"world": "w", "type": "member-of", "roles": {"member": "d2", "group": "fleet-north"}, "t": "T10"}),
    ("PI-06a", "functional-slot conflict", "e2-x-slot-1", "value_at",
     {"world": "w", "type": "located-at", "subject": "c-7", "t": "T6", "key_role": "located", "value_role": "place"}),
    ("PI-06b", "functional-slot conflict", "e2-x-slot-1", "value_at",
     {"world": "w", "type": "located-at", "subject": "c-7", "t": "T3", "key_role": "located", "value_role": "place"}),
    ("PI-07a", "temporal ordering", "e2-p-timing", "before", {"world": "w", "a": "ev-a1", "b": "ev-b1"}),
    ("PI-07b", "temporal ordering", "e2-p-timing", "before", {"world": "w", "a": "ev-i3", "b": "ev-j3"}),
    ("PI-07c", "temporal ordering + as_of", "e2-p-timing", "before", {"world": "w", "a": "ev-k", "b": "ev-b2", "as_of": "@m-k"}),
    ("PI-07d", "temporal ordering + as_of", "e2-p-timing", "before", {"world": "w", "a": "ev-k", "b": "ev-b2"}),
    ("PI-08", "causal lifting (DI-28)", "e2-c-plant", "causes_of", {"world": "w", "effect": "o-trip", "t": "T15"}),
    ("PI-09", "spatial chain", "e2-s-gantry", "transform_between",
     {"world": "w", "source": "fr-carriage", "target": "fr-hall", "t": "T5"}),
    ("PI-10", "measurement comparison", "e2-m-length-1", "compare_measurements",
     {"world": "w", "bearer": "mast-m5", "quality": "length", "t": "T12"}),
]


class C:
    nq = 0
    ntx = 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--reps", type=int, default=15)
    a = ap.parse_args()
    import evaluation.loader as loader
    loader.PREFIX = "wm-e3a-perf-"
    import worldmodel.typeql as q
    from evaluation.e2.check import read_fixtures
    from evaluation.e2.names import fixture_names
    from evaluation.e2.plan import coerce
    from evaluation.e2.readers import reader
    from evaluation.e2.values import normalise

    orig = q.run

    def run(tx, body, params=None):
        C.nq += 1
        return orig(tx, body, params)
    q.run = run

    fixtures = read_fixtures(ROOT / "benchmark/e2/fixtures")
    manifest, expected = {}, []
    loaded = {}
    for sid in sorted({x[2] for x in QUESTIONS}):
        L = loader.load(fixtures[sid])
        names, _, _ = fixture_names(L, fixtures[sid])
        drv = L.wm.driver

        class Drv:
            def __getattr__(s, n):
                return getattr(drv, n)

            def transaction(s, *x, **k):
                C.ntx += 1
                return drv.transaction(*x, **k)
        L.wm.driver = Drv()
        loaded[sid] = L
        manifest[sid] = {"database": L.wm.database, "names": names,
                         "marks": {k: v.isoformat() for k, v in L.marks.items()}}
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True, default=str) + "\n")
    for qid, area, sid, rname, params in QUESTIONS:
        L = loaded[sid]
        if rname == "visible":
            call = lambda: sorted(L.wm.visible(params["world"]))                       # noqa: E731
        else:
            r = reader(rname)
            p = coerce(L, params)
            call = lambda r=r, p=p: normalise(r.call(L.wm, p))                          # noqa: E731
        ans = call()                       # warm-up (and the answer)
        times, nqs, ntxs = [], [], []
        for _ in range(a.reps):
            n0, t0n = C.nq, C.ntx
            t0 = time.perf_counter()
            again = call()
            times.append((time.perf_counter() - t0) * 1000)
            nqs.append(C.nq - n0)
            ntxs.append(C.ntx - t0n)
            assert json.dumps(again, sort_keys=True, default=str) == json.dumps(ans, sort_keys=True, default=str)
        times.sort()
        expected.append({"id": qid, "area": area, "scenario": sid, "database": L.wm.database, "reader": rname,
                         "params": params, "answer": ans,
                         "python": {"median_ms": round(statistics.median(times), 2),
                                    "p95_ms": round(times[int(round(0.95 * (len(times) - 1)))], 2),
                                    "queries": max(nqs), "transactions": max(ntxs), "reps": a.reps}})
        print(qid, rname, expected[-1]["python"], flush=True)
    (a.out / "expected.json").write_text(json.dumps(expected, indent=1, default=str) + "\n")
    print("databases kept:", ", ".join(v["database"] for v in manifest.values()))


if __name__ == "__main__":
    main()
