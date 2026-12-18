# Stage F register: foundational ontology review against UFO (LABS-1.084 §7)

**Status: registered, not started.** A future architectural investigation for Stage F. Registering it changes nothing:
no ontology, schema, reader or evaluation change is made during E3, and none is proposed here.

## Purpose
USWM's core was designed as "a general-purpose, DOLCE-influenced, event-aware, evidence-aware world ontology"
(`docs/core-0.3/README.md`). Stage D concluded that no foundational change was needed for mechanical systems,
organisations or laboratories (`docs/core-0.4/stage-d-review.md`, D-D-1). Stage F will review the foundation against the
**Unified Foundational Ontology (UFO)**, to find where USWM's distinctions agree, differ or are missing, and what any
change would cost.

## Scope: six topics

| Topic | UFO notions to compare | USWM today (core and profiles) | Questions for the review |
|---|---|---|---|
| 1 Identity and persistence | sortals and the identity principle they carry; rigidity; endurants and perdurants; persistence through change | `particular` and its subtypes; `wm-id`; `same-as` links judged per world and perspective, with conflict blocking a merge; existence as attested `existence` propositions | Does every USWM sortal supply an identity principle? Is identity across worlds and perspectives (contextual identity) expressible in UFO's terms, or a genuine extension? |
| 2 Essential types, roles and phases | kinds, subkinds, roles (anti-rigid, relationally dependent), phases (anti-rigid, intrinsic), role mixins | entity types such as `person`, `organisation`, `physical-object`; `social-role` as an entity; `classified-as` and `office-holding` as attested propositions; no phase type | Should roles and phases be types an individual moves in and out of, or stay attested classifications with validity intervals (the current design)? What would change for time-bounded judgements? |
| 3 Relators and propositions | relators as truthmakers of material relations; qua individuals; propositions and situations | relations are subtypes of `proposition`, each made true or false only through attestations (stance, polarity, acceptance, interval, world); `employment`, `office-holding`, `authorisation` | Is USWM's "a relation is a proposition that sources attest" compatible with relators? Are relators and their foundations a better home for evidence, or a parallel structure? |
| 4 Part-whole semantics | component-of, member-of, subcollection-of, subquantity-of; essential and inseparable parts; transitivity per relation | `part-of` (transitive closure `parts_in`), `member-of`, `constitution`; epistemic parts per world and perspective | Should `part-of` be split by UFO's kinds of parthood, each with its own transitivity? What happens to existing data and to the parts readers? |
| 5 Dispositions and capabilities | dispositions as intrinsic moments manifested by events; capabilities | `capability` is a `concept` held through `classified-as` over an attested interval, and plays `authorisation:power` (`agency.py`, Stage C2); qualities (`has-quality`, `quality-kind`) and measurements; no disposition type | Is `capability` a disposition, a social entitlement, or both? Should dispositions and their manifestation by events be modelled for dynamics and causality? |
| 6 Agency, intentions and commitments | agents, intentions, goals, plans, social commitments and claims, normative descriptions | agency as the category `agent`, held through `classified-as`; participant roles in events (actor, instrument); `initiates`, `official-act`, `authorisation`; deliberately no planning or prediction (`agency.py`); no intention, goal or commitment type | Are commitments and claims needed (for organisations and authority), and would they sit beside attestations or replace some uses? Stage D rejected deontic modality as a foundational category: does UFO change that judgement? |

## Method (proposed for Stage F, to be approved then)
1. A crosswalk from every USWM core and profile type to the nearest UFO category, with "agrees", "differs" or "missing".
2. For each difference, a short case study on existing fixtures: what a UFO-aligned model would say, and whether any
   answer of a frozen evaluation would change.
3. A list of candidate changes, each with its migration cost, its effect on the native function library and readers, and
   its effect on frozen evaluations. No change is made without separate approval.

## Constraints
- No substantive ontology change during E3 (LABS-1.084 §7). Stage F has not begun.
- The frozen evaluations, their questions, gold answers and thresholds stay as they are; any later change would be a new
  versioned evaluation.
- Existing decisions stay in force until changed: contextual identity (`docs/core-0.4/pre-e-identity-design.md`), D-D-1,
  and the open decisions SQ-1 to SQ-4 and D-1, D-2, D-6.
