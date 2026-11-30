"""LABS-1.067: fixture-load validation of the E2 corpus before a freeze. Writers only: no evaluation reader is
called and no expected answer is read.

    uv run --offline python scripts/e2_fixture_load_check.py [<fixtures dir>]      (from the checkout root)

Loads every fixture with the harness loader into a fresh database (wm-eval-*), records each step as it runs, and
drops the database again (a failed load is dropped by the loader itself). For each fixture: loaded or not, the step
count, the number of attestations written, the load time, and for a failure the step that raised, the error and
where it was raised. A failure is classified:
- `implementation-blocked`: a valid step (by the pack's fixture format and the approved contracts) that a registered
  writer defect refuses (listed in BLOCKED with its DI);
- `harness-blocked`: a valid step (by the pack's fixture format) that the evaluation harness's loader cannot express
  (listed in HARNESS_BLOCKED with its proposed correction, which is not applied without review);
- `unclassified`: any other failure, which needs review (it may be a malformed fixture or a new defect).
"""
import json
import sys
import time
import traceback
from pathlib import Path

sys.path[:0] = [".", "src"]
import evaluation.loader as ld  # noqa: E402

BLOCKED = {("e2-c-plant", "cc-sleet"): "DI-37 (claim_cause refuses an explicit end)"}
HARNESS_BLOCKED = {("e2-m-mass-1", "mm3"): "loader: `supersedes` on a measure step must name a step that wrote one "
                                          "attestation, but a measure step writes four; the pack's fixture format "
                                          "allows it (CL-12, proposed for review, not applied)"}


def main(folder="benchmark/e2/fixtures"):
    out = {}
    for f in sorted(Path(folder).glob("*.json")):
        fx = json.loads(f.read_text())
        seen = []
        orig = ld._run

        def tracking(loaded, step, _o=orig):
            seen.append(step)
            return _o(loaded, step)
        ld._run = tracking
        t0 = time.perf_counter()
        try:
            L = ld.load(str(f))
            rec = {"loaded": True, "steps": len(fx["steps"]), "steps_run": len(seen),
                   "attestations_written": sum(len(v) for v in L.written.values())}
            ld.drop(L)
        except Exception as e:
            tb = traceback.extract_tb(e.__traceback__)
            step = seen[-1] if seen else None
            sid = (step or {}).get("id")
            rec = {"loaded": False, "steps": len(fx["steps"]), "step_index": len(seen) - 1, "step": step,
                   "error": f"{type(e).__name__}: {e}",
                   "raised_in": [f"{x.filename.split('/')[-1]}:{x.lineno} {x.name}" for x in tb[-4:]],
                   "class": "implementation-blocked" if (fx["id"], sid) in BLOCKED else
                   "harness-blocked" if (fx["id"], sid) in HARNESS_BLOCKED else "unclassified",
                   "defect": BLOCKED.get((fx["id"], sid)) or HARNESS_BLOCKED.get((fx["id"], sid))}
        finally:
            ld._run = orig
        rec["load_s"] = round(time.perf_counter() - t0, 2)
        out[fx["id"]] = rec
    summary = {"fixtures": len(out), "loaded": sum(r["loaded"] for r in out.values()),
               "implementation_blocked": sorted(k for k, r in out.items() if r.get("class") == "implementation-blocked"),
               "harness_blocked": sorted(k for k, r in out.items() if r.get("class") == "harness-blocked"),
               "unclassified": sorted(k for k, r in out.items() if r.get("class") == "unclassified")}
    print(json.dumps({"summary": summary, "fixtures": out}, indent=1))
    return 0 if not summary["unclassified"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
