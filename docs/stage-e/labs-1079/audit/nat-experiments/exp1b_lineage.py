"""Experiment 1b: world lineage (variant worlds see their base up to the branch point and the base knowledge time),
world-depth precedence (the nearest world's deciding attestations win) and level-specific knowledge limits for
acceptances and supersessions, as schema functions, compared with the production reader `judgement()` (polarity
layer value) on data written by the production writers into a disposable database. part-of content (no functional
slot), so only lineage and precedence are exercised.

Design: `visible_atts(w, k)` recursively returns (attestation, depth, knowledge limit of its level); the knowledge
limit is carried as min(as_of, knowledge-at...) with a two-branch disjunction because the built-in min() does not take
datetimes (TL-1)."""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import PREFIX, define, driver, log, rows  # noqa: E402
from exp1_holds import FUNCTIONS as EPISTEMIC  # noqa: E402
from worldmodel.model import WorldModel  # noqa: E402

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)
FAR = datetime(9999, 1, 1, tzinfo=timezone.utc)


def h(n):
    return BASE + timedelta(hours=n)


def lit(d):
    return d.isoformat().replace("+00:00", "Z")


LINEAGE = r"""define
fun visible_atts($w: world, $k: datetime-tz) -> { attestation, integer, datetime-tz }:
  match
    { $a isa attestation (context: $w), has recorded-at $r; $r <= $k; let $d = 0; let $kl = $k; } or
    { $br isa branching (variant: $w, base: $b), has branch-at $at, has knowledge-at $kat, has recorded-at $brec;
      $brec <= $k;
      { $kat < $k; let $k2 = $kat; } or { $kat >= $k; let $k2 = $k; };
      let $a, $d0, $kl0 in visible_atts($b, $k2);
      { not { $a has valid-from-earliest $v0; }; } or { $a has valid-from-earliest $v1; $v1 < $at; };
      let $d = $d0 + 1; let $kl = $kl0; };
  return { $a, $d, $kl };

fun kept_l($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { attestation, boolean, integer }:
  match
    let $a, $d, $kl in visible_atts($w, $k); $a links (content: $c);
    let $u = is_usable($a, $p, $kl); $u == true;
    let $v in verdict_at($a, $t);
    not { $v == false; $a has polarity true, has valid-to-latest $el;
          let $r, $rd, $rkl in visible_atts($w, $k); $r links (content: $c);
          $r has polarity true, has valid-from-earliest $rse, has valid-from-latest $rsl; $rse >= $el; $rsl <= $t;
          let $ru = is_usable($r, $p, $rkl); $ru == true; let $rv in verdict_at($r, $t); };
  return { $a, $v, $d };

fun deciding_l($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { attestation, boolean, integer }:
  match
    let $a, $v, $d in kept_l($c, $w, $p, $k, $t);
    not { let $a2, $v2, $d2 in kept_l($c, $w, $p, $k, $t); $d2 < $d; };
  return { $a, $v, $d };

fun judged_l($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { string }:
  match
    { let $a1, $v1, $d1 in deciding_l($c, $w, $p, $k, $t); $v1 == true;
      not { let $a2, $v2, $d2 in deciding_l($c, $w, $p, $k, $t); $v2 == false; }; let $j = "holds"; } or
    { let $a3, $v3, $d3 in deciding_l($c, $w, $p, $k, $t); $v3 == false;
      not { let $a4, $v4, $d4 in deciding_l($c, $w, $p, $k, $t); $v4 == true; }; let $j = "does-not-hold"; } or
    { let $a5, $v5, $d5 in deciding_l($c, $w, $p, $k, $t); $v5 == true;
      let $a6, $v6, $d6 in deciding_l($c, $w, $p, $k, $t); $v6 == false; let $j = "disputed"; };
  return { $j };
"""


def main():
    drv = driver()
    name = f"{PREFIX}1b"
    cases = mism = 0
    examples = []
    for seed in (21, 22, 23):
        rnd = random.Random(seed)
        clock_t = [h(0)]

        def clock():
            clock_t[0] += timedelta(minutes=5)
            return clock_t[0]

        if drv.databases.contains(name):
            drv.databases.get(name).delete()
        wm = WorldModel.create(name, driver=drv, clock=clock)
        wm.add_entity("social-object", "bob", id="bob")
        base = wm.create_world("base", id="base")
        parts = [wm.add_entity("physical-object", f"m{i}", id=f"m{i}") for i in range(5)]
        pairs = [tuple(rnd.sample(parts, 2)) for _ in range(6)]
        worlds = [base]
        atts = []
        for step in range(3):
            for _ in range(12):
                whole, part = rnd.choice(pairs)
                s = rnd.randrange(0, 15)
                kw = rnd.choice([{"start": h(s), "end": h(s + 4)}, {"start": h(s), "until_superseded": True}])
                fn = wm.deny if rnd.random() < 0.3 else wm.attest
                atts.append(fn(rnd.choice(worlds), "part-of", {"whole": whole, "part": part},
                               attester=rnd.choice(["system", "bob"]), **kw))
            for a in rnd.sample(atts, 5):
                wm.accept(a, rnd.choice(["accepted", "rejected"]), holder=rnd.choice(["system", "bob"]))
            parent = rnd.choice(worlds)
            v = wm.create_world(f"v{step}", kind="hypothetical", base=parent, branch_at=h(rnd.randrange(3, 12)),
                                knowledge_at=clock_t[0] - timedelta(minutes=rnd.choice([0, 20, 60])), id=f"v{step}")
            worlds.append(v)
        mid = clock_t[0] - timedelta(minutes=90)
        qs = [(w, p, k, t) for w in worlds for p in ("system", "bob") for k in (None, mid) for t in (h(2), h(6), h(10), h(16))]
        expected = {}
        for w, p, k, t in qs:
            for whole, part in set(pairs):
                rec = wm.judgement(w, "part-of", {"whole": whole, "part": part}, t, k, p)
                expected[(w, p, k, t, whole, part)] = {True: "holds", False: "does-not-hold",
                                                       "disputed": "disputed"}.get(rec.value)
        define(drv, name, EPISTEMIC)
        define(drv, name, LINEAGE)
        for w, p, k, t in qs:
            r, _ = rows(drv, name, f"""match $w isa world, has wm-id "{w}"; $p isa social-object, has wm-id "{p}";
                $c isa part-of (whole: $x, part: $y); $x has wm-id $xid; $y has wm-id $yid;
                let $j in judged_l($c, $w, $p, {lit(k or FAR)}, {lit(t)});""")
            got = {(row["xid"], row["yid"]): row["j"] for row in r}
            for whole, part in set(pairs):
                cases += 1
                e, g = expected[(w, p, k, t, whole, part)], got.get((whole, part))
                if e != g:
                    mism += 1
                    examples.append((seed, w, p, str(k), str(t), whole, part, e, g))
        log(f"seed {seed}: {len(atts)} attestations in {len(worlds)} worlds compared")
    log(f"RESULT contents compared={cases} mismatches={mism}")
    for e in examples[:10]:
        log("MISMATCH", e)
    if drv.databases.contains(name):
        drv.databases.get(name).delete()


if __name__ == "__main__":
    main()
