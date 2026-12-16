"""LABS-1.080 D: does a function's cost for ONE bound argument grow with unrelated data? (planner anchoring probe)

    uv run --offline python -I native/perf/probe_anchor.py [--history 3 12 48] [--reps 7]

gen.py worlds with 10 things and history H (unrelated located-at data grows with H); the asked part-of content and its
attestations are identical at every H. Times each function for that one content / one attestation. Lab server; no
negation-over-function forms in the main query. Writes data/probe_anchor.json.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import lib  # noqa: E402
import gen  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", type=int, nargs="+", default=[3, 12, 48])
    ap.add_argument("--reps", type=int, default=7)
    a = ap.parse_args()
    drv = lib.driver()
    db = "b0-perf-anchor"
    out = []
    S = '$w isa world, has wm-id "w"; $p isa social-object, has wm-id "system";'
    K, T = "9999-01-01T00:00:00Z", "2026-01-01T01:00:00Z"
    C = '$u isa physical-object, has wm-id "m0"; $v isa physical-object, has wm-id "m1"; $c isa part-of (whole: $u, part: $v);'
    probes = {
        "lookup content": f"match {C}",
        "attestations of content (stored)": f"match {S} {C} $a isa attestation (content: $c, context: $w);",
        "is_usable (its attestations)": f"match {S} {C} $a isa attestation (content: $c, context: $w); let $x = is_usable($a, $p, {K});",
        "is_accepted (its attestations)": f"match {S} {C} $a isa attestation (content: $c, context: $w); let $x = is_accepted($a, $p, {K});",
        "verdict_at (its attestations)": f"match {S} {C} $a isa attestation (content: $c, context: $w); let $x in verdict_at($a, {T});",
        "deciding": f"match {S} {C} let $a, $x in deciding($c, $w, $p, {K}, {T});",
        "tally": f"match {S} {C} let $n1, $n2 = tally($c, $w, $p, {K}, {T});",
        "judged1": f"match {S} {C} let $j in judged1($c, $w, $p, {K}, {T});",
        "judged (audit)": f"match {S} {C} let $j in judged($c, $w, $p, {K}, {T});",
        "parts_at(m0) (audit)": f'match {S} $u isa physical-object, has wm-id "m0"; let $y in parts_at($u, $w, $p, {K}, {T});',
        "parts_at1(m0)": f'match {S} $u isa physical-object, has wm-id "m0"; let $y in parts_at1($u, $w, $p, {K}, {T});',
    }
    for H in a.history:
        info = gen.build(drv, db, things=10, history=H, conflict=0.5, perspectives=0, idchain=0, parts=7)
        for f in ("audit.tql", "tally.tql"):
            lib.define(drv, db, (HERE / "variants" / f).read_text())
        rec = {"history": H, "attestations": info["n_attestations"], "probes": {}}
        for name, text in probes.items():
            r, first, n = lib.native_rows(drv, db, text)
            xs = [lib.native_rows(drv, db, text)[1] for _ in range(a.reps)]
            rec["probes"][name] = {"rows": n, "first_ms": round(first, 1), "ms": lib.stats(xs)}
        lib.log(H, info["n_attestations"], {k: (v["rows"], v["ms"]["p50"]) for k, v in rec["probes"].items()})
        out.append(rec)
    lib.drop(drv, db)
    (HERE / "data" / "probe_anchor.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
