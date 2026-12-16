"""Build the failing identity fixture (exp2 generator, USWM schema) on the CRASH server and extract, per perspective,
the link graph with each same-as link's judgement (holds / bad) as computed by the SAFE `tally` query. The output
(graph-<names>-<seed>.json) feeds make_data.py, which writes a self-contained data.tql for schema.tql.
Also runs the original failing query and the in_conflict1 probe there once each, to record pass/fail.
Run under the timing lock:  B0_PERF_SERVER=crash python -I native/perf/tlp-immediate318/extract.py --names 20 --seeds 2 3"""
import argparse, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import lib  # noqa: E402
import rc_identity as rci  # noqa: E402
exp2 = rci.exp2
assert lib.SERVER == "crash"

ap = argparse.ArgumentParser()
ap.add_argument("--names", type=int, nargs="+", default=[20])
ap.add_argument("--seeds", type=int, nargs="+", default=[2])
ap.add_argument("--no-original", action="store_true")
ap.add_argument("--keep", action="store_true", help="keep the (last) database for dump_typeql")
a = ap.parse_args()
drv = lib.driver()
libs = [(HERE.parent / "variants" / f).read_text() for f in ("audit.tql", "tally.tql", "identity_probe.tql")]
log = []
for n in a.names:
    for seed in a.seeds:
        rci.fresh(drv)
        names, props, atts = exp2.generate(seed, n=n, links=int(1.4 * n), atts=4 * n)
        exp2.load(drv, rci.DB, names, props, atts)
        for t in libs:
            lib.define(drv, rci.DB, t)
        K = lib.lit(exp2.FAR)
        graph = {"names": names, "links": {}, "seed": seed, "n": n}
        for p in ("system", "bob"):
            H = rci.head(p)
            rows, _, _ = lib.native_rows(drv, rci.DB, f"""match {H} $c isa same-as, has wm-id $cid;
                let $np, $nn = tally($c, $w, $p, {K}, 2000-01-01T00:00:00Z); select $cid, $np, $nn;""")
            fl = {r["cid"]: (r["np"] > 0 and r["nn"] == 0, r["nn"] > 0) for r in rows}
            graph["links"][p] = [[pid, x, y, *fl.get(pid, (False, False))] for pid, (x, y) in props]
        out = HERE / f"graph-{n}-{seed}.json"
        out.write_text(json.dumps(graph, indent=0))
        if not a.no_original:
            for p in ("system", "bob"):
                H = rci.head(p)
                for label, q in (("in_conflict1 probe", f"match {H} $x isa physical-object; let $b = in_conflict1($x, $w, $p, {K}); reduce $n = count;"),
                                 ("same_class1 (B-tally)", f"match {H} $x isa physical-object, has wm-id $xid; let $y in same_class1($x, $w, $p, {K}); $y has wm-id $yid; select $xid, $yid;")):
                    lib.log(f"n={n} seed={seed} {p} {label} ...")
                    rows, ms, fail, drv = lib.guarded_rows(drv, rci.DB, q)
                    rec = {"n": n, "seed": seed, "persp": p, "query": label, "ok": not fail, "failed": fail, "ms": ms}
                    log.append(rec)
                    lib.log(json.dumps(rec))
if not a.keep:
    lib.drop(drv, rci.DB)
(HERE / "results-original.jsonl").open("a").write("".join(json.dumps(r) + "\n" for r in log))
