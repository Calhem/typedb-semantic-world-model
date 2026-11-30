# DI-37 implementation plan (LABS-1.068; for approval, not implemented)

**Defect.** Three dynamics writers refuse an explicit end: `claim_cause`, `claim_effect` and `describe_occurrence`
each set `until_superseded=True` by default whether or not an `end` is given, and `attest` refuses both
(dynamics.py 94, 107, 411). Reproduced for all three
([../e2-clarified/repros/di37_explicit_end_writers.py](../e2-clarified/repros/di37_explicit_end_writers.py)); the five
other writers with the same default already guard it (agency, organisation, mechanical, `depend`, laboratory).

## Scope (bounded)

| In | Out |
|---|---|
| the three default lines in `src/worldmodel/dynamics.py` | any reader, any schema, any other writer |
| regression tests for the three writers | the meaning of `until_superseded` or of an explicit end |
| re-running the E2 fixture-load check (writers only) | re-running the E2 corpus (a separate, approved evaluation step) |

**Change.** In each of the three writers, replace `attest.setdefault("until_superseded", True)` with the guard the other
writers use:

```python
if "end" not in attest:
    attest.setdefault("until_superseded", True)
```

Nothing else changes: with no end the claim still holds until superseded; with an explicit end it holds over
[start, end) with end basis "stated"; giving both an end and `until_superseded=True` is still refused by `attest`.

## Tests (new file `tests/test_dynamics_explicit_end.py`, both query paths)

For each of `claim_cause`, `claim_effect`, `describe_occurrence`:
1. start and end: written; end basis "stated"; the claim holds at a t inside [start, end) and not at t ≥ end.
2. start only: written; end basis "until-superseded" (the default is unchanged).
3. no interval: written; unchanged behaviour.
4. end with `until_superseded=True`: refused by `attest` (the core rule is unchanged).
5. end with `until_superseded=False` (the previous caller-side workaround): written, identical to case 1.

Plus one cross-writer test: a causal claim with an explicit end, read by `causes_of` inside and after its interval
(the claim is judged independently of valid time where SD-CAU-7 says so; the test checks only that the write succeeds
and the stored interval is the stated one, not reader semantics owned by DI-35).

## Regression checks (acceptance gates)

- Full test suite on both query paths (`WM_SELECTIVE=1/0`, `WM_PROFILES=0/1`).
- E1 original 267/272 and revised 272/272, records identical to `d06316c` (excluding timings).
- The 106,752 reference answers unchanged.
- E2 harness suite (143) passes.
- E2 writer-only fixture load: 24/24 (`e2-c-plant` loads). The E2 corpus itself is **not** re-run in this increment;
  re-running it against the corrected implementation is a separate evaluation step with its own approval.
- No schema change; `probes/src_semantics_unchanged.py` reports only the three intended lines.

## Risk

Low. The guard is identical to five existing writers. Stored data is unaffected: no existing record can have been
written with an explicit end through these writers, because every such write was refused.
