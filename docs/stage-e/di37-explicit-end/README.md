# DI-37 validation (LABS-1.069)

Correction: `claim_cause`, `claim_effect` and `describe_occurrence` apply their until-superseded default only when no end
is given (`src/worldmodel/dynamics.py`, three lines). Pre-correction code: `a391763` (main after the evaluation merge).
Script: [validate-di37.sh](validate-di37.sh) (paths scrubbed). Outputs: [validate/](validate/).

| Check | Result |
|---|---|
| full suite, 4 configurations (WM_SELECTIVE × WM_PROFILES) | 1056 passed in each ([suite-summary](validate/suite-summary.txt)) |
| new tests `tests/test_dynamics_explicit_end.py` | 16 pass; on `a391763` the 7 defect-specific tests fail and the 9 guards pass |
| reference answers, kept database `wm-probe-pre-e-mp-u` | 106,752 identical, 0 changed ([diff](validate/diff-wm-probe-pre-e-mp-u.out.txt)) |
| reference answers, kept database `wm-probe-stage-e` | 106,752 identical, 0 changed ([diff](validate/diff-wm-probe-stage-e.out.txt)) |
| reference answers, fresh builds by each code version (writers exercised) | raw diff differs only in generated values ([raw](validate/diff-fresh.out.txt)); after normalisation, 106,752 equivalent ([normalised](validate/diff-fresh-normalised.out.txt), see below) |
| occurrence views on both kept databases | 398 views, 0 changes ([up](validate/views-up.out.txt), [stage-e](validate/views-stage-e.out.txt)) |
| E1 original | 267/272, item-for-item identical to `a391763` ([DI-37](validate/e1-original-di37.md), [pre](validate/e1-original-pre.md)) |
| E1 revised | 272/272, item-for-item identical to `a391763` ([DI-37](validate/e1-revised-di37.md), [pre](validate/e1-revised-pre.md)) |
| E2 and E1 harness suites | 148 + 21 = 169 passed |

**Fresh builds.** Each code version built the reference data into its own disposable database (`wm-probe-di37-pre`,
`wm-probe-di37-new`, both dropped). A build generates random attestation ids and records the wall-clock time of the
build, so the raw diff reports changes in `att:<hex>` ids, `recorded_at`, acceptance times and `first_recorded`.
[fresh_snapshot_compare.py](fresh_snapshot_compare.py) replaces ids by `att:*`, build times by a token, and sorts
lists. 6 answers still differed, all `compare_measurements` for `sample-12`: the two members inside a pair's reason
string appear in the opposite order (the order follows the random ids). No status, judgement, value or evidence
differs. The reference builders pass no end to the three writers, as expected, so DI-37 leaves their data unchanged.

**E1 note.** The committed `benchmark/e1/results/report.md` (20 Nov) lists ORG-011 as a wrong judgement. The current
code (both `a391763` and DI-37) reports an `UnknownRoleError` for it. That changed before this correction, by later
reader work, and is unaffected by DI-37.
