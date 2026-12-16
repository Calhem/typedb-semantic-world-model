"""Write the timing plans (perf/plans/*.json) used in the handover. Standard library only.
The queries are the audit's exactly (nat-experiments exp2_identity.py, exp3_production.py; py-independent PI-10),
with their parameters substituted."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
FAR = "9999-01-01T00:00:00Z"


def h(n):
    return f"2026-01-{1 + n // 24:02d}T{n % 24:02d}:00:00Z"


def write(name, groups):
    with open(os.path.join(HERE, "plans", name), "w") as f:
        json.dump({"groups": groups}, f, indent=1)


# (b) identity closure: same_class for all 10 names in one query (exp2), per perspective and knowledge time
groups = []
for p in ("system", "bob"):
    for k in (FAR, h(12)):
        groups.append({"id": f"same_class-{p}-{k[:10]}", "queries": [
            f'match $w isa world, has wm-id "w"; $p isa social-object, has wm-id "{p}";\n'
            f'  $x isa physical-object, has wm-id $xid; let $y in same_class($x, $w, $p, {k});\n'
            f'  $y has wm-id $yid;']})
write("exp2-identity.json", groups)

# (a) native question context: 6 queries (exp3) per (perspective, knowledge time, valid time)
MID = {"s11": "2026-01-01T07:10:30Z", "s12": "2026-01-01T07:03:30Z"}   # printed by provenance/build_perf.py
for seed, mid in MID.items():
    groups = []
    for p in ("system", "bob"):
        for K in (FAR, mid):
            for t in (1, 4, 7, 12, 20):
                T = h(t)
                head = f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{p}";'
                groups.append({"id": f"ctx-{p}-{K[:16]}-t{t}", "queries": [
                    f"match {head} $x isa physical-object, has wm-id $xid;\n"
                    f"  let $y in parts_at($x, $w, $p, {K}, {T}); $y has wm-id $yid;",
                    f"match {head} $x isa physical-object, has wm-id $xid;\n"
                    f"  let $pl, $j in slot_values($x, $w, $p, {K}, {T}); $pl has wm-id $plid;",
                    f"match {head} $x isa physical-object, has wm-id $xid;\n"
                    f"  let $c1, $c2 in slot_conflicts($x, $w, $p, {K}, {T});",
                    f"match {head} $c isa located-at (located: $x, place: $pl);\n"
                    f"  $x has wm-id $xid; $pl has wm-id $plid; let $j in judged($c, $w, $p, {K}, {T});",
                    f"match {head} $c isa located-at (located: $x, place: $pl);\n"
                    f"  $x has wm-id $xid; $pl has wm-id $plid; let $a, $v in deciding($c, $w, $p, {K}, {T});\n"
                    f"  $a has wm-id $aid;",
                    f"match {head} $x isa physical-object, has wm-id $xid; $pl isa place, has wm-id $plid;\n"
                    f"  let $a in excluded_by($x, $pl, $w, $p, {K}, {T});\n  $a has wm-id $aid;"]})
    write(f"exp3-context-{seed}.json", groups)

# (c)+(d) PI-10: query 1 (pairs, nested negation over condition records), query 2 (the same function, no pairs)
text = open(os.path.join(HERE, "queries", "PI-10-measurement-comparison.tql")).read()
parts = [p.strip() for p in text.split("\n# ---") if p.strip()]
write("pi10-q1-pairs-nested-negation.json", [{"id": "PI-10 q1", "queries": [parts[0]]}])
write("pi10-q2-single-stream.json", [{"id": "PI-10 q2", "queries": [parts[1]]}])
print("plans written")
