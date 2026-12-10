"""LABS-1.078: build or verify the freeze of evaluator revision e2-r2 (benchmark/e2/FREEZE-r2.json).

    python3 -I scripts/e2r2_freeze.py verify <checkout root> [<manifest>]
    python3 -I scripts/e2r2_freeze.py build <checkout root> <evaluator commit>     # prints the manifest

The r2 freeze fixes the revision's own files (`evaluation/e2r2/*.py`, the overlay `benchmark/e2/revisions/r2/*`, its
self-test, its corrected specification and isolated review) and states its relationship to r1: the r1 manifest's own
hash. Verification also runs the r1 verification (which runs the final freeze's) and the supplemental freeze's, so an
r2 verification fails whenever any earlier freeze would. Prints a JSON report; exits 1 on any difference.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OWN = {"evaluator_r2": ["evaluation/e2r2/**/*.py"], "overlay_r2": ["benchmark/e2/revisions/r2/**/*"],
       "selftest_r2": ["tests/test_zz_e2r2.py"],
       "tools_r2": ["scripts/e2r2_null_equivalence.py", "scripts/e2r2_compare.py"],
       # the verifiers this verification runs (implementation review D-6): no earlier manifest fixes them
       "verifiers": ["scripts/e2r2_freeze.py", "scripts/e2r1_freeze.py", "scripts/e2_freeze_verify.py"],
       "specification_r2": ["docs/stage-e/labs-1078/e2-r2/specification.md", "docs/stage-e/labs-1078/e2-r2/spec-review.md"]}
R1 = "benchmark/e2/FREEZE-r1.json"
E2S = "benchmark/e2s/FREEZE.json"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def own_files(root):
    return {g: {str(p.relative_to(root)): sha(p) for pat in pats for p in sorted(root.glob(pat)) if p.is_file()
                and "__pycache__" not in p.parts} for g, pats in OWN.items()}


def build(root, commit):
    root = Path(root)
    return {
        "about": "LABS-1.078 freeze of evaluator revision e2-r2: a separately versioned revision of e2-r1 (evidence "
                 "extraction R-1 to R-7, documented refusals R-8, conformance transitions R-9 gated by ancestry). It "
                 "adds evaluation/e2r2, the overlay benchmark/e2/revisions/r2, its self-test and specification, and "
                 "changes no file of any earlier freeze.",
        "revision": "e2-r2", "evaluator_commit": commit,
        "derived_from": {"manifest": R1, "manifest_sha256": sha(root / R1), "supplemental_manifest": E2S,
                         "supplemental_manifest_sha256": sha(root / E2S)},
        "specification": "docs/stage-e/labs-1078/e2-r2/specification.md",
        "unchanged": "every question, fixture, gold value, evidence requirement and threshold; the frozen evaluators "
                     "e2 and e2-r1; every historical result",
        "files": own_files(root)}


def verify(root, manifest=None):
    root = Path(root)
    m = json.loads(Path(manifest or root / "benchmark/e2/FREEZE-r2.json").read_text())
    bad = []
    for k, f in (("manifest_sha256", R1), ("supplemental_manifest_sha256", E2S)):
        if sha(root / f) != m["derived_from"][k]:
            bad.append({"file": f, "why": "an earlier freeze manifest changed"})
    now = own_files(root)
    for g, files in m["files"].items():
        for f in sorted(set(now.get(g, {})) - set(files)):
            bad.append({"group": g, "file": f, "why": "present but not in the freeze"})
        for f, d in files.items():
            if now.get(g, {}).get(f) != d:
                bad.append({"group": g, "file": f, "why": "missing" if f not in now.get(g, {}) else "changed"})
    for cmd, what in (([str(root / "scripts/e2r1_freeze.py"), "verify", str(root)], R1),
                      ([str(root / "scripts/e2_freeze_verify.py"), str(root), E2S], E2S)):
        p = subprocess.run([sys.executable, "-I", *cmd], capture_output=True, text=True)
        if p.returncode != 0:
            bad.append({"file": what, "why": "an earlier freeze does not verify", "detail": p.stdout[-400:]})
    n = sum(len(v) for v in m["files"].values())
    report = {"revision": m["revision"], "files": n, "differences": len(bad), "bad": bad, "ok": not bad}
    print(json.dumps(report, indent=1))
    return 0 if not bad else 1


if __name__ == "__main__":
    if sys.argv[1] == "build":
        print(json.dumps(build(sys.argv[2], sys.argv[3]), indent=1))
    else:
        sys.exit(verify(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
