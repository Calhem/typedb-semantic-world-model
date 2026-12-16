"""LABS-1.080 D: native vs production on the same database and the same questions, over scaling dimensions.

    uv run --offline python -I native/perf/compare.py --dim things --values 10 40 160 [--reps 3 --questions 8]
    uv run --offline python -I native/perf/compare.py --smoke

For each (dimension, value) a disposable database b0-perf-<dim>-<value> is built with the production writers (gen.py),
the production readers answer a sample of questions (value_at, holds, parts, identity members), then the native
function libraries (variants/audit.tql = the audit's library, variants/tally.tql = this study's alternative) are
defined and the same questions are answered by each native formulation. Every native answer is compared with the
production answer. Per (question kind, formulation): latency p50/p95/max over all warm calls, first-call latency,
TypeDB queries and transactions per call, rows returned per call, HTTP response bytes, client CPU per call.
Results: one JSON line per configuration appended to data/compare.jsonl. The database is deleted afterwards.
"""
import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import lib  # noqa: E402
import gen  # noqa: E402
from worldmodel.semantics import Status  # noqa: E402

FAR = "9999-01-01T00:00:00Z"
SLOW_MS = 30000          # a formulation whose first call exceeds this is not repeated (and is skipped for larger sizes)


def head(q):
    return f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{q["p"]}";'


def KT(q):
    return (lib.lit(q["k"]) if q["k"] else FAR), lib.lit(q["t"])


# ---- answers from verdict sets (client mapping, 3 lines: the same rule `judged` encodes) -------------------------
def judgement(verdicts):
    if True in verdicts and False in verdicts:
        return "disputed"
    return "holds" if True in verdicts else ("does-not-hold" if False in verdicts else None)


def by_content(rows, key):
    out = defaultdict(lambda: {"v": set(), "a": set(), "key": None})
    for r in rows:
        d = out[r["c"]]
        d["v"].add(r["v"])
        d["a"].add(r.get("aid"))
        d["key"] = r[key]
    return out


# ---- question kinds --------------------------------------------------------------------------------------------------
def prod_value(wm, q):
    a = wm.value_at("w", "located-at", q["x"], q["t"], q["k"], q["p"])
    return (tuple(sorted(a.values)), a.status == Status.DISPUTED and bool(a.values))


def value_forms(q):
    K, T = KT(q)
    x = f'$x isa physical-object, has wm-id "{q["x"]}";'
    return {
        "F0-audit": ([f'match {head(q)} {x} let $pl, $j in slot_values($x, $w, $p, {K}, {T}); $pl has wm-id $pid;'
                      ' select $pid, $j;',
                      f'match {head(q)} {x} let $c1, $c2 in slot_conflicts($x, $w, $p, {K}, {T}); select $c1, $c2;'],
                     lambda rs: (tuple(sorted({r["pid"] for r in rs[0]})),
                                 bool(rs[0]) and (any(r["j"] == "disputed" for r in rs[0]) or bool(rs[1])))),
        "F1-tally": ([f'match {head(q)} {x} let $pl, $j in slot_values1($x, $w, $p, {K}, {T}); $pl has wm-id $pid;'
                      ' select $pid, $j;'],
                     lambda rs: (tuple(sorted({r["pid"] for r in rs[0]})),
                                 any(r["j"] == "disputed" for r in rs[0])
                                 or len({r["pid"] for r in rs[0] if r["j"] == "holds"}) > 1)),
        "F2-rows": ([f'match {head(q)} {x} $c isa located-at (located: $x, place: $pl); $pl has wm-id $pid;'
                     f' let $a, $v in deciding($c, $w, $p, {K}, {T}); select $c, $pid, $v;'],
                    lambda rs: value_from_rows(rs[0])),
    }


def value_from_rows(rows):
    js = {d["key"]: judgement(d["v"]) for d in by_content(rows, "pid").values()}
    vals = sorted(k for k, j in js.items() if j in ("holds", "disputed"))
    disputed = any(j == "disputed" for j in js.values()) or sum(1 for j in js.values() if j == "holds") > 1
    return (tuple(vals), disputed and bool(vals))


def prod_holds(wm, q):
    a = wm.holds("w", "located-at", {"located": q["x"], "place": q["pl"]}, q["t"], q["k"], q["p"])
    if a.status == Status.DISPUTED:
        cls = "disputed"
    elif a.holds is True:
        cls = "holds"
    elif a.holds is False:
        cls = "excluded" if a.status == Status.INFERRED else "does-not-hold"
    else:
        cls = "none"
    return (cls, tuple(sorted(a.support)))


def holds_forms(q):
    K, T = KT(q)
    x = f'$x isa physical-object, has wm-id "{q["x"]}";'
    return {"F2-rows": ([f'match {head(q)} {x} $c isa located-at (located: $x, place: $pl); $pl has wm-id $pid;'
                         f' let $a, $v in deciding($c, $w, $p, {K}, {T}); $a has wm-id $aid; select $c, $pid, $v, $aid;'],
                        lambda rs, q=q: holds_from_rows(rs[0], q["pl"]))}


def holds_from_rows(rows, pl):
    """The exp3 (audit) classification: own judgement; a rival holding value of the functional slot disputes it;
    no judgement of its own but another value holds undisputed: excluded (support = the other value's deciders)."""
    cs = {d["key"]: (judgement(d["v"]), d["a"]) for d in by_content(rows, "pid").values()}
    holding = {k for k, (j, _) in cs.items() if j == "holds"}
    if pl in cs:
        j, sup = cs[pl]
        if j == "holds" and len(holding) > 1:
            j = "disputed"
        return (j, tuple(sorted(sup)))
    if len(holding) == 1 and not any(j == "disputed" for j, _ in cs.values()):
        return ("excluded", tuple(sorted(cs[next(iter(holding))][1])))
    return ("none", ())


def prod_parts(wm, q):
    return tuple(sorted(wm.parts("w", q["x"], q["t"], q["k"], q["p"])))


def parts_forms(q):
    K, T = KT(q)
    x = f'$x isa physical-object, has wm-id "{q["x"]}";'
    return {
        "F0-audit": ([f'match {head(q)} {x} let $y in parts_at($x, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;'],
                     lambda rs: tuple(sorted({r["yid"] for r in rs[0]}))),
        "F1-tally": ([f'match {head(q)} {x} let $y in parts_at1($x, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;'],
                     lambda rs: tuple(sorted({r["yid"] for r in rs[0]}))),
        "F3-once": ([f'match {head(q)} {x} let $y in parts_at2($x, $w, $p, {K}, {T}); $y has wm-id $yid; select $yid;'],
                    lambda rs: tuple(sorted({r["yid"] for r in rs[0]}))),
        "F2-rows": ([f'match {head(q)} $c isa part-of (whole: $u, part: $v); $u has wm-id $uid; $v has wm-id $vid;'
                     f' let $a, $vv in deciding($c, $w, $p, {K}, {T}); select $c, $uid, $vid, $vv;'],
                    lambda rs, q=q: closure_from_rows(rs[0], q["x"])),
    }


def closure_from_rows(rows, root):
    edges = defaultdict(set)
    per = defaultdict(lambda: [set(), None, None])
    for r in rows:
        d = per[r["c"]]
        d[0].add(r["vv"])
        d[1], d[2] = r["uid"], r["vid"]
    for vs, u, v in per.values():
        if judgement(vs) == "holds":
            edges[u].add(v)
    seen, todo = set(), [root]
    while todo:
        for y in edges[todo.pop()]:
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return tuple(sorted(seen))


def prod_ident(wm, q):
    return tuple(sorted(wm.identity("w", q["k"], q["p"], ids=[q["x"]]).members(q["x"])))


def ident_forms(q):
    K, _ = KT(q)
    x = f'$x isa physical-object, has wm-id "{q["x"]}";'
    T0 = "2000-01-01T00:00:00Z"
    return {
        "F0-audit": ([f'match {head(q)} {x} let $y in same_class($x, $w, $p, {K}); $y has wm-id $yid; select $yid;'],
                     lambda rs: tuple(sorted({r["yid"] for r in rs[0]}))),
        "F1-tally": ([f'match {head(q)} {x} let $y in same_class1($x, $w, $p, {K}); $y has wm-id $yid; select $yid;'],
                     lambda rs: tuple(sorted({r["yid"] for r in rs[0]}))),
        "F2-rows": ([f'match {head(q)} $c isa same-as (same: $u, same: $v); $u has wm-id $uid; $v has wm-id $vid;'
                     f' $uid != $vid; let $a, $vv in deciding($c, $w, $p, {K}, {T0}); select $c, $uid, $vid, $vv;'],
                    lambda rs, q=q: ident_from_rows(rs[0], q["x"])),
    }


def ident_from_rows(rows, x):
    """Client closure over natively judged links: component through holding links; ID-5: a link inside the component
    with a negative deciding verdict (does-not-hold or disputed) blocks the merge."""
    per = defaultdict(lambda: [set(), None, None])
    for r in rows:
        d = per[r["c"]]
        d[0].add(r["vv"])
        d[1], d[2] = r["uid"], r["vid"]
    adj = defaultdict(set)
    for vs, u, v in per.values():
        if judgement(vs) == "holds":
            adj[u].add(v)
            adj[v].add(u)
    comp, todo = {x}, [x]
    while todo:
        for y in adj[todo.pop()]:
            if y not in comp:
                comp.add(y)
                todo.append(y)
    bad = any(False in vs and u in comp and v in comp for vs, u, v in per.values())
    return (x,) if bad else tuple(sorted(comp))


KINDS = {"value_at": (prod_value, value_forms), "holds": (prod_holds, holds_forms),
         "parts": (prod_parts, parts_forms), "identity": (prod_ident, ident_forms)}


def questions(info, n, seed):
    rnd = random.Random(seed)
    T = info["horizon"]
    out = defaultdict(list)
    persp = ["system", "ag0"] if "ag0" in info["agents"] else ["system"]
    for i in range(n):
        base = {"t": gen.h(rnd.randrange(0, T + 4)), "k": rnd.choice([None, info["mid"]]), "p": persp[i % len(persp)]}
        out["value_at"].append({**base, "x": rnd.choice(info["things"])})
        out["holds"].append({**base, "x": rnd.choice(info["things"]), "pl": rnd.choice(info["places"])})
        if info["parts"]:
            out["parts"].append({**base, "t": gen.h(rnd.choice([1, 8])), "x": rnd.choice(info["parts"][:3])})
        if info["aliases"]:
            out["identity"].append({**base, "x": rnd.choice(info["aliases"])})
    return out


def run_native(drv, db, texts, http=None):
    rows, ms, n, cpu = [], 0.0, 0, 0.0
    for text in texts:
        c0 = time.process_time()
        r, m, k = lib.native_rows(drv, db, text)
        cpu += (time.process_time() - c0) * 1000
        rows.append(r)
        ms += m
        n += k
    return rows, ms, n, cpu


def measure(info, drv, nq, reps, kinds, skip, seed=5):
    db = info["db"]
    wm = info["wm"]
    counter = lib.Counting(wm.driver)
    wm.driver = counter
    http = lib.Http()
    qs = questions(info, nq, seed)
    out = {}
    for kind in kinds:
        prod, forms_of = KINDS[kind]
        if not qs.get(kind):
            continue
        res = {"production": defaultdict(list)}
        expected = []
        for q in qs[kind]:
            c0 = time.process_time()
            s0 = counter.snapshot()
            t0 = time.perf_counter()
            ans = prod(wm, q)
            first = (time.perf_counter() - t0) * 1000
            res["production"]["first_ms"].append(first)
            expected.append(ans)
            for _ in range(reps):
                s0 = counter.snapshot()
                c0 = time.process_time()
                t0 = time.perf_counter()
                prod(wm, q)
                ms = (time.perf_counter() - t0) * 1000
                cpu = (time.process_time() - c0) * 1000
                s1 = counter.snapshot()
                res["production"]["ms"].append(ms)
                res["production"]["cpu_ms"].append(cpu)
                res["production"]["tx"].append(s1[0] - s0[0])
                res["production"]["queries"].append(s1[1] - s0[1])
                res["production"]["rows"].append(s1[2] - s0[2])
        for form in forms_of(qs[kind][0]):
            key = f"{kind}/{form}"
            r = res.setdefault(form, defaultdict(list))
            if key in skip:
                r["skipped"] = skip[key]
                continue
            for q, exp in zip(qs[kind], expected):
                texts, mapper = forms_of(q)[form]
                rows, first, n, cpu = run_native(drv, db, texts)
                r["first_ms"].append(first)
                got = mapper(rows)
                r["checked"].append(1)
                if got != exp:
                    r["mismatch"].append({"q": {k: str(v) for k, v in q.items()}, "production": exp, "native": got})
                if first > SLOW_MS:
                    skip[key] = f"first call {first:.0f} ms > {SLOW_MS} ms at {info['label']}"
                    r["skipped"] = skip[key]
                    break
                for _ in range(reps):
                    _, ms, n, cpu = run_native(drv, db, texts)
                    r["ms"].append(ms)
                    r["cpu_ms"].append(cpu)
                    r["rows"].append(n)
                    r["queries"].append(len(texts))
                    r["tx"].append(len(texts))
                for _ in range(2):
                    tot, size = 0.0, 0
                    for text in texts:
                        st, body, ms, nbytes = http.query(db, text)
                        assert st == 200, body
                        tot += ms
                        size += nbytes
                    r["http_ms"].append(tot)
                    r["bytes"].append(size)
        out[kind] = {f: summarise(v) for f, v in res.items()}
    wm.driver = counter._drv
    return out


def summarise(v):
    s = {}
    for k, xs in v.items():
        if k == "mismatch":
            s["mismatches"] = len(xs)
            s["mismatch_examples"] = xs[:3]
        elif k == "checked":
            s["checked"] = len(xs)
        elif k == "skipped":
            s["skipped"] = xs
        elif xs and isinstance(xs[0], (int, float)):
            s[k] = lib.stats(xs)
    s.setdefault("mismatches", 0) if "checked" in s else None
    return s


def config(dim, value):
    p = {"things": 20, "history": 3, "conflict": 0.2, "perspectives": 1, "worlds": 0, "idchain": 4, "parts": 15}
    if dim != "base":
        p[dim] = type(p[dim])(value)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dim", default="base")
    ap.add_argument("--values", nargs="+", default=["0"])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--questions", type=int, default=8)
    ap.add_argument("--kinds", nargs="+", default=list(KINDS))
    ap.add_argument("--out", default=str(HERE / "data" / "compare.jsonl"))
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--audit-max", type=float, default=None,
                    help="skip the audit (F0) forms above this dimension value (lab memory cap, INCIDENTS.md)")
    a = ap.parse_args()
    if a.smoke:
        a.questions, a.reps, a.out = 3, 1, str(HERE / "data" / "smoke.jsonl")
    drv = lib.driver()
    skip = {}
    audit = (HERE / "variants" / "audit.tql").read_text()
    tally = (HERE / "variants" / "tally.tql").read_text()
    for value in a.values:
        p = config(a.dim, value)
        if a.audit_max is not None and float(value) > a.audit_max:
            for kind in KINDS:
                skip.setdefault(f"{kind}/F0-audit", f"not run above {a.dim}={a.audit_max} on the lab server "
                                                    f"(memory cap; audit forms measured on the crash server)")
        label = f"{a.dim}-{value}".replace(".", "p")
        db = lib.check_name(f"b0-perf-{label}")
        t0 = time.perf_counter()
        info = gen.build(drv, db, **p)
        build_s = time.perf_counter() - t0
        info.update(db=db, label=label)
        lib.define(drv, db, audit)       # production answers are unaffected by extra schema functions
        lib.define(drv, db, tally)
        with drv.transaction(db, lib.READ) as tx:
            counts = {t: next(iter(tx.query(f"match $x isa {t}; reduce $n = count;").resolve().as_concept_rows()))
                      .get("n").get() for t in ("attestation", "acceptance", "proposition", "world")}
        lib.log(f"[{label}] built in {build_s:.1f} s: {counts}")
        t0 = time.perf_counter()
        load0 = lib.load_average()
        with lib.MemWatch() as mem:
            res = measure(info, drv, a.questions, a.reps, a.kinds, skip)
        rec = {"load_start": load0, "load_end": lib.load_average(), "mem_start_mib": mem.start,
               "mem_peak_mib": mem.peak, "dim": a.dim, "value": value, "params": p, "counts": counts, "build_s": round(build_s, 1),
               "measure_s": round(time.perf_counter() - t0, 1), "server": lib.SERVER, "reps": a.reps,
               "questions": a.questions, "results": res, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(a.out, "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        for kind, forms in res.items():
            lib.log(f"  {kind}: " + "; ".join(
                f"{f} p50 {v.get('ms', {}).get('p50')} p95 {v.get('ms', {}).get('p95')} q {v.get('queries', {}).get('p50')}"
                f" mism {v.get('mismatches', '-')}" + (f" SKIP" if v.get("skipped") else "") for f, v in forms.items()))
        if not a.keep:
            lib.drop(drv, db)


if __name__ == "__main__":
    main()
