"""LABS-1.067: write the clarified E2 freeze manifest (benchmark/e2/FREEZE-clarified.json).

    python3 -I scripts/e2_clarified_freeze.py <checkout root>

The same file groups and corpus-hash recipe as the original freeze (LABS-1.065; scripts/e2_freeze_verify.py: SHA-256
of "<path>:<sha256>\\n" over every group, groups and paths sorted), plus the clarification record. The original
freeze (FREEZE.json, freeze commit 1da2020, corpus b98c43da...) is not changed. The clarified freeze commit is the
commit that adds FREEZE-clarified.json. Verify with: python3 -I scripts/e2_freeze_verify.py <root>
benchmark/e2/FREEZE-clarified.json
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e2_freeze_verify import GLOBS, sha  # noqa: E402


def main(root, name="FREEZE-clarified.json", about=None, previous=None):
    root = Path(root)
    original = json.loads((root / "benchmark/e2/FREEZE.json").read_text())
    files = {g: {str(p.relative_to(root)): sha(p) for pat in pats for p in sorted(root.glob(pat)) if p.is_file()}
             for g, pats in GLOBS.items()}
    files = {g: f for g, f in files.items() if f}       # a group with no files yet (an earlier freeze) is left out
    corpus = hashlib.sha256("".join(f"{p}:{d}\n" for g in sorted(files)
                                    for p, d in sorted(files[g].items())).encode()).hexdigest()
    qs = [json.loads(x) for f in sorted((root / "benchmark/e2/questions").glob("*.jsonl"))
          for x in f.read_text().splitlines()]
    scored = [q for q in qs if q["class"] in ("A", "H")]
    out = {"about": "LABS-1.067 clarified E2 corpus freeze: the original LABS-1.065 freeze with the applied "
                    "clarifications (benchmark/e2/clarified/corpus-changes.jsonl; harness corrections CL-5, CL-7, CL-8 "
                    "in evaluation/e2; CL-6 withdrawn, CL-12 not applied). The clarified freeze commit is the commit "
                    "that adds this file.",
           "tier": original["tier"],
           "executable_baseline": original["executable_baseline"],
           "original_freeze": {"commit": "1da2020", "corpus_sha256": original["corpus_sha256"],
                               "manifest": "benchmark/e2/FREEZE.json (unchanged)"},
           "author_pack": original["author_pack"],
           "counts": {"fixtures": len(files["fixtures"]), "scored": len(scored),
                      "identity_subset": sum(q.get("subset") == "identity" for q in scored),
                      "targeted": sum(bool(q.get("targets")) for q in scored),
                      "probes": sum(q["class"] == "G" for q in qs), "total": len(qs)},
           "corpus_sha256": corpus, "files": files}
    if about:
        out["about"] = about
    if previous:
        out["previous_freezes"] = previous
    (root / "benchmark/e2" / name).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "files"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
