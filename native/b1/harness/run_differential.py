"""The whole differential test, one fixture at a time: load, record the production answers, ask natively, compare, drop.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 \\
        python3 native/b1/harness/run_differential.py [--source asked,judged,generated] [--limit N] [ID ...]

One database at a time, because every open database keeps about 9 MB on the server whatever is asked of it.
Writes results/differential.json (the merged record) and returns non-zero on any difference or error."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
B1 = ROOT / "native/b1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--source", default="asked,judged,generated")
    ap.add_argument("--limit")
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--all-queries", action="store_true")
    ap.add_argument("--out", default="differential")
    a = ap.parse_args()
    ids = a.ids or sorted(p.stem for d in ("benchmark/e1/fixtures", "benchmark/e2/fixtures", "benchmark/e2s/fixtures",
                                           "native/fixtures") for p in (ROOT / d).glob("*.json"))
    uv = ["uv", "run", "--offline", "python"]
    merged = {"summary": {}, "fixtures": {}, "different": [], "errors": [], "failed": []}
    times = []
    for i in ids:
        for cmd in (uv + ["native/b1/harness/databases.py", i], uv + ["native/b1/harness/questions.py", i],
                    [sys.executable, "native/b1/harness/differential.py", i, "--source", a.source, "--out", "one"]
                    + (["--detail"] if a.detail else []) + (["--all-queries"] if a.all_queries else [])
                    + (["--limit", a.limit] if a.limit else [])):
            r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            if r.returncode and "differential.py" not in cmd[1] or "server down" in r.stderr:
                merged["failed"].append({"fixture": i, "step": Path(cmd[-2] if "one" in cmd else cmd[-2]).name, "message": r.stderr[-600:]})
                print(i, "FAILED", r.stderr[-300:], flush=True)
                break
        else:
            one = json.loads((B1 / "results/one.json").read_text())
            for k in ("different", "errors"):
                merged[k] += one[k]
            merged["fixtures"].update(one["fixtures"])
            times += one["ms"]
            print(i, one["fixtures"].get(i), one["summary"]["ms"], flush=True)
        subprocess.run(uv + ["native/b1/harness/databases.py", "--drop", i], cwd=ROOT, capture_output=True)
    (B1 / "results/one.json").unlink(missing_ok=True)
    times.sort()
    n = sum(f["questions"] for f in merged["fixtures"].values())
    pct = lambda p: times[int(p * (len(times) - 1))] if times else None      # noqa: E731
    merged["summary"] = {"fixtures": len(merged["fixtures"]), "questions": n, "different": len(merged["different"]),
                         "errors": len(merged["errors"]), "failed": len(merged["failed"]),
                         "equal": n - len(merged["different"]) - len(merged["errors"]),
                         "ms": {"p50": pct(.5), "p95": pct(.95), "max": pct(1)}}
    (B1 / f"results/{a.out}.json").write_text(json.dumps(merged, indent=1) + "\n")
    print(json.dumps(merged["summary"]))
    return bool(merged["different"] or merged["errors"] or merged["failed"])


if __name__ == "__main__":
    sys.exit(main())
