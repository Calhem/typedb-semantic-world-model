"""LABS-1.072: build or verify the freeze of evaluator revision e2-r1 (benchmark/e2/FREEZE-r1.json).

    python3 -I scripts/e2r1_freeze.py verify <checkout root> [<manifest>]
    python3 -I scripts/e2r1_freeze.py build <checkout root> <evaluator commit>     # prints the manifest

The r1 freeze fixes the revision's own files (`evaluation/e2r1/*.py`, the overlay `benchmark/e2/revisions/r1/*`) and
states its exact relationship to the final freeze: the final manifest's own hash, and every file of the final freeze
that r1 executes or reads (the frozen evaluator, the loader, blocked.json, the questions and fixtures), whose hashes must
equal the final freeze's. Verification also runs `scripts/e2_freeze_verify.py` against the final freeze, so an r1
verification fails whenever the final freeze would. Prints a JSON report; exits 1 on any difference.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OWN = {"evaluator_r1": ["evaluation/e2r1/*.py"], "overlay_r1": ["benchmark/e2/revisions/r1/*"]}
FINAL = "benchmark/e2/FREEZE-final.json"
USED_FROM_FINAL = ("evaluation_configuration", "questions", "fixtures")   # the final freeze groups r1 executes or reads


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def own_files(root):
    return {g: {str(p.relative_to(root)): sha(p) for pat in pats for p in sorted(root.glob(pat)) if p.is_file()
                and "__pycache__" not in p.parts} for g, pats in OWN.items()}


def build(root, commit):
    root = Path(root)
    final = json.loads((root / FINAL).read_text())
    return {
        "about": "LABS-1.072 freeze of evaluator revision e2-r1 (EF-2 option A): a separately versioned revision of the "
                 "final frozen evaluator. It adds evaluation/e2r1 and the overlay benchmark/e2/revisions/r1 and changes "
                 "no file of any earlier freeze. The four earlier freezes are unchanged.",
        "revision": "e2-r1", "evaluator_commit": commit,
        "derived_from": {"manifest": FINAL, "manifest_sha256": sha(root / FINAL), "freeze_commit": "f183dde",
                         "corpus_sha256": final["corpus_sha256"]},
        "changes": ["probe value comparison total and type-sensitive; malformed probe specifications reported, not "
                    "raised (score.py)",
                    "G-S-04 and G-S-05 retired from the probe schedule, their frozen definitions unchanged; conformance "
                    "checks K-S-04 and K-S-05 added, reported apart (overlay)",
                    "SD-SPA-1 and SD-SPA-2 removed from the checker's unimplemented list (implemented by DI-32)"],
        "unchanged": "every scored question (192), every other probe (35), fixtures, gold, evidence requirements, "
                     "thresholds and the scoring of classes A and H (the frozen code)",
        "uses_from_final": {g: final["files"][g] for g in USED_FROM_FINAL},
        "files": own_files(root)}


def verify(root, manifest=None):
    root = Path(root)
    m = json.loads(Path(manifest or root / "benchmark/e2/FREEZE-r1.json").read_text())
    bad = []
    if sha(root / m["derived_from"]["manifest"]) != m["derived_from"]["manifest_sha256"]:
        bad.append({"file": m["derived_from"]["manifest"], "why": "the final freeze manifest changed"})
    final = json.loads((root / FINAL).read_text())
    for g, files in m["uses_from_final"].items():
        if files != final["files"].get(g):
            bad.append({"group": g, "why": "differs from the final freeze's record"})
        for f, d in files.items():
            if not (root / f).exists() or sha(root / f) != d:
                bad.append({"group": g, "file": f, "why": "missing" if not (root / f).exists() else "changed"})
    now = own_files(root)
    for g, files in m["files"].items():
        for f in sorted(set(now.get(g, {})) - set(files)):
            bad.append({"group": g, "file": f, "why": "present but not in the freeze"})
        for f, d in files.items():
            if now.get(g, {}).get(f) != d:
                bad.append({"group": g, "file": f, "why": "missing" if f not in now.get(g, {}) else "changed"})
    p = subprocess.run([sys.executable, "-I", str(root / "scripts/e2_freeze_verify.py"), str(root), FINAL],
                       capture_output=True, text=True)
    if p.returncode != 0:
        bad.append({"file": FINAL, "why": "the final freeze does not verify", "detail": p.stdout[-400:]})
    n = sum(len(v) for v in m["files"].values()) + sum(len(v) for v in m["uses_from_final"].values())
    report = {"revision": m["revision"], "files": n, "differences": len(bad), "bad": bad, "ok": not bad}
    print(json.dumps(report, indent=1))
    return 0 if not bad else 1


if __name__ == "__main__":
    if sys.argv[1] == "build":
        print(json.dumps(build(sys.argv[2], sys.argv[3]), indent=1))
    else:
        sys.exit(verify(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
