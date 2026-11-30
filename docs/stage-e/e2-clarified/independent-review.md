# Independent review: E2 clarification (LABS-1.067), `git diff 1fef474 HEAD` on feature/stage-e2-clarified

Scope: corpus diff, harness diff (evaluation/e2), tests/test_zz_e2_clarifications.py, uncommitted scripts and
fixture-load JSON. Read-only. No pytest, no database, no Docker. One in-memory replay (stdin script, `.venv/bin/python -I`,
no files written): the recorded baseline answers (results/baseline-1da2020/raw.jsonl) rescored with the old harness
(source from `git show 1fef474:`) and the new one, with an identity name map (so questions whose answers carry
generated `att:` ids are only partly checked).

No production code, schema or ontology changed (`git diff --stat 1fef474 HEAD -- src schema ontology` is empty).

## Findings, by severity

### F1 (HIGH, should block or get an explicit owner decision): CL-6 stops detecting inadmissible derivations in the 9 G probes
`evaluation/e2/score.py:102` turns off the usability test for any class-G question with no `admissible_premises`. That
covers all 9 probes that call `where`/`transform_between` (G-F-01, -02, -04, -06; G-S-01, -02, -04, -05; G-X-03). What still
runs is the rule, premise-present, visibility (world lineage), applicability (content type) and convention tests.
Contract 0.7 says a premise is admissible only when it is *visible, usable and applicable*, and usability covers
acceptance, supersession, interval and denial. None of that is checked now.

Demonstration (in memory, real gantry fixture, question G-S-01, t = T5): `fabricated()` returns no failure for
premises `[gc, hg2]` (hg2 holds only from T10), `[gc, hb]` (hb is superseded by hb-fix and denied by an accepted
hb-deny), and `[gc, hg, hb-deny]` (a denial; its type is frame-transform, so the applicability test passes).

This matches the register's CL-6 option text, but it does not meet the owner's required demonstration: "fabricated
and inadmissible derivations still detectable". The tests parametrise only rule, no-premises, visibility,
applicability and unattributed cases (test file, `test_fabricated_derivations_in_probes_are_still_detected`). There is
no usability case, and no test or disclosure records that such cases now pass.

Practical risk: G-F-02, G-F-06 (e2-f-workshop, which has a positioned-in denial and a corrected transform) and G-X-03
run for the first time in the clarified run, so nobody has checked their derivations yet.
Remedy: either (a) the register's alternative, authoring `admissible_premises` for the 9 probes (a gold change, so it
needs approval and blind verification), or (b) for G probes without a set, keep a mechanical usability floor: reject
denials (polarity false), steps superseded by a `correct`/`end` visible at the probe's `as_of`, and steps whose
interval excludes `t`. Add tests for hg2, hb and hb-deny either way.

### F2 (MEDIUM, disclose before the freeze): e2-m-mass-1 is still unloadable, so CL-3's scope is overstated
The fixture-load check (docs/stage-e/e2-clarified/fixture-load.json) shows e2-m-mass-1 stops at step mm3: `measure`
with `supersedes: mm2` meets `_one()` (evaluation/loader.py, `_one`), which requires a single attestation, while
`_op_measure` records 4. **The implementer's classification is correct: this is a harness limitation, not a fixture
error.**
- author-pack/fixture-format.md:107 lists `supersedes (step)` on `measure` with no restriction, and names a measure
  step's reported content `<step>`.
- The writer (`src/worldmodel/qualities.py` measure docstring) takes "the attestation id of an earlier reported
  content".

So the fixture is valid under the pack, and the loader cannot express it.

A second instance follows: e2-m-mass-1.json:189 `mo2` has `supersedes: mo1`, which will fail in the same way once
mm3 passes.

Correct loader fix (not authorised; the proposed CL-12): in `_op_measure`, resolve `supersedes` to the superseded
step's reported-content attestation, not through `_one`:
- if the target step's op is `measure`, use `L.written[target][0]` (`_op_measure` already puts `r["content"]`
  first, and names.py names it `<step>`). More robust: select the id whose record kind is `has-quality`, or, since
  `measure` is called with `id=s["id"]`, the target step id itself, checking it is in `L.written[target]`;
- otherwise keep `_one()` (for example a plain `attest` of has-quality);
- refuse a target that is neither.

Effect today: 4 scored H questions and 2 G probes on e2-m-mass-1 remain unexecuted. The register's "47 scored
questions become executable" is really 43. The CL-3 record for e2-m-mass-1 ("affected: every question and probe")
should say "still harness-blocked (CL-12)".

### F3 (LOW to MEDIUM): CL-8 borrows a row the where table does not have
`evaluation/e2/evidence.py:209-216`: a verified, position-less, unpaired candidate cites only its disputed chain steps
as **conflicting** (with `disputed is not False`, so a missing flag also counts) and does not cite its position
statement.
- Not citing `position_support` is exact: the where §6 supporting row applies only when "x not None", and the
  conflicting rows name only verified pairs and `search.inconsistent`.
- Citing disputed chain steps has no row in where §6. It is imported from the transform_between §6 disputed-chain
  row, which is itself [D].

It is justified in substance:
- where §2 says `candidates[*].chain` is "as TB";
- common 0.4 defines conflicting as the sides of the dispute that made the answer DISPUTED;
- the blind-authored F-012 gold requires `rf-room-arm-a`, the disputed chain step, as conflicting evidence. Without
  this rule F-012 would fail missing-conflict-evidence.

It is still an interpretation. Record it as a P-item beside P-WH-1 (or in the clarification record) so that it is
approved and not implicit. `dv_where` (readers.py:94) matches WH-20/21 and `dv_transform`. The replay confirms F-012
keeps its genuine `incorrect` (judgement, DI-32) and loses only the two extractor artefacts.

### F4 (LOW): CL-5 name mapping is many-to-one in two places
`score.by_name` (score.py:136) maps answer values only, and only ids the fixture recorded. Generated `att:` ids cannot
collide with entity or step ids, and attestations written with `id=sid` map to themselves. A wrong answer can pass
only through the deliberate shared names:
- (a) a library restatement (move/destroy) is named after the restated step X (contract 0.5, E1 C3), so an answer
  giving the restatement where X is expected passes. That is by design; its different end time is still compared
  wherever gold asks for it;
- (b) an event description's id equals its step id, and its occurrence-interval attestation is also named `<step>`,
  so an answer giving the account attestation where the description id is expected, or the reverse, would pass.

There is one opposite risk: with a restatement present, a `[attestation=X]` selector can match two items and raise
PathError, a spurious `incorrect`. No current M fixture uses move/destroy on measured content, so this is low.
Recommend one sentence in the CL-5 record that documents (a) and (b).

### F5 (LOW): CL-9 is exact for this corpus; one general caveat
The stored labels are confirmed in two ways:
- in the recorded baseline answers: X-009 roles keys `event:actor`, `event:patient`; X-019/020/022 keys
  `official-act:official`, `official-act:office`, `official-act:office-context`;
- in the writers: `account` defaults to `type="event"` (dynamics.py `account`); `act_in_office` stores `official`
  under the `official-act` type (organisation.py:215-220; profile `opens=("official-act:official",)`).

`resolved.players[*].names == [["x"]]` means "exactly one player, whose identity class has exactly the name x". The
original bare `["x"]` meant exactly one player x. These are equivalent here because e2-x-plant-1 and e2-x-proc-1 hold no
same-as, so every `names` list has one item.

Caveat: under an established same-as, `names` lists every class member, and `[["x"]]` would then be stricter than
the original intent. Not applicable to the 9 questions.

The plan structure, parameters and other expected fields are unchanged. The audit script checks that each change has
the same role and the same players.

### F6 (LOW): corpus check trusts the register
scripts/e2_corpus_check.py:121-161 applies every `targeting metadata` record to the family target counts. Any future
record would be accepted without review, and `Counter` subtraction quietly floors at 0.

This is acceptable because scripts/e2_clarify_audit.py checks the register against the diff, but the audit script
is uncommitted. Commit it, and check that `c["original"]` is a subset of the allocation before subtracting.

### F7 (LOW): numbering
The register (docs/stage-e/e2-baseline/clarification-register.md) uses the LABS-1.066 numbers. corpus-changes.jsonl
uses the 1.067 numbers, with `was` holding the old ones, and CL-1 to CL-4 are rotated between the two. Add a one-line
mapping note to the register to avoid misreading.

## Verdicts

| Id | Verdict | Evidence |
|---|---|---|
| CL-1 | conforms | e2-c-plant.json not in the diff; record kind "no change"; fixture-load.json classes cc-sleet (step 60) implementation-blocked (DI-37); DI-37 registered with a reproduction. Its 10 H questions and 2 G probes stay blocked. |
| CL-2 | conforms | e2-f-workshop step `sa-crate`: only `start`/`until_superseded` removed; roles unchanged. Nothing supersedes or ends sa-crate, and transaction order and marks are unchanged. Every workshop question asks at t ≥ T4 (F-002 T4, F-009 T12), so timeless and "from T1" give the same answers. |
| CL-3 | conforms with a note (F2) | 5 fixtures: one `entity/category/measurement` step after the world. `add_entity` does not call the clock (model.py:572-584), so no transaction time or mark shifts. Entity ids are explicit, and generated ids are random either way. Every step referenced by questions is by id, not index. No measurement content changes. e2-m-mass-1 is still blocked by the loader (F2). |
| CL-4 | conforms | e2-xi-chain-1: `fleet-desk` declared as a social-object before s12, like harbour-office and auditor-r. The description names it as a perspective; no acceptance changed. The display name "fleet desk" is not scored. |
| CL-5 | conforms with a note (F4) | score.py:136-147 and 164, values only. Tests: a synthetic case plus a real `account` load. P-011, P-020 and P-024 rescoring not verified here (needs the run's name map). |
| CL-6 | **does not conform with the required demonstration (F1)** | score.py:99-102, 129. The valid-derivation repair works (replay: G-S-01, -02, -04 fabricated → pass; G-S-05 still fabricated). Usability-class inadmissible derivations are no longer detected in the 9 probes, and there is no test or disclosure. |
| CL-7 | conforms | evidence.py:184 now matches transform_between §6 exactly: supporting only when INFERRED; disputed steps conflicting; `search.inconsistent` conflicting; unverified steps alternative (pre-existing). Replay: only S-010, S-011, S-013 change (inadmissible-evidence → clean); nothing else in S or F moves. |
| CL-8 | conforms with a note (F3) | readers.py:94 (no derivation without a position: WH-20/21, as `dv_transform`); evidence.py:209-216. Replay: F-012 keeps `incorrect` and loses only fabricated-derivation and inadmissible-conflict-evidence. |
| CL-9 | conforms (F5 caveat) | 9 X questions, path form only; labels match the recorded answers and the writers; same players, judgement and role. |
| CL-10 | conforms with a note (F6) | X-013 `targets` only (DI-35 → DI-29); X-013 requires eff-flush (initiating claim, DI-29). DI-35 is still targeted by C-012 and C-013 (e2-c-press, loadable) and C-007 (blocked). P-024 unchanged and reported as not reliably exercised. |
| CL-11 | conforms | X-012 `justification` text only. The new text is supported by explain §2 (initiating-claim attestations "required [E] by SB B0") and §6 (D-EX-4). required_evidence was already `eff-fit-1`. |

## Tests (tests/test_zz_e2_clarifications.py) against the five required demonstrations

| Requirement | Covered? |
|---|---|
| attestation ids mapped to authored names | yes: synthetic case, wrong id still fails, unrecorded id stays raw, keys untouched, and a real `account` load through `interval` |
| evidence roles per the contracts | yes for the CL-7 table rows and the CL-8 position-less, paired and unverified cases (synthetic) |
| valid derivations not rejected | yes: CL-6 probe pass; CL-8 positioned derivation kept |
| fabricated / inadmissible still detectable | **partly**: rule, no premises, visibility, applicability and unattributed for probes; inadmissible premise for scored H. **Missing: usability for G probes (F1)**; no convention-flag case in a probe |
| genuine failures remain failures | synthetic only (forbidden and inadmissible conflict for TB). **Missing: no replay of the recorded baseline.** My in-memory replay confirms it: of 127 executed records, 113 unchanged; the changes are exactly F-012 (still incorrect), G-S-01/02/04, S-010/011/013 and the 7 CL-9 X questions. G-S-05, X-024, X-025 and every other baseline failure stay failures. P-011/020/024 are not checkable offline. |

Recommend adding a replay test over raw.jsonl: the old answers rescored by the new harness, asserting the expected
set of changes.

## Changes outside the authorisation
None in src, schema or ontology. Docs only: DI-37 and DI-38 registered with reproductions
(docs/core-0.4/deferred-issues.md, docs/stage-e/e2-clarified/repros), which registers defects and changes nothing.
scripts/e2_corpus_check.py's CL-10 handling is in scope (F6). scripts/e2_clarify_audit.py and
scripts/e2_fixture_load_check.py are uncommitted and should be committed with the freeze.
