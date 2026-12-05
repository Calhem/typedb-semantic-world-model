# DI-35 / DI-36 regression records (LABS-1.075)

One directory per production part, named `<part>-<revision>`, each produced by `scripts/gate.sh <rev> <part>` against
the previous part's record (35-A is compared with the DI-28 merge, `4c4143f`, whose E2 results are in
`../di28-causal/regression/e2/3826195/` and whose sweep is `../di28-causal/regression/3826195/sweep/`).

Each gate runs, in this order: the focused test files of the part and the causal test files on both query paths
(`WM_SELECTIVE=1` and `0`); the causal sweep (`probes/di28_causal_sweep.py`, every causal reader over every E2 and e2s
fixture at every boundary time, both paths); E1 (original and revised); the diagnostics; freeze verification of the
three E2 freezes; the frozen E2 and e2s corpora under evaluator revision e2-r1; freeze verification again.

Files per part: `status.txt` (the gate log), `focus-summary.txt`, `sweep-causal-<rev>.json.gz`, `attr-sweep.json`
(`scripts/attr_part.py`: every changed sweep answer, field by field, with its attribution; an answer that matches no
rule of the part is `UNEXPLAINED` and fails the gate), `dx.json`, `e1/`, `e2/`, `e2s/`, `e2-vs-di28.txt` or
`e2-vs-<previous part>.txt` (`scripts/compare_e2.py`).

**Attestation ids are not stable between builds.** An attestation written without a fixture id (for example a
describes link written by a helper) gets a random id (`model.py`, `uuid4`). Every gate builds fresh databases, so such
ids differ from run to run at the same revision (checked: two loads of `e2-sup-pumphall-causes` at `e435d5b` give
different `lifted_via` support ids). `attr_part.py` normalises them; such answers are reported as `build-id`.

## 35-A (`e435d5b`): causal claims judged timelessly

| Check | Result |
|---|---|
| focused tests (35-A file, causal files, decision and evidence-role tests) | 205 passed, both paths |
| causal sweep | 5,388 answers, path agreement 5,388/5,388; 22 changed: 12 SD-CAU-7 (timeless claim judgement), 10 build-id; 0 unexplained |
| E1 | original 267/272, revised 272/272 (unchanged from DI-28) |
| diagnostics | unchanged except DX-9, which differs only by build ids |
| freezes | verified before and after (FREEZE-final, e2s FREEZE, FREEZE-r1) |
| E2 (192) | 178 → **179**: C-007 gained (targeted; `cc-sleet` cited); nothing lost; forbidden citations unchanged (X-024 only); fabricated 0 |
| e2s (29) | 19 → 19, no question changed |

The 12 SD-CAU-7 sweep changes are all `causes_of(o-frost)` in `e2-c-plant`: `cc-sleet` is attested for [T20, T22) and
was judged "not yet effective" before T20 and "denied" after T22; it is now accepted at every t (the C-007 correction).

**C-029 (untargeted): incorrect → execution-error.** C-029 asks `changes` for the inverted window T7 to T3 and expects
the documented refusal `{refused: true}` (SD-CAU-8). Before 35-A the reader answered with no transitions (incorrect);
it now refuses with a `ValueError`, as SD-CAU-8 decides. The frozen evaluator (e2-r1) lists no documented refusal for the
`changes` template (`evaluation/e2/readers.py`), so it scores any exception as an execution error. The library is
correct against the approved contract; the evaluator cannot score this refusal. Recorded as evaluator finding **EF-4**
(proposed for the next evaluator revision, with EF-1 and EF-3); the frozen evaluator is not changed. Correctness is
unchanged (C-029 was not correct before and is not now); the failure category changes.

## 35-B (`e44e06a`): `accepted_change` from world-state transitions

The gate ran at `bb460a0`. One focused test failed there on both paths (`test_h_b1_events`): it, and
`test_k_d1_mechanical` (not then in the focused set; it is now), expected the old rule, under which fitting bearing-3 in
the gearbox world (UNKNOWN to held) was an accepted change. LABS-1.075 item 37 decides it is not. Both tests were
updated, citing the decision, and the commit amended to `e44e06a`; source, evaluator, benchmark and probes are identical
to `bb460a0` (checked with `git diff`), so the sweep, E1, diagnostics and E2 results below stand for `e44e06a`. The
focused tests were rerun at `e44e06a`: 241 passed on both paths.

| Check | Result |
|---|---|
| focused tests | 241 passed, both paths (at `e44e06a`) |
| causal sweep (against 35-A) | 5,388 answers, path agreement 5,388/5,388; 730 changed: 612 the additive `transitions` field only, 108 `accepted_change` changed with it (each checked against the new transitions: true exactly when one is a timing-consistent world-state transition complete by t), 10 build-id; 0 unexplained |
| E1 | original 267/272, revised 272/272 (unchanged) |
| diagnostics | DX-14 no longer reproduced (`accepted_change` false for UNKNOWN to held); the rest unchanged |
| freezes | verified before and after |
| E2 (192) | 179 → **181**: C-012 and C-013 gained (both targeted); nothing lost; forbidden citations unchanged; fabricated 0 |
| e2s (29) | 19 → **20**: SU-C-09 gained (targeted); nothing lost |

**C-013, evidence (separate from correctness).** Correct, but supporting recall stays 0.667 (unchanged): `att-crack`,
the assertion from T14 that establishes the delayed change, is not cited. The frozen evaluator takes `effects_of`
evidence from the claim and the judged states at the event's start and end (T10, T11), where the denial holds; it does
not read `transitions`, which carries no support ids yet. Recorded for the DI-29 provenance plan and the proposed
evaluator revision; not changed here.
