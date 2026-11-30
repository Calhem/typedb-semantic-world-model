"""LABS-1.068: write the supplemental E2 corpus freeze manifest (benchmark/e2s/FREEZE.json), independent of the
original 229 cases. Same recipe as the E2 freezes (scripts/e2_freeze_verify.py). The evaluation configuration group
is the final E2 harness (evaluation/loader.py, evaluation/e2/*.py, the contracts and the blocked list).
Verify: python3 -I scripts/e2_freeze_verify.py <root> benchmark/e2s/FREEZE.json
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e2_freeze_verify import GLOBS, sha  # noqa: E402

GROUPS = ["e2s_fixtures", "e2s_questions", "e2s_calculations", "e2s_author_pack_v1_2",
          "e2s_authoring_and_verification", "evaluation_configuration"]


def main(root="."):
    root = Path(root)
    files = {g: {str(p.relative_to(root)): sha(p) for pat in GLOBS[g] for p in sorted(root.glob(pat)) if p.is_file()}
             for g in GROUPS}
    corpus = hashlib.sha256("".join(f"{p}:{d}\n" for g in sorted(files)
                                    for p, d in sorted(files[g].items())).encode()).hexdigest()
    qs = [json.loads(x) for f in sorted((root / "benchmark/e2s/questions").glob("*.jsonl"))
          for x in f.read_text().splitlines()]
    out = {"about": "LABS-1.068 supplemental E2 corpus freeze, independent of the original 229 cases. The "
                    "supplemental freeze commit is the commit that adds this file. Results are reported separately "
                    "and never pooled into the E2 denominator.",
           "tier": "development-tier specification-conformance evaluation; procedurally isolated authoring and blind "
                   "verification; not externally independent or sealed",
           "executable_baseline": "d06316c", "author_pack": "v1.2 (benchmark/e2s/author-pack)",
           "harness": "the final E2 harness (freeze f183dde)",
           "counts": {"fixtures": len(files["e2s_fixtures"]), "scored": sum(q["class"] in ("A", "H") for q in qs),
                      "targeted": sum(bool(q.get("targets")) for q in qs if q["class"] in ("A", "H")),
                      "probes": sum(q["class"] == "G" for q in qs), "total": len(qs)},
           "corpus_sha256": corpus, "files": files}
    (root / "benchmark/e2s/FREEZE.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "files"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:2])
