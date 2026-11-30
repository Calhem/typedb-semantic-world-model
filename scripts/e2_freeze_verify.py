"""LABS-1.066: verify a checkout against the E2 freeze record (benchmark/e2/FREEZE.json).

    python3 -I scripts/e2_freeze_verify.py <checkout root> [<FREEZE.json>]

Recomputes the SHA-256 of every file the freeze lists, and the corpus hash the freeze records (SHA-256 of the lines
"<path>:<sha256>\n" over every group, groups and paths sorted: the method used at the freeze, LABS-1.065). It also
checks that each group's file set is exactly what the freeze lists (no file added or removed in a listed directory).
Prints a JSON report; exits 1 on any difference.
"""
import hashlib
import json
import sys
from pathlib import Path

GLOBS = {                                  # the file sets the freeze was built from (LABS-1.065)
    "fixtures": ["benchmark/e2/fixtures/*.json"],
    "questions": ["benchmark/e2/questions/*.jsonl"],
    "calculations": ["benchmark/e2/calc/**/*.md"],
    "verification": ["benchmark/e2/verification/status.json", "benchmark/e2/verification/*/resolutions.jsonl"],
    "coverage_and_coordination": ["benchmark/e2/spec/coverage-matrix.md", "benchmark/e2/authoring/coordination.json",
                                  "benchmark/e2/authoring/quarantined.jsonl",
                                  "benchmark/e2/authoring/desirability.jsonl"],
    "author_pack_v1_1": ["benchmark/e2/author-pack/*"],
    "evaluation_configuration": ["benchmark/e2/spec/blocked.json", "benchmark/e2/spec/reader-contracts.md",
                                 "evaluation/loader.py", "evaluation/e2/*.py"],
    # LABS-1.067: the clarified freeze (FREEZE-clarified.json) also fixes the record of its corpus changes
    "clarification_record": ["benchmark/e2/clarified/corpus-changes.jsonl"],
    # LABS-1.068: the final freeze (FREEZE-final.json) also fixes the record of the final corpus changes
    "clarification_record_final": ["benchmark/e2/clarified/corpus-changes-final.jsonl"],
    # LABS-1.068: the supplemental corpus freeze (benchmark/e2s/FREEZE.json)
    "e2s_fixtures": ["benchmark/e2s/fixtures/*.json"],
    "e2s_questions": ["benchmark/e2s/questions/*.jsonl"],
    "e2s_calculations": ["benchmark/e2s/calc/*.md"],
    "e2s_author_pack_v1_2": ["benchmark/e2s/author-pack/*"],
    "e2s_authoring_and_verification": ["benchmark/e2s/authoring/*/*", "benchmark/e2s/verification/*",
                                       "benchmark/e2s/assembly-log.json"],
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(root, freeze_path=None):
    root = Path(root)
    fp = Path(freeze_path) if freeze_path else root / "benchmark/e2/FREEZE.json"
    if not fp.is_absolute() and not fp.exists():
        fp = root / fp                                     # LABS-1.067: a manifest path relative to the checkout
    freeze = json.loads(fp.read_text())
    bad, n = [], 0
    for group, files in freeze["files"].items():
        present = {str(p.relative_to(root)) for g in GLOBS[group] for p in root.glob(g) if p.is_file()}
        for extra in sorted(present - set(files)):
            bad.append({"group": group, "file": extra, "why": "present but not in the freeze"})
        for f, d in files.items():
            n += 1
            p = root / f
            if not p.exists():
                bad.append({"group": group, "file": f, "why": "missing"})
            elif sha(p) != d:
                bad.append({"group": group, "file": f, "why": "hash differs", "frozen": d, "now": sha(p)})
    whole = hashlib.sha256("".join(f"{p}:{d}\n" for g in sorted(freeze["files"])
                                   for p, d in sorted(freeze["files"][g].items())).encode()).hexdigest()
    now = hashlib.sha256("".join(f"{p}:{sha(root / p) if (root / p).exists() else 'missing'}\n"
                                 for g in sorted(freeze["files"])
                                 for p in sorted(freeze["files"][g])).encode()).hexdigest()
    out = {"files": n, "differences": bad, "recorded_corpus_sha256": freeze["corpus_sha256"],
           "manifest_corpus_sha256": whole, "checkout_corpus_sha256": now,
           "ok": not bad and whole == now == freeze["corpus_sha256"]}
    print(json.dumps(out, indent=1))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
