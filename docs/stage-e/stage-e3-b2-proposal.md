# Stage E3-B2 architectural proposal: the core readers on the native library (LABS-1.084)

Status: **proposal for review. B2 has not started.** 2026-12-18, branch `feature/e3-b2-plan` (from the accepted B1 revision
`1faf463`, tag `e3-b1-accepted`). Nothing here changes production semantics, the schema, an evaluator or a frozen
evaluation. Production integration needs separate approval (§8).

Companion documents:
- [complexity assessment](labs-1084/complexity.md): the baseline and projection, measured.
- [TypeDB findings register](labs-1084/typedb-findings-register.md): what the engine does and does not yet do.
- [schema and function export](labs-1084/README.md): the schemas, both B1 libraries, the inventory and example queries.

## 1. Where we start
- **B1 is accepted as an experimental semantic-correctness milestone** (LABS-1.084 §1), not as ready for production. The
  validated revision is kept as tag `e3-b1-accepted` (`1faf463`); its review and all evaluation records stay on
  `feature/e3-b1-core`. Nothing is merged into `main`.
- B1 gives, in TypeDB, the whole judgement of one statement, with the same answers and evidence as production in 8,477 of
  8,477 comparisons. **No production reader uses it.**
- Today all 28 production readers but `convert` read attestation records into Python (the loader) and decide there.

## 2. Aim and boundary
**Aim:** the core readers answer from TypeDB's decisions, with Python left to ask, check inputs, arrange and serialise.
This should reduce the number of places where a rule lives, the requests per answer, and the data that crosses to
Python, without making the whole system harder to understand.

| In B2 | Not in B2 |
|---|---|
| native versions of the 9 core readers: `holds`, `judgement`, `value_at`, `value_of`, `visible`, `identity`, `history`, `facts_about`, `office_holders` | identity at scale (B3), dynamics and causality (B4), parts, space and measurement (B5) |
| a production switch, **off by default**, and side-by-side comparison | switching it on (needs separate approval) |
| consolidating B1 functions where the semantics are unchanged (§6) | SQ-1 to SQ-4, D-1, D-2, D-6, any ontology change, any evaluator change |
| the gates of §8 | deleting Python (planned, §5; done only after integration is approved) |

## 3. What runs where
**The rule stays B1's:** if a step needs a world-model rule to get right, it runs in TypeDB. Python may only build the
question, check inputs, group, sort and serialise. Each step a native reader takes in Python is listed in its module, as
mechanical, input check or orchestration. The target for "residual semantic" is zero; a reader that needs one is not
migrated.

**Responsibilities that stay in Python, one by one**

| Responsibility | Why it stays |
|---|---|
| Connection, sessions, transactions, retries | infrastructure, not a rule |
| Writers: `attest`, `deny`, `accept`, `end`, `create_world`, `add_entity`, ids and keys | writing validation and id minting are the writer's job; TypeDB enforces the schema. Their **reads** (`move`, `destroy`) do move (B4) |
| Schema installation, profiles, compatibility gate, migration | administration of the database itself; runs once per database |
| Input checks: the type exists, its mandatory roles are given, role names are known | the same errors as production (`UnknownRoleError`, `IncompleteContentError`), raised before any query, so that bad input never reaches TypeDB |
| Building query text: escaping names, times and ids, choosing the template | mechanical; templates are fixed and tested |
| Turning rows into the answer: grouping by attestation, sorting ids, building the dict or dataclass | mechanical; the answer format is a frozen contract |
| Generating layer 6 from the database's slot records | build step, needed while a function cannot take a type or role as an argument (TL-2) |
| `convert` (units) | arithmetic on given values, no stored data |
| Spatial and measurement maths: composing rotations, uncertainty propagation | TypeQL has no trigonometry (TL-3); decided in B5, not now |
| The differential reference (`semantics.py`, `judgement.py`, the loader) | kept until every caller has moved and integration is approved; the comparison needs it |
| Evaluation harness, schema-export tooling, example worlds | not part of answering a question |

## 4. Readers to migrate, and what each needs

| Reader | B1 functions it uses | New TypeQL needed | Python left | Expected requests (production median) | Increment |
|---|---|---|---|---|---|
| `visible` | `wm_chain`, `wm_seen`, `wm_acceptance`, `wm_superseded`, `wm_replacements` | `wm_visible` (listing: record, depth, acceptance, replacements) | arrange records | 1-2 (17) | B2.1 |
| `identity` (`members`, `reach`, `report`) | `wm_members`, `wm_reach`, `wm_link_state`, `wm_identity_conflicts` | `wm_identity_report` (links with their states) | arrange | 1-2 (5) | B2.1 |
| `holds` | layers 1-7 (B1 client) | none | input checks, query text, arrange | 2-3 measured (12) | B2.2 |
| `judgement` | `wm_judged`, `wm_cited`, `wm_alternatives`, scopes | `wm_claims` (every claim with its acceptance, provenance and interval) | arrange | 2-4 (not measured) | B2.2 |
| `value_at`, `value_of` | `wm_slot_*_asked`, `wm_constrained`, `wm_rivals` | `wm_slot_*_values` (generated with layer 6) | input checks, arrange | 1-3 (9) | B2.3 |
| `facts_about` | layer 7 per content | `wm_facts` (every judged content that involves a subject, as one pipeline) | arrange | 1-3 (not measured) | B2.3 |
| `history` | `wm_seen`, `wm_acceptance`, `wm_superseded`, `wm_members` | `wm_history` | sort by time | 1 (not measured) | B2.3 |
| `office_holders` | layer 6 scope functions, `wm_judged` | `wm_office_holders` (profile function, installed with the profile) | arrange | 1-3 (not measured) | B2.4 |

**Routing the later readers through the core.** Some domain readers (spatial, measurement, dynamics) reach the loader
through `facts_about`, `_view` or `judgement`; others call `_load` directly (complexity assessment §3). Where a later reader only needs judged facts, B3-B5 will call the native
`facts_about` or `judgement` instead of `_load`. Each such caller leaves the loader early, without waiting for its own
native rewrite. B2 records, for each later reader, whether it can do that (a static check plus one differential run),
and changes none of them.

**Dependencies between B1 functions and B2 readers**

```
layer 1 (wm_chain, wm_seen) ─┬─> visible, history
layer 2 (acceptance)  ───────┤
layer 4 (wm_members, wm_reach, wm_link_state) ──> identity
layers 1-5 ──> layer 6 (slots, scopes) ──> value_at, value_of, office_holders
layers 1-7 ──> holds, judgement, facts_about
```

## 5. Python that becomes redundant, and when
Nothing is deleted in B2. Deletion follows the last caller, and integration must be approved first.

| Python | Becomes redundant when | Size (lines incl. docstrings) |
|---|---|---|
| `model.py` core reader paths: `holds`, `judgement`, `value_at`, `value_of`, `_value`, `_question`, `_answer`, `_combined`, `_judge`, `_class`, `_conflicts`, `_alternatives`, `_constraint_support`, `facts_about`, `_contents`, `_slot_rivals`, `history` | B2 integration approved and the switch on for 1 evaluation cycle | part of 682 |
| `judgement.py`: `without_attested`, `attested_conflict`, `collection_status` | the same | about 30 |
| the loader: `_load`, `_level`, `_filters`, `_world_chain`, `_supersessions`, `_anchored`, `_absent`, `_view`, `visible`, `identity`, `_identity_links`, `_linked_ids`, `_selective_identity`, `_role_maps` | **the last of** the B3-B5 readers, `move`, `destroy` and `exists` have moved | rest of the 682 |
| `semantics.py`: `acceptance_state`, `superseded`, `usable`, `in_interval`, `verdict`, `applicability`, `decide`, `answer_status`, `Identity` and 20 others | the same, except temporal ordering (`b_time`, `precedes_across` and others), which B4 needs until it is native | about 640 with `judgement.py` |
| `library.py` `SCOPES` (copied declaration) | attested constraints are declared in the database (an ontology decision, not proposed) | 3 |

The complexity assessment (§7) shows the consequence: **B2 alone removes almost no Python.** The gain arrives in steps
as B3-B5 move the remaining callers.

## 6. Consolidating the 77 functions
Each change below must keep zero differences on all 8,477 judgements, the per-rule comparison, the edge questions and the
broken-rule check, and must not slow any shape by more than 10%. Each is one reversible commit.

| Candidate | Functions now | After | Needs |
|---|---|---|---|
| layer 6 helpers that only count or test (`_is`, `_unsettled`, `_count`, `_state` of the scope) folded into their callers as stages | 38 generated | about 30 | nothing; multi-stage bodies (R-7) |
| `wm_accepted` and `wm_unreviewed` as tests on `wm_acceptance` | 3 | 1 | a speed check: `wm_accepted` is called most |
| one answer path: the single-statement answer (`wm_answer`, `wm_cited`) as the one-contribution case of `wm_contribution`, `wm_combined`, `wm_combined_cites` | 5 | 3 | a speed check on the ordinary case |
| `wm_unmatched` and `wm_unmatched_back` as one symmetric function | 2 | 1 | none |
| workaround helpers: `wm_tmin` (TL-1), `wm_inside_rows` (TL-P-1), "any other type" branches (TL-P-10) | 2 + branches | 0 | engine corrections |
| layer 6 as one generic set instead of one set per slot | 38 | about 9 | a function argument for a type or role (TL-2), or slots as schema (D-1, an ontology decision) |
| the shared build | +5 | 0 | the engine sharing non-recursive calls (TL-P-9, R-5) |

Without engine changes: **77 → about 64.** With the engine corrections and D-1: **about 35.** The B2 readers add about 8-10.

## 7. Expected reductions
Measured where marked, otherwise estimated from B0 prototypes and the B1 client (complexity assessment §4 and §7).

| Measure | Today (production) | After B2 integration |
|---|---|---|
| Requests for `holds` | median 12, up to 43 (measured) | median 2, up to 3 (measured) |
| Rows to Python for `holds` | median 10 (measured) | median 1 (measured) |
| Requests for `value_at`, `visible`, `identity` | 9, 17, 5 (measured) | 1-3 (B0 prototypes) |
| Python rule functions run per `holds` | up to 17 | 0 |
| Places a core rule lives | 1 (Python) during production; 2 during migration | 1 (TypeDB) after deletion |
| Bytes per answer | not measured for the driver | 11-24 KB over HTTP for `holds` (measured); a driver client to be measured in B2.0 |

## 8. Increments and acceptance gates
Every increment is a separate branch or commit series, reversible on its own: the native reader sits behind a switch
(`WM_NATIVE_READERS`, a list of reader names, empty by default), so turning it off restores production exactly. Nothing is
deleted.

| Increment | Work | Reversible by |
|---|---|---|
| B2.0 | the native reader module (one place for query templates and row arrangement), the driver-based transport, generalised gates | removing the module; no reader uses it yet |
| B2.1 | `visible`, `identity` | switch off |
| B2.2 | `holds`, `judgement` | switch off |
| B2.3 | `value_at`, `value_of`, `facts_about`, `history` | switch off |
| B2.4 | `office_holders` (profile functions installed with the profile) | switch off; uninstall the profile functions |
| B2.5 | consolidation (§6), one candidate at a time | revert the commit |
| B2.6 | report, then stop for review | - |

**Gates.** Each must pass before the next increment starts, on capped throwaway servers only (never the retained one).

| Gate | Pass condition |
|---|---|
| G1 Equivalence | zero differences from the validated production baseline in **whole answers and evidence** (every field the reader returns: support, conflicts, alternatives, evidence entries, provenance, intervals, ordering where it is part of the contract) for every question of E1, E2, e2s and the reference worlds the reader answers, plus generated questions as in B1; per-rule row comparison (no missing, extra or different row); edge questions; refusals refused the same way |
| G2 Frozen evaluations | all ten freeze checks pass; `git diff 5938b81 -- src schema benchmark tests evaluation` is empty, except the switch in `src`, whose default must give byte-identical answers; every evaluation suite gives the same scores through the production path |
| G3 No Python-side judgement | every Python step in a migrated reader is listed as mechanical, input check or orchestration; a run with every query sent gives the same answers; a broken-rule check (as B1's 19) is noticed by the comparison |
| G4 Speed, cold and warm | first execution and warm p50, p95 and max per question shape, with request counts; warm p95 within the B1 targets (25 ms facts, 150 ms other) or within 1.2 times production, whichever is larger; first execution below 1 s; misses reported, not waived |
| G5 Concurrency and memory | 1, 2, 4 and 8 clients on a 2.5 GB cap: no out-of-memory kill and no server stop; each exit status recorded; one-hour run with memory split into in use, kept and resident: memory in use without an upward trend; no claim that there is no leak |
| G6 Recovery | 10 kills during queries: the server recovers and every answer after it is correct |
| G7 Engine behaviour | the gates run on the **canonical** build. The shared build may be measured, but production may use it only after TypeDB confirms the recursion workaround (R-5). Multi-stage bodies (R-7) and stage boundaries (R-6) need TypeDB's confirmation before production deployment |
| G8 Stability of first runs | the R-2 variation measured for every migrated reader (3 fresh-server runs); a reader whose first run varies more than 10 times is reported and not proposed for integration |

**Production integration is a separate decision.** Passing every gate makes a reader eligible to be proposed for
integration. It does not switch it on.

## 9. Risks and open decisions
| Risk or decision | Effect | Handling |
|---|---|---|
| TypeDB does not confirm the recursion workaround | the fast build cannot be deployed; the plain build is about four times slower and does not cope with 8 clients on 2.5 GB (R-3) | gate on the canonical build; size servers; wait for the engine |
| first-run variation (R-2) | unpredictable first answers | G8; ask TypeDB |
| the attested constraint is declared only in Python | `office_holders` and constraint checks depend on a copied declaration | keep the copy and test it; moving the declaration into the database is an ontology decision for the owner |
| SQ-1 to SQ-4, D-1, D-2, D-6 | open | untouched; B2 does not need them |
| HTTP bytes | larger answers than expected | B2.0 measures the driver transport |

**Decision requested:** approve B2 as planned here (B2.0 to B2.6), or ask for changes first.
