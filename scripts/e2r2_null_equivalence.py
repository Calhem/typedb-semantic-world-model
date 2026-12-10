"""LABS-1.078: with no rule switched on, the r2 extraction equals the recorded frozen extraction, on every step answer
of the given result files (results.json or results.json.gz). Compares extraction only: no r2 outcome is computed.

    uv run --offline python -I scripts/e2r2_null_equivalence.py <checkout root> <results file> [...]
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
sys.path.insert(0, str(Path(sys.argv[1]) / "src"))

from evaluation.e2.evidence import as_lists  # noqa: E402
from evaluation.e2r2.evidence import extract  # noqa: E402

steps = diff = 0
for f in sys.argv[2:]:
    data = json.load(gzip.open(f) if f.endswith(".gz") else open(f))
    for r in data["results"]:
        for st in r.get("steps") or []:
            ans = st.get("answer")
            if "answer" not in st or "cited" not in st or (isinstance(ans, dict) and ans.get("refused") is True):
                continue
            if st["reader"].startswith("selftest"):
                continue
            steps += 1
            got = as_lists(extract(st["reader"], ans, frozenset()))
            if got != st["cited"]:
                diff += 1
                print(f"DIFF {f} {r['id']} {st['step']}")
print(json.dumps({"files": len(sys.argv) - 2, "steps": steps, "differences": diff}))
sys.exit(1 if diff else 0)
