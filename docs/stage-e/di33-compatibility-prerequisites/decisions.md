# Decisions recorded at LABS-1.072 (items 8–19)

The owner approved these at the review of LABS-1.071
([stage-e2-labs-1071-review.md](../stage-e2-labs-1071-review.md) §11). This file records them as approved. It also
records the three policy choices this increment made in implementing the compatibility gate, which are **for review**.

## Approved

| Id | Decision | What it fixes | Where it applies |
|---|---|---|---|
| **D-32-3** | **Visibility is not acceptance.** A frame with a visible record permits the frame-identity convention (`transform_between(f, f)` is the identity, basis `frame-identity`). Visibility does **not** establish any claim about the frame's physical existence, and acceptance is not required for the convention | the identity condition stays "a visible record involves the frame" (K1, K3) | `physical.transform_between` as merged (`05f1002`); unchanged |
| **D-32-4** | **An incomparable statement blocks an overall compatibility judgement** wherever several candidates must be compared | `where` gives no overall `compatible` when one candidate's statement cannot be compared (K7) | `physical.where` as merged; unchanged |
| **EF-2-A** | **Option (a):** a separately versioned evaluator revision | e2-r1: total, type-sensitive probe comparison; G-S-04 and G-S-05 replaced by conformance checks K-S-04 and K-S-05; all four freezes unchanged | [evaluation/e2r1](../../../evaluation/e2r1/), [benchmark/e2/revisions/r1](../../../benchmark/e2/revisions/r1/), [FREEZE-r1.json](../../../benchmark/e2/FREEZE-r1.json) |
| **M1** | **Stays binding:** migrate only records classified as unambiguous by verified provenance; report the rest; never infer intent | the DI-33 migration plan | [di33-design.md](di33-design.md) §6 |
| **D-33-A** | **X1, approved in principle:** in-place representation correction with an immutable migration record. **Ordinary supersession must not be used for representation migration** | the migration mechanics | [di33-design.md](di33-design.md) §2–3 |
| **D-33-B** | **Justified corrections are retroactive for domain knowledge-time queries.** A demonstrably justified representation correction changes how a fact was recorded, not what was known, so `as_of` queries before the migration read the corrected representation. **Domain knowledge time** (`recorded-at`, `as_of`) stays distinct from **migration time** (when the correction ran). Each historical physical representation must be reconstructable from the migration records | reader semantics after migration; the migration record's content | [di33-design.md](di33-design.md) §2, §4 |
| **D-33-C** | **Format 4 approved.** Format 3 stays available only where the complete exported representation is format-3-compatible | export | [di33-design.md](di33-design.md) §5 |
| **D-33-D** | **An explicitly empty interval cannot establish occurrence ordering.** Its endpoints may be compared only where a reader contract explicitly asks about boundaries | `before` and every ordering reader (DI-36) | [di33-design.md](di33-design.md) §7 |
| **Ambiguous records** | **The 8 ambiguous records stay unchanged.** Intent is not inferred | migration scope | identified individually in [ambiguous-records.out.json](ambiguous-records.out.json); [di33-design.md](di33-design.md) §6. **Open (found here):** the other 8 retained databases, which the LABS-1.069 inventory did not cover, hold **52 further** equal-ended records (60 in all; [equal-ended-all-retained.out.json](equal-ended-all-retained.out.json)). The decision does not name them: they are unchanged in this increment and need an owner decision |

**Constraints that come with them (this increment):**
- no instantaneous temporal semantics is introduced, and no existing domain record is migrated;
- the instant module is installed into **no retained database** (it is only recorded into disposable test databases,
  to show the gate refuses it);
- EF-1 stays unresolved and unchanged until DI-29.

## Policy choices made by the gate (reviewed at LABS-1.073: see the end of this file)

The task said to stop and report alternatives if legacy databases could not be handled without a new policy decision.
**No retained database needed one:** all 12 (`wm-probe-stage-e`, `wm-probe-pre-e-*`, `wm-reference-*`) record their
modules completely and assess as `compatible` (read-only check). The gate still has to say what it does with states
that no retained database is in. These are its choices:

| Id | Case | Choice | Alternatives | Why |
|---|---|---|---|---|
| **G-1** | a database with types but no `schema-module` type, or with module records but no `core` record | **refused** (`no-metadata`, `incomplete-metadata`), with an error saying nothing is assumed | (b) read it as Core 0.3 (the oldest core); (c) read it with a warning | every database this library has ever created records `core` (Core 0.3 onwards); such a database was not created by it, so compatibility cannot be demonstrated. "Never silently assume compatibility" |
| **G-2** | an empty database (no types at all) | **readable** (`empty`), so `WorldModel.create` and `install_module("core")` still work | refuse it | there is nothing to interpret; refusing it would break database creation |
| **G-3** | profile modules (`profile:<name>`) and extension modules (any other non-core name) | **accepted when well-formed, at any version** | (b) register every profile and extension version; (c) refuse unknown extensions | profiles are declarative by construction (install_profile admits only additive schema interpreted by core mechanisms) and their versions are already reported by the schema export (established behaviour, tested); extensions are test and draft schema installed through `install_module(files=…)`. A **new semantic capability must be a core module**: that is what makes it refusable. Refusing either would break established, tested behaviour without protecting any semantics |

A malformed record (no version, two versions, an empty or whitespace name, an ill-formed profile name) is refused
(`malformed`) in every case.

## Decisions recorded at LABS-1.073

LABS-1.072 was approved subject to the G-3 qualification. The owner's decisions:

| Id | Decision | Where it applies |
|---|---|---|
| **G-1** | **Approved.** A non-empty database without enough recorded-module metadata to establish compatibility is refused (`no-metadata`, `incomplete-metadata`) | `compatibility.assess`; unchanged |
| **G-2** | **Approved.** A genuinely empty database (no type at all, so no data of any kind) may be opened for initialisation. A database holding unrecognised data is never `empty` because module metadata is absent: any type makes it `no-metadata`, a `schema-module` type without a `core` record `incomplete-metadata` (tested: an entity with data, an attribute type with data, a module type without records) | `compatibility.assess`; tests in `tests/test_compatibility_gate.py` |
| **G-3** | **Not approved as proposed** (unrestricted acceptance of any profile or extension version). **Revised** (gate 2): library-managed modules (core modules, and the profiles the library ships) are supported only at known versions; user-defined extensions are accepted as opaque only when the database shows that every library-managed type, role, attribute and function is exactly as the recorded library modules define it; anything else is refused | [compatibility-boundary.md](compatibility-boundary.md); `compatibility.py` |
| **K-S-05** | **Approved:** the exact convention representation `basis == {"convention": "frame-identity"}` for the current contract | `benchmark/e2/revisions/r1` (unchanged) |
