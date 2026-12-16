# D-3: epistemic replacements for `parts_in` and `frames_linked` (design investigation)

**Status: design investigation (LABS-1.080 G). No schema change made.** Source: E3 review §6 D-3. Native inventory
§4, §3.9, §3.13; EA-21.

## 1. Question

The core schema publishes two record-level closure functions:
- `fun parts_in($whole: particular, $w: world) -> { particular }` (`schema/core/core-0.3.tql`, about line 134);
- `fun frames_linked($f: spatial-frame, $w: world) -> { spatial-frame }` (`schema/core/core-0.4-a2.tql`).

Both are documented in the LABS-1.078 export (`docs/stage-e/labs-1078/schema-export/uswm-schema-functions.md`) as
"records only: time, acceptance and perspective are applied in Python". They follow any `part-of` /
`frame-transform` that has **any** attestation in `$w`, and so ignore:
- denials;
- acceptance;
- supersession;
- valid and knowledge time;
- world lineage;
- identity;
- for `frames_linked`, slot rivals.

What should the epistemic replacements be, and how should they be named so that the published record-level meaning is
not silently changed?

## 2. Affected contracts and code

**Reader contracts:**
- `benchmark/e1/spec/reader-docs.md:46-49`: `WorldModel.parts(world, whole, t, as_of, perspective, report)`,
  "Transitive parts at t (application closure over the part-of content established for the perspective)".
- E1 template `parts` (`benchmark/e1/TEMPLATES.md:31`): "every transitive part established at t". Six frozen E1
  questions use it (`mechanical.jsonl` 5, `cross-domain.jsonl` 1).
- `benchmark/e2/spec/reader-contracts.md` Part B, `transform_between` (line 827+): the frame chain, the SD-SPA-1 to
  SD-SPA-3 rules (lines 212-214), and TB-15 / WH-17 (frame chains are not judged under same-as identity).

**Code:**
- `parts` / `_closure`: `model.py:1999-2003` and `:2039-2080`. Its rules:
  - only ESTABLISHED links are traversed;
  - the perspective's identity class of every reached thing is followed;
  - reported ids are the stated ids;
  - `report=True` adds `not_traversed`.
- `_frame_edges`: `physical.py:210-233`. ESTABLISHED and DISPUTED edges, with the slot applied and no identity.
- Inspection only: `parts_in_database` (`model.py:2082-2087`) and `frames_linked_in_database` (`physical.py:572-580`).
  No reader calls either.

**Tests and scripts that pin the record-level meaning:**
- `tests/test_g_a1_physical.py:91` ("ignores time and acceptance");
- `tests/test_m1_core.py:101`;
- `tests/test_g_a2_spatial.py:114`;
- `tests/test_g_a2_traversal.py:223`;
- `tests/test_o_schema_export.py:86-108, 219, 263, 483-484, 554` (function names, text, modules);
- `src/worldmodel/compatibility_schema.json` (function hashes);
- `scripts/show_reference_world.py:26`, `scripts/show_spatial_reasoning.py:27`.

## 3. Evidence

- Native inventory §4 and §3.9: the epistemic `parts_at` (built on the audit's `judged`) gave answers **identical to
  `parts` in 240/240** questions. The record-level `parts_in` **differed from `parts` in 220/240**.
- No reader, E1 or E2 question uses either function (native inventory §1, NI-52, NI-89).
- SQ-4 (`sq4_retained_generations.out`): every retained database has both functions installed. They are part of
  every generation since Core 0.3 and A2.

## 4. Proposed signatures and semantics

The replacements are **new names**. The record-level functions keep their meaning under clearer names during a
deprecation window.

```typeql
# established at t, for perspective $p, knowing what was recorded by $k, in world $w with its lineage
fun parts_at($whole: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { particular }:
  match
    let $m in wm_same_class($whole, $w, $p, $k);                       # identity (ID-8): every name of the class
    { $c isa part-of (whole: $m, part: $x);
      let $j in wm_judged_at($c, $w, $p, $k, $t); $j == "holds"; } or
    { $c2 isa part-of (whole: $m, part: $y);
      let $j2 in wm_judged_at($c2, $w, $p, $k, $t); $j2 == "holds";
      let $x in parts_at($y, $w, $p, $k, $t); };
  return { $x };

fun frames_linked_at($f: spatial-frame, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz)
    -> { spatial-frame }:
  match
    { $c1 isa frame-transform (parent: $f, child: $g); let $j1 in wm_judged_at($c1, $w, $p, $k, $t);
      { $j1 == "holds"; } or { $j1 == "disputed"; }; } or
    { $c2 isa frame-transform (child: $f, parent: $g); let $j2 in wm_judged_at($c2, $w, $p, $k, $t);
      { $j2 == "holds"; } or { $j2 == "disputed"; }; } or
    { … the two recursive branches, as frames_linked … };
  return { $g };
```

Semantics, dimension by dimension:

| Dimension | `parts_at` (= `parts`) | `frames_linked_at` (= connectivity of `_frame_edges`) |
|---|---|---|
| acceptance, supersession, polarity | through `wm_judged_at`: only `holds` is traversed. A denial or dispute stops traversal | `holds` **and** `disputed` edges connect (a chain through a disputed edge is DISPUTED, SD-SPA-3). Denied edges do not |
| valid time t / knowledge time k | judged at t, records with `recorded-at <= k` | same |
| world lineage | the nearer world decides (lineage-aware judgement, audit `judged_l`) | same |
| perspective | `$p` | same |
| identity | the same-as class of every reached thing (ID-8, `_closure`). Returned ids are the **stated** ids | **none**: frames are never identified (TB-15, WH-17) |
| functional slot | none (part-of has no slot) | the `frame-transform` slot: two accepted different transforms for one pair make the edge disputed (as `_frame_edges`) |
| cycles | terminate (set semantics, no values carried) | terminate (verified for `frames_linked` on cyclic graphs). Value-carrying composition stays Python (TL-4) |

**Report shape stays Python.** `not_traversed` (the `parts` `report=True` variant), the chain, composed transform,
`search`, `verified` and truncation are Python: TL-4 (value-carrying recursion on cycles) and TL-5 (no lists) rule out
native chain reporting.

**Naming:**
- The **new** names carry `_at` (`parts_at`, `frames_linked_at`): they take a time, so they cannot be called with the
  old two-argument signature by mistake. TypeQL functions are not overloaded, so a call with the old arity fails
  rather than silently changing meaning.
- The **old** functions are kept for one release under **record-level names**, `parts_recorded_in($whole, $w)` and
  `frames_recorded_in($f, $w)`, defined identically. The old names stay as deprecated aliases in the same module
  version, then are removed in a later core module version.
- No function named `parts_in` ever returns judged answers. A client that relied on the record-level meaning keeps it
  under an honest name, and a client that wants contract answers uses `_at`.

## 5. Expected behavioural changes

- **Contract answers:** none. `parts` and `transform_between` stay the readers. The new functions *implement*
  `parts`, which keeps its contract; they are not a second contract.
- **E1 / E2:** none. No question calls the schema functions.
- **Tests:** export and compatibility tests that pin the function names, texts and hashes change with the module
  version (`test_o_schema_export.py`, `compatibility_schema.json`). The inspection tests keep their meaning under the
  renamed function.

## 6. Migration and compatibility

- **A new core module version**, defining `parts_at`, `frames_linked_at`, `parts_recorded_in` and
  `frames_recorded_in`, and later dropping `parts_in` and `frames_linked`. It is installed by the SQ-4 upgrader. It is
  schema-only: no data changes.
- Schema export: the functions document lists each function with its module. The deprecation is recorded in the
  responsibility comment.
- Dependency: `wm_judged_at` and `wm_same_class` must exist natively first (B1). Composition must be proven on the
  crash server first: TL-P-1, where the identity closure composed with judgement made the server panic in the
  py-independent pilot (PI-05b).

## 7. Recommendation and open points

**Recommendation:**
- Add `parts_at` / `frames_linked_at` with the signatures above as part of B1/B4.
- Rename the record-level functions to `*_recorded_in`, with a one-release alias.
- Make the export say explicitly which functions are judged (contract-equivalent) and which are record-level
  inspection.

Until B1 exists, do nothing except make the export's wording more prominent. The current functions are honestly
documented, and there are no callers.

Owner points:
1. Keep a record-level inspection view at all? It is useful for authoring and debugging data (`e2s_author_pack.py`
   uses `parts_in_database`). Alternatively, drop it with the next core module.
2. Should `frames_linked_at` include disputed edges (connectivity as the reader sees it), or should it be
   `holds`-only with a separate `frames_disputed_at`?
3. Is the one-release alias window acceptable under the SQ-4 policy (P-6)?
