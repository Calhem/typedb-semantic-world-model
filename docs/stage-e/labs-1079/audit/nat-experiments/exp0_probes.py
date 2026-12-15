"""Experiment 0: TypeQL 3.14.1 language probes the native designs depend on (functions, structs, keys, labels)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import define, driver, fresh, log, rows, try_read, try_schema, write  # noqa: E402

drv = driver()
db = fresh(drv, 0)
log("server version:", rows(drv, db, "match $x isa world; limit 1;")[0] if False else "(see TypeDB 3.14.1 container)")

write(drv, db, """insert
  $w isa world, has wm-id "w", has world-kind "actual";
  $s isa social-object, has wm-id "system"; $b isa social-object, has wm-id "bob";
  $x isa physical-object, has wm-id "x"; $pl1 isa place, has wm-id "p1"; $pl2 isa place, has wm-id "p2";
  $c1 isa located-at (located: $x, place: $pl1), has proposition-key "k1", has wm-id "p:1";
  $c2 isa located-at (located: $x, place: $pl2), has proposition-key "k2", has wm-id "p:2";
  $a1 isa attestation (attester: $s, content: $c1, context: $w), has wm-id "a1", has stance "asserts",
     has polarity true, has end-basis "stated", has recorded-at 2026-01-01T00:00:00Z,
     has valid-from-earliest 2026-01-01T00:00:00Z, has valid-from-latest 2026-01-01T00:00:00Z,
     has valid-to-earliest 2026-02-01T00:00:00Z, has valid-to-latest 2026-02-01T00:00:00Z;
  $acc1 isa acceptance (accepted: $a1, holder: $b), has wm-id "acc1", has verdict "accepted", has recorded-at 2026-01-02T00:00:00Z;
  $acc2 isa acceptance (accepted: $a1, holder: $b), has wm-id "acc2", has verdict "rejected", has recorded-at 2026-01-03T00:00:00Z;
""")

probes = {}

# P1: a boolean function with `return check;`
probes["P1 return check"] = try_schema(drv, db, """define
fun has_acceptance($a: attestation) -> boolean:
  match acceptance (accepted: $a);
  return check;""")
if probes["P1 return check"] == "ok":
    probes["P1 use"] = try_read(drv, db, """match $a isa attestation, has wm-id $id; let $b = has_acceptance($a);""")[0]

# P2: struct types (value types with fields)
probes["P2 struct"] = try_schema(drv, db, """define
struct window:
  earliest value datetime-tz,
  latest value datetime-tz?;""")

# P3: reduce max over datetime attributes, bound parameters, datetime comparison against a parameter
probes["P3 reduce max datetime"] = try_schema(drv, db, """define
fun latest_decision($a: attestation, $p: particular, $k: datetime-tz) -> { datetime-tz }:
  match acceptance (accepted: $a, holder: $p), has recorded-at $r; $r <= $k;
  let $rv = $r;
  return { $rv };
fun latest_max($a: attestation, $p: particular, $k: datetime-tz) -> datetime-tz:
  match acceptance (accepted: $a, holder: $p), has recorded-at $r; $r <= $k;
  return max($r);""")
if probes["P3 reduce max datetime"] == "ok":
    probes["P3 use"] = try_read(drv, db, """match $a isa attestation; $p isa social-object, has wm-id "bob";
      let $m = latest_max($a, $p, 2026-12-31T00:00:00Z);""")[0]

# P4: computed string values returned from disjunction branches
probes["P4 let in branches"] = try_schema(drv, db, """define
fun verdict_label($a: attestation) -> { string }:
  match { $a has polarity true; let $v = "holds"; } or { $a has polarity false; let $v = "does-not-hold"; };
  return { $v };""")
if probes["P4 let in branches"] == "ok":
    probes["P4 use"] = try_read(drv, db, "match $a isa attestation; let $v in verdict_label($a);")[0]

# P5: datetime arithmetic with a duration (EPS = 1 microsecond) and built-in min/max over values
probes["P5 duration arithmetic"] = try_read(drv, db, """match $a isa attestation, has valid-from-earliest $s;
  let $e = $s - PT0.000001S;""")[0]
probes["P5b min() of datetimes"] = try_read(drv, db, """match $a isa attestation, has valid-from-earliest $s,
  has valid-to-earliest $e; let $m = min($s, $e);""")[0]
probes["P5c min() of doubles"] = try_read(drv, db, "match let $m = min(1.0, 2.0);")[0]

# P6: a type label from a string value (string-encoded predicates and roles)
probes["P6 label from string"] = try_read(drv, db, """match let $n = "located-at"; $t label $n;""")[0]
probes["P6b type by name comparison"] = try_read(drv, db, """match $c isa! $t; $t label located-at;
  $s isa functional-slot;""")[0]

# P7: composite key (two attributes jointly unique) and @unique on a role player
probes["P7 composite key syntax"] = try_schema(drv, db, """define
relation pair-test, relates l, relates r, owns name @key(l, r);""")
probes["P7b @unique on relates"] = try_schema(drv, db, "define relation pair-test2, relates l @unique;")

# P8: a storage cardinality on `plays` (the only cross-relation count constraint): one located-at per thing ever
probes["P8 plays card on located"] = try_schema(drv, db, """define
physical-object plays located-at:located @card(0..1);""")

# P9: @range on datetime and @regex on a string attribute
probes["P9 @range datetime"] = try_schema(drv, db, """define attribute probe-time, value datetime-tz @range(2000-01-01T00:00:00Z..);""")
probes["P9b @regex"] = try_schema(drv, db, """define attribute probe-id, value string @regex("^p:[0-9a-f]{24}$");""")

# P10: functions returning several values in a tuple, recursion with a depth counter
probes["P10 tuple + recursion + arithmetic"] = try_schema(drv, db, """define
fun lineage($w: world) -> { world, integer }:
  match
    { $x isa world; $x is $w; let $d = 0; } or
    { branching (variant: $w, base: $b); let $x, $d0 in lineage($b); let $d = $d0 + 1; };
  return { $x, $d };""")
if probes["P10 tuple + recursion + arithmetic"] == "ok":
    probes["P10 use"] = try_read(drv, db, """match $w isa world, has wm-id "w"; let $x, $d in lineage($w);""")[0]

# P2b: can a struct be an attribute's value type, and be inserted and read?
if probes["P2 struct"] == "ok":
    probes["P2b struct attribute"] = try_schema(drv, db, "define attribute probe-window, value window; attestation owns probe-window;")

for k, v in probes.items():
    log(f"{k}: {v}")
