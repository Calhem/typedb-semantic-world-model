# E2 clarification register (LABS-1.067)

**Status: applied on `feature/stage-e2-clarified` for the clarified evaluation only.** The original freeze (`1da2020`,
corpus `b98c43da…`) and the original results ([benchmark/e2/results/baseline-1da2020/](../../../benchmark/e2/results/baseline-1da2020/))
are unchanged and remain the record of the original baseline (84/192).

Numbering follows LABS-1.067. The LABS-1.066 proposal numbers differ for the fixture items:

| LABS-1.067 | LABS-1.066 proposal | Subject | Applied |
|---|---|---|---|
| CL-1 | CL-4 (option a) | `e2-c-plant` explicit-end causal claim | retained unchanged: implementation-blocked by DI-37 |
| CL-2 | CL-1 | timeless same-as `sa-crate` given an interval | yes |
| CL-3 | CL-2 | `measurement` category not declared | yes |
| CL-4 | CL-3 | perspective `fleet-desk` not declared | yes |
| CL-5, CL-7, CL-8 | CL-5, CL-7, CL-8 | harness corrections | yes, with regression tests |
| CL-6 | CL-6 | gap-probe premise admissibility | **withdrawn after the independent review; stopped for review** |
| CL-9 | CL-9 | occurrence role paths | yes |
| CL-10 | CL-10 | targeting | X-013 retargeted; P-024 unchanged (its remedy is a new question) |
| CL-11 | CL-11 | X-012 wording | yes |
| CL-12 | — (found by fixture-load validation) | loader cannot express `supersedes` on a `measure` step | **proposed only; stopped for review** |

Every corpus change below is machine-recorded in
[benchmark/e2/clarified/corpus-changes.jsonl](../../../benchmark/e2/clarified/corpus-changes.jsonl) by
`scripts/e2_clarify.py`, which refuses to edit a file that differs from the original freeze.
`scripts/e2_clarify_audit.py` proves that the clarified corpus differs from the freeze by these changes only, and that
no expected value, evidence set, premise set, difficulty, case type or question text changed
([audit.json](audit.json)).

## Corpus changes (original and revised content)

| CL | Kind | File | Item | Original | Revised | Affected |
|---|---|---|---|---|---|---|
| CL-2 | fixture | `e2-f-workshop.json` | step 37 (sa-crate) | `{"op": "attest", "id": "sa-crate", "world": "w", "type": "same-as", "roles": {"same": ["crate-17", "crate-B7"]}, "start": "T1", "until_superseded": true}` | `{"op": "attest", "id": "sa-crate", "world": "w", "type": "same-as", "roles": {"same": ["crate-17", "crate-B7"]}}` | all 20 scored F questions and 3 probes on e2-f-workshop become executable; F-002 and F-009 cite sa-crate |
| CL-3 | fixture | `e2-m-calib-1.json` | new step 1 (after the world) | — | `{"op": "entity", "kind": "category", "id": "measurement"}` | every question and probe on e2-m-calib-1 |
| CL-3 | fixture | `e2-m-length-1.json` | new step 1 (after the world) | — | `{"op": "entity", "kind": "category", "id": "measurement"}` | every question and probe on e2-m-length-1 |
| CL-3 | fixture | `e2-m-mass-1.json` | new step 1 (after the world) | — | `{"op": "entity", "kind": "category", "id": "measurement"}` | every question and probe on e2-m-mass-1 |
| CL-3 | fixture | `e2-m-thermal-1.json` | new step 1 (after the world) | — | `{"op": "entity", "kind": "category", "id": "measurement"}` | every question and probe on e2-m-thermal-1 |
| CL-3 | fixture | `e2-x-lab-1.json` | new step 1 (after the world) | — | `{"op": "entity", "kind": "category", "id": "measurement"}` | every question and probe on e2-x-lab-1 |
| CL-4 | fixture | `e2-xi-chain-1.json` | new step 8 (after the other perspectives, before s12) | — | `{"op": "entity", "kind": "social-object", "id": "fleet-desk", "name": "fleet desk"}` | X-101, X-102, X-103, X-104, X-113 |
| CL-1 | no change | `e2-c-plant.json` | step cc-sleet (claim_cause with start T20, end T22) | — | — | all 10 scored C questions and 1 probe on e2-c-plant (implementation-blocked) |
| CL-9 | gold path | `X.jsonl` | X-009 s1 expected | `{"roles.patient.resolved.judgement": "union"}` | `{"roles.event:patient.resolved.judgement": "union"}` | X-009 |
| CL-9 | gold path | `X.jsonl` | X-009 s1 expected | `{"roles.patient.resolved.players": ["seal-n2"]}` | `{"roles.event:patient.resolved.players[*].names": [["seal-n2"]]}` | X-009 |
| CL-9 | gold path | `X.jsonl` | X-009 s1 expected | `{"roles.actor.resolved.players": ["tech-ines"]}` | `{"roles.event:actor.resolved.players[*].names": [["tech-ines"]]}` | X-009 |
| CL-9 | gold path | `X.jsonl` | X-010 s1 expected | `{"roles.patient.resolved.players": ["seal-n2"]}` | `{"roles.event:patient.resolved.players[*].names": [["seal-n2"]]}` | X-010 |
| CL-9 | gold path | `X.jsonl` | X-011 s1 expected | `{"roles.patient.resolved.judgement": "union"}` | `{"roles.event:patient.resolved.judgement": "union"}` | X-011 |
| CL-9 | gold path | `X.jsonl` | X-011 s1 expected | `{"roles.patient.resolved.players": ["seal-n3"]}` | `{"roles.event:patient.resolved.players[*].names": [["seal-n3"]]}` | X-011 |
| CL-9 | gold path | `X.jsonl` | X-019 s2 expected | `{"roles.official.resolved.players": ["pers-hale"]}` | `{"roles.official-act:official.resolved.players[*].names": [["pers-hale"]]}` | X-019 |
| CL-9 | gold path | `X.jsonl` | X-020 s2 expected | `{"roles.official.resolved.players": ["pers-ward"]}` | `{"roles.official-act:official.resolved.players[*].names": [["pers-ward"]]}` | X-020 |
| CL-9 | gold path | `X.jsonl` | X-022 s2 expected | `{"roles.official.resolved.players": ["pers-ilse"]}` | `{"roles.official-act:official.resolved.players[*].names": [["pers-ilse"]]}` | X-022 |
| CL-9 | gold path | `X.jsonl` | X-024 s1 expected | `{"roles.official.resolved.players": ["pers-hale"]}` | `{"roles.official-act:official.resolved.players[*].names": [["pers-hale"]]}` | X-024 |
| CL-9 | gold path | `X.jsonl` | X-025 s1 expected | `{"roles.patient.resolved.players": ["seal-n2"]}` | `{"roles.event:patient.resolved.players[*].names": [["seal-n2"]]}` | X-025 |
| CL-9 | gold path | `X.jsonl` | X-026 s1 expected | `{"roles.official.resolved.players": ["pers-ilse"]}` | `{"roles.official-act:official.resolved.players[*].names": [["pers-ilse"]]}` | X-026 |
| CL-10 | targeting metadata | `X.jsonl` | X-013 targets | `["DI-35"]` | `["DI-29"]` | X-013 |
| CL-10 | no change | `P.jsonl` | P-024 | — | — | P-024 |
| CL-11 | wording | `X.jsonl` | X-012 justification | `"The initiating claim's attestation may be cited (B0 provenance), so eff-fit-1 is admissible, not required."` | `"A conforming answer lists the accepted initiating claim's attestation (explain §2, §6: the B0 provenance requirement), and the claim judgement 'accepted' rests on it, so eff-fit-1 is required (verification resolution)."` | X-012 |

### Justifications

- **CL-2** (step 37 (sa-crate)): Identity (same-as) is timeless content (ontology v0.2 3.4, given in the author pack; ID-3), and the writer refuses an interval on same-as. The step's own content (the two names it identifies) is unchanged; only the invalid interval is removed.
- **CL-3** (new step 1 (after the world)): `measure` records the activity under the category `measurement`, which must be declared (qualities.py; the library's own lab example and the harness self-test fixtures declare it). The author pack's fixture format omits the precondition. A declaration only: no measurement, value, time, attester or acceptance changes, and every later step keeps its order.
- **CL-4** (new step 8 (after the other perspectives, before s12)): The description names fleet-desk as 'a second perspective' that accepts the system's links and the two membership assertions; its steps list it in accepted_by but none declares it. Declared like the scenario's other perspectives (harbour-office, auditor-r: social-object with a name). No acceptance changes.
- **CL-1** (step cc-sleet (claim_cause with start T20, end T22)): Retained as authored: the explicit end is the intended temporal semantics, and the writer's refusal is the implementation defect DI-37. No workaround; the fixture's questions stay implementation-blocked.
- **CL-9** (every CL-9 path): Occurrence answers key `roles` by stored role label (contracts occurrence section 5, ER-5; the `account` writer stores `event:<role>`), and each `resolved.players` entry is an object with `names`, `accounts` and `status` (docs/stage-e/e1-reconciliation-design.md R1). Path form only: the same role, the same players and the same judgement are expected.
- **CL-9** (every CL-9 path): Occurrence answers key `roles` by stored role label (contracts occurrence section 5, ER-5; the `act_in_office` writer stores `official-act:<role>`), and each `resolved.players` entry is an object with `names`, `accounts` and `status` (docs/stage-e/e1-reconciliation-design.md R1). Path form only: the same role, the same players and the same judgement are expected.
- **CL-10** (X-013 targets): Targeting metadata only. The fixture cannot expose DI-35 here (reproduction x013_di35_unreviewed.py: DI-35 appears only when acc-prime-2 is the system's own account, which would change the scenario). The question's required evidence includes the initiating claim eff-flush, so it tests DI-29 (initiating-claim provenance). Question, plan, gold and evidence sets are unchanged.
- **CL-10** (P-024): Not changed. P-024 passes its DI-36 trap only because the tie-break picks the clerk's account; the remedy (a mirror case) is a new question, which LABS-1.067 does not authorise. Its DI-36 result is reported as not reliably exercised.
- **CL-11** (X-012 justification): The justification contradicted the question's own required_evidence, which the blind verification set (resolution X-012). Text only; no scored field changes.

## Harness corrections (evaluation configuration, `evaluation/e2`)

| CL | Original | Revised | Authority | Affected |
|---|---|---|---|---|
| CL-5 | `score._check_steps` compares each expected field with the raw answer, so an answer field holding a generated attestation id (`att:…`, written by `account`) can never equal the step name the gold expects | before comparison, every answer **value** that is an attestation id the fixture recorded is replaced by its fixture-level name (`score.by_name`, names.py); keys and all other strings are unchanged; the recorded answer is not altered | contracts §0.5 (evidence is named by fixture step, P-2); the answer form tells authors to expect step ids; evidence scoring already applied the same names | P-011, P-020, P-024; every question with an attestation-valued field (39 measurement questions expect `attestation` fields) |
| CL-6 (**withdrawn**, see below) | `score.fabricated` treats a missing `admissible_premises` as the empty set, so every premise of every derivation in a gap probe is "not admissible" (check.py exempts class G from authoring the set) | for class G **without** an authored set only, the usability test is skipped; the rule, premise-count, visibility, applicability and convention tests still apply; a probe that authors the set, and every scored question, keep the full test | contracts §0.7 (P-4): usability is "listed in the question's authored `admissible_premises`"; a probe has no authored set to test against | G-S-01, G-S-02, G-S-04 (and unexecuted G-F-02, G-F-03, G-F-06, G-X-03 if they present a valid derivation); G-S-05 stays fabricated (no premises) |
| CL-7 | `evidence.ev_transform_between` marks an undisputed chain step's support as supporting whatever the answer's status | supporting only when the answer is INFERRED; on any other status (verified) an undisputed chain step is not cited; disputed steps stay conflicting, unverified ones alternative, inconsistent edges conflicting | contracts transform_between §6 table ("supporting: `chain[*].support`, when status INFERRED") | S-010, S-011, S-013 |
| CL-8 | `readers.dv_where` presents a derivation for a candidate with no position; `evidence.ev_where` marks such a candidate's position statement and chain as conflicting | a candidate with no position presents no derivation (as `dv_transform`); outside a verified conflict pair, only its disputed chain steps (and inconsistent edges) are conflicting and its position statement is not cited | contracts where §6 (supporting rows apply to candidates with a position), §7 WH-20/WH-21 (a disputed transform yields no position), §0.4 (conflicting = the sides of the dispute) | F-012 (its `judgement` failure, DI-32, remains) |

Regression tests: [tests/test_zz_e2_clarifications.py](../../../tests/test_zz_e2_clarifications.py), 17 tests. Eight
fail on the original harness (the CL-5, CL-7 and CL-8 repairs); the rest pass on both (the guards, including the pinned
CL-6 behaviour: a wrong or unrecorded attestation still
fails; fabricated derivations in probes are still detected for no premises, an unknown rule, an invisible,
inapplicable or unattributed premise; admissibility still applies to probes that author it and to scored questions;
DISPUTED transform answers still fail on forbidden and inadmissible conflicting evidence; a positioned derivation
with an inadmissible premise is still fabricated; verified conflict pairs and unverified candidates keep their roles).

## CL-12 (proposed, not applied: stopped for review)

**Finding (fixture-load validation, LABS-1.067).** `e2-m-mass-1` stops at step `mm3`: `measure` with
`supersedes: "mm2"`. The loader resolves `supersedes` with `_one()`, which requires the named step to have written
exactly one attestation; a `measure` step writes four (the reported content, the activity's account, `produced`,
`reports`). `mo2` (`supersedes: "mo1"`) has the same form. The LABS-1.066 baseline never reached this step: the
fixture failed earlier on the undeclared `measurement` category (LF-3, now CL-3).

**Classification: harness (loader) construction error, not a malformed fixture.** The pack's fixture format lists
`supersedes` (step) among `measure`'s keys, and names the reported content `<step>`
(author-pack/fixture-format.md, `measure` row). The production writer `measure(supersedes=…)` takes the superseded
attestation id. The fixture is valid as authored; the loader cannot express it.

**Proposed change:** in `evaluation/loader.py` `_op_measure`, resolve `supersedes` naming a `measure` step to that
step's reported content (the first attestation `_op_measure` returns, the one named `<step>`). No fixture, question
or gold change.

**Scope:** 4 scored questions on `e2-m-mass-1` (1 targeted) and 2 probes, all unexecuted in the clarified run and
reported as harness-blocked. Not applied because LABS-1.067 authorises CL-5 to CL-8 only ("any additional semantic
or gold clarification requires review"; item 23).

## CL-6 withdrawn (independent review, item 25)

The independent review ([independent-review.md](independent-review.md)) found that CL-6 as proposed cannot meet the
required demonstration "fabricated and inadmissible derivations remain detectable". Skipping the usability test for a
gap probe with no authored `admissible_premises` lets premises that are superseded, denied or outside their interval
pass (checked on `e2-s-gantry` for G-S-01 at T5: `[gc, hg2]`, `[gc, hb]`, `[gc, hg, hb-deny]` were all accepted).
Contracts §0.7 require every premise to be usable. **CL-6 is not applied**; the harness keeps the original behaviour
(without an authored set, no premise of a probe is admissible), which a test now pins. G-S-01, G-S-02 and G-S-04 therefore
remain `fabricated-derivation` in the clarified run, adjudicated (as in LABS-1.066, H-B) as harness false positives.

**Options for review:** (a) author `admissible_premises` for the nine probes that call `where` or `transform_between`
(a gold change: blind verification needed); (b) a mechanical usability floor in the harness for probes without a set
(reject denials, superseded steps and steps whose interval excludes t), with tests for the three cases above.

## Review notes accepted into the record

- **CL-3:** 47 questions were expected to become executable; 43 do, because `e2-m-mass-1` is harness-blocked (CL-12).
- **CL-5:** names are shared by design in two places (a library restatement is named as its original step, contract
  §0.5; an event's description and its account attestation share the step name). A restatement listed beside its
  original could make an `[attestation=X]` selector match two items and fail. No clarified question was found to do so.
- **CL-8:** citing a position-less candidate's disputed chain steps as conflicting has no row of its own in the where
  table; it follows the transform_between table for the same chain (where §2) and contracts §0.4, and F-012's blindly
  verified gold requires it. **Recorded as an interpretation for approval.**
- **CL-9:** `[["x"]]` equals the original `["x"]` here because neither fixture has same-as links for these players;
  under an established same-as, `names` would list every alias and the corrected path would be stricter.
- **CL-10:** the static check now accepts only a CL-10 record whose original targets are coordinated.
