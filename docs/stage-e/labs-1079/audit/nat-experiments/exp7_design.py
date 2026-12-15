"""Experiment 7: probes for schema-design alternatives and arithmetic: content identity (`put`, duplicate relations),
string/label conversion, struct values, list values, math built-ins, a generic functional slot by role
specialisation, and frame-chain transform composition (including a cycle, with and without a hop bound)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import define, driver, fresh, log, rows, try_read, try_schema, write  # noqa: E402
from typedb.driver import TransactionOptions  # noqa: E402
from worldmodel.spatial import Transform  # noqa: E402

drv = driver()
db = fresh(drv, 7)
out = {}

write(drv, db, """insert $w isa world, has wm-id "w", has world-kind "actual";
  $b isa physical-object, has wm-id "b"; $q isa quality-kind, has wm-id "mass"; $u isa unit, has wm-id "kg";
  $v isa category, has wm-id "heavy"; $x isa physical-object, has wm-id "x"; $pl isa place, has wm-id "pl";
  $h isa has-quality (bearer: $b, quality: $q, unit: $u, value: $v), has wm-id "p:h1", has proposition-key "kh1";""")

# Q1: `put` as native content identity: does it treat content without the optional `value` role as existing?
try:
    write(drv, db, """match $b isa physical-object, has wm-id "b"; $q isa quality-kind, has wm-id "mass";
      $u isa unit, has wm-id "kg";
      put $h isa has-quality (bearer: $b, quality: $q, unit: $u);""")
    out["Q1 put without optional role"] = rows(drv, db, "match $h isa has-quality; reduce $n = count;")[0]
except Exception as e:
    out["Q1 put without optional role"] = " ".join(str(e).split())

# Q2: two relations with identical players are both stored (no native content uniqueness without a key)
write(drv, db, """match $x isa physical-object, has wm-id "x"; $pl isa place, has wm-id "pl";
  insert $c1 isa located-at (located: $x, place: $pl), has proposition-key "kA", has wm-id "p:a";
         $c2 isa located-at (located: $x, place: $pl), has proposition-key "kB", has wm-id "p:b";""")
out["Q2 duplicate content stored"] = rows(drv, db, "match $c isa located-at; reduce $n = count;")[0]

# Q3: string functions and type <-> string conversion
out["Q3 concat"] = try_read(drv, db, 'match let $s = concat("a", "b");')[0]
out["Q3b type label compared with string attribute"] = try_read(drv, db, """match $t label located-at;
  $s isa functional-slot, has slot-predicate $p; $p == $t;""")[0]
out["Q3c label() of a type"] = try_read(drv, db, "match $t label located-at; let $s = label($t);")[0]

# Q4: math built-ins and lists
out["Q4 sqrt"] = try_read(drv, db, "match let $x = sqrt(2.0);")[0]
out["Q4b abs/round/floor"] = try_read(drv, db, "match let $x = abs(-2.5); let $y = round(2.5); let $z = floor(2.5);")[0]
out["Q4d erf/atan2"] = try_read(drv, db, "match let $x = erf(1.0);")[0], try_read(drv, db, "match let $x = atan2(1.0, 1.0);")[0]
out["Q4c list literal"] = try_read(drv, db, "match let $l = [1, 2];")[0]

# Q9: is wm-id @key unique across hierarchies (a particular and a concept with the same id)?
try:
    write(drv, db, 'insert $a isa physical-object, has wm-id "dup"; $b isa category, has wm-id "dup";')
    out["Q9 same wm-id on a particular and a concept"] = rows(drv, db, 'match $x has wm-id "dup"; reduce $n = count;')[0]
except Exception as e:
    out["Q9 same wm-id on a particular and a concept"] = " ".join(str(e).split())[:300]

# Q10: default cardinalities: an attestation with no stance/polarity/end-basis is accepted today; two places in one
# located-at (default relates cardinality); proposed @card(1..1) on the attestation's own attributes
for label, ins in [
        ("Q10 attestation without stance, polarity, basis, end-basis, recorded-at",
         'match $w isa world, has wm-id "w"; $x isa physical-object, has wm-id "x"; $c isa located-at, has wm-id "p:a"; '
         'insert $n isa attestation (attester: $x, content: $c, context: $w), has wm-id "bare";'),
        ("Q10b located-at with two places",
         'match $x isa physical-object, has wm-id "x"; $pl isa place, has wm-id "pl"; $b isa physical-object, has wm-id "b"; '
         'insert $q isa place, has wm-id "plq"; $c isa located-at (located: $x, place: $pl, place: $q), has wm-id "p:two", '
         'has proposition-key "two";')]:
    try:
        write(drv, db, ins)
        out[label] = "accepted (committed)"
    except Exception as e:
        out[label] = " ".join(str(e).split())[:300]
out["Q10c @card(1..1) on attestation attributes (existing bare record present)"] = try_schema(drv, db, """define
attestation owns stance @card(1..1), owns polarity @card(1..1), owns end-basis @card(1..1), owns recorded-at @card(1..1);""")

# Q5: struct values: define, then insert and read one
out["Q5 struct define"] = try_schema(drv, db, """define struct window: earliest value datetime-tz, latest value datetime-tz?;
  attribute probe-window, value window; attestation owns probe-window;""")
for i, ins in enumerate([
        'match $w isa world; insert $x isa world, has wm-id "w2", has probe-window window { earliest: 2026-01-01T00:00:00Z };',
        'insert $x isa attestation, has probe-window { earliest: 2026-01-01T00:00:00Z, latest: 2026-01-02T00:00:00Z };']):
    try:
        write(drv, db, ins)
        out[f"Q5 struct insert form {i}"] = "ok"
    except Exception as e:
        out[f"Q5 struct insert form {i}"] = " ".join(str(e).split())[:300]

# Q6: a generic functional slot by role specialisation (one function for every single-key slot type)
out["Q6 define"] = try_schema(drv, db, """define
relation functional-proposition @abstract, sub proposition, relates slot-key @abstract, relates slot-value @abstract;
relation located-at-f sub functional-proposition, relates located as slot-key, relates place as slot-value;
relation anchored-to-f sub functional-proposition, relates frame as slot-key, relates anchor as slot-value;
physical-object plays located-at-f:located, plays anchored-to-f:anchor; place plays located-at-f:place;
spatial-frame plays anchored-to-f:frame;
fun slot_rivals($c: functional-proposition) -> { functional-proposition }:
  match $c isa! $t; $d isa! $t;
    $c links (slot-key: $k, slot-value: $v1); $d links (slot-key: $k, slot-value: $v2); not { $v1 is $v2; };
  return { $d };""")
if out["Q6 define"] == "ok":
    write(drv, db, """match $x isa physical-object, has wm-id "x"; $pl isa place, has wm-id "pl"; $b isa physical-object, has wm-id "b";
      insert $pl2 isa place, has wm-id "pl2"; $f isa spatial-frame, has wm-id "f";
      $c1 isa located-at-f (located: $x, place: $pl), has proposition-key "f1", has wm-id "p:f1";
      $c2 isa located-at-f (located: $x, place: $pl2), has proposition-key "f2", has wm-id "p:f2";
      $c3 isa anchored-to-f (frame: $f, anchor: $x), has proposition-key "f3", has wm-id "p:f3";
      $c4 isa anchored-to-f (frame: $f, anchor: $b), has proposition-key "f4", has wm-id "p:f4";""")
    out["Q6 generic rivals"] = sorted((r["a"], r["b"]) for r in rows(drv, db, """match
      $c isa functional-proposition, has wm-id $a; let $d in slot_rivals($c); $d has wm-id $b;""")[0])

# Q7: frame-chain transform composition (translation + quaternion), compared with spatial.Transform
chain = [("f0", "f1", (1.0, 0.0, 0.0), (math.cos(0.2), 0.0, 0.0, math.sin(0.2))),
         ("f1", "f2", (0.0, 2.0, 0.0), (math.cos(0.4), 0.0, math.sin(0.4), 0.0)),
         ("f2", "f3", (0.0, 0.0, 3.0), (1.0, 0.0, 0.0, 0.0))]
ins = ["insert " + " ".join(f'$f{i} isa spatial-frame, has wm-id "f{i}";' for i in range(4))]
for parent, child, t, q in chain:
    ins.append(f"""match $p isa spatial-frame, has wm-id "{parent}"; $c isa spatial-frame, has wm-id "{child}";
      insert $r isa frame-transform (parent: $p, child: $c), has proposition-key "{parent}-{child}",
      has wm-id "p:{parent}{child}", has tx {t[0]}, has ty {t[1]}, has tz {t[2]},
      has qw {q[0]}, has qx {q[1]}, has qy {q[2]}, has qz {q[3]};""")
write(drv, db, *ins)
COMPOSE = r"""define
fun pose_in($c: spatial-frame, $root: spatial-frame) -> { double, double, double, double, double, double, double }:
  match
    { $r isa frame-transform (parent: $root, child: $c), has tx $tx, has ty $ty, has tz $tz,
        has qw $qw, has qx $qx, has qy $qy, has qz $qz;
      let $x = $tx; let $y = $ty; let $z = $tz; let $w = $qw; let $i = $qx; let $j = $qy; let $k = $qz; } or
    { $r2 isa frame-transform (parent: $m, child: $c), has tx $ax, has ty $ay, has tz $az,
        has qw $aw, has qx $ai, has qy $aj, has qz $ak;
      let $bx, $by, $bz, $bw, $bi, $bj, $bk in pose_in($m, $root);
      # T_root,c = T_root,m o T_m,c : q = qb*qa, t = R(qb) ta + tb   (R(q)v = v + 2w(u x v) + 2 u x (u x v))
      let $cx = $bj * $az - $bk * $ay; let $cy = $bk * $ax - $bi * $az; let $cz = $bi * $ay - $bj * $ax;
      let $dx = $bj * $cz - $bk * $cy; let $dy = $bk * $cx - $bi * $cz; let $dz = $bi * $cy - $bj * $cx;
      let $x = $ax + 2.0 * $bw * $cx + 2.0 * $dx + $bx;
      let $y = $ay + 2.0 * $bw * $cy + 2.0 * $dy + $by;
      let $z = $az + 2.0 * $bw * $cz + 2.0 * $dz + $bz;
      let $w = $bw * $aw - $bi * $ai - $bj * $aj - $bk * $ak;
      let $i = $bw * $ai + $bi * $aw + $bj * $ak - $bk * $aj;
      let $j = $bw * $aj - $bi * $ak + $bj * $aw + $bk * $ai;
      let $k = $bw * $ak + $bi * $aj - $bj * $ai + $bk * $aw; };
  return { $x, $y, $z, $w, $i, $j, $k };
"""
out["Q7 define composition"] = try_schema(drv, db, COMPOSE)
if out["Q7 define composition"] == "ok":
    r, ms = rows(drv, db, """match $c isa spatial-frame, has wm-id "f3"; $root isa spatial-frame, has wm-id "f0";
      let $x, $y, $z, $w, $i, $j, $k in pose_in($c, $root);""")
    tr = Transform()
    for _, _, t, q in chain:
        tr = tr.then(Transform(q, t))
    native = (r[0]["x"], r[0]["y"], r[0]["z"]), (r[0]["w"], r[0]["i"], r[0]["j"], r[0]["k"])
    out["Q7 native f3 in f0"] = native
    out["Q7 python f3 in f0"] = (tr.t, tr.q)
    out["Q7 max abs difference"] = max(abs(a - b) for a, b in zip(native[0] + native[1], tr.t + tr.q))
    out["Q7 ms"] = round(ms, 1)
    # Q8: the same function on a cyclic graph (f3 -> f0 closes a loop with a non-identity transform)
    write(drv, db, """match $p isa spatial-frame, has wm-id "f3"; $c isa spatial-frame, has wm-id "f0";
      insert $r isa frame-transform (parent: $p, child: $c), has proposition-key "f3-f0", has wm-id "p:f3f0",
      has tx 0.5, has ty 0.0, has tz 0.0, has qw 1.0, has qx 0.0, has qy 0.0, has qz 0.0;""")
    try:
        with drv.transaction(db, __import__("nat").READ, TransactionOptions(transaction_timeout_millis=20000)) as tx:
            import time as _t
            t0 = _t.perf_counter()
            ans = tx.query("""match $c isa spatial-frame, has wm-id "f3"; $root isa spatial-frame, has wm-id "f0";
              let $x, $y, $z, $w, $i, $j, $k in pose_in($c, $root); limit 50;""").resolve()
            got = list(ans.as_concept_rows())
            out["Q8 cyclic composition, limit 50"] = (f"{len(got)} answers in {(_t.perf_counter() - t0) * 1000:.0f} ms; "
                                                     f"distinct x: {len({round(g.get('x').get(), 6) for g in got})}")
    except Exception as e:
        out["Q8 cyclic composition, limit 50"] = " ".join(str(e).split())[:300]

for k, v in out.items():
    log(f"{k}: {v}")
