"""LABS-1.080 D, slow case 2: the identity closure (audit exp2: same_class for 10 names, median 7,746 ms).
Same generator and loader as the audit (exp2_identity.generate/load, imported read-only), the full USWM schema export,
lab server, database b0-perf-ident. Expected answers: exp2.python_classes (production worldmodel.semantics.Identity).

    uv run --offline python -I native/perf/rc_identity.py [--names 10 20 40] [--reps 3]

Formulations (all names in one query, as in the audit):
  A-audit     same_class (judged per link inside the recursion; in_conflict over component x component)
  B-tally     same_class1 (one deciding evaluation per link via tally; in_conflict from links leaving the component)
  C-rows      one query: deciding rows of every same-as content; closure and ID-5 blocking in the client
  D-bounded   reachd (depth-bounded recursion over linked1) + in_conflict1, depth = number of names (exact for any
              simple path); answers checked like the others
  M-material  MATERIALISED-LINK EXPERIMENT (needs architectural review): established links written as relations for
              the asked (perspective, as_of), then recursion without judgement; write cost reported separately
Decomposition: link_state / tally over all links, linked / linked1 for all names, reach0 (recursion only, stored
links), reach, reach1, component, in_conflict, in_conflict1. Writes data/rc_identity.json.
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
import exp2_identity as exp2  # noqa: E402  (audit code, read-only)
from compare import judgement  # noqa: E402

DB = "b0-perf-ident"
SCHEMA = REPO / "docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql"
CAP_MS = 20000          # warm-time cap: a form whose warm p50 exceeds it is not run at larger sizes
FIRST_CAP_MS = 400000   # first executions may take minutes (handover TL-P-7); beyond this the form is dropped


def fresh(drv):
    lib.drop(drv, DB)
    drv.databases.create(DB)
    lib.define(drv, DB, SCHEMA.read_text())


def head(p):
    return f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{p}";'


def by_x(rows):
    got = defaultdict(set)
    for r in rows:
        got[r["xid"]].add(r["yid"])
    return got


def classes_from_rows(rows, names):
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
    out = {}
    for x in names:
        comp, todo = {x}, [x]
        while todo:
            for y in adj[todo.pop()]:
                if y not in comp:
                    comp.add(y)
                    todo.append(y)
        bad = any(False in vs and u in comp and v in comp for vs, u, v in per.values())
        out[x] = {x} if bad else comp
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", type=int, nargs="+", default=[10, 20, 40])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out", default="rc_identity.json")
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    drv = lib.driver()
    libs = [(HERE / "variants" / f).read_text() for f in ("audit.tql", "tally.tql", "identity_probe.tql")]
    out = {"runs": []}
    slow = set()
    for n in a.names:
        for seed in a.seeds:
            fresh(drv)
            names, props, atts = exp2.generate(seed, n=n, links=int(1.4 * n), atts=4 * n)
            exp2.load(drv, DB, names, props, atts)
            for text in libs:
                lib.define(drv, DB, text)
            run = {"names": n, "seed": seed, "links": len(props), "attestations": len(atts), "cases": [],
                   "decomposition": {}}
            for persp in ("system", "bob"):
                for as_of in (None, exp2.h(12)):
                    K = lib.lit(as_of or exp2.FAR)
                    H = head(persp)
                    exp = exp2.python_classes(names, atts, persp, as_of)
                    case = {"persp": persp, "as_of": str(as_of), "merged": sum(1 for v in exp.values() if len(v) > 1)}
                    forms = {
                        "A-audit": f"match {H} $x isa physical-object, has wm-id $xid; let $y in same_class($x, $w, $p, {K}); $y has wm-id $yid; select $xid, $yid;",
                        "B-tally": f"match {H} $x isa physical-object, has wm-id $xid; let $y in same_class1($x, $w, $p, {K}); $y has wm-id $yid; select $xid, $yid;",
                        "C-rows": f"match {H} $c isa same-as (same: $u, same: $v); $u has wm-id $uid; $v has wm-id $vid; $uid != $vid; let $a, $vv in deciding($c, $w, $p, {K}, 2000-01-01T00:00:00Z); select $c, $uid, $vid, $vv;",
                        "D-bounded": f"""match {H} $x isa physical-object, has wm-id $xid;
                            {{ $y isa particular; $y is $x; }} or
                            {{ let $b = in_conflict1($x, $w, $p, {K}); $b == false; let $y in reachd($x, $w, $p, {K}, {n}); }};
                            $y has wm-id $yid; select $xid, $yid;""",
                    }
                    for name, text in forms.items():
                        key = (name, n)
                        if name == "A-audit" and (n > 10 or (n == 10 and seed != a.seeds[0])):
                            case[name] = {"skipped": "audit form measured at n<=10 (first seed at n=10) only; its "
                                                     "timings are in the TypeDB handover section 3.2"}
                            continue
                        if key in slow:
                            case[name] = {"skipped": f"slower than {CAP_MS} ms at a smaller size"}
                            continue
                        r, first, fail, drv = lib.guarded_rows(drv, DB, text)
                        if fail:
                            case[name] = {"failed": fail}
                            slow.update({(name, m) for m in a.names if m >= n})
                            continue
                        if name == "C-rows":
                            got = classes_from_rows(r, names)
                        else:
                            g = by_x(r)
                            got = {x: g.get(x, set()) for x in names}
                        xs = [] if first > FIRST_CAP_MS else [lib.native_rows(drv, DB, text)[1] for _ in range(a.reps)]
                        if first > FIRST_CAP_MS or (xs and sorted(xs)[len(xs) // 2] > CAP_MS):
                            slow.update({(name, m) for m in a.names if m > n})
                        case[name] = {"first_ms": round(first, 1), "ms": lib.stats(xs), "correct": got == exp}
                    # materialised links (experiment): write cost, then closure without judgement
                    t0 = time.perf_counter()
                    with drv.transaction(DB, lib.WRITE) as tx:
                        tx.query("match $l isa perf-established-link; delete $l;").resolve()
                        tx.query(f"""match {H} $c isa same-as (same: $x, same: $y); $x has wm-id $xid; $y has wm-id $yid;
                            $xid < $yid; let $h = link_holds1($c, $w, $p, {K}); $h == true;
                            insert perf-established-link (linked-end: $x, linked-end: $y);""").resolve()
                        tx.commit()
                    wms = (time.perf_counter() - t0) * 1000
                    mt = f"""match {H} $x isa physical-object, has wm-id $xid;
                        {{ $y isa particular; $y is $x; }} or
                        {{ let $b = in_conflict1($x, $w, $p, {K}); $b == false; let $y in reach_m($x); }};
                        $y has wm-id $yid; select $xid, $yid;"""
                    r, first, _ = lib.native_rows(drv, DB, mt)
                    g = by_x(r)
                    got = {x: g.get(x, set()) for x in names}
                    mt2 = f"match $x isa physical-object, has wm-id $xid; let $y in reach_m($x); $y has wm-id $yid; select $xid, $yid;"
                    case["M-material"] = {"write_ms": round(wms, 1), "first_ms": round(first, 1),
                                          "ms": lib.stats([lib.native_rows(drv, DB, mt)[1] for _ in range(a.reps)]),
                                          "closure_only_ms": lib.stats([lib.native_rows(drv, DB, mt2)[1] for _ in range(a.reps)]),
                                          "correct": got == exp}
                    run["cases"].append(case)
                    lib.log(f"n={n} seed={seed} {persp} {as_of}: " + "; ".join(
                        f"{k} {v.get('first_ms')}/{v.get('ms', {}).get('p50')} {'ok' if v.get('correct') else ('SKIP' if 'skipped' in v else 'WRONG')}"
                        for k, v in case.items() if isinstance(v, dict)))
            # decomposition at (system, now)
            H, K = head("system"), lib.lit(exp2.FAR)
            probes = {
                "same-as contents": "match $c isa same-as; reduce $n = count;",
                "link_state over all links": f"match {H} $c isa same-as; let $j in link_state($c, $w, $p, {K}); reduce $n = count;",
                "tally over all links": f"match {H} $c isa same-as; let $a, $b = tally($c, $w, $p, {K}, 2000-01-01T00:00:00Z); reduce $n = count;",
                "linked (all names)": f"match {H} $x isa physical-object; let $y in linked($x, $w, $p, {K}); reduce $n = count;",
                "linked1 (all names)": f"match {H} $x isa physical-object; let $y in linked1($x, $w, $p, {K}); reduce $n = count;",
                "reach0 recursion only (all names)": "match $x isa physical-object; let $y in reach0($x); reduce $n = count;",
                "reach (all names)": f"match {H} $x isa physical-object; let $y in reach($x, $w, $p, {K}); reduce $n = count;",
                "reach1 (all names)": f"match {H} $x isa physical-object; let $y in reach1($x, $w, $p, {K}); reduce $n = count;",
                "component (all names)": f"match {H} $x isa physical-object; let $y in component($x, $w, $p, {K}); reduce $n = count;",
                "component pairs u,v (in_conflict's join)": f"match {H} $x isa physical-object; let $u in component($x, $w, $p, {K}); let $v in component($x, $w, $p, {K}); reduce $n = count;",
                "in_conflict (all names)": f"match {H} $x isa physical-object; let $b = in_conflict($x, $w, $p, {K}); reduce $n = count;",
                "in_conflict1 (all names)": f"match {H} $x isa physical-object; let $b = in_conflict1($x, $w, $p, {K}); reduce $n = count;",
            }
            for name, text in probes.items():
                if (n > 10 or seed != a.seeds[0]) and "tally" not in name and "1" not in name and "reach0" not in name \
                        and "contents" not in name:
                    run["decomposition"][name] = {"skipped": "audit form slower than cap at this size"}
                    continue
                with lib.MemWatch(0.5) as mem:
                    r, first, fail, drv = lib.guarded_rows(drv, DB, text)
                if fail:
                    run["decomposition"][name] = {"failed": fail}
                    continue
                xs = [lib.native_rows(drv, DB, text)[1] for _ in range(a.reps)] if first < FIRST_CAP_MS else []
                run["decomposition"][name] = {"rows": r[0]["n"] if r else 0, "first_ms": round(first, 1),
                                              "ms": lib.stats(xs), "mem_start_mib": mem.start, "mem_peak_mib": mem.peak}
                lib.log(f"   {name}: rows {run['decomposition'][name]['rows']} first {first:.0f} p50 "
                        f"{run['decomposition'][name]['ms'].get('p50')}")
            out["runs"].append(run)
            (HERE / "data" / a.out).write_text(json.dumps(out, indent=1, default=str) + "\n")
    lib.drop(drv, DB)


def _main_watched():
    load0 = lib.load_average()
    with lib.MemWatch(every=2.0) as mem:
        main()
    lib.log(f"RUN-ENV load_start {load0} load_end {lib.load_average()} server_mem_start_mib {mem.start} "
            f"server_mem_peak_mib {mem.peak}")


if __name__ == "__main__":
    _main_watched()
