"""LABS-1.066: execute the frozen E2 corpus with the unchanged harness, keeping every raw path output.

    cd <checkout of the freeze commit>
    uv run --offline python <this script> --root . --out <dir> [harness options]

It runs `evaluation.e2.run.main` exactly as frozen (same check, worker, budget, reference limit, scoring and
report). The one addition: before each question is scored, its raw selective and full-load path outputs (every
step's parameters, answer, cited evidence, derivations, reader time, errors and traces, and the parent's
wall-clock time) are appended to `<out>/raw.jsonl`. The harness's own results.json keeps the full-load steps only
when the paths disagree; raw.jsonl keeps them always. The tee runs after the answer has arrived, outside the
budgeted wait, and passes the same arguments on unchanged, so it cannot change an answer, a score or a timing.

LABS-1.067: the tee also writes, once per scenario, the fixture-level name map and the recorded attestation ids the
harness scored with (`<out>/names.json`), so that results can be rescored offline (attribution only).
"""
import json
import sys
from pathlib import Path


def main():
    args = sys.argv[1:]
    root = Path(args[args.index("--root") + 1]).resolve()
    del args[args.index("--root"):args.index("--root") + 2]
    out = Path(args[args.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    sys.path[:0] = [str(root), str(root / "src")]
    import evaluation.e2.run as run

    raw = (out / "raw.jsonl").open("w")
    scored = run.score
    names_by_scenario = {}

    def tee(q, sel, full, names, recorded, budget, full_reason=None, fixture=None):
        raw.write(json.dumps({"id": q["id"], "scenario": q["scenario"], "selective": sel, "full": full,
                              "full_reason": full_reason}, default=str) + "\n")
        raw.flush()
        if q["scenario"] not in names_by_scenario:
            names_by_scenario[q["scenario"]] = {"names": names, "recorded": sorted(recorded or [])}
        return scored(q, sel, full, names, recorded, budget, full_reason, fixture=fixture)

    run.score = tee
    try:
        return run.main(args)
    finally:
        raw.close()
        (out / "names.json").write_text(json.dumps(names_by_scenario, indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    sys.exit(main())
