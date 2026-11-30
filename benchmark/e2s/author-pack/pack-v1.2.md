# Author pack v1.2: additions (LABS-1.068)

These rules apply to every fixture, question and expected answer in the supplemental corpus. They state requirements
that pack v1.1 left implicit. They do not change any approved semantics.

## 1. Fixture preconditions

- **Measurement category.** A fixture that has any `measure` step must declare the category `measurement` before the
  first one: `{"op": "entity", "kind": "category", "id": "measurement"}`. Units (`define_unit`) and quality kinds
  (`define_quality_kind`) used by a `measure` must also be declared earlier.
- **Timeless identity.** A `same-as` attestation takes **no** `start`, `end` or `until_superseded` (identity is timeless:
  ontology v0.2 §3.4; identity design ID-3).
- **Perspectives are declared.** Every perspective named in `accepted_by`, `holder` or `attester` (other than
  `system`) must be declared as an entity before it is used (for example `{"op": "entity", "kind": "social-object",
  "id": "qa-office", "name": "QA office"}`).
- **Causal claims in this corpus** (`claim_cause`, `claim_effect`, `describe_occurrence`): give a `start` and
  `until_superseded: true`, or no interval at all. Do not give these steps an explicit `end` in this corpus.
- **Measurement supersession.** `supersedes` on a `measure` step names an earlier `measure` step of the same attester;
  it supersedes that measurement's reported content only.

## 2. Names of attestations and how answers refer to them

- Evidence, premises, `[attestation=…]` selectors and attestation-valued answer fields are written with
  **fixture-level names**: the step id, or the derived names below. The harness maps the recorded attestation ids to
  these names before comparing, and resolves selectors in later plan steps by them.
- **Generated identifiers.** Some steps do not store their attestation under the step id: an `account` (the event
  description's interval) and a `measure` (its reported content, activity, links) get generated ids. Never write a
  generated id; always the fixture-level name.
- **Derived names:** a measurement's reported content is `<step>`; its
  activity's account `<step>/activity`; the activity's classification `<step>/kind:measurement`; its links
  `<step>/produced`, `<step>/reports`; a describes link written with an account `<step>/describes`; effects
  `<step>/effect:<n>`.
- A selector must pick **exactly one** item. A name shared by two listed items (for example a restatement beside its
  original) makes the selector ambiguous: avoid it.

## 3. Representations in answers (established forms)

- **Occurrence roles** are keyed by the **stored role label** `<relation>:<role>`: an `account` stores
  `event:<role>` (for example `roles.event:patient`); an `act_in_office` stores `official-act:official`.
- **Resolved role players** (`occurrence`, `roles.<label>.resolved.players`) are objects with `names` (a list),
  `accounts` and `status`: address `resolved.players[*].names`, which is a list of lists.
- **Content roles are lists of players.** In `facts_about` entries, `roles.<role>` is a list
  (`["cal-house-ostra"]`), even with one player.
- **Measurement activities** list `operator` and `instrument` as lists of ids: `records[*].activities[*].instrument`
  is a list of lists of lists (`[[["gauge-q4"]]]` for one record with one activity and one instrument).
- `measurement_calibration`'s own `instrument` field is a single id.
- When in doubt about a field's form, the contracts' output tables (column "type") decide; do not expect a field
  whose form the contracts leave open.

## 4. Default attestation basis

An attestation written by an `attest` or `deny` step has basis **testimony** unless the step says otherwise; a
`stipulates` stance (variant worlds only) has basis **stipulation**. A measurement's reported content has basis
**observation**. Derived results (frame-transform derivations) have no stored attestation and no basis.

## 5. Derivations and premises

- Every question or probe whose plan calls a reader that can present a derivation (`where`, `transform_between`)
  authors `admissible_premises` (contracts §0.7): fixture steps that are visible, applicable
  (`positioned-in` or `frame-transform` content) and usable (accepted, not superseded, not denied by an accepted
  denial, holding at t) for the question's world, perspective, `as_of` and t. An empty set when no valid derivation
  is possible, or for a declared convention (frame identity, SD-SPA-2).

## 6. `where`: position-less candidates (approved CL-8 interpretation)

- A disputed chain may provide **conflicting** evidence explaining why a position cannot be established.
- It cannot support a derived spatial conclusion: a candidate with no position contributes no supporting evidence
  and presents no spatial derivation.
- Unverified candidates and pairs, `alternatives` and `incomparable` keep the role **alternative**.
- Both candidates of a verified conflict pair are **conflicting**, whether or not they have a position.
