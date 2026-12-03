"""Stage E2 evaluator revision e2-r1 (LABS-1.072, EF-2 option A): a separately versioned revision of the final frozen
evaluator (`evaluation/e2`, final freeze f183dde, benchmark/e2/FREEZE-final.json). The frozen package is imported and
never changed; this package adds only what the revision changes, and its own manifest
(benchmark/e2/FREEZE-r1.json) fixes it together with the frozen files it uses.

What r1 changes, and nothing else:
1. **Probe value comparison is total and type-sensitive** (`score.probe_value_equal`). The frozen probe tested
   `returned in accept`, which raises on a dict or list (EF-2) and lets `True` equal `1`. r1 compares every JSON value
   (None, bool, number, string, list, dict) without coercion and never raises; a malformed probe specification is a
   `probe-spec-error` result, never a crash.
2. **Two gap probes become conformance checks** (class K, benchmark/e2/revisions/r1/). G-S-04 (SD-SPA-1, the chain
   tolerance) and G-S-05 (SD-SPA-2, the identity basis) probed approved capabilities that DI-32/DI-38 implemented. r1
   retires them from its probe schedule (their frozen definitions are unchanged and stay in the frozen corpus) and adds
   K-S-04 and K-S-05, scored like class H questions but reported apart: a conformance result is never counted as a
   probe pass, nor in the 192 scored questions. The transition is registered in transitions.json.
3. The checker's list of approved-but-unimplemented answer paths omits SD-SPA-1 and SD-SPA-2 (implemented by DI-32),
   so that only the conformance checks, which need them, may expect them.

Scored questions (classes A and H), their expected answers, evidence requirements, fixtures, gold and the acceptance
thresholds are those of the final freeze, scored by the frozen code.
"""

REVISION = "e2-r1"
DERIVED_FROM = {"freeze": "benchmark/e2/FREEZE-final.json", "freeze_commit": "f183dde",
                "corpus_sha256": "c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310"}
