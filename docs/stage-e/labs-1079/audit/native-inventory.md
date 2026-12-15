# E3-A native-semantics audit (tag `nat`): where USWM's semantics execute, and how much could run in TypeDB

Scope: production Python in `<repo>/src/worldmodel` at the validated revision, the schema export
(`<repo>/docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql`), the reader contracts
(`<repo>/benchmark/e2/spec/reader-contracts.md`, `<repo>/docs/readers/`). Experiments ran on disposable databases
`wm-e3a-nat-*` on TypeDB 3.14.1 (driver 3.14.0); scripts and their verbatim output are in `nat-experiments/`, verified
TypeDB limitations in `typedb-limitations.md`. Line numbers are those of the audited revision.

## Summary

- **Where the semantics run today.** TypeDB stores the records and checks types, keys, vocabularies (`@values`) and role cardinalities. Every semantic judgement runs in Python over fetched rows: acceptance, supersession, validity in time, polarity, world lineage, identity, functional slots, attested constraints, exclusion and evidence classification. The two schema functions (`parts_in`, `frames_linked`) ignore time, acceptance, polarity, lineage and identity, and no reader uses them. Readers issue 7 to 406 TypeQL round trips each (section 1.1).
- **Inventory.** 119 operations: 64 directly transferable to TypeQL, 34 appropriately Python, 11 native now, 6 eliminable by schema design, 4 blocked by a demonstrated limitation.
- **Feasibility shown by experiment.** All differential tests against the production semantics agree: holds-at-time with acceptance, polarity, supersession, half-open and uncertain validity (E1: 3240 judgements); world lineage with depth precedence (E1b: 1088 cases); same-as identity classes with ID-5 (E2); epistemic `parts_at`, functional-slot conflicts, values, EXCLUDED, and supporting/conflicting evidence, all against the production readers (E3: 0 of 2320 comparisons differ); and transform composition along a chain (E7). One generic slot function can read the existing slot data if that data stores scoped role labels (E8).
- **Main risk: performance.** The native identity closure is slow (median 7.7 s for 10 names), and on small data a native question context takes 2.1 s against 0.6 s in Python. A native port must be redesigned and measured at E3 scale before the Python judgement layer is removed.
- **What stays in Python.** Report assembly (timelines, chain resolution, routes), argument checking and refusals, the canonical key and its hash, transactions, clock, administration, and geometry that needs `sqrt`/`atan2`/`erf`.
- **Limitations.** TL-1 to TL-9 in `typedb-limitations.md`.
- **Owner decisions needed** (section 11): moving slot and event-role declarations from data into schema; mandatory `@card(1..1)`; replacing `parts_in`/`frames_linked`.

---

## 1. How the system executes today (the architecture in one page)

**Storage is native, judgement is not.** TypeDB holds every record (attestations, acceptances, supersessions,
branchings, propositions, slot and event-role declarations, module records) and enforces types, role players,
`@key`, `@values`, a few `@range`/`@card`. Every semantic decision a reader returns is computed in Python over rows
fetched into memory:

1. **Loading** (`model.py:1246` `_load`, `:1111` `_level`, `:1067` `_world_chain`, `:1193` `_supersessions`,
   `:1231` `_anchored`, `:1295` `_absent`): per world level x content type x subject, a head query (dynamic text built by
   `_filters`, `model.py:1083`) plus 4-8 follow-up queries (parameters, roles, the perspective's acceptances,
   supersession pairs, the replacements' attributes, the replacements' acceptances), assembled into `AttestationRecord`s.
   Three of these mechanisms (`_anchored` O-1, `_absent` O-2, the two-step supersession F6) exist only to steer the
   TypeDB 3.14.1 planner away from costs measured in the client-side design.
2. **Epistemics** (`semantics.py`, pure Python): acceptance state (`:86`), supersession for a perspective (`:106`),
   usability (`:115`), half-open validity with four end bases and uncertain windows (`:121`), verdicts (`:216`), the
   polarity layer with world-depth precedence and the restart rule (`:328`), identity classes (`:349`), answer status by
   basis (`:317`), temporal ordering and B-time (`:233`-`:307`).
3. **Judgement** (`judgement.py`, `model.py:1392-1667`): content classes under identity, declared functional-slot
   conflicts, attested constraints (exclusive office) with their own judgement, exclusion and override, undecided
   reasons, rule Q (`combine`), rule C.
4. **Readers** (`model.py`, `dynamics.py`, `physical.py`, `qualities.py`, `agency.py`, profiles): compose 2-4 into
   reports; many re-enter the loader repeatedly (N+1 patterns; census in §1.1).

**Native today:** two schema functions (`parts_in`, `frames_linked`), used by no reader (only by the inspection methods
`parts_in_database`, `model.py:2082`, and `frames_linked_in_database`, `physical.py:572`), plus single lookups
(`world_kind`, `modules`, `evidence_of`, `proposition_types`, ...). No judgement, no acceptance, no time and no identity
is evaluated by TypeDB.

### 1.1 Query census (experiment 6, reference gearbox world)

| reader | queries | ms | outcome |
|---|---|---|---|
| `holds(part-of)` | 12 | 23 | Answer |
| `value_at(located-at)` | 9 | 29 | Answer |
| `facts_about(gbx-100)` | 19 | 100 | list |
| `parts(gbx-100)` | 9 | 24 | list |
| `parts_in_database(gbx-100)` | 1 | 8 | list |
| `exists(bearing-1)` | 14 | 25 | Answer |
| `history(bearing-1)` | 13 | 22 | list |
| `identity(bearing-1)` | 2 | 3 | Identity |
| `changes(gbx-100, T0..AFTER)` | 95 | 162 | dict |
| `transform_between(f-gearbox,f-workshop)` | 8 | 19 | dict |
| `where(housing, f-workshop)` | 31 | 85 | dict |
| `occurrence(o-bearing-replacement)` | 47 | 81 | dict |
| `causes_of(o-test-run)` | 134 | 184 | list |
| `effects_of(ev-worklog-replacement)` | 406 | 652 | list |
| `explain(part-of bearing-3)` | 238 | 331 | dict |
| `measurements(housing, mass)` | 104 | 149 | list |
| `compare_measurements(housing, mass)` | 104 | 142 | dict |
| `dependencies(output-shaft)` | 7 | 20 | list |
| `mechanical.connections(housing)` | 11 | 20 | list |
| `capable(technician, ...)` | 11 | 27 | dict |

Queries counted by wrapping `worldmodel.typeql.run` (`exp6_census.py`); single runs on a small reference world, so ms are indicative only. Every reader except the two inspection functions issues 7-406 round trips, and every one of them evaluates the semantics in Python.

---

## 2. Per-function inventory

Legend. **Where:** `Py` = Python over fetched data; `TQ` = TypeQL issued from Python (`s` static text, `d` text
generated at run time: labels, disjunctions, attribute lists); `Fn` = schema function call. **Q/call:** TypeQL
round trips per call (`L` = one `_load` = 1 world-chain query per level + per (level, type, subject): 1 absent check + 1
head + 0-3 parameter queries + roles + acceptances + 1-3 supersession queries; measured totals in §1.1).
**Class:** `NATIVE` native now; `XFER` directly transferable to TypeQL; `SCHEMA` eliminable by schema design;
`PY` appropriately Python; `BLOCKED` blocked by a demonstrated TypeDB limitation. "E1"..."E7" cite experiments
(section 13). **Risk:** semantic risk of moving it (L/M/H).

Excluded and listed apart (one line each):
- `examples/` (gearbox, lab, laboratory, organisation): fixture builders through the public writers; no semantics of their own.
- `schema_export/` (export, parse, attribution, crosscheck, introspect, docs, explorer, sourcescan, validate): offline tooling that renders and checks the schema export; not on any reader or writer path.
- Exception classes (`model.py:176-236`, `operations.py:15-39`, `compatibility.py:283-310`, `profiles.py:105`): message formatting for refusals (presentation).
- Trivial getters/properties: `Window.at`, `AttestationRecord.kind/evidence`, `ContentJudgement` properties (`judgement.py:91-156`), `Profile.module/chain`, `EventRole.id`, `typeql.label/opt/rows/documents`, `keys.as_ids`, `utcnow`, `deny`, `is_agent`, `define_capability`, `_public`, `_until`, `_require`, `_judged`.

| NI | path:line | Operation | Where | Q/call | Class | Justification / proposed TypeQL or schema change | Risk |
|---|---|---|---|---|---|---|---|
| **Epistemic core (`semantics.py`)** |||||||
| NI-1 | `semantics.py:86` `acceptance_state` | perspective's latest decision by as_of wins; rejected/retracted win ties; own claims accepted; stipulations accepted for all | Py | 0 | XFER | `is_accepted($a,$p,$k)` (E1, `return check` with two negations); verified through `decide` on 108 random cases (3240 judgements) | L |
| NI-2 | `semantics.py:106` `superseded` | superseded for the perspective only when the replacement is accepted by it | Py | 0 | XFER | `is_superseded` calls `is_accepted` on the replacement (E1) | L |
| NI-3 | `semantics.py:115` `usable` | supporting stance and accepted and not superseded | Py | 0 | XFER | `is_usable` (E1) | L |
| NI-4 | `semantics.py:121` `in_interval` | half-open validity: missing start, uncertain windows, four end bases, existence before creation | Py | 0 | XFER | `inside($a,$t) -> {boolean}` (E1): five disjunction branches, datetime comparisons | M (boundary cases; covered by E1 differential) |
| NI-5 | `semantics.py:148` `occupied_end` | end of an occupied interval | Py | 0 | XFER | unused (2.2); delete rather than port | L |
| NI-6 | `semantics.py:161` `temporal_kind` | DI-33 temporal kind of a record | Py | 0 | XFER | disjunction returning a string (E0 P4 pattern) | L |
| NI-7 | `semantics.py:175` `applicability` | established / possible / excluded at t | Py | 0 | XFER | disjunction over `inside` plus window tests; test-only today | L |
| NI-8 | `semantics.py:216` `verdict` | what an attestation says at t (polarity x inside; same-as and TIMELESS ignore time) | Py | 0 | XFER | `verdict_at` (E1); TIMELESS = a separate `verdict_timeless` returning polarity | L |
| NI-9 | `semantics.py:233` `endpoint_before`, `:241` `occurrence_precedes`, `:263` `occurrence_start` | strict precedence by temporal kind | Py | 0 | XFER | `fun precedes($a,$b) -> boolean` with branches per end basis (datetime `<`, `<=`); E0 P1/P5 show the needed operators | M |
| NI-10 | `semantics.py:270` `b_time`, `:283` `precedes_across`, `:297` `b_time_across` | certainty across every admissible account | Py | 0 | XFER | universal quantification as double negation: `not { let $x in admissible($d1); let $y in admissible($d2); let $o = precedes($x,$y); $o == false; }` | M |
| NI-11 | `semantics.py:310` `certainly_before` | retired; raises | Py | 0 | PY | dead API guard; delete with its callers' migration | L |
| NI-12 | `semantics.py:317` `answer_status` | STIPULATED > ASSERTED > INFERRED by basis of support | Py | 0 | XFER | three-branch function over the deciding attestations' `basis` | L |
| NI-13 | `semantics.py:328` `decide` | polarity layer: restart rule, nearest world depth, dispute on mixed verdicts | Py | 0 | XFER | `deciding`/`judged` (E1) and `deciding_l`/`judged_l` with depth (E1b) | M (most central rule; E1+E1b differential) |
| NI-14 | `semantics.py:349` `Identity.__init__` (+ `_root`, `_union`, `canonical`, `members`, `reach`) | same-as classes: established links only, ID-5 conflict blocks merging | Py | 0 | XFER | recursive `reach`/`component`/`in_conflict`/`same_class` (E2) | M |
| NI-15 | `semantics.py:447` `Identity.report` | identity explanation for a reader | Py | 0 | PY | presentation of links already judged (could read `link_state` rows) | L |
| **Judgement layer (`judgement.py`)** |||||||
| NI-16 | `judgement.py:159` `pending_of`, `:164` `state_of` | unreviewed, not superseded, deciding at t; claim state label | Py | 0 | XFER | `is_unreviewed` = not stipulation, no decision by $p <= k, attester is not $p; plus `is_superseded` | L |
| NI-17 | `judgement.py:168` `undecided` | DI-5 reasons for an undecided content (end_unknown, not_yet_effective, pending, unaccepted, silent, not_supporting, no_evidence) | Py | 0 | XFER | ordered disjunction with negations returning the reason string (the order is a priority list: each branch negates the earlier ones) | M |
| NI-18 | `judgement.py:194` `decided` | ESTABLISHED / DISPUTED(polarity / constraint) / NOT_HOLDING(ended / denied) | Py | 0 | XFER | branches over `judged` and the rival functions (E3) | M |
| NI-19 | `judgement.py:212` `claim_label`, `:276` `holding_label`, `dynamics.py:29` `link_state`, `:119` `account_state` | vocabularies over the judgement (accepted, denied, expired, unreviewed, missing, not in effect...) | Py | 0 | PY | presentation mappings of a judgement already computed; one table each; keep in the SDK (could be TypeQL, gains nothing) | L |
| NI-20 | `judgement.py:236` `combine` (rule Q), `:264` `collection_status` (rule C) | answer to one question from several records | Py | 0 | XFER | negation-based: disputed if any disputed or (accepted and denied); else established if any; else denied/expired | M |
| NI-21 | `judgement.py:284` `parse_scopes`, `:293` `_attested_scopes` | which attested constraints apply to a type: **declared in Python profile objects, not in TypeDB** | Py | 0 | SCHEMA | the profile's schema file defines the constraint function (`exclusive_office_rivals`, §6); the database then knows its own constraints | M |
| NI-22 | `judgement.py:303` `_attested_conflicts`, `:334` `_judge_constraints`, `:423` `_scope_rivals` | attested constraint (exclusive office): applies only where its own judgement is ESTABLISHED; rivals loaded | Py + L per constraint type | >=1 L | XFER | `fun office_rivals($c: office-holding, ...) -> {office-holding}: match $c links (class:$o, context:$x, classified:$h1); $d isa office-holding (class:$o, context:$x, classified:$h2); not {$h1 is $h2;}; $e isa exclusive-office (office:$o, context:$x); let $j in judged($e,...); $j=="holds"; let $jd in judged($d,...); $jd=="holds";` (E3 pattern) | M |
| NI-23 | `judgement.py:355` `_records` | the canonical per-content record: polarity, declared + attested constraints, exclusion/override, undecided reasons | Py | 0 (+rival loads) | XFER | composition of NI-13/17/18/22/27/28 functions; returns (content, judgement, reason) rows | H (the whole contract surface; needs the E2 gold as regression) |
| NI-24 | `judgement.py:463` `without_attested`, `:476` `attested_conflict` | office_holders' choice-A presentation (judgement before the attested constraint) | Py | 0 | PY | report shaping fixed by contract (choice A) over native judgements | L |
| **Loading and visibility (`model.py`)** |||||||
| NI-25 | `model.py:1067` `_world_chain` | variant lineage with tightest valid-time and knowledge limits | TQ-s per level | levels+1 | XFER | recursive `visible_atts(w,k) -> {attestation, integer, datetime-tz}` (E1b); min of datetimes by a two-branch disjunction (TL-1) | M |
| NI-26 | `model.py:1083` `_filters` | head query: world, type, subject, knowledge and valid-time limits | TQ-d (labels, optional clauses) | - | XFER | replaced by `visible_atts` + typed match `$c isa <type>` (polymorphic) | L |
| NI-27 | `model.py:1111` `_level` | one level's attestations with parameters, roles, acceptances, supersessions | TQ-d | 5-9 | XFER | the judgement functions read these relations directly; only the final answer rows are fetched | M |
| NI-28 | `model.py:1193` `_supersessions` | supersession pairs then replacements' attributes (F6 two-step) | TQ-s | 2 + chunks | XFER | `is_superseded` (E1); planner cost to be re-measured natively (risk) | M |
| NI-29 | `model.py:1231` `_anchored`, `:1295` `_absent` | planner workarounds: given-row anchoring (O-1), absent-subject skip (O-2) | TQ-d | 1/chunk, 1 | XFER | disappear with native judgement; their measured TypeDB costs are a performance risk to re-test natively | M |
| NI-30 | `model.py:1246` `_load` | merge levels, dedupe acceptances, filter supersessions by the replacement's level limits | Py + L | L | XFER | `visible_atts` + `is_usable($a,$p,$kl)` with the level's knowledge limit (E1b) | M |
| NI-31 | `model.py:1308` `visible` | full unfiltered load of a world | L | L (all types) | XFER | `visible_atts`; callers (find, agency_report, non-selective paths) should not need it | L |
| NI-32 | `model.py:1312` `identity`, `:1320` `_identity_links`, `:1350` `_selective_identity`, `:1337` `_linked_ids` | same-as closure by iterative frontier loads; per-50-id dynamic disjunction | TQ-d + Py | 1 L per frontier round + ceil(n/50) | XFER | `same_class` (E2), one query for any number of ids | M |
| NI-33 | `model.py:1367` `_role_maps`, `:584` `core_role` | profile role labels to core role names | Py (schema read once) | 0 (+1 cached) | NATIVE | TypeDB already matches specialised roles under their parent: `$e links (actor: $x)` matches `official-act:official` (role specialisation `as`); the mapping is needed only because records are fetched as labels | L |
| NI-34 | `model.py:1377` `_view` | selective load around subjects + identity | Py + L | 2-4 L | XFER | `same_class` + typed function call | L |
| NI-35 | `model.py:1392` `_class` | content equivalence class under identity (canonical players) | Py | 0 | XFER | `fun equivalent($c1,$c2)`: same exact type, every (role, player) of one has a same-class player in the same role of the other, both directions (double negation over `links ($r: $x)` with a shared role variable) | M |
| NI-36 | `model.py:1401` `_judge` | polarity per class + nearer-world slot override | Py | 0 | XFER | `judged_l` (E1b) + a depth comparison on slot rivals | M |
| NI-37 | `model.py:1435` `_conflicts` | declared functional-slot conflicts (role values; @params ranges/rotations) | Py | 0 | XFER | role-valued: `slot_conflicts` (E3); @params: range overlap and rotation equality by arithmetic (no sqrt needed: separation <= tol iff |v|^2 <= tan^2(tol/2) w^2) | M |
| NI-38 | `model.py:1459` `_alternatives` | unreviewed, unsuperseded, deciding attestations | Py | 0 | XFER | NI-16 | L |
| NI-39 | `model.py:124` `_combined` | several decided records of one exact question (type + subtype, parameterised content): no load-order choice | Py | 0 | XFER | over `judged` rows of `$c isa <type>` (polymorphic match returns the subtype contents): disputed if any disputed or (holding and a denial of the same parameters by a same-or-more-general type) | M |
| **Readers in `model.py`** |||||||
| NI-40 | `model.py:1463` `value_at`, `:1486` `value_of` | argument checks (roles, half-specified, no-declared-slot) then `_value` | Py | + `_value` | PY | refusal contracts SD-CORE-2/DI-27 are argument checking (needs slot metadata: §6) | L |
| NI-41 | `model.py:1499` `_value` | values of a functional slot at t, DISPUTED, sides, alternatives | Py + 2-3 L | ~2-4 L | XFER | `slot_values` + `slot_conflicts` (E3: values and DISPUTED identical on 160 questions) + NI-16; Answer assembly in Python | M |
| NI-42 | `model.py:1540` `holds`, `:1557` `judgement`, `:1608` `_question`, `:1589` `_answer`, `:1574` `_constraint_support` | exact content judgement with constraint rivals, EXCLUDED fallback, support/conflicts | Py + several L | see census | XFER | `judged` + `deciding` (support) + rival functions (conflicts) + `excluded_by` (E3: class, support and conflicts identical on 640 questions); the exact-content match (SD-CORE-1) is a typed match plus "no other role player" negation | H |
| NI-43 | `model.py:1669` `history` | every visible attestation about a subject with acceptance state | Py + L | 2-4 L | XFER | `visible_atts` + `is_accepted`/`is_superseded` + `fetch` | L |
| NI-44 | `model.py:1749` `events` | usable event accounts + their classifications | Py + 2 L | 2-4 L | XFER | `is_usable` + `classified-as` judged | L |
| NI-45 | `model.py:1776` `descriptions` | descriptions the perspective accepts as describing an occurrence | Py + L | 2 L | XFER | `judged(describes)` with `same_class` | L |
| NI-46 | `model.py:1789` `occurrence` | merged occurrence view (participants, accounts, roles) | Py + many L | high | PY | report composition; its judgements (links, accounts, event roles) move to functions (Primary class; detail: PY (assembly) over XFER parts.) | M |
| NI-47 | `model.py:1876` `exists` | existence judgement; inferred from participation; occurrences only from existence | Py + L | 2-4 L | XFER | `judged(existence)`; participation = any content with the subject judged "holds"; occurrence kind by `$x isa occurrence` | M |
| NI-48 | `model.py:1909` `facts_about`, `:1940` `_contents`, `:1965` `_slot_rivals` | every content involving a subject, with rivals of slots where the subject is the value | Py + 2-5 L | see census | XFER | `fun facts($x,...) -> {proposition, string}`: `$c links ($r: $m); let $m in same_class($x...); let $j in judged...` plus rival functions | M |
| NI-49 | `model.py:1988` `find` | ids by name; with a world: only things visible there | TQ-s + full `visible` load | 1 + L(all) | XFER | `match $x has name == $n; let $a, $d, $kl in visible_atts($w,$k); $a links (content: $c); $c links ($r: $x);` one query | L |
| NI-50 | `model.py:1999` `parts`, `:2015` `dependencies`, `:2039` `_closure` | transitive closure over ESTABLISHED links (whole type loaded) + identity | Py + 2 L (whole type, all same-as) | see census | XFER | recursive `parts_at` (E3: identical to `parts` on 240 questions); kind filter for depends-on is one extra pattern | M |
| NI-51 | `model.py:2023` `direct_dependencies` | listing of established/disputed dependencies | Py + `_contents` | as NI-48 | XFER | `judged(depends-on)` rows | L |
| NI-52 | `model.py:2082` `parts_in_database` | inspection through `parts_in` | Fn | 1 | NATIVE | non-epistemic (section 4) | - |
| **Writers and their validation (`model.py`)** |||||||
| NI-53 | `model.py:904` `attest` | stance/basis defaults by world kind; E7 stipulation only in variants; timeless same-as; same-attester supersession; window and instant rules; end-basis derivation; one insert (+ evidence links) | Py checks + TQ-d | 2 + `_ensure_proposition` (1-2) + per evidence 1 | PY | cross-instance conditional rules (stance vs world-kind, supersession same attester, instant has no end) cannot be schema annotations in 3.14 (no rules/check constraints); some are eliminable by schema design (section 8: attestation subtypes per end basis) (Primary class; detail: PY (checks) / NATIVE (insert).) | M |
| NI-54 | `model.py:809` `_ensure_proposition` | canonical key, id, collision check, insert-once | Py (key) + TQ-d | 2 (+ `_kinds_of`) | PY | section 7: TypeQL has no hashing; `put` is not exact content identity (E7 Q1) (Primary class; detail: PY (key).) | M |
| NI-55 | `model.py:781` `_kinds_of`, `:797` `_players` | exact type of each player id, one query per id, to type the insert pattern | TQ-d | n ids | XFER | match players by `has wm-id` only (`match $p0 has wm-id == $i0; ... insert ... (role: $p0)`); TypeDB infers the role compatibility; saves n queries per write. Caveat: wm-id is unique per owner hierarchy only (E7 Q9) | L |
| NI-56 | `model.py:999` `accept` | acceptance insert | TQ-s | 1 | NATIVE | verdict `@values` native already | L |
| NI-57 | `model.py:1029` `end` | supersede with a stated end (same attester, instant refusal) | Py + TQ | 3 | PY | instant-has-no-end check: schema subtypes (section 8) (Primary class; detail: PY (checks) / NATIVE (insert).) | L |
| NI-58 | `model.py:740` `add_entity`, `:754` `create_world`, `:845` `proposition`, `:851` `describe_event` | inserts with id checks | Py + TQ-d | 1-2 | NATIVE | id charset could be `@regex` (E0 P9b) on `owns wm-id`; the reserved `p:` form needs negation (Python) (Primary class; detail: NATIVE (insert) / PY (id regex).) | L |
| NI-59 | `model.py:1685` `record_event`, `:1717` `move`, `:1840` `declare_existence`, `:1847` `create_thing`, `:1854` `destroy` | composite writers; `move` and `destroy` read judgements before writing | Py + readers + writers | many | PY | transaction control: conditional writes depending on reads in one operation; the reads become native judgement calls | L |
| NI-60 | `model.py:2005` `depend` | writer default until-superseded | Py | 0 | PY | argument defaults | L |
| **Schema lattice, slots and metadata (`model.py`)** |||||||
| NI-61 | `model.py:548` `_schema_lattice`, `:562` `ancestors`, `:572` `is_a`, `:575` `is_a_any`, `:580` `core_type` | type hierarchy re-implemented in Python (3 queries, cached) | TQ-s + Py | 3 (once) | NATIVE | TypeDB evaluates `isa`/`sub` polymorphically; needed only because records are labels in Python | L |
| NI-62 | `model.py:595` `role_names`, `:610` `check_roles`, `:620` `mandatory_roles`, `:629` `check_complete` | role-name refusals (UnknownRoleError, IncompleteContentError); OPTIONAL_ROLES constant `model.py:101` | Py | 1 (once) | SCHEMA | declare mandatory roles `@card(1..1)` in the schema instead of `OPTIONAL_ROLES` (section 8); the refusal itself is argument checking (Primary class; detail: SCHEMA (mandatory roles) / PY (refusal).) | M (writers would then refuse incomplete content: owner decision) |
| NI-63 | `model.py:643` `declare_slot`, `:673` `slots`, `:692` `_constraints`, `:638` `_declare_core_slots`, constants `CORE_SLOTS`/`MODULE_SLOTS` | functional slots as string data + Python inheritance | TQ-d + Py | 1-2 | SCHEMA | role specialisation onto an abstract `functional-proposition (slot-key, slot-value)` gives one generic function (E7 Q6); composite and @params slots need per-slot functions (section 6); alternatively keep the data with scoped role labels and one `label()`-driven function (E8) | H (foundational: slots as data, U-5) |
| NI-64 | `model.py:698` `_param_names` (`PARAMS` `model.py:94`) | which parameters a content type owns | Py constant | 0 | NATIVE | `match $t label has-quality; $t owns $a;` (introspection); constant duplicates the schema | L |
| NI-65 | `model.py:517` `event_role_constraints`, `:535` `_event_constraints` | event-role constraints as string data + inheritance | TQ-d (optional fetch field) | 1 (cached) | SCHEMA | profile schema functions per constraint (section 6) | H |
| NI-66 | `model.py:76` `_core_labels` | core labels by regex over schema files | Py (file I/O) | 0 | PY | module bookkeeping (core vs profile is a module notion, not a type notion) | L |
| NI-67 | `model.py:702` `proposition_types`, `:542` `modules`, `:410` `has_proposition_ids`, `:435` `has_instants`, `:896` `world_kind`, `:891` `count`, `:839` `proposition_id`, `:1013` `_attestation`, `:868` `content` | lookups | TQ-s | 1 each (`content`: 2 + params) | NATIVE | `content` could be one `fetch` with nested subqueries (fewer round trips) | L |
| NI-68 | `model.py:289` `operation`, `:338` `_reading`, `:711` `_now`, `:270` `compatibility`, `:276` `_check_compatibility`, `:349` `create`, `:372` `open`, `:381` `install_module`, `:417`/`:442`/`:466`/`:488` `upgrade_to_*` | transactions, recorded time, module gate, schema installation and upgrades | Py + TQ | - | PY | transaction control, clock, file I/O, schema administration | L |
| **Dynamics (`dynamics.py`)** |||||||
| NI-69 | `dynamics.py:188` `_admissible_accounts`, `:180` `interval`, `:199` `temporal_accounts`, `:1180` `_representative`, `:1186` `_account_view`, `:1151` `admissible_starts` | admissible temporal accounts of a description (SD-CAU-10) | Py + L (all events of the world unless memo) | L | XFER | `fun admissible($d: event, $w, $p, $k) -> {attestation}: let $a,$dd,$kl in visible_atts($w,$k); $a links (content:$d); $a has polarity true; let $u=is_usable($a,$p,$kl); $u==true;` | L |
| NI-70 | `dynamics.py:702` `before` | strict precedence across all admissible account pairs | Py + 2 L | 2 L | XFER | NI-9/NI-10 over `admissible` | M |
| NI-71 | `dynamics.py:560` `_links`, `:587` `_established_occurrences`, `:593` `_description_links`, `:607` `_occurrence_entries`, `:642` `_links_considered`, `:63` `link_report`, `:694` `occurrences_of` | describes links judged per DI-28 | Py + `_contents` | as NI-48 per subject | XFER | `judged(describes)` + `same_class`; link_report shaping stays Python | M |
| NI-72 | `dynamics.py:656` `_status_at`, `:663` `_applicability`, `:727` `occurrence_status` | occurrence status from existence only; applies flag | Py + `exists` + `_contents` | several L | XFER | `judged(existence)` of the occurrence; `applies` = three-branch function | L |
| NI-73 | `dynamics.py:222` `effects_of`, `:285` `_outcome_transitions`, `:669` `_events_claiming` | effect claims (timeless), states before/after, transitions in the claimed direction | Py + readers (holds, changes, _contents) | high | PY | the timeless claim judgement and B-time are functions; the transition list comes from `changes` (Primary class; detail: PY (assembly) over XFER parts.) | M |
| NI-74 | `dynamics.py:327` `changes` | timeline: boundaries, judged state per boundary, segment merging (A, UNKNOWN*, B), explanations | Py over 3+ L | high | PY | per-boundary state is `judged`/`slot_values` at each boundary (one query with given rows per boundary); the run-length segmentation with look-ahead over an ordered timeline is a sequence computation with no list/sequence values in TypeQL 3.14 (E7 Q4c) and is report assembly (Primary class; detail: PY (segmentation) over XFER (per-boundary states).) | M |
| NI-75 | `dynamics.py:761` `_event_roles`, `:925` `_resolved_role` | event-role constraints (ER-1..5, MP-2/3): compared accounts, kind-scoped declarations, multiplicity one/set, union | Py + TQ-s per description + `judgement` per kind | many | SCHEMA | constraints as profile functions; set equality across accounts via double negation; MP-3 override as negation of an applicable kind-scoped constraint | H |
| NI-76 | `dynamics.py:971` `causes_of`, `:1055` `explain`, `:1103` `process_steps`, `:1136` `actions_of` | causal claims judged timelessly, lifted through ESTABLISHED describes links; explanations; process steps | Py + many L | high | PY | each judgement (claim, link, occurrence status, B-time) is a function; lifting = join over `judged(describes)=="holds"` (Primary class; detail: PY (assembly) over XFER parts.) | M |
| NI-77 | `dynamics.py:130` `account`, `:148` `describe_occurrence`, `:155` `claim_effect`, `:713` `claim_cause` | writers (effect kind check, self-causation refusal) | Py + writers | as attest | PY | argument checking (SD-CAU-11) | L |
| NI-78 | `dynamics.py:169` `_proposition_by_id`, `:722` `_kind_of_id` | lookups | TQ-s | 1-3 | NATIVE | - | L |
| NI-79 | `dynamics.py:78` `_Memo`, `:1158`-`:1177` `judgement_key`, `judgement_label`, `agreed` | per-question caches; DI-39 agreement across account starts | Py | 0 | PY | caching is accidental (gone with native judgement); `agreed` is presentation of "same at every start" | L |
| **Physical and spatial (`physical.py`, `spatial.py`)** |||||||
| NI-80 | `physical.py:32` `_range`, `:41` `_quaternion`, `:65` `position`, `:75` `relate_frames`, `:87` `anchor_frame` | argument checking (finite, lower <= upper, unit norm) + attest | Py | as attest | PY | cross-attribute constraints (lower <= upper, unit norm) are not schema annotations | L |
| NI-81 | `physical.py:92` `_facts`, `:97` `poses`, `:120` `frame_info` | filters over facts_about | Py + facts_about | as NI-48 | XFER | typed `judged` rows | L |
| NI-82 | `physical.py:150` `composition`, `:163` `contents`, `:175` `materials` | recursive trees, one facts_about per node | Py + N x facts_about | N x NI-48 | XFER | `parts_at` (E3) + one query per tree; `materials` = two `judged(classified-as)` joins | L |
| NI-83 | `physical.py:197` `names` | name of each id, **one query per id** | TQ-s | n | XFER | one query with given rows or a disjunction | L |
| NI-84 | `physical.py:210` `_frame_edges` | frame-transform records judged at t (slot applied) | Py + L | L | XFER | `judged` on frame-transform + @params rivals (NI-37) | M |
| NI-85 | `physical.py:236` `_search`, `:263` `_blocks`, `:303` `_relevant_edges`, `:330` `_describe`, `:341` `_resolve` | BFS shortest chain, composed transforms, biconnected components, all-simple-chain consistency, truncation | Py | 0 | BLOCKED | path-structured graph algorithms (Tarjan, block-cut tree, edge-visit budget) over a small edge set; TypeQL 3.14 has no list/path values (E7 Q4c) and value-carrying recursion over a cycle does not terminate without a hop bound (E7 Q8, TL-4); composition along one acyclic chain is native (E7 Q7) **Blocked (TL-4, TL-5)** for a fully native version; Python is the right home meanwhile. | M |
| NI-86 | `physical.py:414` `_with_visible_records` | ids with any visible record | Py + L | L | XFER | `visible_atts` join | L |
| NI-87 | `physical.py:427` `transform_between`, `:475` `where` | chain resolution, identity convention, candidate comparison (map_box, overlap, angular separation), status | Py | as NI-84/85 + facts_about | PY | reported `separation_rad` needs atan2/sqrt (absent: E7 Q4, TL-3); comparison itself is arithmetic (Primary class; detail: PY (geometry + assembly).) | M |
| NI-88 | `spatial.py:30`-`:120` `qmul`, `qconj`, `rotate`, `angular_separation`, `same_rotation`, `Transform`, `map_box`, `boxes_overlap`, `params_compatible` | quaternion and box math | Py | 0 | PY | numeric presentation (angles) needs atan2/sqrt (TL-3); products/overlaps are expressible (E7 Q7) and would be ported only with NI-37 | L |
| NI-89 | `physical.py:572` `frames_linked_in_database` | inspection through `frames_linked` | Fn | 1 | NATIVE | non-epistemic (section 4) | - |
| **Qualities (`qualities.py`)** |||||||
| NI-90 | `qualities.py:31` `coverage_level` | erf(k/sqrt 2) | Py | 0 | BLOCKED | no `erf`/`sqrt` in TypeQL 3.14 (E7 Q4/Q4d, TL-3); computed at write **Blocked (TL-3)**; keep computing at write time. | L |
| NI-91 | `qualities.py:50` `define_unit`, `:60` `define_quality_kind`, `:38` `_set_attributes` | reference data writers; si_factor > 0 and finite | Py + TQ-d | 2-3 | NATIVE | `owns si-factor @card(1..1)`, `@range` cannot express "> 0" exclusively (inclusive bounds) (Primary class; detail: NATIVE (insert) / SCHEMA (partial).) | L |
| NI-92 | `qualities.py:67` `_unit`, `:77` `_dimension_of`, `:84` `si_unit`, `:96` `convert`, `:256` `_in_si` | unit lookup, SI unit (filtered in Python), conversion | TQ-s + Py | 2-4 | XFER | `fun convert($v: double, $u: unit, $to: unit) -> double: match $u has dimension $d, has si-factor $f, has si-offset $o; $to has dimension $d, has si-factor $f2, has si-offset $o2; let $r = ($v * $f + $o - $o2) / $f2; return first $r;` and `si_unit` = `has si-factor 1.0, has si-offset 0.0` in the match | L |
| NI-93 | `qualities.py:109` `measure` | composite measurement writer (dimension check, SI range, coverage level) | Py + writers | ~10 | PY | transaction control and arithmetic at write (erf) | L |
| NI-94 | `qualities.py:169` `evidence_of`, `:180` `_record` | rests-on links; result record (2 queries) | TQ-s | 1, 2 | NATIVE | `_record` as one `fetch` | L |
| NI-95 | `qualities.py:197` `measurements`, `:209` `_measurement_entries` | stated values with provenance, acceptance, SI | Py + per attestation (evidence_of, _record, 2 x _contents, interval, content, occurrences_of, description links) | N+1 (high) | XFER | one fetch per bearer: attestations of has-quality judged + nested rests-on/produced/reports subqueries | M |
| NI-96 | `qualities.py:273` `compare_measurements`, `:326` `_incomparable`, `:341` `_valid_overlap` | pairwise relation (compatible / incompatible / incomparable + reason), denials disputing measurements | Py | 0 | XFER | pairs by a self-join with `not { $a is $b; }`; condition-set equality by double negation over `has condition`; coverage tolerance and overlap are arithmetic | M |
| **Agency (`agency.py`)** |||||||
| NI-97 | `agency.py:45` `_holdings`, `:57` `capable`, `:37` `_judgement` | applicable holdings (general or in context) combined by rule Q | Py + `_contents` | as NI-48 | XFER | `judged(classified-as)` filtered by context (absent or equal) + rule Q function (NI-20) | L |
| NI-98 | `agency.py:86` `roles_of` | social roles held: **one query per class** inside the loop | TQ-s in loop + facts_about | 1 + facts_about + n | XFER | `$k isa social-role` in the same query | L |
| NI-99 | `agency.py:101` `check_action`, `:140` `agency_report` | composite reports; agency_report loads the whole world | Py + readers | high | PY | - (Primary class; detail: PY (assembly) over XFER.) | L |
| NI-100 | `agency.py:27` `grant` | writer | Py | as attest | PY | defaults | L |
| **Profiles: mechanical, organisation, laboratory** |||||||
| NI-101 | `mechanical.py:61` `connections` | established/disputed connections of a part | Py + `_contents` | as NI-48 | XFER | `judged(connected-to)` with `same_class` | L |
| NI-102 | `mechanical.py:100` `replacement`, `:74` `replace_part`, `:50` `connect` | account report; writers | Py + readers | high / writers | PY | report assembly; writers | L |
| NI-103 | `organisation.py:127` `_appointments`, `:139` `office_holders`, `:167` `offices_of`, `:122` `_constraint` | appointments with the exclusive-office conflict; offices_of calls office_holders per appointment (N+1) | Py + readers | high | XFER | NI-22 function; rule C (NI-20) | M |
| NI-104 | `organisation.py:195` `authorised`, `:96` `employment` | grants for exactly one scope; employment listing | Py + `_contents` | as NI-48 | XFER | `judged(authorisation)` with equality on scope | L |
| NI-105 | `organisation.py:224` `official_act`, `:275` `_official_at` | act report judged at every admissible start | Py + readers | high | PY | - (Primary class; detail: PY (assembly).) | L |
| NI-106 | `organisation.py:89`/`:108`/`:116`/`:187`/`:216` writers | attest wrappers | Py | as attest | PY | - | L |
| NI-107 | `laboratory.py:86` `_sampling_accounts`, `:112` `provenance` | sampling accounts; constitution chain with every simple route, established routes, cycles | Py + TQ-s + readers | high | BLOCKED | routes are reported as lists of steps; TypeQL 3.14 has no list values (E7 Q4c) to return a route; per-link judgement is `judged(constitution)` **Blocked (TL-5)** for returning routes; per-link judgement is transferable. | M |
| NI-108 | `laboratory.py:209` `_references` | reference text per certificate, **one query per certificate** | TQ-s | n | XFER | one query | L |
| NI-109 | `laboratory.py:220` `calibration_status`, `:242` `_calibration_over`, `:286` `_recorded_certificates` | calibration at t; throughout an uncertain window (boundary sampling) | Py + readers | k x calibration_status | XFER | `judged(calibration-of)` + rule Q; boundaries inside the window as a query, judged with given rows | M |
| NI-110 | `laboratory.py:299` `_reference_check`, `:310` `_reference_result`, `:324` `measurement_calibration` | exact-text reference check; per measurement/record/activity/instrument rows | Py | 0 + readers | PY | exact text equality is trivially TypeQL; the report is assembly (Primary class; detail: PY (assembly).) | L |
| NI-111 | `laboratory.py:378` `interpretations`, `:362` `interpret` | everything resting on a record, each content judged | TQ-s + per attestation (_attestation, content, _contents) | N+1 | XFER | one query: `rests-on (attestation: $a, record: $r); $a links (content: $c); let $j in judged($c...)` | L |
| NI-112 | `laboratory.py:68` `take_sample`, `:184` `register_certificate`, `:198` `calibrate` | writers | Py + writers | as attest | PY | - | L |
| **Keys, driver helpers, operations** |||||||
| NI-113 | `keys.py:41` `proposition_key`, `:36` `number`, `:53` `proposition_id` | canonical content key (sorted roles, 12-significant-digit numbers) and its SHA-256 id | Py | 0 | BLOCKED | no hash and no number formatting in TypeQL 3.14 (E7 Q3; TL-5); section 7 **Blocked (TL-3 no hash/concat, TL-6 no composite key)** for native identity; the Python key is the right design. | L |
| NI-114 | `keys.py:14` `check_id`, `:23` `check_new_id` | id syntax; reserved `p:` form | Py | 0 | SCHEMA | `owns wm-id @regex(...)` per owner (E0 P9b shows @regex) (Primary class; detail: SCHEMA (charset) / PY (reserved form).) | L |
| NI-115 | `typeql.py:53` `run` (+ `_value_type`, `to_driver`, `from_driver`, `parse_datetime`) | parameter binding with `given`, datetime conversion | Py | 1 | PY | driver adaptation | L |
| NI-116 | `operations.py:33` `cardinality_error`, `:57` `atomic`, `:67` `atomic_schema` | operation nesting; CNT5 errors as domain errors | Py | 0 | PY | transaction control; presentation of a native constraint error | L |
| **Administration (`profiles.py`, `compatibility.py`, `migration.py`)** |||||||
| NI-117 | `profiles.py:297` `install_profile`, `:396` `upgrade_profile`, `:117` `schema_snapshot`, `:131` `_violations`, `:171` `_slot_problems`, `:195` `_event_role_problems`, `:240` `_opens_problems` | additive-only profile check by schema diff; vocabulary, slots, event roles inserted | Py + TQ (5 introspection queries) | ~10 | PY | schema administration: TypeDB has no "additive-only" policy; diffing introspected schema is the right tool | L |
| NI-118 | `compatibility.py:325` `assess` (+ `library_schema_differences`, `check_installable`) | refuse unreadable databases | Py + TQ + schema text | 4 + schema() | PY | module gate; note it would need to accept profile-defined functions in a native design | L |
| NI-119 | `migration.py:195` `migrate`, `:308` `verify`, `:95` `plan`, `:284` `_correct` | DI-33 representation migration with digests | Py + TQ | many | PY | one-off data migration with audit records | L |


### 2.1 Classification counts

| Class | Count |
|---|---|
| native now (`NATIVE`) | 11 |
| directly transferable to TypeQL (`XFER`) | 64 |
| eliminable by schema design (`SCHEMA`) | 6 |
| appropriately Python (`PY`) | 34 |
| blocked by a demonstrated TypeDB limitation (`BLOCKED`) | 4 |
| **total** | **119** |

Rows that mix concerns carry their primary class; the secondary concern is noted in the justification. Most `PY` rows are report assembly, argument checking, transaction control, schema administration or geometry; their *judgement* inputs are the `XFER` rows. `NATIVE` includes four rows where TypeDB already does the work and the Python duplicates it (NI-33, NI-61, NI-64, role/parameter checks).

### 2.2 Dead or duplicated code found while inventorying (simplification list)

- `model.py:1358-1365`: unreachable tail of `_selective_identity` after `return` (an older closure loop).
- `organisation.py:292-305`: unreachable tail of `_official_at` after `return` (the pre-DI-39 body, referring to an
  undefined `report`).
- `model.py:773` `find(name)` is shadowed by `model.py:1988` `find(name, world=None, ...)` (same class; the first is dead).
- Unused in production and tests: `dynamics.py:555` `_key_of`, `semantics.py:148` `occupied_end`, `spatial.py:102`
  `boxes_equal`, `spatial.py:123` `angle_about_z`; used only by tests: `qualities.py:177` `_content_key`,
  `semantics.py:175` `applicability`, `semantics.py:161` `temporal_kind` (also used by `occurrence_precedes`),
  `dynamics.py:574` `describes_link`. `semantics.py:310` `certainly_before` is a retired function kept only to raise.
- Compatibility switches kept as reference paths for tests: `SUPERSESSION_TWO_STEP` (`model.py:1191`), `SKIP_ABSENT`
  (`:1293`), `SCOPE_OCCURRENCE` (`:1787`), `selective` (`:242`, the full-load path through every reader). Each doubles a
  code path; a native judgement layer would retire all four.

---

## 3. Candidate areas: current implementation, native design, feasibility evidence

Each area: **Now** (current implementation), **Native** (design), **Evidence** (experiment and result), **Verdict**.

### 3.1 Attestation acceptance and polarity
**Now.** `semantics.py:86` `acceptance_state` and `:115` `usable` run in Python over `AttestationRecord`s assembled by
`_level` (`model.py:1111`) from 5-9 queries per level (head, parameters, roles, the perspective's acceptances,
supersession pairs and replacements). Polarity is an attribute read into the record; `verdict` (`semantics.py:216`)
combines it with time.
**Native.** Three boolean functions `is_accepted($a,$p,$k)`, `is_superseded`, `is_usable` (`return check`, E0 P1),
written in `nat-experiments/exp1_holds.py` (`FUNCTIONS`). Ties (rejected/retracted win at equal recorded-at) are a
negation over an equal-time decision with a different verdict; "latest decision wins" is a negation over a later one.
**Evidence.** E1 compares the native `judged` with `semantics.decide` over random data: 0 mismatching cases of 108 (2 perspectives x 3 knowledge times x 6 valid times x 3 seeds; 3240 content judgements, every end basis, uncertain windows, denials, supersessions, ties); one query judges all 30 contents of a world, median 262 ms.
**Verdict.** Directly transferable. Strongest single candidate: it removes the acceptance and supersession follow-up
queries (`model.py:1150-1230`) and the F6 two-step.

### 3.2 Epistemic judgements (holds / does-not-hold / disputed; ESTABLISHED / DISPUTED / NOT_HOLDING / UNDECIDED / EXCLUDED / OVERRIDDEN)
**Now.** `semantics.decide` (`semantics.py:328`) gives the polarity layer; `judgement.py:355` `_records` adds slot and
attested-constraint conflicts, exclusion, override and the DI-5 undecided reason; `model.py:1608` `_question` assembles
support and conflicts.
**Native.** `deciding`/`judged` (E1), with world depth `deciding_l`/`judged_l` (E1b); slot rivals and exclusion
`slot_conflicts`/`excluded_by` (E3, `exp3_production.py`). The full judgement is a function returning
`(status, reason)`; the undecided reasons are an ordered disjunction (each branch negates the earlier reasons).
**Evidence.** E1 0 mismatching cases of 108 (2 perspectives x 3 knowledge times x 6 valid times x 3 seeds; 3240 content judgements, every end basis, uncertain windows, denials, supersessions, ties); one query judges all 30 contents of a world, median 262 ms; E1b 0 mismatches in 1088 content judgements (3 seeds, 4 worlds each incl. variants of variants, 2 perspectives, 2 knowledge times, 4 valid times) against the production `judgement()`; the first run without the restart rule in the lineage version gave 17 mismatches (holds vs disputed), fixed by applying the restart filter before depth precedence as `decide` does; E3 against the production readers `holds`/`value_at`: against the production readers on data written by the production writers: `parts` 240/240 identical, `value_at` 160/160 (values and DISPUTED), `holds` 640/640 classes (holds / does-not-hold / disputed / excluded), support sets 640/640, conflict sets 640/640 (first run: 15 EXCLUDED mismatches because the native `excluded_by` took a stored content as input, so it could not answer for content never stated; fixed by taking the players, as the reader does); time per question context: native 6 queries median 2137 ms vs Python median 605 ms.
**Verdict.** Directly transferable; the risk is in the long tail of contract cases (DI-5 reasons, OVERRIDDEN, choice A
for office holders), so the E2 gold and the reader-contract tests are the regression oracle for any port.

### 3.3 Temporal validity and uncertainty
**Now.** `semantics.py:121` `in_interval` (half-open `[start, end)`, uncertain windows `earliest/latest`, end bases
stated/unknown/until-superseded/instant, existence false before creation), `occurrence_precedes`/`b_time`
(`:241`, `:270`) for ordering; `dynamics.py:327` `changes` samples boundaries.
**Native.** `inside($a,$t) -> {boolean}` (E1): every branch is a datetime comparison; the "unknown inside the window"
case returns no row (three-valued by absence). Ordering is datetime `<`/`<=`; instants need `PT0.000001S`
arithmetic in one place (E0 P5 works). `min`/`max` of two datetimes needs a disjunction (TL-1); `reduce max(...)`
over a stream of datetimes works (E0 P3).
**Evidence.** E1 covers every end basis and uncertain windows: 0 mismatching cases of 108 (2 perspectives x 3 knowledge times x 6 valid times x 3 seeds; 3240 content judgements, every end basis, uncertain windows, denials, supersessions, ties); one query judges all 30 contents of a world, median 262 ms.
**Verdict.** Directly transferable for point questions. `changes` (timeline segmentation) stays Python (NI-74).

### 3.4 Supersession
**Now.** Stored as `supersession (old, new)`; applied in Python per perspective (`semantics.py:106`) after a two-step
fetch (`model.py:1193`, F6), with the replacement's own world level limits (`model.py:1246`).
**Native.** `is_superseded` (E1) calls `is_accepted` on the replacement; across levels the knowledge limit of the
level that holds the replacement is carried as the third column of `visible_atts` (E1b).
**Evidence.** E1 0 mismatching cases of 108 (2 perspectives x 3 knowledge times x 6 valid times x 3 seeds; 3240 content judgements, every end basis, uncertain windows, denials, supersessions, ties); one query judges all 30 contents of a world, median 262 ms; E1b 0 mismatches in 1088 content judgements (3 seeds, 4 worlds each incl. variants of variants, 2 perspectives, 2 knowledge times, 4 valid times) against the production `judgement()`; the first run without the restart rule in the lineage version gave 17 mismatches (holds vs disputed), fixed by applying the restart filter before depth precedence as `decide` does.
**Verdict.** Directly transferable. The F6 planner workaround and the replacement's separate acceptance load disappear;
whether the native plan is fast enough is open (performance risk; the E3 baseline measured the client-side shape only).

### 3.5 World and perspective visibility
**Now.** `_world_chain` (`model.py:1067`) one query per lineage level; `_filters` builds a head query per level with
the tightest valid-time (`branch-at`) and knowledge (`knowledge-at`) limits; nearest-level precedence in `decide`.
**Native.** Recursive `visible_atts($w,$k) -> {attestation, integer depth, datetime-tz level-limit}` (E1b): base
attestations are visible below the branch point, the knowledge limit tightens per level (two-branch disjunction for
min, TL-1), depth gives precedence. Perspective = the `$p` argument of `is_accepted`.
**Evidence.** 0 mismatches in 1088 content judgements (3 seeds, 4 worlds each incl. variants of variants, 2 perspectives, 2 knowledge times, 4 valid times) against the production `judgement()`; the first run without the restart rule in the lineage version gave 17 mismatches (holds vs disputed), fixed by applying the restart filter before depth precedence as `decide` does.
**Verdict.** Directly transferable. The precise branch-at semantics (attestations with no start, or a start before the
branch point, are inherited) is encoded in one place instead of `_filters` + `_load`.

### 3.6 Identity equivalence (same-as classes)
**Now.** `semantics.py:349` `Identity` (union-find over same-as links judged ESTABLISHED per pair; ID-5: a component
containing a denied or disputed pair is not merged), loaded by iterative frontier queries (`model.py:1320-1350`) with
dynamic id disjunctions in chunks of 50 (`:1337`).
**Native.** `link_state` (per pair, via `judged`), `linked` (established, both directions), recursive `reach`,
`component`, `in_conflict` (any member pair denied/disputed), `same_class($x) -> {particular}` (itself when in
conflict) in `exp2_identity.py`.
**Evidence.** E2: 0 mismatching cases of 24 (6 seeds x 2 perspectives x 2 knowledge times, 12-14 links incl. denied and disputed links, ID-5 conflicts); **but slow**: `same_class` for 10 names in one query median 7.7 s, max 31.9 s (recursion re-judges every link at every step).
**Verdict.** Directly transferable; one query replaces the frontier loop. Recursion over a cyclic `same-as` graph
terminates because the function returns entities only (set semantics, no value accumulation; contrast TL-4).

### 3.7 Functional-slot constraints
**Now.** Declared as data: `functional-slot` entities with string `slot-predicate`, `slot-role`, `value-role`
(`model.py:643` `declare_slot`; schema `core-0.4-a0-slots.tql`); inherited by subtypes through the Python lattice
(`model.py:692`); conflicts detected in Python (`model.py:1435`), including `@params` slots compared by range
overlap and rotation equality.
**Native.** Two options. (a) Per-slot generated function at `declare_slot`/profile install time:
`fun located_at_rivals($c: located-at, ...) -> {located-at}` (`slot_conflicts` in E3) — the database then holds the
slot as code, and the string entity becomes redundant. (b) Schema design: an abstract
`functional-proposition (slot-key, slot-value)` with each functional content type specialising its roles
(`relates located as slot-key`), and one generic `slot_rivals` (E7 Q6). (c) Keep the data but store scoped role labels; one
generic function interprets it through `label()` (E8). A string cannot be turned into a type (TL-2), but a type
can be turned into a string.
**Evidence.** E3 against the production readers on data written by the production writers: `parts` 240/240 identical, `value_at` 160/160 (values and DISPUTED), `holds` 640/640 classes (holds / does-not-hold / disputed / excluded), support sets 640/640, conflict sets 640/640 (first run: 15 EXCLUDED mismatches because the native `excluded_by` took a stored content as input, so it could not answer for content never stated; fixed by taking the players, as the reader does); time per question context: native 6 queries median 2137 ms vs Python median 605 ms; E7 Q6 one generic `slot_rivals` over `functional-proposition` found exactly the rival pairs of two different slot types (located-at by `located`, anchored-to by `frame`): `[(f1,f2),(f2,f1),(f3,f4),(f4,f3)]`; E8 label() of a role is scoped (located-at:located); with the stored unscoped role names the generic function finds nothing; with scoped labels it finds exactly the rival pairs [(p:1,p:2),(p:2,p:1)]; P8: `@card` on `plays` counts every stored relation regardless of time,
world and acceptance, so the slot cannot be a storage constraint (`[CNT5] Constraint '@card(0..1)' has been violated: found 2 instances` (TL-7)).
**Verdict.** Directly transferable with a data change (option c, E8) or per-slot functions (a); eliminable by schema design (option b) for single-key role-valued slots; composite keys need one
`slot-key` role played twice (`@card(1..)`) and a set-equality negation; `@params` slots (positions, transforms) need
per-slot functions with arithmetic. **Flag:** option (b) changes how profiles declare slots (U-5): needs owner
decision (section 11).

### 3.8 Event-role constraints
**Now.** `event-role-constraint` entities with string `constrained-event-type`, `constrained-role`, optional
`constraint-kind`, `role-multiplicity` (`core-0.4-event-roles.tql`; `model.py:517`); evaluated in
`dynamics.py:761-970` across admissible accounts with kind-scoped override (MP-3), one roles query per description.
**Native.** A function per declared constraint, installed by the profile's schema (`fun official_act_actor($e:
official-act, ...) -> {particular, string}`) returning the resolved player(s) and the status (agreed / disputed /
missing); multiplicity "one" = disputed if two different players across usable accounts; "set" = union.
**Evidence.** Not run (no uncertainty beyond E3 patterns: double negation and per-type functions already shown).
**Verdict.** Eliminable by schema design (constraint as profile code, not string data); medium effort, high contract
surface (ER-1..5, MP-2/3). Same flag as 3.7.

### 3.9 Structural and causal traversal
**Now.** `parts`/`dependencies` (`model.py:1999-2080`) load every part-of / depends-on attestation of the world plus
full identity, then BFS in Python. Causal readers (`dynamics.py:971-1150`) judge claims timelessly and lift them
through ESTABLISHED describes links, in Python over many loads.
**Native.** `parts_at($x,$w,$p,$k,$t)` recursive over `judged(part-of) == "holds"` with identity (E3); causal lifting is a
join over `judged(describes)`.
**Evidence.** 240/240 identical to `parts`; the record-level `parts_in` differed from `parts` in 220 of the same 240 questions.
**Verdict.** Directly transferable (traversal); report assembly stays Python.

### 3.10 Evidence classification (supporting / conflicting / alternative)
**Now.** `model.py:1589` `_answer`, `:1608` `_question`, `:1574` `_constraint_support`: support = deciding attestations
of the answer's polarity; conflicts = the other side, slot rivals, attested-constraint rivals; alternatives =
unreviewed deciding attestations (`:1459`).
**Native.** `deciding` rows split by `$v` (support/conflict), plus rival functions (`slot_conflicts`, `excluded_by`)
and `is_unreviewed` for alternatives.
**Evidence.** E3 compares support and conflict sets with the production reader: against the production readers on data written by the production writers: `parts` 240/240 identical, `value_at` 160/160 (values and DISPUTED), `holds` 640/640 classes (holds / does-not-hold / disputed / excluded), support sets 640/640, conflict sets 640/640 (first run: 15 EXCLUDED mismatches because the native `excluded_by` took a stored content as input, so it could not answer for content never stated; fixed by taking the players, as the reader does); time per question context: native 6 queries median 2137 ms vs Python median 605 ms.
**Verdict.** Directly transferable.

### 3.11 Measurement compatibility and unit conversion
**Now.** `qualities.py:96` `convert`, `:84` `si_unit` (filters factor 1/offset 0 in Python), `:273`
`compare_measurements` (pairs, condition sets, coverage-interval overlap, denials), `:31` `coverage_level` (erf).
**Native.** `convert` is one arithmetic `let` in a function (shown in NI-92); compatibility is a self-join of judged
has-quality attestations with arithmetic overlap and double-negation condition-set equality.
**Evidence.** E0 P5c and E7 Q4 (arithmetic built-ins): arithmetic, `abs`, `round`, `floor` work; `sqrt`, `erf`, `atan2` do not exist (TL-3).
**Verdict.** Conversion and comparison directly transferable; `coverage_level` needs `erf` (absent, TL-3): keep it
computed at write time (it is stored with the measurement).

### 3.12 Calibration validity
**Now.** `laboratory.py:220-360`: calibration-of judged at t, over an uncertain window by sampling boundaries,
references checked by exact text, one query per certificate (`:209`).
**Native.** `judged(calibration-of)` at each boundary, boundaries from one query; reference check is an equality in
the same query.
**Evidence.** Pattern covered by E1/E3.
**Verdict.** Directly transferable (the window sampling loop can stay a Python loop over native calls, or a function
taking the boundary stream).

### 3.13 Spatial connectivity and transformations
**Now.** `physical.py:210` loads every frame-transform of the world, judges them, then `_search` (BFS), `_blocks`
(Tarjan biconnected components), `_resolve` (agreement of all simple chains in the relevant blocks, with an
edge-visit budget), quaternion math in `spatial.py`.
**Native.** Connectivity: an epistemic `frames_linked_at` (as `parts_at`). Composition along one acyclic chain: a
recursive function that carries seven doubles per hop (E7 Q7). Agreement of all simple chains and shortest-chain
selection need paths as values and termination on cycles: absent (no list values, E7 Q4c; value-carrying recursion
on a cycle does not terminate without a bound, E7 Q8, TL-4). Angular separation needs atan2/sqrt (TL-3).
**Evidence.** E7 Q7: a recursive `pose_in` composing translation + quaternion along a 3-hop chain matched `spatial.Transform` exactly (max abs difference 0.0, 46.7 ms). E7 Q8: after closing a cycle the same function produced 50 distinct poses under `limit 50` (unbounded; TL-4).
**Verdict.** Connectivity transferable; chain resolution appropriately Python (graph algorithms over a small judged
edge set) or blocked by TL-3/TL-4 for a fully native version.


---

## 4. `parts_in` and `frames_linked`

**Definitions.** `parts_in` (`<repo>/schema/core/core-0.3.tql:134`) and `frames_linked`
(`<repo>/schema/core/core-0.4-a2.tql:12`; both in the export, `uswm-schema-functions.md`): transitive closure over
`part-of` / `frame-transform` relations that have *any* attestation in world `$w`.

**What they ignore** (by their own header comments, and confirmed by reading): valid time, knowledge time
(`recorded-at`), acceptance and perspective, polarity (a *denial* `polarity false` of a part-of still makes the part
"in" the whole), supersession, world lineage (a variant world sees nothing of its base: only `context: $w`), and
identity (same-as classes). `frames_linked` also ignores which records a functional slot would reject. So they answer
"which records mention a path", not any contract question; no reader calls them (only `parts_in_database`,
`model.py:2082`, and `frames_linked_in_database`, `physical.py:572`, used by tests and the E2S author pack). Keeping them
as *named schema functions* invites misuse: a client calling `parts_in` gets answers that contradict `parts`.

**Correct epistemic versions** (E3, `exp3_production.py` `NATIVE`, tested in one world without identity links):
```
fun parts_at($whole: particular, $w: world, $p: particular, $k: datetime-tz, $t: datetime-tz) -> { particular }:
  match
    { $c isa part-of (whole: $whole, part: $x); let $j in judged($c, $w, $p, $k, $t); $j == "holds"; } or
    { $c2 isa part-of (whole: $whole, part: $m); let $j2 in judged($c2, $w, $p, $k, $t); $j2 == "holds";
      let $x in parts_at($m, $w, $p, $k, $t); };
  return { $x };
```
Result against the production reader `parts`: 240/240 identical to `parts`; the record-level `parts_in` differed from `parts` in 220 of the same 240 questions. The full version swaps `judged` for the lineage-aware
`judged_l` (E1b) and wraps whole and part in `same_class` (E2): `let $m in same_class($whole, ...); $c isa part-of
(whole: $m, part: $y); ...; let $x in same_class($y, ...);` (composition of verified pieces, not run as one function).
`frames_linked_at` is the same shape over `frame-transform` in both directions with the slot rivals of NI-37 removed.
Recommendation: replace both functions with the epistemic versions (or rename the record-level ones
`parts_recorded_in`/`frames_recorded_in` if an inspection view is wanted); do not keep both under similar names.


---

## 5. Reusable schema functions to replace repeated application-side operations

Repeated application-side operations and the single function that would replace each (one definition, many callers):

| Repeated operation | Call sites (examples) | Replacement function |
|---|---|---|
| "is this attestation usable for p at k" | `semantics.usable` via `decide`, `_alternatives` `model.py:1459`, `pending_of` `judgement.py:159`, `_admissible_accounts` `dynamics.py:188`, `account_attestations` `:211` | `is_usable` (E1) |
| "judged content at t" (holds / not / disputed) | `_judge` `model.py:1401`, `holds`, `judgement`, `exists`, `_contents` `:1940`, `capable` `agency.py:57`, `connections`, `authorised`, `calibration_status`, `_status_at` | `judged_l` (E1b) |
| "everything said about a subject, judged" | `facts_about` `model.py:1909` (called by `poses`, `frame_info`, `composition` per node, `contents`, `materials`, `roles_of`, `occurrence`) and `_contents` (called by `capable`, `connections`, `employment`, `authorised`, `direct_dependencies`, `_links`, `_measurement_entries`, `interpretations`) | `facts($x,...)` -> `{proposition, string}` |
| identity class of an id | `identity`, `_selective_identity`, `_view`, `_class`, `_closure`, every reader through `_view` | `same_class` (E2) |
| transitive closure over a judged relation | `_closure` (`parts`, `dependencies`), `composition`, `contents`, `_search` (frames), `provenance` routes | one recursive function per relation type, same body (`parts_at`) |
| slot rivals of a content | `_conflicts`, `_slot_rivals` `model.py:1965`, `_frame_edges` | generic `slot_rivals` (E7 Q6) or per-slot functions |
| name/kind of each id, one query per id | `names` `physical.py:197`, `_kinds_of` `model.py:781`, `roles_of` `agency.py:86`, `_references` `laboratory.py:209`, `_event_roles` `dynamics.py:792` | not functions: batch with one query each (N+1 removal) |
| world lineage with limits | `_world_chain`, every `_load` | `visible_atts` (E1b) |
| rule Q / rule C | `combine`, `collection_status` used by `_question`, `capable`, `office_holders`, `calibration_status` | `combined_status` over `judged` rows |


---

## 6. String-encoded predicate and role references

**Where.** `functional-slot` (`slot-predicate`, `slot-role`, `value-role`: type and role labels as strings,
`core-0.4-a0-slots.tql`), `event-role-constraint` (`constrained-event-type`, `constrained-role`, `constraint-kind`),
`module` records, the `@params` marker inside slot ids, Python `AttestedConstraint` and `EventRole` objects in
`profiles.py:51-104`, `PARAMS`/`OPTIONAL_ROLES`/`CORE_SLOTS` constants in `model.py:38-114`.

**Duplication.** Every string label names a type or role that already exists in the schema; the Python lattice
(`model.py:548-600`) re-implements `sub`, `relates ... as` and inheritance so that these strings can be interpreted.
Nothing in TypeDB checks that a `slot-predicate` names a real type (a typo is accepted by the database; only
`install_profile` checks it in Python, `profiles.py:171`).

**Can they be used natively as they are?** Only one way round. TypeQL 3.14 cannot turn a string into a type
(`$t label $n` with a variable is a parse error, TL-2), but `label($t)` turns a type or role into a string (E7 Q3c,
E8). E8 defines ONE function that interprets the slot entities: `$c isa! $t; let $tn = label($t); $s isa
functional-slot, has slot-predicate == $tn, has slot-role $kr, has value-role $vr; $c links ($rk: $key); let $rkn =
label($rk); $rkn == $kr; ...`. With the data as stored today (unscoped role names `located`, `place`) it finds nothing,
because `label()` of a role is scoped (`located-at:located`) and there is no `concat` to build that string (TL-3);
with scoped role labels in the data it finds exactly the rival pairs. Untested: inheritance of a slot to subtypes
(would match `$c isa $st` over supertypes instead of `isa!`) and specialised roles (`relates x as y` has its own
scoped label), composite keys (several `slot-role` values) and `@params` slots.

**Native alternatives.**
1. *Role specialisation* (E7 Q6): an abstract `functional-proposition` with abstract roles `slot-key`/`slot-value`;
   each functional type specialises them (`relates located as slot-key`). The slot declaration *is* the schema; one
   generic `slot_rivals` serves every single-key role-valued slot; subtype inheritance is native. Trade-offs: a content
   type can belong to one such family only per role pair (multiple functional slots on one type, e.g. frame-transform's
   (parent, child) key, need a composite key role played twice); `@params` slots still need arithmetic functions;
   changes the core relation hierarchy (flag, section 11).
2. *Generated functions*: `declare_slot`/`install_profile` emit `define fun <slot>_rivals(...)`. Keeps the hierarchy;
   the database holds executable slot semantics; the string entity can stay as documentation or be dropped. Trade-off:
   schema writes at declaration time (already the case for profiles), generated code to review.
3. *Keep strings, evaluate in Python* (today). Simple, but it is the main reason judgement cannot be native.
4. *Keep strings, evaluate in TypeQL* (E8): store scoped role labels and interpret the data with `label()`. Smallest
   change (a data migration of slot and event-role records), keeps U-5; cost: string matching inside every judgement,
   inheritance and specialised roles to be designed and tested.
Recommendation: option 4 or 2 for the migration (no ontology change); option 1 as the target only if the owner
accepts the hierarchy change.


---

## 7. Proposition identity and `proposition-key`

**Construction.** `keys.py:41` `proposition_key(type, roles, params)` = `type|role=id,id|param=value` with roles and
ids sorted and numbers normalised to 12 significant digits (`keys.py:36`); `keys.py:53` `proposition_id` =
`"p:" + sha256(key)[:24]`. Stored as `proposition-key @key` and `wm-id @key` on `proposition`. Callers:
`_ensure_proposition` (`model.py:809`, the only writer), lookups by key (`model.py:842`, `:868`, `:968`, `:1055`),
`dynamics.py:174`, `:556` (dead), `:1075`, `qualities.py:155`, and the id upgrade `model.py:417-435`.

**What the key is for.** Store each content once (U3 in v0.2) and give it a stable id; explicitly *not* semantic
equivalence (identity is judged separately, `keys.py:3-5`). Readers mostly match content structurally (players and
parameters) and use the key only for exact lookups.

**Could identity be native?**
- Composite keys over role players do not exist (E0 P7: `@key(l, r)` parse error; P7b: `@unique` not supported on
  `relates`; TL-6). TypeDB stores two relations with identical players without complaint (E7 Q2), so "stored once" is
  not native.
- `put` (insert-if-absent) is the closest native idiom, but it matches a *pattern*, not exact content: E7 Q1 a `put` of `has-quality (bearer, quality, unit)` without the optional `value` role matched the stored content that has a `value` (count stayed 1).
  For a relation with optional roles or parameters, `put` would reuse a content that has *more* players/parameters than
  asked for, which changes identity (SD-CORE-1 exact content). Not safe as the identity mechanism.
- There is no hash function and no number formatting in TypeQL 3.14 (E7 Q3/Q4: `concat`, `sqrt` do not exist (TL-3); `label($t)` gives a type's label as a string), so the key/id cannot be
  computed in the database.
- A function `same_content($c1,$c2) -> boolean` (same exact type, same role players both ways, equal parameters) is
  expressible (double negation) and could *check* uniqueness after writes, but not enforce it at commit.
**Verdict.** Appropriately Python (canonicalisation + hash in the thin SDK, enforced by `@key` on the string), i.e. the
current design is the right one for 3.14. Simplification available: the key and the id are redundant with each other
(both `@key`); if ids are wanted short, keep only `wm-id` and store the key for diagnostics without `@key`, or vice
versa (an owner decision on the identifier contract, not a semantic one).


---

## 8. Native constraints that could replace application validation

Python validations and their native replacement (or why not). "Card" = `@card`; defaults in TypeDB 3: `owns` and
`relates` are `@card(0..1)` unless annotated.

| Validation (path:line) | Native replacement | Status |
|---|---|---|
| stance/basis/end-basis/verdict/world-kind vocabularies (`attest`, `accept`, `create_world`) | `@values` | **native now** (schema lines 34-48) |
| credence in [0,1] | `@range(0.0..1.0)` | **native now** |
| attestation has exactly one attester/content/context; acceptance one holder/accepted; supersession one old/new | role `@card(1..1)` | **native now** |
| every attestation has stance, polarity, end-basis, recorded-at (`attest` always writes them) | `owns stance @card(1..1)`, etc. | **eliminable by schema design**; today a bare attestation is accepted by TypeDB: E7 Q10 a bare attestation with no stance, polarity, basis, end-basis or recorded-at was committed; Q10c adding `@card(1..1)` afterwards is refused at commit with `[CNT5] ... found 0 instances` for the bare record, so the constraint is enforceable once data is clean |
| mandatory roles of content (`check_complete` `model.py:629`, `OPTIONAL_ROLES` `:101`) | `relates whole @card(1..1)` etc. on each content type; only roles listed in OPTIONAL_ROLES stay `@card(0..1)` | **eliminable by schema design** (refusal message stays Python); E7 Q10b default `relates` cardinality is already `@card(0..1)`: a located-at with two places was refused (`[CNT5]`) |
| unknown role names (`check_roles` `:610`) | TypeDB rejects an undeclared role at insert | native now (error is generic; Python keeps the friendly message) |
| unknown parameters (`_ensure_proposition` `:813`) | TypeDB rejects `has` of an attribute the type does not own | native now (same remark) |
| same-as has two `same` players | `relates same @card(2..2)` | native now |
| id charset (`keys.py:11`) | `owns wm-id @regex("^[A-Za-z0-9][A-Za-z0-9:_.\\-]*$")` (E0 P9b) | eliminable by schema design |
| reserved `p:` id form for non-propositions (`keys.py:23`) | needs a negated regex per owner; possible as `@regex` with a negative class but awkward | appropriately Python |
| wm-id unique across all owners | `@key` is per owner type hierarchy (E7 Q9 the same wm-id on a physical-object and a category was accepted (count 2)) | appropriately Python (or one `@unique` on a common supertype attribute owner) |
| start window `earliest <= latest`, end after start (`attest` `model.py:904-990`), range lower <= upper (`physical.py:32`) | cross-attribute comparisons: no schema annotation | appropriately Python (or a validation function run after writes) |
| unit quaternion (`physical.py:41`), finite numbers | arithmetic constraint: none | appropriately Python |
| si-factor > 0 (`qualities.py:50`) | `@range` bounds are inclusive; `@range(1e-300..)` approximates | appropriately Python |
| stipulations only in variant worlds; supersession only by the same attester; instants have no end; same-as is timeless | conditional cross-instance rules: no rules/triggers in 3.x | appropriately Python; schema design can remove some (an `instant-attestation` subtype that does not own `valid-to-*`) |
| functional slots (one value per key at a time) | `@card` on `plays` counts stored relations regardless of time/world/acceptance (E0 P8) | not a storage constraint: semantic (judgement-time) constraint, native as a function (3.7) |
| event-role multiplicity | same as slots | function (3.8) |
| profile additivity (`profiles.py:131`) | none (schema administration) | appropriately Python |
| abstractness: `proposition`, `particular`, `concept` already `@abstract` | - | native now; `occurrence`/`event` content could be marked abstract where no instances are allowed (check per profile) |


---

## 9. Shared semantic primitives across domain profiles

The same few primitives serve every profile; profiles today re-assemble them in Python:
1. **Visibility** `visible_atts(world, as_of)` (lineage, knowledge time).
2. **Acceptance** `is_accepted` / `is_superseded` / `is_usable(attestation, perspective, as_of)`.
3. **Validity** `inside(attestation, t)` and ordering `precedes`.
4. **Judgement** `judged(content, world, perspective, as_of, t) -> status` (+ reason), with `deciding` for support.
5. **Identity** `same_class(x, ...)`.
6. **Conflict** `slot_rivals` (functional) and per-profile constraint functions (exclusive office, event roles).
7. **Closure** recursive traversal over a judged relation (part-of, depends-on, constitution, frame-transform,
   describes lifting).
8. **Rule Q/C** combination of several judged contents.
Mechanical (`connections`, `replacement`): 4, 5, 7. Laboratory (`calibration_status`, `provenance`, `interpretations`):
4, 7, 8 + conversion. Organisation (`office_holders`, `authorised`, `official_act`): 4, 6 (exclusive office, event
roles), 8. Agency: 4, 8. Physical: 4, 6 (@params slots), 7. Each profile then needs only its own constraint functions
and report shaping.


---

## 10. Dual implementations

Recommendation: no permanent dual implementation. A bounded migration period *is* justified for the judgement layer
only, because the Python `semantics.py`/`judgement.py` are the executable oracle that the E2 gold and the contract tests
were validated against: run both on the reference worlds and the E2 corpus until the native layer agrees on every
contract case (as E1/E2/E3 did on random data), then delete the Python judgement and the planner workarounds (`_anchored`,
`_absent`, `SUPERSESSION_TWO_STEP`, `selective=False`, `SKIP_ABSENT`, `SCOPE_OCCURRENCE`). The existing Python
reference paths already double several code paths (2.2); they should go in the same step, not survive it.


---

## 11. Changes that would require reconsidering foundational ontology decisions (flagged)

**Needs owner semantic decision / foundational ontology decisions** (none of these changes a contract answer by itself,
but each changes a decision recorded in the ontology):
1. **Slots and event-role constraints as schema rather than data (U-5 / slot design).** Replacing `functional-slot` and
   `event-role-constraint` string entities with role specialisation (abstract `functional-proposition`) or generated
   functions changes how profiles declare constraints and the core relation hierarchy. (3.7, 3.8, 6.)
2. **Mandatory roles and attributes as `@card(1..1)`.** Turns writer conventions into storage constraints; existing
   databases with incomplete records (if any) would fail the schema change (E7 Q10c shows the commit-time check).
   `OPTIONAL_ROLES` becomes schema.
3. **`parts_in` / `frames_linked` replaced by epistemic versions** changes what the published schema functions mean
   (record-level vs judged).
4. **Attested constraints declared in profile Python objects** (`profiles.py`, `AttestedConstraint`) moving into the
   profile's schema as functions: the constraint becomes part of the database's installed vocabulary (module gate in
   `compatibility.py` must then accept profile-defined functions).
5. **Identifier contract** (key and id both `@key`): whether to keep both.
None of the recommendations requires changing polarity, acceptance, supersession, lineage or time semantics; the
functions were checked *against* the current semantics.


---

## 12. Recommended target architecture (the simplest sound one found)

1. **Schema** (`core` + profiles): types as today; mandatory `@card(1..1)` on attestation attributes and mandatory
   content roles; `@regex` on wm-id.
2. **Core schema functions** (one module, `core-judgement.tql`): `visible_atts`, `is_accepted`, `is_superseded`,
   `is_usable`, `inside`, `verdict_at`, `deciding_l`, `judged_l`, `same_class`, `slot_rivals` (generic or generated),
   `facts`, recursive closures, `combined_status`; plus epistemic `parts_at`/`frames_linked_at`.
3. **Profile schema functions**: exclusive office, event-role constraints, profile-specific closures.
4. **Thin Python SDK**: argument checking and friendly refusals, canonical proposition key + hash, write composition
   inside one transaction, clock and `recorded-at`, module installation and migration, and *report assembly*
   (timelines `changes`, frame-chain resolution with geometry, provenance routes, `occurrence`/`explain` reports) over
   rows returned by the functions. Graph-path algorithms and trigonometry stay in Python because TypeQL 3.14 lacks list
   values, `atan2`/`sqrt`/`erf`, and terminating value-carrying recursion on cycles (TL-3, TL-4).
5. **Performance risk.** The planner workarounds exist because the client-side query shapes were slow on 3.14.1; the
   native functions above have not been timed at E3 scale (E1-E3 timings are small-data indications only). A native
   port must be measured on the E3 baseline worlds before the Python layer is deleted.


---

## 13. Experiments

| E | Script (`nat-experiments/`) | Purpose | Result |
|---|---|---|---|
| E0 | `exp0_probes.py` | language probes: boolean functions, structs, reduce, let in branches, duration arithmetic, min on datetimes, label from string, composite keys, @card on plays, @range/@regex, recursive tuple function | see TL-1, TL-2, TL-6, TL-7; everything else works |
| E1 | `exp1_holds.py` | epistemic holds-at-time (acceptance, polarity, supersession, half-open validity, restart rule) vs `semantics.decide` on random data | 0 mismatching cases of 108 (2 perspectives x 3 knowledge times x 6 valid times x 3 seeds; 3240 content judgements, every end basis, uncertain windows, denials, supersessions, ties); one query judges all 30 contents of a world, median 262 ms |
| E1b | `exp1b_lineage.py` | world lineage visibility (branch-at, knowledge-at), depth precedence, level-specific limits vs production `judgement()` | 0 mismatches in 1088 content judgements (3 seeds, 4 worlds each incl. variants of variants, 2 perspectives, 2 knowledge times, 4 valid times) against the production `judgement()`; the first run without the restart rule in the lineage version gave 17 mismatches (holds vs disputed), fixed by applying the restart filter before depth precedence as `decide` does |
| E2 | `exp2_identity.py` | recursive same-as closure with ID-5 vs `semantics.Identity` | 0 mismatching cases of 24 (6 seeds x 2 perspectives x 2 knowledge times, 12-14 links incl. denied and disputed links, ID-5 conflicts); **but slow**: `same_class` for 10 names in one query median 7.7 s, max 31.9 s (recursion re-judges every link at every step) |
| E3 | `exp3_production.py` | epistemic `parts_at`, functional-slot conflicts, values, exclusion, support/conflict classification vs production readers | against the production readers on data written by the production writers: `parts` 240/240 identical, `value_at` 160/160 (values and DISPUTED), `holds` 640/640 classes (holds / does-not-hold / disputed / excluded), support sets 640/640, conflict sets 640/640 (first run: 15 EXCLUDED mismatches because the native `excluded_by` took a stored content as input, so it could not answer for content never stated; fixed by taking the players, as the reader does); time per question context: native 6 queries median 2137 ms vs Python median 605 ms |
| E6 | `exp6_census.py` | queries per production reader (reference gearbox world) | table in 1.1 |
| E7 | `exp7_design.py` | `put`, duplicate contents, string/label functions, math built-ins, lists, structs, generic slot by role specialisation, transform composition, cycles, key scope, default cardinalities | Q1-Q10 in sections 3, 6-8 and TL-3..TL-8 |
| E8 | `exp8_slot_data.py` | one function interpreting the existing string slot data through `label()` | label() of a role is scoped (located-at:located); with the stored unscoped role names the generic function finds nothing; with scoped labels it finds exactly the rival pairs [(p:1,p:2),(p:2,p:1)] |

Timing runs were made under `caffeinate -ims`; `pmset` shows no Sleep after 14:57 GMT; all runs were between
16:03 and 16:36 GMT. Each script's `.out` file is its verbatim output.

Databases created and deleted: wm-e3a-nat-0, -1, -1b, -2, -3, -6, -7, -8 (1b and 6 deleted by their scripts, the rest by `cleanup.py`; none remain).
