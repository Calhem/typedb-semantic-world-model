"""Experiment 2: the identity closure (same-as classes, ID-1..ID-7) as recursive schema functions, differentially
tested against worldmodel.semantics.Identity on random graphs (with cycles, denials, disputes, unreviewed and rejected
links, supersessions), in one world.

Native design: a link (one same-as content) is judged timelessly by the polarity layer (exp1's `judged`, whose
verdict for same-as is its polarity); `reach` is the transitive closure over ESTABLISHED links; `same_class` is reach
unless the component contains a pair whose own link is denied or disputed (ID-5: then nothing merges)."""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import define, driver, fresh, log, rows, write  # noqa: E402
from exp1_holds import FUNCTIONS as EPISTEMIC, FAR, h, lit  # noqa: E402
from worldmodel.semantics import AttestationRecord, Identity, Replacement  # noqa: E402

IDENTITY = r"""define
fun link_state($c: same-as, $w: world, $p: particular, $k: datetime-tz) -> { string }:
  match let $j in judged($c, $w, $p, $k, 2000-01-01T00:00:00Z);
  return { $j };

fun linked($x: particular, $w: world, $p: particular, $k: datetime-tz) -> { particular }:
  match $c isa same-as (same: $x, same: $y); not { $x is $y; };
    let $j in link_state($c, $w, $p, $k); $j == "holds";
  return { $y };

fun reach($x: particular, $w: world, $p: particular, $k: datetime-tz) -> { particular }:
  match
    { let $y in linked($x, $w, $p, $k); } or
    { let $m in linked($x, $w, $p, $k); let $y in reach($m, $w, $p, $k); };
  return { $y };

fun component($x: particular, $w: world, $p: particular, $k: datetime-tz) -> { particular }:
  match
    { $y isa particular; $y is $x; } or
    { let $y in reach($x, $w, $p, $k); };
  return { $y };

fun in_conflict($x: particular, $w: world, $p: particular, $k: datetime-tz) -> boolean:
  match let $u in component($x, $w, $p, $k); let $v in component($x, $w, $p, $k);
    $c isa same-as (same: $u, same: $v); not { $u is $v; };
    let $j in link_state($c, $w, $p, $k); { $j == "does-not-hold"; } or { $j == "disputed"; };
  return check;

fun same_class($x: particular, $w: world, $p: particular, $k: datetime-tz) -> { particular }:
  match
    { let $b = in_conflict($x, $w, $p, $k); $b == true; $y isa particular; $y is $x; } or
    { let $b2 = in_conflict($x, $w, $p, $k); $b2 == false; let $y in component($x, $w, $p, $k); };
  return { $y };
"""


def generate(seed, n=10, links=14, atts=40):
    rnd = random.Random(seed)
    names = [f"n{i}" for i in range(n)]
    pairs = sorted({tuple(sorted(rnd.sample(names, 2))) for _ in range(links)})
    props = [(f"p:{i:024x}", pair) for i, pair in enumerate(pairs)]
    out = []
    for j in range(atts):
        pid, pair = rnd.choice(props)
        out.append(dict(id=f"a{j}", content=pid, pair=pair, attester=rnd.choice(["system", "system", "bob"]),
                        stance=rnd.choice(["asserts", "asserts", "believes", "doubts"]), polarity=rnd.random() < 0.8,
                        recorded=h(rnd.randrange(0, 30)), acc=[], sup=[]))
    for _ in range(20):
        a = rnd.choice(out)
        a["acc"].append((rnd.choice(["system", "bob"]), rnd.choice(["accepted", "rejected", "accepted"]),
                         h(rnd.randrange(0, 30))))
    for _ in range(6):
        old, new = rnd.sample(out, 2)
        old["sup"].append((new["id"], h(rnd.randrange(0, 30))))
    return names, props, out


def load(drv, db, names, props, atts):
    write(drv, db, "insert $w isa world, has wm-id \"w\", has world-kind \"actual\"; "
                   "$s isa social-object, has wm-id \"system\"; $b isa social-object, has wm-id \"bob\";"
          + "".join(f' $e{i} isa physical-object, has wm-id "{x}";' for i, x in enumerate(names)))
    write(drv, db, *[f"""match $x isa physical-object, has wm-id "{a}"; $y isa physical-object, has wm-id "{b}";
        insert $c isa same-as (same: $x, same: $y), has wm-id "{pid}", has proposition-key "k{pid}";"""
                     for pid, (a, b) in props])
    qs = []
    for a in atts:
        qs.append(f"""match $w isa world, has wm-id "w"; $who isa social-object, has wm-id "{a['attester']}";
            $c isa proposition, has wm-id "{a['content']}";
            insert $n isa attestation (attester: $who, content: $c, context: $w), has wm-id "{a['id']}",
            has stance "{a['stance']}", has polarity {str(a['polarity']).lower()}, has end-basis "until-superseded",
            has recorded-at {lit(a['recorded'])}, has basis "testimony";""")
    write(drv, db, *qs)
    qs, n = [], 0
    for a in atts:
        for holder, v, rec in a["acc"]:
            n += 1
            qs.append(f"""match $a isa attestation, has wm-id "{a['id']}"; $h isa social-object, has wm-id "{holder}";
                insert acceptance (accepted: $a, holder: $h), has wm-id "acc{n}", has verdict "{v}",
                has recorded-at {lit(rec)};""")
        for new, rec in a["sup"]:
            qs.append(f"""match $o isa attestation, has wm-id "{a['id']}"; $n isa attestation, has wm-id "{new}";
                insert supersession (old: $o, new: $n), has recorded-at {lit(rec)};""")
    write(drv, db, *qs)


def python_classes(names, atts, persp, as_of):
    k = as_of or FAR
    byid = {a["id"]: a for a in atts}
    recs = []
    for a in atts:
        if a["recorded"] > k:
            continue
        reps = [Replacement(new, rec, byid[new]["attester"], byid[new]["stance"],
                            [(hh, v, r) for hh, v, r in byid[new]["acc"] if hh == persp and r <= k])
                for new, rec in a["sup"] if rec <= k]
        recs.append(AttestationRecord(id=a["id"], content=a["content"], ctype="same-as", roles={"same": list(a["pair"])},
                                      params={}, attester=a["attester"], world="w", stance=a["stance"],
                                      polarity=a["polarity"], basis="testimony", start=None, end=None,
                                      end_basis="until-superseded", recorded_at=a["recorded"],
                                      acceptances=[(hh, v, r) for hh, v, r in a["acc"] if hh == persp and r <= k],
                                      superseded_by=reps))
    ident = Identity(recs, persp, as_of)
    return {x: set(ident.members(x)) for x in names}


def main():
    drv = driver()
    cases = mismatches = 0
    timings = []
    examples = []
    for seed in range(1, 7):
        db = fresh(drv, 2)
        define(drv, db, EPISTEMIC)
        define(drv, db, IDENTITY)
        names, props, atts = generate(seed)
        load(drv, db, names, props, atts)
        for persp in ("system", "bob"):
            for as_of in (None, h(12)):
                exp = python_classes(names, atts, persp, as_of)
                r, ms = rows(drv, db, f"""match $w isa world, has wm-id "w"; $p isa social-object, has wm-id "{persp}";
                    $x isa physical-object, has wm-id $xid; let $y in same_class($x, $w, $p, {lit(as_of or FAR)});
                    $y has wm-id $yid;""")
                timings.append(ms)
                got = {x: set() for x in names}
                for row in r:
                    got[row["xid"]].add(row["yid"])
                cases += 1
                if got != exp:
                    mismatches += 1
                    examples.append((seed, persp, str(as_of), {x: (sorted(exp[x]), sorted(got[x])) for x in names
                                                               if exp[x] != got[x]}))
                multi = sum(1 for v in exp.values() if len(v) > 1)
        log(f"seed {seed}: {len(props)} links, {len(atts)} attestations; last case: {multi} names in merged classes")
    timings.sort()
    log(f"RESULT cases={cases} mismatching_cases={mismatches}")
    for e in examples[:5]:
        log("MISMATCH", e)
    log(f"same_class for all 10 names, one query: median {timings[len(timings)//2]:.1f} ms, max {timings[-1]:.1f} ms")


if __name__ == "__main__":
    main()
