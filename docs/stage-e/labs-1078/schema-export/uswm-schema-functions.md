# Schema-defined TypeQL functions (LABS-1.078 item 32)

The schema defines 2 functions, the same in both exports. TypeDB 3.14.1 has no query that lists functions, so they are read from the `schema()` text, checked by the exporter's exact parse and round trip.

## `parts_in`

- **Signature:** `fun parts_in($whole: particular, $w: world) -> { particular }`
- **Module:** `core` (attributed by replay)
- **Types used:** `attestation`, `part-of`, `particular`, `world`
- **Responsibility (module comment, `schema/core/core-0.3.tql` line 134):** database-side reasoning Transitive parts of a whole among part-of propositions attested in one world (status and time are applied in Python).

```typeql
fun parts_in($whole: particular, $w: world) -> { particular }:
  match
    { $c isa part-of (whole: $whole, part: $p); attestation (content: $c, context: $w); } or
    { $c isa part-of (whole: $whole, part: $m); attestation (content: $c, context: $w); let $p in parts_in($m, $w); };
  return { $p };
```

## `frames_linked`

- **Signature:** `fun frames_linked($f: spatial-frame, $w: world) -> { spatial-frame }`
- **Module:** `core-0.4-a2` (attributed by replay)
- **Types used:** `attestation`, `frame-transform`, `spatial-frame`, `world`
- **Responsibility (module header comment, `schema/core/core-0.4-a2.tql` lines 3-5; the exporter records no comment directly above the function):** every frame connected to $f through frame-transform facts attested in world $w, in either direction and transitively (records only: time, acceptance and perspective are applied in Python, as with parts_in). Verified to terminate on cyclic frame graphs (probes/core04_a2_probes.py). Distinct variable names per branch (REP44).

```typeql
fun frames_linked($f: spatial-frame, $w: world) -> { spatial-frame }:
  match
    { $c1 isa frame-transform (parent: $f, child: $g); attestation (content: $c1, context: $w); } or
    { $c2 isa frame-transform (child: $f, parent: $g); attestation (content: $c2, context: $w); } or
    { $c3 isa frame-transform (parent: $f, child: $m3); attestation (content: $c3, context: $w);
      let $g in frames_linked($m3, $w); } or
    { $c4 isa frame-transform (child: $f, parent: $m4); attestation (content: $c4, context: $w);
      let $g in frames_linked($m4, $w); };
  return { $g };
```
