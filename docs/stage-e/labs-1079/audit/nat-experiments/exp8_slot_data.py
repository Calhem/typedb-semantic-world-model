"""Experiment 8: can ONE schema function interpret the existing string-encoded functional-slot data (slot-predicate,
slot-role, value-role) by converting types and roles to strings with label() (E7 Q3c showed label() of a type works)?
Probes what label() returns for a role type, then defines a generic single-key slot rival detector over records."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import driver, fresh, log, try_read, try_schema, write  # noqa: E402

drv = driver()
db = fresh(drv, 8)
out = {}
write(drv, db, """insert $x isa physical-object, has wm-id "x"; $y isa physical-object, has wm-id "y";
  $p1 isa place, has wm-id "p1"; $p2 isa place, has wm-id "p2";
  $c1 isa located-at (located: $x, place: $p1), has wm-id "p:1", has proposition-key "k1";
  $c2 isa located-at (located: $x, place: $p2), has wm-id "p:2", has proposition-key "k2";
  $c3 isa located-at (located: $y, place: $p1), has wm-id "p:3", has proposition-key "k3";
  $c4 isa part-of (whole: $x, part: $y), has wm-id "p:4", has proposition-key "k4";
  $c5 isa part-of (whole: $p1, part: $y), has wm-id "p:5", has proposition-key "k5";
  $s isa functional-slot, has slot-id "located-at|located|place", has slot-predicate "located-at",
    has slot-role "located", has value-role "place";""")
out["label of a role type"] = try_read(drv, db, """match $c isa located-at, has wm-id "p:1"; $c links ($r: $m);
  let $n = label($r);""")[0]
out["label of exact type via isa!"] = try_read(drv, db, """match $c isa! $t, has wm-id "p:1"; let $n = label($t);""")[0]
out["define generic"] = try_schema(drv, db, """define
fun data_slot_rivals($c: proposition) -> { proposition }:
  match
    $c isa! $t; let $tn = label($t);
    $s isa functional-slot, has slot-predicate == $tn, has slot-role $kr, has value-role $vr;
    $c links ($rk: $key); let $rkn = label($rk); $rkn == $kr;
    $c links ($rv: $v1); let $rvn = label($rv); $rvn == $vr;
    $d isa! $t; $d links ($rk: $key); $d links ($rv: $v2); not { $v1 is $v2; };
  return { $d };""")
if out["define generic"] == "ok":
    r = try_read(drv, db, """match $c isa proposition, has wm-id $a; let $d in data_slot_rivals($c); $d has wm-id $b;""")[0]
    out["generic rivals (stored unscoped role names)"] = sorted((x["a"], x["b"]) for x in r) if isinstance(r, list) else r
    # The same function with the slot data holding scoped role labels (as label() returns them).
    write(drv, db, """match $s isa functional-slot, has slot-role $r, has value-role $v; delete has $r of $s; has $v of $s;
      insert $s has slot-role "located-at:located", has value-role "located-at:place";""")
    r = try_read(drv, db, """match $c isa proposition, has wm-id $a; let $d in data_slot_rivals($c); $d has wm-id $b;""")[0]
    out["generic rivals (scoped role labels)"] = sorted((x["a"], x["b"]) for x in r) if isinstance(r, list) else r
for k, v in out.items():
    log(f"{k}: {v}")
