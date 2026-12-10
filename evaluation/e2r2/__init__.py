"""Stage E2 evaluator revision e2-r2 (LABS-1.077 specification, LABS-1.078 implementation): a separately versioned
revision of e2-r1. The frozen packages `evaluation/e2` and `evaluation/e2r1` are imported and never changed; this
package adds only what r2 changes, and its manifest (benchmark/e2/FREEZE-r2.json) fixes it and the hashes of the
earlier manifests. The specification is docs/stage-e/labs-1078/e2-r2/specification.md (the LABS-1.077 specification as
corrected after its isolated review, docs/stage-e/labs-1078/e2-r2/spec-review.md).

What r2 changes, and nothing else (P1: only how answers are read):
- evidence extraction, rules R-1 to R-7 (evidence.py), each falling back to the r1 extraction when its field is absent or malformed;
- the documented refusals of R-8 (readers.py), only where the evaluated revision provides their exception classes;
- the transitions of gap probes into conformance checks of R-9 (check.py, benchmark/e2/revisions/r2/), applied only on
  revisions where the capability is implemented; r1's own transitions are gated the same way.

Every r2 result also records the r1 outcome of the same answers and attributes each difference to one rule (score.py).
Questions, gold, fixtures, thresholds and historical results are those of the final freeze.
"""

REVISION = "e2-r2"
DERIVED_FROM = {"revision": "e2-r1", "manifest": "benchmark/e2/FREEZE-r1.json",
                "freeze": "benchmark/e2/FREEZE-final.json", "freeze_commit": "f183dde",
                "corpus_sha256": "c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310"}
