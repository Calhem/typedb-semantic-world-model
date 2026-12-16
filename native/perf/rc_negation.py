"""LABS-1.080 D, slow case 4 (TL-P-4): negation over function streams, as a controlled experiment.

    uv run --offline python -I native/perf/rc_negation.py [--history 3 12 48] [--reps 5]

Data: gen.py worlds (production writers), 10 things, history H located-at segments each, conflict 0.5, so the number
of attestations per content grows with H. Same question in each form ("which located-at contents of x hold at t, for
system, now"); only the way the negative side is excluded varies:
  pos-only      deciding rows with v true (no exclusion; lower bound, NOT the answer)
  neg-function  positive deciding rows and `not { deciding(...) false }` (negation over a function stream)
  judged        the audit's judged (three branches, each with a negated function call)
  tally         one deciding evaluation reduced to counts, no negation
  set-diff      two queries (true rows, false rows), difference in the client
  no-restart    deciding without its restart-rule negation (cost attribution only; not the semantics)
Writes data/rc_negation.json.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import lib  # noqa: E402
import gen  # noqa: E402

NORESTART = """define
fun deciding_nr($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { attestation, boolean }:
  match
    $a isa attestation (content: $c, context: $w), has recorded-at $r; $r <= $k;
    let $u = is_usable($a, $p, $k); $u == true;
    let $v in verdict_at($a, $t);
  return { $a, $v };
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", type=int, nargs="+", default=[3, 12, 48])
    ap.add_argument("--reps", type=int, default=5)
    a = ap.parse_args()
    drv = lib.driver()
    db = "b0-perf-neg"
    out = []
    failures = []
    for H in a.history:
        peaks = {}
        info = gen.build(drv, db, things=10, history=H, conflict=0.5, perspectives=0, idchain=0, parts=0)
        for f in ("audit.tql", "tally.tql"):
            lib.define(drv, db, (HERE / "variants" / f).read_text())
        lib.define(drv, db, NORESTART)
        rec = {"history": H, "attestations": info["n_attestations"], "forms": {}}
        S = '$w isa world, has wm-id "w"; $p isa social-object, has wm-id "system";'
        for x, tt in (("x1", 2 * H), ("x5", 4 * H - 1)):
            T, K = lib.lit(gen.h(tt)), "9999-01-01T00:00:00Z"
            C = f'$x isa physical-object, has wm-id "{x}"; $c isa located-at (located: $x, place: $pl); $pl has wm-id $pid;'
            forms = {
                "pos-only": [f"match {S} {C} let $a, $v in deciding($c, $w, $p, {K}, {T}); $v == true; select $pid; distinct;"],
                "neg-function": [f"match {S} {C} let $a, $v in deciding($c, $w, $p, {K}, {T}); $v == true;"
                                 f" not {{ let $a2, $v2 in deciding($c, $w, $p, {K}, {T}); $v2 == false; }}; select $pid; distinct;"],
                "judged": [f'match {S} {C} let $j in judged($c, $w, $p, {K}, {T}); $j == "holds"; select $pid;'],
                "tally": [f"match {S} {C} let $np, $nn = tally($c, $w, $p, {K}, {T}); $np > 0; $nn == 0; select $pid;"],
                "set-diff": [f"match {S} {C} let $a, $v in deciding($c, $w, $p, {K}, {T}); $v == true; select $pid; distinct;",
                             f"match {S} {C} let $a, $v in deciding($c, $w, $p, {K}, {T}); $v == false; select $pid; distinct;"],
                "no-restart": [f"match {S} {C} let $a, $v in deciding_nr($c, $w, $p, {K}, {T}); select $pid, $v;"],
            }
            answers = {}
            for name, texts in forms.items():
                xs, rows = [], None
                for i in range(a.reps + 1):
                    tot, rs = 0.0, []
                    for t in texts:
                        lib.log(f"  run H={H} {x} {name} rep {i}")
                        with lib.MemWatch(1.0) as mem:
                            r, ms, fail, drv = lib.guarded_rows(drv, db, t)
                        if fail:
                            failures.append({"history": H, "subject": x, "form": name, "rep": i, "query": t,
                                             "state": fail})
                            r, ms = [], float("nan")
                        peaks.setdefault(name, []).append(mem.peak)
                        tot += ms
                        rs.append({row["pid"] for row in r})
                    if i:
                        xs.append(tot)
                    rows = rs
                ans = rows[0] - rows[1] if name == "set-diff" else rows[0]
                answers[name] = sorted(ans)
                rec["forms"].setdefault(name, defaultdict(list))["ms"].extend(xs)
            ref = answers["judged"]
            for name in forms:
                rec["forms"][name].setdefault("agrees_with_judged", []).append(answers[name] == ref)
        rec["forms"] = {k: {"ms": lib.stats([x for x in v["ms"] if x == x]),
                            "agrees_with_judged": all(v["agrees_with_judged"]),
                            "server_mem_peak_mib": max([m for m in peaks.get(k, []) if m] or [0])}
                        for k, v in rec["forms"].items()}
        rec["failures"] = [f for f in failures if f["history"] == H]
        out.append(rec)
        lib.log(H, info["n_attestations"], {k: (v["ms"]["p50"], v["agrees_with_judged"]) for k, v in rec["forms"].items()})
    lib.drop(drv, db)
    (HERE / "data" / "rc_negation.json").write_text(json.dumps(out, indent=1) + "\n")


def _main_watched():
    load0 = lib.load_average()
    with lib.MemWatch(every=2.0) as mem:
        main()
    lib.log(f"RUN-ENV load_start {load0} load_end {lib.load_average()} server_mem_start_mib {mem.start} "
            f"server_mem_peak_mib {mem.peak}")


if __name__ == "__main__":
    _main_watched()
