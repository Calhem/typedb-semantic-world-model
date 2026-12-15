"""Experiments 3, 4 and 5 against the production library: data is written with the real WorldModel writers
(attest, deny, accept, end) into a disposable database, the production readers answer first, then the candidate
schema functions are defined and the same questions are answered by TypeQL alone. Compared:

- exp3: `parts(world, whole, t, perspective)` (Python closure over ESTABLISHED part-of records) vs a recursive
  epistemic function `parts_at`, and the existing schema function `parts_in` (records only) for contrast;
- exp4: the located-at functional slot: `value_at(world, "located-at", thing, t)` (values, DISPUTED or not) vs
  `slot_values` / `slot_conflicts` functions;
- exp5: evidence classification for `holds(world, "located-at", {located, place}, t)`: status class, supporting
  (`support`) and conflicting (`conflicts`) attestation ids vs functions `support_of` / `conflicts_of`, including the
  EXCLUDED fallback (another value holds: INFERRED False, citing the other value's support).

One world (no lineage), no same-as (identity is exp2). Times on an hour grid."""
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import PREFIX, define, driver, log, rows  # noqa: E402
from exp1_holds import FUNCTIONS as EPISTEMIC  # noqa: E402
from worldmodel.model import WorldModel  # noqa: E402
from worldmodel.semantics import Status  # noqa: E402

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)
FAR = datetime(9999, 1, 1, tzinfo=timezone.utc)


def h(n):
    return BASE + timedelta(hours=n)


def lit(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S") + "Z"


NATIVE = r"""define
fun parts_at($whole: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { particular }:
  match
    { $c isa part-of (whole: $whole, part: $x); let $j in judged($c, $w, $p, $k, $t); $j == "holds"; } or
    { $c2 isa part-of (whole: $whole, part: $m); let $j2 in judged($c2, $w, $p, $k, $t); $j2 == "holds";
      let $x in parts_at($m, $w, $p, $k, $t); };
  return { $x };

fun located_judged($x: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { located-at, place, string }:
  match $c isa located-at (located: $x, place: $pl); let $j in judged($c, $w, $p, $k, $t);
  return { $c, $pl, $j };

fun slot_conflicts($x: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { located-at, located-at }:
  match let $c1, $pl1, $j1 in located_judged($x, $w, $p, $k, $t); $j1 == "holds";
        let $c2, $pl2, $j2 in located_judged($x, $w, $p, $k, $t); $j2 == "holds";
        not { $pl1 is $pl2; };
  return { $c1, $c2 };

fun slot_values($x: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { place, string }:
  match let $c, $pl, $j in located_judged($x, $w, $p, $k, $t);
    { $j == "holds"; } or { $j == "disputed"; };
  return { $pl, $j };

fun excluded_by($x: particular, $pl: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { attestation }:
  match
    not { $c0 isa located-at (located: $x, place: $pl); let $j0 in judged($c0, $w, $p, $k, $t); };
    let $o, $opl, $oj in located_judged($x, $w, $p, $k, $t); $oj == "holds"; not { $opl is $pl; };
    not { let $d, $dpl, $dj in located_judged($x, $w, $p, $k, $t); $dj == "disputed"; };
    not { let $r1, $r2 in slot_conflicts($x, $w, $p, $k, $t); };
    let $a, $v in deciding($o, $w, $p, $k, $t);
  return { $a };
"""


def build(drv, name, seed):
    rnd = random.Random(seed)
    clock_t = [h(0)]

    def clock():
        clock_t[0] += timedelta(minutes=7)
        return clock_t[0]

    if drv.databases.contains(name):
        drv.databases.get(name).delete()
    wm = WorldModel.create(name, driver=drv, clock=clock)
    w = wm.create_world("w", id="w")
    wm.add_entity("social-object", "bob", id="bob")
    things = [wm.add_entity("physical-object", f"x{i}", id=f"x{i}") for i in range(4)]
    places = [wm.add_entity("place", f"pl{i}", id=f"pl{i}") for i in range(4)]
    parts = [wm.add_entity("physical-object", f"m{i}", id=f"m{i}") for i in range(12)]
    atts = []

    def interval():
        s = rnd.randrange(0, 12)
        kind = rnd.choice(["end", "until", "unknown", "instant"])
        if kind == "end":
            return {"start": h(s), "end": h(s + rnd.choice([1, 3, 8]))}
        if kind == "until":
            return {"start": h(s), "until_superseded": True}
        if kind == "instant":
            return {"start": h(s), "instant": True}
        return {"start": (h(s), h(s + rnd.choice([0, 2])))}

    for _ in range(40):
        x, pl = rnd.choice(things), rnd.choice(places)
        who = rnd.choice(["system", "system", "bob"])
        kw = interval()
        fn = wm.deny if rnd.random() < 0.2 else wm.attest
        atts.append(fn(w, "located-at", {"located": x, "place": pl}, attester=who, **kw))
    for _ in range(45):
        whole, part = rnd.sample(parts, 2)
        who = rnd.choice(["system", "system", "bob"])
        kw = interval()
        fn = wm.deny if rnd.random() < 0.15 else wm.attest
        atts.append(fn(w, "part-of", {"whole": whole, "part": part}, attester=who, **kw))
    for a in rnd.sample(atts, 30):
        wm.accept(a, rnd.choice(["accepted", "accepted", "rejected"]), holder=rnd.choice(["system", "bob"]))
    for a in rnd.sample(atts, 8):
        rec = wm._attestation(a)
        if rec["end_basis"] != "instant":
            try:
                atts.append(wm.end(w, a, h(rnd.randrange(2, 14))))
            except ValueError:
                pass
    return wm, w, things, places, parts, clock_t[0]


def classify(ans):
    if ans.status == Status.DISPUTED:
        return "disputed"
    if ans.holds is True:
        return "holds"
    if ans.holds is False:
        return "excluded" if ans.status == Status.INFERRED else "does-not-hold"
    return "none"


def main():
    drv = driver()
    report = {"parts": [0, 0], "parts_in_differs_from_parts": 0, "value_at": [0, 0], "holds": [0, 0],
              "support": [0, 0], "conflicts": [0, 0]}
    mism = []
    py_ms, nat_ms = [], []
    for seed in (11, 12):
        name = f"{PREFIX}3"
        wm, w, things, places, parts, last = build(drv, name, seed)
        mid = last - (last - h(0)) / 2
        questions = [(p, k, t) for p in ("system", "bob") for k in (None, mid) for t in (h(1), h(4), h(7), h(12), h(20))]
        # production answers first (the compatibility gate then never sees the extra functions)
        py = {}
        for p, k, t in questions:
            t0 = time.perf_counter()
            for whole in parts[:6]:
                py[("parts", whole, p, k, t)] = wm.parts(w, whole, t, k, p)
                py[("parts_in", whole)] = wm.parts_in_database(w, whole)
            for x in things:
                py[("value", x, p, k, t)] = wm.value_at(w, "located-at", x, t, k, p)
                for pl in places:
                    py[("holds", x, pl, p, k, t)] = wm.holds(w, "located-at", {"located": x, "place": pl}, t, k, p)
            py_ms.append((time.perf_counter() - t0) * 1000)
        define(drv, name, EPISTEMIC)
        define(drv, name, NATIVE)
        for p, k, t in questions:
            K, T = lit(k or FAR), lit(t)
            head = f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{p}";'
            t0 = time.perf_counter()
            r, _ = rows(drv, name, f"""match {head} $x isa physical-object, has wm-id $xid;
                let $y in parts_at($x, $w, $p, {K}, {T}); $y has wm-id $yid;""")
            nparts = {}
            for row in r:
                nparts.setdefault(row["xid"], set()).add(row["yid"])
            r, _ = rows(drv, name, f"""match {head} $x isa physical-object, has wm-id $xid;
                let $pl, $j in slot_values($x, $w, $p, {K}, {T}); $pl has wm-id $plid;""")
            nvals = {}
            for row in r:
                nvals.setdefault(row["xid"], set()).add((row["plid"], row["j"]))
            r, _ = rows(drv, name, f"""match {head} $x isa physical-object, has wm-id $xid;
                let $c1, $c2 in slot_conflicts($x, $w, $p, {K}, {T});""")
            nconf = {row["xid"] for row in r}
            r, _ = rows(drv, name, f"""match {head} $c isa located-at (located: $x, place: $pl);
                $x has wm-id $xid; $pl has wm-id $plid; let $j in judged($c, $w, $p, {K}, {T});""")
            njudged = {(row["xid"], row["plid"]): row["j"] for row in r}
            r, _ = rows(drv, name, f"""match {head} $c isa located-at (located: $x, place: $pl);
                $x has wm-id $xid; $pl has wm-id $plid; let $a, $v in deciding($c, $w, $p, {K}, {T});
                $a has wm-id $aid;""")
            nsupport = {}
            for row in r:
                nsupport.setdefault((row["xid"], row["plid"]), set()).add(row["aid"])
            r, _ = rows(drv, name, f"""match {head} $x isa physical-object, has wm-id $xid; $pl isa place, has wm-id $plid;
                let $a in excluded_by($x, $pl, $w, $p, {K}, {T});
                $a has wm-id $aid;""")
            nexcl = {}
            for row in r:
                nexcl.setdefault((row["xid"], row["plid"]), set()).add(row["aid"])
            nat_ms.append((time.perf_counter() - t0) * 1000)

            for whole in parts[:6]:
                exp, got = set(py[("parts", whole, p, k, t)]), nparts.get(whole, set())
                report["parts"][0] += 1
                if exp != got:
                    report["parts"][1] += 1
                    mism.append(("parts", seed, whole, p, str(k), str(t), sorted(exp), sorted(got)))
                if set(py[("parts_in", whole)]) != exp:
                    report["parts_in_differs_from_parts"] += 1
            for x in things:
                ans = py[("value", x, p, k, t)]
                vals = nvals.get(x, set())
                n_disputed = x in nconf or any(j == "disputed" for _, j in vals)
                exp = (tuple(sorted(ans.values)), ans.status == Status.DISPUTED)
                got = (tuple(sorted({v for v, _ in vals})), n_disputed if vals else False)
                report["value_at"][0] += 1
                if exp != got:
                    report["value_at"][1] += 1
                    mism.append(("value_at", seed, x, p, str(k), str(t), exp, got))
                for pl in places:
                    ans = py[("holds", x, pl, p, k, t)]
                    j = njudged.get((x, pl))
                    rivals = set()
                    if j == "holds" and x in nconf:
                        rivals = {a for (xx, pp), ids in nsupport.items() if xx == x and pp != pl
                                  and njudged.get((xx, pp)) == "holds" for a in ids}
                    if j is None and (x, pl) in nexcl:
                        ncls, nsup = "excluded", nexcl[(x, pl)]
                    else:
                        ncls = "disputed" if (j == "disputed" or rivals) else (j or "none")
                        nsup = nsupport.get((x, pl), set()) if j else set()
                    report["holds"][0] += 1
                    if classify(ans) != ncls:
                        report["holds"][1] += 1
                        mism.append(("holds", seed, x, pl, p, str(k), str(t), classify(ans), ncls))
                        continue
                    report["support"][0] += 1
                    if set(ans.support) != nsup:
                        report["support"][1] += 1
                        mism.append(("support", seed, x, pl, p, str(k), str(t), sorted(ans.support), sorted(nsup)))
                    report["conflicts"][0] += 1
                    if set(ans.conflicts) != rivals:
                        report["conflicts"][1] += 1
                        mism.append(("conflicts", seed, x, pl, p, str(k), str(t), sorted(ans.conflicts), sorted(rivals)))
        log(f"seed {seed}: compared")
    log("RESULT (compared, mismatches):", report)
    for m in mism[:15]:
        log("MISMATCH", m)
    py_ms.sort()
    nat_ms.sort()
    log(f"per question context (6 parts + 4 value_at + 16 holds): python median {py_ms[len(py_ms)//2]:.0f} ms; "
        f"native (6 queries) median {nat_ms[len(nat_ms)//2]:.0f} ms; n={len(py_ms)}")


if __name__ == "__main__":
    main()
