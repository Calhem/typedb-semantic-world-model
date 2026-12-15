# Isolated implementation review: evaluator revision e2-r2

Checkout reviewed: `<worktree>` (branch `feature/e2-r2-evaluator`, HEAD `ca50d6b`; the r2 files are untracked).
Read: the corrected specification and the spec review (docs/stage-e/labs-1078/e2-r2/), reader contracts (spot checks),
the frozen `evaluation/e2` and `evaluation/e2r1`, every r2 file, the r2 overlay, the frozen questions and fixtures named
by the K-checks, and the production commits named as prerequisites (`git show`). No results/report/raw file, no
regression record and no other labs-1078 document was opened. No score was seen. Nothing in the repository was edited.

Executed: `pytest tests/test_zz_e2r2.py -k "not e2e"` (159 passed); `scripts/e2r2_freeze.py build` to a scratch manifest
and `verify` against it (ok, 14 files); three throwaway probes on synthetic answers (scratch files `probe1.py`,
`probe2.py`, `probe3.py`, not kept). Running pytest may have written `__pycache__` folders into the checkout
(excluded from the freeze).

## Verdict

**Approve with required changes.** The structure is right: frozen packages imported, never patched; templates replaced
through `dataclasses.replace` and passed to the frozen `run_plan`; every extraction rule starts from the frozen
extractor; null equivalence holds on the controls; refusal patterns are anchored and match the production messages at
their introducing commits; the five K-checks match the reviewer's derivations, the frozen probe line hashes verify, and
the evidence sets of K-C-06/07/08 are copied exactly from C-018/C-017/C-022 with identical plan steps.

Four defects must be fixed before the freeze because they make a reported number wrong or hide a failure:
D-1 (the r1 comparison keeps a stale `plan_error` after an R-8 conversion), D-2 (attribution labels ordinary
multi-rule differences `unattributed`, which would block the run spuriously), D-3 (R-2 can remove a forbidden or
inadmissible id that the answer cites in `support`), D-4 (malformed nested input raises in four rules where the frozen
extractor does not, turning a step into a harness error under r2 and corrupting the r1 comparison). D-5 (P8 ancestry
not implemented for extraction rules) and D-6 (freeze does not hash its own verifier) are also required; the rest are
minor.

**No point needs a new semantic decision.** D-3's remedy narrows R-2's applicability (a fallback); since r2 is frozen
from the specification, the narrowing needs a one-line specification amendment and an isolated re-check of that line,
not a semantic decision. D-7 is editorial (registry commit labels).

## Per-rule table

| Rule | 1. Code = spec | 2. Nothing the contracts reject is accepted | 3. Null / own readers / malformed | Controls | Defects |
|---|---|---|---|---|---|
| R-1 | Yes: literal condition (`lifted is True`, accepted, `applies is True`), established links only, shape fallback (non-empty list of dicts with `state` str and `support` list), one component per link, listing fields never read, `explain` nested causes keep r1. Unaccepted link attestations are made alternative for every lifted claim with a DI-28-shaped `lifted_via`, whatever its judgement (the spec sentence is ambiguous; harmless, alternative only) | Yes; link support ∩ unaccepted link attestation is reported `alternative-as-support` (same component) | Null and own-reader: yes. **Malformed: raises** on a non-string, non-None link attestation id (`evidence.py:56`), frozen does not | Good (N-1 variants, shapes, listing fields, same-link overlap) | D-4 |
| R-2 | Mostly: all `where` conditions present (verified, position, not paired, DISPUTED, non-empty `against`, no inconsistent chains, every step well-formed). Poses: DISPUTED, `conflicts` empty, non-empty `against`. frame_info untouched. Cross-listing with top-level `alternatives` and `incomparable` support recorded in the candidate component | **No**: `support`/`position_support` is replaced by `sides`; an id the answer cites in `support` but not in `sides` disappears, including a forbidden one (probe3: r1 `forbidden-evidence` on FORB, r2 clean, attributed to R-2). An id in a non-verified candidate's support (alternative in r1) is not cross-checked (spec scope; observation) | Null and own-reader: yes; malformed: no new raise found | Good, except no control for support ⊄ sides | D-3 |
| R-3 | Yes, slightly narrower: a side with no `status` is also excluded (spec lists only UNKNOWN, NOT_YET_KNOWN, DISPUTED) | Yes; additive; requires `for` empty, so slot tracks where another value holds are excluded; DISPUTED sides keep r1; explanations never read | Yes | Good | D-10 (doc/spec alignment of the None-status narrowing) |
| R-4 | Yes: accepted claim, `category == "world-state"`, `support` a list, own component | Yes (additive; production `support` is `after.for` / `after.against`, 265c882) | Yes | Good | — |
| R-5 | Yes: `claim_support` supporting only for `claim == "accepted"`, otherwise alternative; unaccepted attestations alternative in the same component; all `alternatives[m]` attestations alternative; cross-listed id recorded in the initiator component; nested causes r1 | Yes | Null/own: yes. **Malformed: raises** on a non-string initiator attestation id (`evidence.py:223`) | Good; malformed `alternatives` shapes untested (the fallback test deletes `alternatives`) | D-4, D-9 |
| R-6 | Yes: precedence unaccepted → alternative, overall disputed → frozen conflicting, overall NYE → frozen; otherwise a certificate's own NYE → accepted entries supporting; no own judgement → r1 | Yes (contract path is verbatim) | Null/own: yes. **Malformed: raises** on a non-string attestation in a NYE certificate under a non-NYE overall judgement (`evidence.py:243`); the frozen branch adds nothing there | Good | D-4 |
| R-7 | Yes: DISPUTED, accepted, non-empty `denies`, in a listed measurement's `disputed_by` → conflicting; unaccepted → alternative (for any status); `measurements` reader untouched | Yes | Null/own: yes. **Malformed: raises** on a non-list `disputed_by` (`evidence.py:271`) or `denies` (`:278`) | Good | D-4 |
| R-8 | Yes: three refusals, anchored patterns (verified against `dynamics.py:350`, `model.py:211-212, 225-228`, and at `c252a40`/`d1ea711`); missing class → not added (`getattr`); added refusals first; frozen refusals kept; no overlap with UNKNOWN_ROLE (separate class) or NO_SINGLE_SLOT (pattern "one-role functional constraints" absent from the half-specified message), so converting back to an execution error is what r1 records | Yes: near-miss messages, other classes, `no-declared-slot` stay errors (tested) | **r1 conversion wrong when a later step had a plan error** (stale `plan_error`, probe2: r1 failures `[execution-error, plan-error]`, true r1 `[execution-error]`). `inverted-window` is added unconditionally and listed in `refusals_available` on pre-35-A revisions (it cannot match there: no such message before e435d5b) | Missing: template/`available_refusals` with the class removed (only `_optional` is tested); stale plan_error; probe step | D-1, D-5, D-9 |
| R-9 | Yes: ancestry via `git merge-base --is-ancestor <c> HEAD`; errors other than 0/1 raise; r1's G-S-04/05 gated by 831df8f; per-revision `implemented` list feeds the checker; line hashes verified (all five recomputed here and equal); `not_applied` recorded | K-checks: see below; all justified | — | All-on / all-off only; no partial set, no test of `is_ancestor` itself | D-7, D-9 |

### K-checks (item 5)

| Check | Expected | Evidence sets | Finding |
|---|---|---|---|
| K-C-05 | `[*].attribution == ["ambiguous"]` | derived: admissible ce-unlock, deny-open, att-open-1, att-open-2; forbidden ce-shut; conflicting none | Agrees with SD-CAU-1, the reviewer's derivation and C-026 ("now": ambiguous). Fixture e2-c-yard: e-unlock has one claim (ce-unlock), the content begins at T4 (deny-open → att-open-1) and T9 (att-open-2), no rival, so no conflicting id is expected; R-4 on 29-C+ adds `after.for` of each beginning (att-open-1, att-open-2), inside the set. Note: the reviewer's "ce-unlock must not support the transition" cannot be expressed by the component-blind frozen scorer; R-4 keeps it in a separate component but nothing checks it. Implementing commit: see D-7 (442738d is a test commit; the field landed in d932e16) |
| K-C-06 | `initiated_by[*].event == ["e-tremor"]`, its `timing == "unresolved"` | C-018's, identical plan step | Correct; `timing` first appears in 3aa75d5 (verified) |
| K-C-07 | `initiated_by[*].event == ["e-jam"]`, `alternatives[*].event == ["e-kick"]`, claim `unreviewed` | C-017's, identical plan step; ce-kick forbidden (alternative role is not counted as forbidden, correctly) | Correct; registered at 6e0986e (35-C alternatives), attestations not required |
| K-C-08 | exact `attestations[*].attestation == ["ce-fill"]`, acceptance accepted, attribution unique | C-022's, identical plan step; ce-fill forbidden | Correct; `attestations` on explanations lands in 2a4475c (verified); no `claim_support` checked |
| K-X-04 | `[type=office-holding].constraint_support[*].support == [["ex-ql"]]` | derived: supporting ap-ward, aio-release; conflicting ap-ward, ap-yeo, ex-ql; nothing required | Correct shape (`_constraint_support`, model.py:1574-1586: `support` tuple of ids, one entry per applied attested constraint; ex-ss is for another office). The sets are a superset of what the frozen facts_about extractor can cite (assertions, denials, conflicts); harmless |

## Defects

**D-1 (required). R-8 conversion keeps a stale `plan_error`.** `evaluation/e2r2/score.py:51` copies every run key except
`steps`, then truncates the steps at the converted refusal (`:53-57`). If a later step of the r2 run had a plan error
(typical: it refers into the refused step), `plan_error` survives, and the frozen scorer adds `plan-error` to the r1
outcome (`evaluation/e2/score.py:266-268`). Probe2: r1 failures `[execution-error, plan-error]` instead of
`[execution-error]`; the r1/r2 difference in `plan-error` is then hidden. Fix: build `out` without `error` and
`plan_error` (`{k: v for k, v in run.items() if k not in ("steps", "error", "plan_error")}`) and set `error` only from the
conversion; optionally recompute `ms` from the kept steps. Add a control with a refused step followed by a plan error.

**D-2 (required). Attribution reports normal multi-rule changes as `unattributed`.** `score.py:104-110`: a fact that
two or more single rules each reproduce gets `"unattributed"` immediately; only facts with no reproducing rule try the
combination. When two rules each add one required id, the old recall value is removed by both single rules, so it is
`unattributed`. The repository's own combination test shows it: probe2 on the test's inputs gives
`'-supporting.recall=0.0': 'unattributed'`; `test_a_difference_two_rules_make_together_is_attributed_to_the_combination`
(tests/test_zz_e2r2.py, combination test) passes only because it does not assert that key. In a run this marks the
question unattributed and fails the blocking criterion. It is conservative (it cannot mislabel something attributed)
but it would block on a correct evaluator. Fix: collect every fact with `len(who) != 1`; take the union of the
single-attributed rules and every rule in those `who` lists; label them with that combination only if
`combined(union) == now`, else `unattributed`. Assert in the test that no value is `unattributed`.

**D-3 (required; spec amendment line, not a semantic decision). R-2 can hide cited ids, forbidden ones included.**
`evidence.py:119-132` (where) and `:146-147` (poses) replace the frozen `support_of(c)` / `support` with `position_sides`
and steps' `sides.for`. Every other rule is additive; R-2 is the only one that removes citations. If the answer's
`position_support`, an undisputed step's `support`, or a poses entry's `support` contains an id that `sides` omits, it
is no longer cited in any role. Probe3: r1 `['forbidden-evidence', 'inadmissible-conflict-evidence']`, r2 `[]`; the
change is attributed to R-2, and §4's blocking list (new forbidden id, new alternative-as-support) does not cover a
removed one. Production builds sides from the same assertions/denials (dfdbd81), so a conforming answer is unaffected;
the evaluator must not depend on that (same principle as the review's R5-a). Fix: apply R-2 to a candidate only if
`set(position_support) == set(for) | set(against)` and, for each undisputed step, `set(step.support) <= set(sides.for)`;
to a poses entry only if `set(support) == set(for) | set(against)`; otherwise r1. Add controls (forbidden id in support
only → r1 result). Also add "forbidden id or failure removed relative to r1" to the blocking list in `report.py`.

**D-4 (required). Malformed nested input raises where the frozen extractor does not.** `Ev.add` iterates a non-string
id (`_ids(5)` → TypeError). New raise sites: `evidence.py:56` (R-1 link attestation id), `:223` (R-5 initiator
attestation id), `:243` (R-6 certificate attestation id), `:271` (R-7 `disputed_by` not a list), `:278` (R-7 `denies` not
a list). All confirmed by probe1 (frozen ok, r2 TypeError). In a run the evidence call is outside the plan runner's
try (`evaluation/e2/plan.py:110`), so the question becomes a harness error under r2, and `path_as` leaves a harness error
untouched, so the "r1 outcome of the same answers" is also a harness error instead of r1's real score. Fix: add only
string ids on the new paths (`if isinstance(e["attestation"], str)`), and read `disputed_by`/`denies` only when they are
lists. Extend the malformed test with nested junk per rule (non-string ids, non-list `disputed_by`/`denies`,
non-dict `alternatives` entries), not just top-level junk.

**D-5 (required, low practical impact). P8 ancestry is not implemented for extraction rules or `inverted-window`.**
`score.py:123-130` always scores with every rule; applicability rests on field shape only, which P8 says is never the
test, and §3's "only these rules can change an outcome on a revision" is neither enforced nor recorded. I checked that
each field first appears in its stated prerequisite (position_sides dfdbd81; changes `sides` 2a4475c; effects_of
transition `support` 265c882; `claim_support` and alternatives' `attestations` c7813c4; list-shaped `lifted_via` c33c904,
an ancestor of 3826195; `disputed_by` d2a4656), so no outcome on the §3 revisions should differ today. `readers.py:18-20`
adds `inverted-window` unconditionally, so `refusals_available` reports it on pre-35-A revisions. Fix: a registry of
rule → prerequisite commit (§1 table), `active_rules = {r: is_ancestor(c)}` (R-6 always), pass that set to `score_as` and
attribution, record it in `meta`, and add `inverted-window` only when e435d5b is an ancestor. Control with a fake
`implemented`.

**D-6 (required). The freeze does not fix its own verifier.** `scripts/e2r2_freeze.py:17-19` hashes the r2 files but
not `scripts/e2r2_freeze.py`, nor the two verifiers it executes (`scripts/e2r1_freeze.py`,
`scripts/e2_freeze_verify.py`, `:63-67`); no earlier manifest hashes them either (checked FREEZE-final, FREEZE-r1, e2s
FREEZE). An edited verifier would pass silently. Otherwise verification does fail on any change to an earlier manifest,
an r2 file (changed, missing or added in a group), or an earlier freeze. Fix: add the three scripts to `OWN` (e.g.
`tools_r2`). Minor: the globs are not recursive (`evaluation/e2r2/*.py`, `revisions/r2/*`); a subpackage or data file
would escape; use `**/*`.

**D-7 (editorial; spec and registry). Two "implementing commits" are test commits.** `transitions.json` G-C-05
`production: 442738d` is "test(regression): add the causal-temporal sweep"; effects_of `attribution` was added by
`d932e16` (35-B). The spec's R-1 prerequisite `3826195` is a test commit; list-shaped `lifted_via` landed in `c33c904`.
Both are ancestors of the named commits and no §3 revision lies between them, so no schedule changes. Fix: use the
implementing commits, or name the field "first evaluated revision" in the spec and registry.

**D-8 (required by spec §4, not found).** "The r1 outcome is also compared with the historical r1 result of that
revision" is not implemented in `run.py`/`report.py`. Add the comparison (or the tool that does it) before the
retrospective, or state where it lives.

**D-9 (missing controls).**
- D-1, D-2, D-3, D-4 controls as above.
- R-8: rebuild `READERS` with the class absent (reload the module) and assert the template refusals equal the frozen
  ones and `available_refusals()` omits it; a converted refusal on a probe step gives r1's `execution-error` probe
  result. Static inventory done here: no G probe calls `changes` with t1 > t2 or `value_at` half-specified; the only G
  `holds` probe (SG-X-01) gives both roles; C-029 and X-025 are the H questions on these paths.
- R-9: a partial ancestry set (e.g. only 3aa75d5 and 6e0986e), the checker on that partial schedule, and `is_ancestor`
  against a throwaway git repo (0, 1, and error → RuntimeError); e2s corpus unchanged under an active overlay.
- R-5: malformed `alternatives` (not a list, non-dict entries, non-list attestations) with `claim_support` present.
- P8 (D-5): an extraction rule not applied when its prerequisite is not an ancestor.
Each existing negative control was checked against loosening its rule (dropping `rests`, the `established` test, the
pair exclusion, the inconsistent-chain test, the `against` requirement, the R-5 accepted guard, the R-6 NYE test, the
R-7 DISPUTED test): each would fail. The exception is D-2's combination test, which passes on the defect.

**D-10 (minor).**
- `check.py:76`: conformance rows are numbered by position in the active list, not by line of their file.
- Stale references: tests docstring cites `docs/stage-e/labs-1077/e2-r2-specification.md` and "§4"; `readers.py:3`
  cites "specification §3, R-8" (R-8 is in §1).
- R-3 excludes a side with no `status` (`evidence.py:169`), narrower than the spec text; align spec or code.
- `Ev.add` turns a dict-valued id into its keys (frozen behaviour, reached by new paths; alternative role only).

## Points needing a decision (none semantic)

| Point | Kind |
|---|---|
| D-3 narrowing of R-2 (fallback when `sides` do not account for `support`) | specification amendment line plus isolated re-check; no new semantic decision |
| D-7 registry commit labels | editorial |
| K-C-05: "ce-unlock must not support the transition" (reviewer) cannot be scored by the component-blind frozen scorer | evaluator-scope, only if the owner wants it enforced; not required by the spec |
