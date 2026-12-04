# DI-28: the bounded causal-applicability plan (LABS-1.073 items 101–105; not implemented)

**Status: a plan for review.** Nothing here is implemented. DI-28, DI-35, DI-36 and DI-29 are not started.

## 1. What DI-28 corrects

These are registered at LABS-1.064 (contract adjudication D-CO-1, D-CO-2 and D-CO-3; decision SD-CAU-9; the ownership
of describes-link provenance is from LABS-1.069). They are measured by E2 C-001 to C-003 and supplemental SU-C-03 to
SU-C-06.

| Defect | Today (`dynamics.causes_of`, reached also through `explain`) | Required |
|---|---|---|
| D-CO-1 (DX-8): lifting without a link | a claim about another description is lifted when the cause description has **no** describes link (`lifted`, `applies: true`, `cause_occurrences: []`) | a description-level claim answers an occurrence question only when **both** sides have an **established** describes link for the perspective |
| D-CO-3 (DX-10): lifting through a disputed or denied link | `occurrences_of` and `descriptions` admit any usable positive link attestation, so a link disputed by an accepted denial still lifts | a link lifts only when its canonical judgement is **established** (one judgement: `holds` on the `describes` content) |
| D-CO-2 (DX-9): uncited links | `lifted_via` names the description and the occurrence only, and only on the effect side | the lifted answer **cites the describes links used**, on both sides: their attestations, attesters and judgement |
| SD-CAU-9 (G, approved, not implemented) | `effects_of` entries and `changes` explanations carry no occurrence status or `applies` | the LABS-1.011 fields (each involved occurrence's status, and `applies`) are added to both, additively |

## 2. The four link states, and what each does

A describes link is judged **once**, by the canonical judgement of the content `describes(description, occurrence)`
for the perspective at knowledge time `as_of`. Its valid time is the account's start (as `_event_roles` already judges
it: the time the account is about).

| Link state (canonical judgement) | Lifts? | Reported |
|---|---|---|
| **missing** (no visible link attestation) | no | not lifted. A direct claim about the description stays, unchanged, at the description level |
| **denied** (established negative) | no | listed in `links_considered` with its judgement and attestations, so that "why not lifted" is answerable |
| **disputed** (an accepted assertion against an accepted denial) | no (D-CO-3) | listed in `links_considered` as disputed, with both sides' attestations |
| **established** (positive, accepted, not superseded for the perspective) | **yes** | cited in `lifted_via` (below) |

A link that is unreviewed, rejected or retracted is "not established" and lifts nothing. It is reported like a missing
link when it is not visible, and in `links_considered` when it is.

## 3. Provenance of the describes links (the requirements approved at LABS-1.069)

Every lifted entry's `lifted_via` becomes a list with one item per side used (cause and effect):
`{"side", "description", "occurrence", "link": {"judgement", "status", "attestations": [{attestation, attester, stance,
basis, recorded_at}], "accepted_by": [...]}}`. Requirements:
- **both sides:** a claim lifted from a description to an occurrence on the cause side and on the effect side cites
  both links;
- **the links' own attestations:** the attestations that established each link, exactly as the canonical judgement
  used them (its `support`). Never a summary, and never the claim's own attestations;
- **per perspective and knowledge time:** the citation is what that perspective accepted at `as_of`;
- **stable under migration:** citations are attestation ids. A DI-33 migration keeps every attestation id
  (X1 in place), so a citation recorded before a migration still names the same attestation afterwards;
- **no new authority:** `links_considered` and `lifted_via` report judgements; they never make a link established.

`explain` inherits all of this through `causes_of`. DI-29 keeps the rest of provenance completeness (labs-1069
decisions: H-F and the remaining items).

## 4. Bounded implementation steps

| Step | Content | Tests and gate |
|---|---|---|
| 1 | One link judgement helper: `describes_link(world, description, occurrence, t, as_of, perspective)` → state and support, from the canonical judgement (no new judgement path) | one test per link state, both query paths |
| 2 | `occurrences_of` / `descriptions` gain a mode that admits only established links (the default for `causes_of`). The old behaviour stays available where other readers rely on it (identity and roles use their own rules) | a regression test per reader that calls them |
| 3 | `causes_of`: lift only through established links on both sides; `lifted_via` cites both links; `links_considered` lists the non-lifting ones | C-001 to C-003 and SU-C-04 to SU-C-06 as targeted tests |
| 4 | SD-CAU-9: `occurrences` / `applies` on `effects_of` entries and on `changes` explanations (additive fields) | field tests; every existing field unchanged |
| 5 | Regression: references (106,752 answers and 398 views) attributed to D-CO-1/2/3 and SD-CAU-9 only; E1; E2-r1 and the supplemental corpus | zero unattributed changes |

Out of scope: DI-35 (`explain` / `effects_of` timing and inclusion), DI-36 (ordering), DI-29 (other provenance),
any change to how links are written.

## 5. Dependencies introduced by DI-33

| Dependency | Consequence for DI-28 |
|---|---|
| Accounts written without an end are now **instants** (no end window) | any DI-28 reader that asks whether an account "has finished by t", or judges a link over the account's interval, must use `semantics.occupied_end` (an instant ends at its start), not the end window. `explain` already does (fixed in DI-33). The link's valid time is the account's start, which is unchanged |
| **Explicitly empty** accounts [s, s): ordering unchanged by DI-33 (D-33-D was withdrawn: the design assigns ordering to DI-36) | DI-28 does not order anything; no effect. DI-36 decides whether an empty interval establishes an ordering; DI-28 and DI-35 must not settle it on the way |
| The 44 records DI-33 leaves [s, s) (40 ambiguous, and 4 intended instants kept by owner decision; the original 8 owner-decided records are 4 of each) and all unmigrated retained records **stay [s, s)** | DI-28's regression against retained databases runs on unmigrated databases and on separate migrated copies, like DI-33's. Lifting does not depend on the end basis, so the two should agree; any difference is a finding |
| **Migration keeps attestation ids** (X1) | citations stay valid across a migration (§3) |
| Gate 2 and format 4 | DI-28 adds no module and no schema: the gate and the export are unaffected. If DI-28 needed a new stored field, it would have to be a recorded core module (the G-3 boundary) |
| Frozen evaluator e2-r1 | DI-28 must not edit the frozen corpus; C-001 to C-003 and SU-C-04 to SU-C-06 are measured as they stand |
