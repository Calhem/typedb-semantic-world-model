# DI-33 preparation: decisions, migration mechanics, compatibility and temporal semantics (LABS-1.071)

Architectural preparation only. Nothing here is implemented, and nothing is in the DI-32/DI-38 production diff: this
branch (`feature/di33-investigation`) holds the investigation, its probes and their outputs. The previous review is
[stage-e-di33-architectural-review.md](stage-e-di33-architectural-review.md) (LABS-1.069).

Probes (disposable databases, dropped at the end; production code read-only from a checkout of `main` at `354fade`):
- [di33-investigation/di33_supersession_probe.py](di33-investigation/di33_supersession_probe.py) →
  [supersession-probe.out.json](di33-investigation/supersession-probe.out.json): semantic preservation (§2);
- [di33-investigation/di33_compat_probe.py](di33-investigation/di33_compat_probe.py) →
  [compat-probe.out.json](di33-investigation/compat-probe.out.json): detection and refusal (§3).

## 1. Decisions recorded (LABS-1.071 item 64)

| # | Decision | Status after this investigation |
|---|---|---|
| 1 | Explicit `instant` end basis | approved; unchanged |
| 2 | Recorded core module `core-0.4-e-instant` | approved; unchanged |
| 3 | Guarded, repeatable upgrade procedure | approved; unchanged (the redefine is refused when repeated, so the guard checks the module record first, as the event-role upgrades do) |
| 4 | Migration policy M1 (migrate only the unambiguous; report the rest) | approved; unchanged |
| 5 | Auditable supersession preferred, **subject to semantic preservation** | **the condition is not met** (§2). Alternative mechanics are prepared for review (§2.3) |
| 6 | Verified record-level builder replay admissible as historical provenance | approved; used in the plan (§5, step 3) |
| 7 | Conditional retention of export format 3 | **the condition is not met** for databases with `instant` records (§3). A format-version decision is prepared (§3.3) |
| 8 | Separate migrated reference baseline | approved; in the plan (§5, step 6) |
| 9 | DI-33 before DI-36 | approved; the dependency is mapped in §4.2 |

**Ambiguous records (items 65 and 66).**
- The 8 equal-ended event-description intervals in the kept databases stay unchanged.
- They are listed per record for an explicit owner decision.
- Intent is never inferred from content type, writer category or a likely historical default.
- Only verified record-level builder replay (decision 6) can classify a record as unambiguous.

## 2. Does migration by supersession preserve the record's semantics? (items 67-69)

### 2.1 What was measured

The probe writes:
- an equal-ended record `r0` by `tracker`, accepted by `system` and `cam`;
- an accepted denial of the same content by `auditor`;
- a chain `r1 → r2` (the source replaced r1 with r2);
- a hypothetical world branched before the migration.

It then migrates `r0`, `r1` and `r2` in three ways:
- **M0:** by the system migration attester (the approved mechanics);
- **M1:** by a replacement in the original attester's name (what the writer allows);
- **M2:** as M1, plus acceptances recorded for the perspectives (acceptance by proxy).

The migrated value plays no part in any property below: supersession, acceptance, visibility and inheritance never
read the end basis.

### 2.2 Results

| Property (item 67) | Preserved? | Evidence |
|---|---|---|
| **M0 is possible at all** | **no** | the writer refuses it: "an attestation can only be superseded by its own attester (E3)". In this model a supersession *is* a source's own revision |
| original attester and assertion authority | **no** (M1, M2) | the replacement must be written as `tracker`. The migration would author a claim in the source's name, and a system attester taking that role would become the evidential source (forbidden by item 68) |
| acceptance and denial status | **no** for acceptance; yes for denial | M1: the replacement is unreviewed for `system` and `cam`, so for them the original stays in effect; only `tracker` sees the migration. M2 makes it effective only by writing acceptances on the perspectives' behalf. A denial of the same content still disputes it (same content), so denial status is kept |
| perspective visibility | **no** | M1: effective for the source only. M2: effective only for the perspectives the migration chose to accept for (`auditor` never reviewed either record) |
| world inheritance | **no** | a hypothetical world branched before the migration keeps the original in every perspective (its inherited knowledge ends at its branch's knowledge time, and the supersession is recorded later). Every existing variant world would disagree with its base about the same record |
| historical knowledge-time queries | partly | queries before the migration see the original, which is honest history of what was stored. But they keep reading a representation defect (an instant read as an empty interval), not an earlier state of knowledge |
| existing supersession chains | **no** | migrating `r1`, which its source had already replaced, gives it two successors (`r2` and the migrated `c1`) and makes `c1` usable beside `r2`/`c2`: it revives a withdrawn claim. Migrating the head `r2` extends the chain as expected |
| references to the original attestation | **no** | acceptance relations, supersession links, `rests-on` evidence links and external citations (gold, fixtures, reference snapshots) keep naming `r0`, while answers after M2 cite the migrated id |
| evidence and provenance relations | **no** | as above: `rests-on` stays on the original, so a migrated attestation has no evidence unless the migration copies the links (which would claim the source rested the new claim on them) |

**Conclusion.** Ordinary supersession cannot carry a representation migration without changing who said what, who
accepted it, which worlds see it and what cites it. The approved preference ("subject to semantic preservation")
therefore does not apply.

### 2.3 Alternative migration mechanics, for review (item 69)

| | Mechanics | Attester, acceptance, perspectives, worlds, chains, references | Knowledge-time history | Audit | Schema and readers |
|---|---|---|---|---|---|
| **X1** (recommended) | **in-place representation correction with an immutable migration record**. Each migrated attestation keeps its id; `valid-to-*` is removed and `end-basis` set to `instant` in one transaction per record; a `representation-migration` record names the migration version, the attestation, its previous stored values and the provenance that classified it (the builder-replay digest, decision 6) | all preserved (nothing about the attestation's identity, source or links changes) | the correction is retroactive: an `as_of` before the migration also reads the instant. The stored previous values let anyone reconstruct the pre-migration reading | complete: one record per migrated attestation, plus a run record (version, counts, ids); re-running finds nothing to do | one new entity type in the `core-0.4-e-instant` module; no reader change beyond DI-33's own |
| **X2** | a **correction relation** `representation-correction (corrected, correction)` that readers apply for every perspective and world, whatever the acceptance or branch knowledge time | preserved, if every reader applies it | either retroactive or from its recorded time (a decision) | complete | a new relation, and every reader of attestation intervals must apply it: a cross-cutting reader change |
| **X3** | supersession with a new **non-authority kind** (a "representation supersession" exempt from E3 and acceptance) | preserved only by changing what supersession means in the core | as supersession | complete | changes core semantics (E3, `superseded`), affecting every reader; not recommended |

- **Decision D-33-A:** the mechanics (X1 recommended).
- **Decision D-33-B, under X1:** whether a representation correction may be retroactive for knowledge-time queries
  (recommended, because it corrects how a fact was recorded, not what was known), or must apply only from its
  recorded time (which needs X2).
- **Atomicity (measured):** a half-migrated record, with the end basis changed but the end kept, is read by today's
  code as "certainly not at the instant" (false certainty; first compat-probe run, recorded in §3.1). The migration
  must change both in one transaction per record.

## 3. Compatibility: detecting and refusing unsupported `instant` semantics (items 70-72)

### 3.1 What today's implementation does (measured)

The pre-DI-33 implementation (`main` at `354fade`) opens a database carrying the recorded module `core-0.4-e-instant`
and an `instant` record (no end):
- **No detection:** no error, and no warning about the unknown module. `open()` and `modules()` never compare the
  recorded modules with what the implementation knows.
- **Meaning:** the record is silent at its instant and afterwards (`in_interval` None, `verdict` None), and `holds`
  is UNKNOWN. That is wrong (the content held at its instant), but never falsely certain.
- **Half-migrated record:** with the end left in place it is read as `False` at the instant: false certainty, hence
  the atomicity requirement in §2.3.

**Documentation alone is therefore insufficient (item 71):** an incompatible implementation proceeds silently.

### 3.2 How refusal can be enforced

| Consumer | Enforceable? | Mechanism | Measured |
|---|---|---|---|
| implementations released **with or after** a recorded-module gate | **yes** | before any read, refuse a database recording a module the implementation does not know, naming it ("nothing was read") | the prototype gate refuses the probe database, naming `core-0.4-e-instant` |
| implementations released **before** the gate (every current one) | **no** | none: they cannot be changed retroactively | they read the record as silent (§3.1): wrong but safe, provided the migration is atomic |
| export consumers of **format 3** | **no** | a format-3 export of an upgraded database validates (LABS-1.069 schema probe), and the format carries no semantics for the fourth value | the existing validator accepts the `format` field of a format-3 document |
| export consumers of a **new format** (`wm-schema-export/4`) | **yes**, for any consumer that checks `format` | a format-3-only consumer rejects the document at `format` | the existing validator reports "`$.format: must be 'wm-schema-export/3'`" |

**Mitigation:** ship the gate in the increment before DI-33 (a small, separate production change), so that any
implementation able to meet an `instant` database already refuses it. The window of silent-but-safe readers is then
limited to implementations older than the gate.

### 3.3 Format-version decision (item 72)

Enforceable compatibility cannot be achieved under format 3. **Decision D-33-C** (recommended):
- **Format 4:** introduce `wm-schema-export/4`, defining the `instant` end basis and naming the required module and
  minimum implementation version.
- **Format 3 stays conditional:** it is written only for a database without `core-0.4-e-instant`. Otherwise it is
  refused, naming the module, exactly as format 2 is refused for set-valued event-role constraints (LABS-1.050,
  `as_format`).
- **Validator:** keeps reading formats 1 to 3, each against its own schema.

This is the approved "conditional retention of format 3", with the condition stated and enforced. The alternative,
format 3 with a compatibility note only, leaves existing consumers unable to notice the new value.

## 4. Temporal semantics (items 73 and 74)

### 4.1 Matrix

Notation: an interval is `[s, e)` (half-open); a window `[e₁, l₁]` is the possible values of one uncertain instant,
both bounds included (SD-CAU-5). "Today" is the reading in `semantics.in_interval` and `certainly_before` at
`354fade`.

| Case | Representation after DI-33 | Holds at t (required) | Today | Ordering against an interval `[s₂, …)`: `before(a, b)` required | Today | Owner |
|---|---|---|---|---|---|---|
| certain instant at s | start s (exact), no end, `end-basis instant` | at t = s: **yes**; other t: silent (no information), never "no" | not representable. Written as `[s, s)`, so it holds nowhere, or, with no end, silent | `before` True iff s < s₂; at s = s₂: **None** (s is b's first instant) | `[s, s)` gives True at s = s₂ (end ≤ start) | DI-33 representation + DI-36 reader |
| uncertain instant, window [e₁, l₁] | start window, no end, `instant` | inside the window: **possibly** (None, never True); outside: silent | silent | True iff l₁ < s₂.earliest; if l₁ = s₂.earliest: **None** (a shared possible instant is never discarded) | uses `start.latest ≤ s₂.earliest`: True at equality | DI-33 + DI-36 |
| bounded half-open interval [s, e) | start, end, `stated` | s ≤ t < e: yes; t ≥ e: no | as required | True iff e.latest ≤ s₂.earliest ("meets" is before) | as required | none |
| explicitly empty interval [s, s) | start = end, `stated` (only by an explicit writer choice after DI-33) | at no instant | as required | degenerate: no instant to order. **Decision D-33-D**: None (recommended) or order by the bound | True at s ≤ s₂ | DI-36 (decision) |
| unknown end | start, no end, `unknown` | from s: silent ("decides nothing after the start") | as required | True only if the end is known; **None** (the end may be after s₂) | treats the start as the end (`a_end = start.latest`): **True** when s ≤ s₂, a false certainty | DI-36 reader (does not need DI-33) |
| until-superseded end | start, no end, `until-superseded` | from s until a supersession is recorded: yes | as required | None while unsuperseded; the replacement's start bounds it afterwards | as "unknown end" (false certainty) | DI-36 reader |
| boundary equality, interval end = instant | `[a, 12)` and instant 12 | — | — | **True** (12 is excluded from a) | True | none |
| boundary equality, instant = interval start | instant 12 and `[12, …)` | — | — | **None** | True (instant written as `[12, 12)`) | DI-33 + DI-36 |
| two instants at the same time | instants 12, 12 | — | — | **None** both ways | True both ways if written as `[12, 12)` | DI-33 + DI-36 |
| possible vs established ordering | any windows | — | — | `before` True only when **established** (every possible end precedes every possible start, under the half-open rule for intervals and the closed rule for instants); otherwise None, never True for a merely possible order; across several accounts, only if established under **every** combination (SD-CAU-10) | uses one representative account (`interval()` takes the first usable record) | DI-36 reader |

### 4.2 Which DI-36 behaviours depend on the representation (item 74)

| DI-36 behaviour | Needs DI-33's representation? | Why |
|---|---|---|
| instants in `before` (SD-CAU-5 rows 3-6: simultaneity, instant at an interval's start) | **yes** | the reader must tell an instant from an empty interval, which only `end-basis instant` records |
| measurements at an instant (SD-MEA-2) | **yes** | the same marker |
| unknown and until-superseded ends in `before` (false "True") | **no**: a separate reader correction | `certainly_before` treats a missing end as the start. The fix is to read a missing end as unbounded unless the end basis is `instant` |
| empty intervals in `before` | partly | needs decision D-33-D; the reader can apply it once instants are distinguishable |
| certainty across every account, every account reported (SD-CAU-10) | **no**: a separate reader correction | `interval()` picks one representative. The fix is reader logic across accounts, independent of representation |
| B-time consistency with instants and windows | partly | windows are already representable. Instants need the marker |

## 5. Bounded DI-33 implementation and migration plan (item 75; for approval, not implemented)

| Step | Content | Gate |
|---|---|---|
| 0 | **Recorded-module gate** (§3.2), as its own small production increment before DI-33 | tests: unknown module refused before any read; every known profile opens |
| 1 | Module `core-0.4-e-instant`: the 4-value redefine plus the `representation-migration` entity (X1); guarded upgrade `upgrade_to_instant()`, idempotent through the module record, refused when the types exist without a record | schema probe repeated; upgrade twice gives the same result; rollback is refused while `instant` exists (documented one-way, like the multiplicity module) |
| 2 | Writers: an explicit instant (`instant=True`, or `start` with no `end` where the writer's contract says "at an instant": `measure`, `describe_occurrence` with `instant=True`). `end == start` is kept as an explicit empty interval | writer tests; no change to existing writes without the flag |
| 3 | **Classification (M1, decision 6):** replay each kept database's builder record by record. A record is unambiguous only when the replayed write had no end. The ambiguous ones (8 known) are listed for owner decision (items 65-66) | replay digest per database; the classification report is reviewed before any write |
| 4 | **Migration (X1):** one transaction per record (end removed, `instant` set, `representation-migration` written); a run record; re-running migrates nothing | dry run first; counts compared with the report; idempotence test |
| 5 | Readers (DI-33 scope only): `in_interval` gives an instant True at its exact time and silent elsewhere; a window gives None. `before` and the ordering rows are DI-36 | focused tests per matrix row (§4.1) on both query paths |
| 6 | **Separate migrated reference baseline:** regenerate the reference answers and views on migrated copies; attribute every change to SD-MEA-2 or SD-CAU-5; the pre-migration baseline is kept, never replaced | zero unattributed changes |
| 7 | Export: format 4, and conditional format 3 (§3.3) | export check; format 3 refused for an `instant` database |
| 8 | Frozen E2: both corpora, both paths, against the DI-32 revision | the fixture convention (`measure` without `end`) is now an explicit instant |

Out of scope: DI-36's reader corrections (§4.2), any change to supersession semantics, and the ambiguous records.

## 6. Decisions needed

- **D-33-A:** migration mechanics: X1 (recommended), X2 or X3. Supersession is excluded by §2.2.
- **D-33-B:** under X1, whether the correction is retroactive for `as_of` queries (recommended), or applies only from
  its recorded time (needs X2).
- **D-33-C:** format 4, with format 3 conditional (recommended), or format 3 with a note only (not enforceable).
- **D-33-D:** how `before` orders an explicitly empty interval: None (recommended) or by its bound.
- **Step 0:** whether the recorded-module gate ships as a separate increment before DI-33 (recommended).
- **The 8 ambiguous records:** an owner decision per record, outside DI-33's automatic migration.
