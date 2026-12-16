"""LABS-1.080 D, slow case 1: the audit's native "question context" (exp3: 6 parts + 4 value_at + 16 holds; audit
median 2,137 ms native vs 605 ms Python). Same data as the audit (exp3_production.build, seeds 11 and 12, imported
read-only from the audit directory), on the lab server, database b0-perf-ctx.

    uv run --offline python -I native/perf/rc_context.py [--reps 3]

Measured per question context (20 contexts per seed: 2 perspectives x 2 knowledge times x 5 valid times):
  production   the production readers (wm.parts x6, value_at x4, holds x16), queries and transactions counted
  A-audit      the audit's 6 native queries, unchanged (unbound subjects: every thing, every whole, every place)
  B-tally      3 queries: parts_at1 for every whole, judged1 for every located-at content, deciding for support
  C-rows       2 queries: deciding rows for every located-at and every part-of content; client mapping
Decomposition (one context): each audit query alone; intermediate cardinalities (contents, deciding rows, judged
rows, excluded_by candidate pairs); cost of deciding vs judged vs tally over the same contents (repeated evaluation).
Correctness: B and C are compared field by field with the production answers (classification as in exp3).
Writes data/rc_context.json.
"""
import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "src"), str(REPO / "docs/stage-e/labs-1079/audit/nat-experiments")]
import lib  # noqa: E402
import exp3_production as exp3  # noqa: E402  (audit code, read-only: build() and the question grid)
from compare import judgement, closure_from_rows  # noqa: E402
from worldmodel.semantics import Status  # noqa: E402

DB = "b0-perf-ctx"


def classify(ans):
    return exp3.classify(ans)


def prod_context(wm, w, things, places, parts, p, k, t):
    out = {}
    for whole in parts[:6]:
        out[("parts", whole)] = tuple(sorted(wm.parts(w, whole, t, k, p)))
    for x in things:
        a = wm.value_at(w, "located-at", x, t, k, p)
        out[("value", x)] = (tuple(sorted(a.values)), a.status == Status.DISPUTED and bool(a.values))
        for pl in places:
            a = wm.holds(w, "located-at", {"located": x, "place": pl}, t, k, p)
            out[("holds", x, pl)] = (classify(a), tuple(sorted(a.support)))
    return out


def head(p):
    return f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{p}";'


def audit_queries(p, K, T):
    H = head(p)
    return [
        f"""match {H} $x isa physical-object, has wm-id $xid; let $y in parts_at($x, $w, $p, {K}, {T}); $y has wm-id $yid;""",
        f"""match {H} $x isa physical-object, has wm-id $xid; let $pl, $j in slot_values($x, $w, $p, {K}, {T}); $pl has wm-id $plid;""",
        f"""match {H} $x isa physical-object, has wm-id $xid; let $c1, $c2 in slot_conflicts($x, $w, $p, {K}, {T});""",
        f"""match {H} $c isa located-at (located: $x, place: $pl); $x has wm-id $xid; $pl has wm-id $plid; let $j in judged($c, $w, $p, {K}, {T});""",
        f"""match {H} $c isa located-at (located: $x, place: $pl); $x has wm-id $xid; $pl has wm-id $plid; let $a, $v in deciding($c, $w, $p, {K}, {T}); $a has wm-id $aid;""",
        f"""match {H} $x isa physical-object, has wm-id $xid; $pl isa place, has wm-id $plid; let $a in excluded_by($x, $pl, $w, $p, {K}, {T}); $a has wm-id $aid;""",
    ]


def tally_queries(p, K, T):
    H = head(p)
    return [
        f"""match {H} $x isa physical-object, has wm-id $xid; let $y in parts_at1($x, $w, $p, {K}, {T}); $y has wm-id $yid; select $xid, $yid;""",
        f"""match {H} $c isa located-at (located: $x, place: $pl); $x has wm-id $xid; $pl has wm-id $plid; let $j in judged1($c, $w, $p, {K}, {T}); select $xid, $plid, $j;""",
        f"""match {H} $c isa located-at (located: $x, place: $pl); $x has wm-id $xid; $pl has wm-id $plid; let $a, $v in deciding($c, $w, $p, {K}, {T}); $a has wm-id $aid; select $xid, $plid, $aid;""",
    ]


def rows_queries(p, K, T):
    H = head(p)
    return [
        f"""match {H} $c isa located-at (located: $x, place: $pl); $x has wm-id $xid; $pl has wm-id $pid; let $a, $v in deciding($c, $w, $p, {K}, {T}); $a has wm-id $aid; select $c, $xid, $pid, $v, $aid;""",
        f"""match {H} $c isa part-of (whole: $u, part: $v); $u has wm-id $uid; $v has wm-id $vid; let $a, $vv in deciding($c, $w, $p, {K}, {T}); select $c, $uid, $vid, $vv;""",
    ]


def slot_answers(js, sup, things, places):
    """js: {(x, pl): judgement}, sup: {(x, pl): {attestation ids}} -> value and holds answers (exp3 rules)."""
    out = {}
    for x in things:
        mine = {pl: j for (xx, pl), j in js.items() if xx == x and j}
        vals = sorted(pl for pl, j in mine.items() if j in ("holds", "disputed"))
        holding = {pl for pl, j in mine.items() if j == "holds"}
        disputed = any(j == "disputed" for j in mine.values()) or len(holding) > 1
        out[("value", x)] = (tuple(vals), disputed and bool(vals))
        for pl in places:
            if pl in mine:
                j = mine[pl]
                if j == "holds" and len(holding) > 1:
                    j = "disputed"
                out[("holds", x, pl)] = (j, tuple(sorted(sup.get((x, pl), ()))))
            elif len(holding) == 1 and not any(j == "disputed" for j in mine.values()):
                out[("holds", x, pl)] = ("excluded", tuple(sorted(sup.get((x, next(iter(holding))), ()))))
            else:
                out[("holds", x, pl)] = ("none", ())
    return out


def answers_B(rs, things, places, parts):
    out = {}
    pp = defaultdict(set)
    for r in rs[0]:
        pp[r["xid"]].add(r["yid"])
    for whole in parts[:6]:
        out[("parts", whole)] = tuple(sorted(pp.get(whole, ())))
    js = {(r["xid"], r["plid"]): r["j"] for r in rs[1]}
    sup = defaultdict(set)
    for r in rs[2]:
        sup[(r["xid"], r["plid"])].add(r["aid"])
    out.update(slot_answers(js, sup, things, places))
    return out


def answers_C(rs, things, places, parts):
    out = {}
    per = defaultdict(lambda: [set(), set(), None])
    for r in rs[0]:
        d = per[r["c"]]
        d[0].add(r["v"])
        d[1].add(r["aid"])
        d[2] = (r["xid"], r["pid"])
    js = {d[2]: judgement(d[0]) for d in per.values()}
    sup = {d[2]: d[1] for d in per.values()}
    for whole in parts[:6]:
        out[("parts", whole)] = closure_from_rows(rs[1], whole)
    out.update(slot_answers(js, sup, things, places))
    return out


class Failed(Exception):
    pass


STATE = {}


def run_set(drv, texts):
    rs, per = [], []
    for t in texts:
        with lib.MemWatch(0.5) as mem:
            r, ms, fail, STATE["drv"] = lib.guarded_rows(STATE.get("drv", drv), DB, t)
        if fail:
            raise Failed(fail)
        STATE.setdefault("mem", []).append((t[:60], mem.start, mem.peak))
        rs.append(r)
        per.append((ms, len(r)))
    return rs, per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    drv = lib.driver()
    out = {"seeds": {}}
    for seed in (11, 12):
        drv = STATE.get("drv", drv)
        wm, w, things, places, parts, last = exp3.build(drv, DB, seed)
        counter = lib.Counting(wm.driver)
        wm.driver = counter
        mid = last - (last - exp3.h(0)) / 2
        grid = [(p, k, t) for p in ("system", "bob") for k in (None, mid)
                for t in (exp3.h(1), exp3.h(4), exp3.h(7), exp3.h(12), exp3.h(20))]
        res = defaultdict(lambda: defaultdict(list))
        expected = {}
        for p, k, t in grid:
            expected[(p, k, t)] = prod_context(wm, w, things, places, parts, p, k, t)     # warm-up + answers
            for _ in range(a.reps):
                s0 = counter.snapshot()
                t0 = time.perf_counter()
                prod_context(wm, w, things, places, parts, p, k, t)
                res["production"]["ms"].append((time.perf_counter() - t0) * 1000)
                s1 = counter.snapshot()
                res["production"]["queries"].append(s1[1] - s0[1])
                res["production"]["tx"].append(s1[0] - s0[0])
                res["production"]["rows"].append(s1[2] - s0[2])
        lib.define(drv, DB, (HERE / "variants" / "audit.tql").read_text())
        lib.define(drv, DB, (HERE / "variants" / "tally.tql").read_text())
        failed = {}
        mism = defaultdict(int)
        checked = defaultdict(int)
        examples = []
        for i, (p, k, t) in enumerate(grid):
            K, T = lib.lit(k or exp3.FAR), lib.lit(t)
            for name, texts, mapper in (("A-audit", audit_queries(p, K, T), None),
                                        ("B-tally", tally_queries(p, K, T), answers_B),
                                        ("C-rows", rows_queries(p, K, T), answers_C)):
                if name in failed or (name == "A-audit" and i >= 4):
                    continue                    # audit form: 4 contexts per seed (its full timing: handover 3.1)
                try:
                    rs, per = run_set(drv, texts)          # first run of this context
                except Failed as e:
                    failed[name] = str(e)
                    continue
                res[name]["first_ms"].append(sum(ms for ms, _ in per))
                if mapper:
                    got = mapper(rs, things, places, parts)
                    for key, exp in expected[(p, k, t)].items():
                        checked[name] += 1
                        if got.get(key) != exp:
                            mism[name] += 1
                            if len(examples) < 6:
                                examples.append((name, str(key), str((p, k, t)), exp, got.get(key)))
                for _ in range(a.reps):
                    try:
                        rs, per = run_set(drv, texts)
                    except Failed as e:
                        failed[name] = str(e)
                        break
                    res[name]["ms"].append(sum(ms for ms, _ in per))
                    res[name]["rows"].append(sum(n for _, n in per))
                    res[name]["queries"].append(len(texts))
                    for j, (ms, n) in enumerate(per):
                        res[f"{name}[{j}]"]["ms"].append(ms)
                        res[f"{name}[{j}]"]["rows"].append(n)
        # decomposition at one context: cost of the same contents through deciding / tally / judged
        p, k, t = grid[3]
        K, T = lib.lit(k or exp3.FAR), lib.lit(t)
        H = head(p)
        probes = {
            "located-at contents": f"match $c isa located-at; reduce $n = count;",
            "part-of contents": f"match $c isa part-of; reduce $n = count;",
            "attestations": f"match $a isa attestation; reduce $n = count;",
            "deciding over all located-at": f"match {H} $c isa located-at; let $a, $v in deciding($c, $w, $p, {K}, {T}); reduce $n = count;",
            "tally over all located-at": f"match {H} $c isa located-at; let $np, $nn = tally($c, $w, $p, {K}, {T}); reduce $n = count;",
            "judged1 over all located-at": f"match {H} $c isa located-at; let $j in judged1($c, $w, $p, {K}, {T}); reduce $n = count;",
            "judged over all located-at": f"match {H} $c isa located-at; let $j in judged($c, $w, $p, {K}, {T}); reduce $n = count;",
            "is_usable over all attestations": f"match {H} $a isa attestation; let $u = is_usable($a, $p, {K}); reduce $n = count;",
            "verdict_at over all attestations": f"match $a isa attestation; let $v in verdict_at($a, {T}); reduce $n = count;",
            "located_judged over all things": f"match {H} $x isa physical-object; let $c, $pl, $j in located_judged($x, $w, $p, {K}, {T}); reduce $n = count;",
            "excluded_by candidate pairs": f"match $x isa physical-object; $pl isa place; reduce $n = count;",
            "parts_at over all things": f"match {H} $x isa physical-object; let $y in parts_at($x, $w, $p, {K}, {T}); reduce $n = count;",
            "parts_at1 over all things": f"match {H} $x isa physical-object; let $y in parts_at1($x, $w, $p, {K}, {T}); reduce $n = count;",
            "parts_at over the 6 asked wholes only": f"""match {H} $x isa physical-object, has wm-id $xid; {{ $xid == "m0"; }} or {{ $xid == "m1"; }} or {{ $xid == "m2"; }} or {{ $xid == "m3"; }} or {{ $xid == "m4"; }} or {{ $xid == "m5"; }}; let $y in parts_at($x, $w, $p, {K}, {T}); reduce $n = count;""",
        }
        dec = {}
        drv = STATE.get("drv", drv)
        for name, text in probes.items():
            xs, n, fail = [], None, None
            with lib.MemWatch(0.5) as mem:
                for _ in range(max(3, a.reps)):
                    r, ms, fail, drv = lib.guarded_rows(drv, DB, text)
                    if fail:
                        break
                    xs.append(ms)
                    n = r[0]["n"] if r and "n" in r[0] else len(r)
            dec[name] = {"rows": n, "ms": lib.stats(xs), "mem_start_mib": mem.start, "mem_peak_mib": mem.peak,
                         **({"failed": fail} if fail else {})}
            lib.log(f"  [{seed}] {name}: {n} rows, p50 {dec[name]['ms']['p50']} ms")
        out["seeds"][seed] = {"summary": {k: {m: lib.stats(v) for m, v in d.items()} for k, d in res.items()},
                              "checked": dict(checked), "mismatches": dict(mism), "examples": examples,
                              "decomposition": dec, "contexts": len(grid), "failed": failed,
                              "mem_per_query": STATE.pop("mem", [])}
        for k2, d in out["seeds"][seed]["summary"].items():
            lib.log(f"[{seed}] {k2}: ms {d['ms']}" + (f" first {d['first_ms']['p50']}" if 'first_ms' in d else ""))
        lib.log(f"[{seed}] checked {dict(checked)} mismatches {dict(mism)} {examples[:2]}")
        lib.drop(drv, DB)
    (HERE / "data" / "rc_context.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


def _main_watched():
    load0 = lib.load_average()
    with lib.MemWatch(every=2.0) as mem:
        main()
    lib.log(f"RUN-ENV load_start {load0} load_end {lib.load_average()} server_mem_start_mib {mem.start} "
            f"server_mem_peak_mib {mem.peak}")


if __name__ == "__main__":
    _main_watched()
