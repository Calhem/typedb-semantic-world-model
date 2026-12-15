"""Experiment 1: the epistemic judgement of a content at valid time t as schema functions, differentially tested
against the library's own Python semantics (worldmodel.semantics: acceptance_state, superseded, usable, in_interval,
verdict, decide) on random synthetic data in one world.

Covered natively: knowledge-time visibility (recorded-at <= as_of), the perspective's acceptance (latest decision by
as_of wins, rejected/retracted win ties, own attestations accepted, stipulations accepted for everyone), supersession
for the perspective (replacement accepted by it), supporting stances, half-open validity with every end basis (stated,
unknown, until-superseded, instant; uncertain windows; before-creation for existence), polarity, the restart rule of
`decide`, and the three-valued result holds / does-not-hold / disputed. Not covered here: world lineage depth (see
exp1b), identity classes (exp2), constraints (exp4)."""
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import define, driver, fresh, log, rows, write  # noqa: E402
from worldmodel.semantics import AttestationRecord, Replacement, Window, decide, usable, verdict  # noqa: E402

FUNCTIONS = r"""define
fun is_accepted($a: attestation, $p: particular, $k: datetime-tz) -> boolean:
  match
    { $a has stance "stipulates"; } or
    { $d isa acceptance (accepted: $a, holder: $p), has verdict "accepted", has recorded-at $r; $r <= $k;
      not { acceptance (accepted: $a, holder: $p), has recorded-at $r2; $r2 <= $k; $r2 > $r; };
      not { acceptance (accepted: $a, holder: $p), has verdict $v3, has recorded-at $r3; $r3 == $r; $v3 != "accepted"; }; } or
    { $a links (attester: $p);
      not { acceptance (accepted: $a, holder: $p), has recorded-at $r4; $r4 <= $k; }; };
  return check;

fun is_superseded($a: attestation, $p: particular, $k: datetime-tz) -> boolean:
  match supersession (old: $a, new: $n), has recorded-at $r; $r <= $k;
    let $ok = is_accepted($n, $p, $k); $ok == true;
  return check;

fun is_usable($a: attestation, $p: particular, $k: datetime-tz) -> boolean:
  match $a has stance $s; { $s == "asserts"; } or { $s == "believes"; } or { $s == "stipulates"; };
    let $acc = is_accepted($a, $p, $k); $acc == true;
    let $sup = is_superseded($a, $p, $k); $sup == false;
  return check;

fun inside($a: attestation, $t: datetime-tz) -> { boolean }:
  match
    { $a has valid-from-latest $sl; $t < $sl; $a has valid-from-earliest $se; $t < $se; $a has polarity true;
      $a links (content: $c); $c isa existence; let $v = false; } or
    { $a has end-basis "instant", has valid-from-earliest $ie, has valid-from-latest $il; $ie == $il; $il == $t;
      let $v = true; } or
    { { not { $a has valid-from-latest $s0; }; } or { $a has valid-from-latest $s1; $s1 <= $t; };
      not { $a has end-basis "instant"; };
      { $a has valid-to-earliest $te; $t < $te; let $v = true; } or
      { $a has valid-to-earliest $te2, has valid-to-latest $tl; $t >= $te2; $t >= $tl; let $v = false; } or
      { not { $a has valid-to-earliest $te3; }; $a has end-basis "until-superseded"; let $v = true; }; };
  return { $v };

fun verdict_at($a: attestation, $t: datetime-tz) -> { boolean }:
  match
    { $a links (content: $c1); $c1 isa same-as; $a has polarity $pol; let $v = $pol; } or
    { $a links (content: $c2); not { $c2 isa same-as; }; $a has polarity true; let $i2 in inside($a, $t); let $v = $i2; } or
    { $a links (content: $c3); not { $c3 isa same-as; }; $a has polarity false; let $i3 in inside($a, $t); $i3 == true;
      let $v = false; };
  return { $v };

fun deciding($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { attestation, boolean }:
  match
    $a isa attestation (content: $c, context: $w), has recorded-at $r; $r <= $k;
    let $u = is_usable($a, $p, $k); $u == true;
    let $v in verdict_at($a, $t);
    not { $v == false; $a has polarity true, has valid-to-latest $el;
          $a2 isa attestation (content: $c, context: $w), has recorded-at $r2, has polarity true,
            has valid-from-earliest $se2, has valid-from-latest $sl2;
          $r2 <= $k; $se2 >= $el; $sl2 <= $t;
          let $u2 = is_usable($a2, $p, $k); $u2 == true;
          let $v2 in verdict_at($a2, $t); };
  return { $a, $v };

fun judged($c: proposition, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { string }:
  match
    { let $a1, $v1 in deciding($c, $w, $p, $k, $t); $v1 == true;
      not { let $a2, $v2 in deciding($c, $w, $p, $k, $t); $v2 == false; }; let $j = "holds"; } or
    { let $a3, $v3 in deciding($c, $w, $p, $k, $t); $v3 == false;
      not { let $a4, $v4 in deciding($c, $w, $p, $k, $t); $v4 == true; }; let $j = "does-not-hold"; } or
    { let $a5, $v5 in deciding($c, $w, $p, $k, $t); $v5 == true;
      let $a6, $v6 in deciding($c, $w, $p, $k, $t); $v6 == false; let $j = "disputed"; };
  return { $j };
"""

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)
FAR = datetime(9999, 1, 1, tzinfo=timezone.utc)


def h(n):
    return BASE + timedelta(hours=n)


def lit(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S") + "Z"


def generate(seed, n_props=30, n_atts=160):
    rnd = random.Random(seed)
    agents = ["system", "bob", "carol"]
    props = []
    for i in range(n_props):
        kind = rnd.choice(["located-at", "located-at", "existence", "same-as"])
        props.append((f"p:{i:024x}", kind, i))
    atts = []
    for j in range(n_atts):
        pid, kind, i = rnd.choice(props)
        start = None
        if rnd.random() < 0.85:
            s0 = rnd.randrange(0, 20)
            start = Window(h(s0), h(s0 + rnd.choice([0, 0, 0, 2])))
        eb = rnd.choice(["stated", "unknown", "until-superseded", "instant"])
        end = None
        if eb == "instant" and start is None:
            eb = "unknown"
        if eb == "stated":
            base_ = start.latest if start else h(0)
            e0 = base_ + timedelta(hours=rnd.choice([0, 1, 3, 6]))
            end = Window(e0, e0 + timedelta(hours=rnd.choice([0, 0, 2])))
        atts.append(dict(id=f"a{j}", content=pid, kind=kind, attester=rnd.choice(agents),
                         stance=rnd.choice(["asserts", "asserts", "believes", "doubts", "hypothesises", "stipulates"]),
                         polarity=rnd.random() < 0.7, start=start, end=end, end_basis=eb,
                         recorded=h(rnd.randrange(0, 30)), acc=[], sup=[]))
    for j in range(70):
        a = rnd.choice(atts)
        a["acc"].append((rnd.choice(["system", "bob"]), rnd.choice(["accepted", "accepted", "rejected", "retracted"]),
                         h(rnd.randrange(0, 30))))
    for j in range(25):
        old, new = rnd.sample(atts, 2)
        if old["content"] == new["content"] or rnd.random() < 0.5:
            old["sup"].append((new["id"], h(rnd.randrange(0, 30))))
    return props, atts


def load(drv, db, props, atts):
    q = ["""insert $w isa world, has wm-id "w", has world-kind "actual";
        $s isa social-object, has wm-id "system"; $b isa social-object, has wm-id "bob";
        $c isa social-object, has wm-id "carol";
        $x isa physical-object, has wm-id "x"; $y isa physical-object, has wm-id "y";
        $p1 isa place, has wm-id "pl1"; $p2 isa place, has wm-id "pl2";"""]
    write(drv, db, *q)
    qs = []
    for pid, kind, i in props:
        if kind == "located-at":
            body = f'$c isa located-at (located: $x, place: $pl), has wm-id "{pid}", has proposition-key "k{i}";'
            m = f'$x isa physical-object, has wm-id "x"; $pl isa place, has wm-id "pl{1 + i % 2}";'
        elif kind == "existence":
            body = f'$c isa existence (existent: $x), has wm-id "{pid}", has proposition-key "k{i}";'
            m = '$x isa physical-object, has wm-id "x";'
        else:
            body = f'$c isa same-as (same: $x, same: $y), has wm-id "{pid}", has proposition-key "k{i}";'
            m = '$x isa physical-object, has wm-id "x"; $y isa physical-object, has wm-id "y";'
        qs.append(f"match {m} insert {body}")
    write(drv, db, *qs)
    qs = []
    for a in atts:
        attrs = [f'has wm-id "{a["id"]}"', f'has stance "{a["stance"]}"', f'has polarity {str(a["polarity"]).lower()}',
                 f'has end-basis "{a["end_basis"]}"', f'has recorded-at {lit(a["recorded"])}', 'has basis "testimony"']
        if a["start"]:
            attrs += [f"has valid-from-earliest {lit(a['start'].earliest)}", f"has valid-from-latest {lit(a['start'].latest)}"]
        if a["end"]:
            attrs += [f"has valid-to-earliest {lit(a['end'].earliest)}", f"has valid-to-latest {lit(a['end'].latest)}"]
        qs.append(f"""match $w isa world, has wm-id "w"; $who has wm-id "{a['attester']}";
            {{ $who isa social-object; }}; $c isa proposition, has wm-id "{a['content']}";
            insert $n isa attestation (attester: $who, content: $c, context: $w), {', '.join(attrs)};""")
    write(drv, db, *qs)
    qs = []
    n = 0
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


def python_judgements(props, atts, persp, as_of, t):
    """The library's own semantics on the same data (one world, depth 0), as _load and _judge apply it."""
    k = as_of or FAR
    byid = {a["id"]: a for a in atts}
    recs = {}
    for a in atts:
        if a["recorded"] > k:
            continue
        accs = [(hh, v, r) for hh, v, r in a["acc"] if hh == persp and r <= k]
        reps = []
        for new, rec in a["sup"]:
            if rec <= k:
                n = byid[new]
                reps.append(Replacement(new, rec, n["attester"], n["stance"],
                                        [(hh, v, r) for hh, v, r in n["acc"] if hh == persp and r <= k]))
        recs[a["id"]] = AttestationRecord(id=a["id"], content=a["content"], ctype=a["kind"], roles={}, params={},
                                          attester=a["attester"], world="w", stance=a["stance"],
                                          polarity=a["polarity"], basis="testimony", start=a["start"], end=a["end"],
                                          end_basis=a["end_basis"], recorded_at=a["recorded"], acceptances=accs,
                                          superseded_by=reps)
    out = {}
    for pid, kind, i in props:
        items = [(r, verdict(r, t)) for r in recs.values() if r.content == pid and usable(r, persp, as_of)
                 and verdict(r, t) is not None]
        d = decide(items, t)
        if d is not None:
            out[pid] = {True: "holds", False: "does-not-hold", "disputed": "disputed"}[d[0]]
    return out


def main():
    drv = driver()
    db = fresh(drv, 1)
    define(drv, db, FUNCTIONS)
    log("functions defined")
    results = {"cases": 0, "mismatch_cases": 0, "contents_compared": 0, "mismatches": []}
    timings = []
    for seed in (1, 2, 3):
        if seed > 1:
            db = fresh(drv, 1)
            define(drv, db, FUNCTIONS)
        props, atts = generate(seed)
        load(drv, db, props, atts)
        for persp in ("system", "bob"):
            for as_of in (None, h(10), h(22)):
                for t in (h(0), h(3), h(5), h(9), h(14), h(25)):
                    expected = python_judgements(props, atts, persp, as_of, t)
                    got_rows, ms = rows(drv, db, f"""match $w isa world, has wm-id "w";
                        $p isa social-object, has wm-id "{persp}"; $c isa proposition, has wm-id $cid;
                        let $j in judged($c, $w, $p, {lit(as_of or FAR)}, {lit(t)});""")
                    timings.append(ms)
                    got = {}
                    for r in got_rows:
                        got.setdefault(r["cid"], set()).add(r["j"])
                    got = {c: (js.pop() if len(js) == 1 else tuple(sorted(js))) for c, js in got.items()}
                    results["cases"] += 1
                    results["contents_compared"] += len(props)
                    if got != expected:
                        results["mismatch_cases"] += 1
                        diff = {c: (expected.get(c), got.get(c)) for c in set(expected) | set(got)
                                if expected.get(c) != got.get(c)}
                        results["mismatches"].append({"seed": seed, "persp": persp, "as_of": str(as_of), "t": str(t),
                                                      "diff": diff})
        log(f"seed {seed}: {len(atts)} attestations, {sum(len(a['acc']) for a in atts)} acceptances, "
            f"{sum(len(a['sup']) for a in atts)} supersessions")
    timings.sort()
    log("RESULT", {k: v for k, v in results.items() if k != "mismatches"})
    for m in results["mismatches"][:10]:
        log("MISMATCH", m)
    log(f"query latency ms (one query judges all 30 contents): median {timings[len(timings) // 2]:.1f}, "
        f"max {timings[-1]:.1f}, n={len(timings)}")


if __name__ == "__main__":
    main()
