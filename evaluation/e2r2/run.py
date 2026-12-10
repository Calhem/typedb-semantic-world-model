"""Evaluator revision e2-r2: run questions and write results.json, report.md, raw.jsonl and names.json.

    cd <checkout of the production revision, with this revision's files added>
    uv run --offline python -m evaluation.e2r2.run --questions Q.jsonl [...] --fixtures DIR --out DIR
        [--budget 5] [--reference-limit 60] [--gold-commit C]

The r1 run (`evaluation.e2r1.run`) with the r2 worker (r2 reader templates), checker (the transitions active on the
evaluated revision), scoring (with the r1 outcome of the same answers and the attribution of every difference) and
summary. The budget, the reference limit and the order of the paths are the frozen code's.
"""

import argparse
import json
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from evaluation.e2.check import read_fixtures  # noqa: E402
from evaluation.e2.run import BUDGET_S, REFERENCE_LIMIT_S, QuestionProblems  # noqa: E402
from evaluation.e2r2 import DERIVED_FROM, REVISION  # noqa: E402
from evaluation.e2r2.check import active, applies, check, frozen_line_problems, read_overlay, schedule  # noqa: E402
from evaluation.e2r2.readers import available_refusals  # noqa: E402
from evaluation.e2r2.report import report_md, summarise  # noqa: E402
from evaluation.e2r2.score import active_rules, score  # noqa: E402
from evaluation.e2r2.worker import Worker  # noqa: E402


def run(question_paths, fixtures, overlay, budget=BUDGET_S, reference_limit=REFERENCE_LIMIT_S, selftest=False,
        raw=None, names_out=None):
    problems = check(question_paths, fixtures, overlay, selftest)
    if problems:
        raise QuestionProblems("; ".join(f"{f}:{n} {i}: {p}" for f, n, i, p in problems[:20]))
    by_scenario = defaultdict(list)
    for _, _, q in schedule(question_paths, overlay):
        by_scenario[q["scenario"]].append(q)
    results, workers = [], {}
    rules = active_rules()

    def scored(q, sel, full, w, reason, fx):
        if raw is not None:
            raw.write(json.dumps({"id": q["id"], "scenario": q["scenario"], "selective": sel, "full": full,
                                  "full_reason": reason}, default=str) + "\n")
            raw.flush()
        if names_out is not None and q["scenario"] not in names_out:
            names_out[q["scenario"]] = {"names": w.names if w else {}, "recorded": sorted(w.recorded or []) if w else []}
        return score(q, sel, full, w.names if w else {}, w.recorded if w else set(), budget, reason, fixture=fx,
                     rules=rules)

    for sid, qs in sorted(by_scenario.items()):
        w = Worker(fixtures[sid], selftest=selftest)
        try:
            w.start()
        except RuntimeError as e:
            for q in qs:
                results.append(scored(q, {"harness_error": f"fixture did not load: {e}"}, None, None,
                                      "the fixture did not load", None))
            continue
        try:
            for q in qs:
                if not q["plan"]:
                    results.append(scored(q, {}, None, w, None, fixtures[sid]))
                    continue
                sel = w.ask(q, True, budget)
                full, reason = None, None
                if "timeout" in sel:
                    reason = "the selective path timed out, so the reference path was not run"
                elif q["class"] != "G":                          # scored and conformance questions
                    full = w.ask(q, False, reference_limit)
                results.append(scored(q, sel, full, w, reason, fixtures[sid]))
        finally:
            workers[sid] = {"restarts": w.restarts, "load_ms": w.load_ms}
            w.stop()
    return results, workers


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", nargs="+", required=True, type=Path)
    ap.add_argument("--fixtures", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--budget", type=float, default=BUDGET_S)
    ap.add_argument("--reference-limit", type=float, default=REFERENCE_LIMIT_S)
    ap.add_argument("--gold-commit", default=None)
    ap.add_argument("--selftest", action="store_true", help="allow the harness self-test readers")
    a = ap.parse_args(argv)
    git = lambda *c: subprocess.run(["git", "-C", str(ROOT), *c], capture_output=True, text=True).stdout.strip()
    full_overlay = read_overlay()
    bad = frozen_line_problems(full_overlay)
    if bad:
        raise SystemExit(f"[{REVISION}] retired probes' frozen definitions do not verify: {bad}")
    overlay = active(full_overlay)
    meta = {"started": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": git("rev-parse", "--short",
            "HEAD"), "evaluator_revision": REVISION, "derived_from": DERIVED_FROM,
            "overlay_applied": applies(a.questions, overlay),
            "questions": ", ".join(str(p) for p in a.questions), "gold_commit": a.gold_commit,
            "budget": a.budget, "reference_limit": a.reference_limit, "selftest": a.selftest,
            "refusals_available": available_refusals(), "transitions_not_applied": overlay["not_applied"],
            "transitions_applied": [r["probe"] for r in overlay["transitions"]["retired"]],
            "rules_applied": sorted(active_rules())}
    a.out.mkdir(parents=True, exist_ok=True)
    names = {}
    t0 = time.perf_counter()
    try:
        with (a.out / "raw.jsonl").open("w") as raw:
            results, workers = run(a.questions, read_fixtures(a.fixtures), overlay, a.budget, a.reference_limit,
                                   a.selftest, raw, names)
    finally:
        (a.out / "names.json").write_text(json.dumps(names, indent=1, sort_keys=True, default=str))
    meta["seconds"] = round(time.perf_counter() - t0, 1)
    meta["workers"] = workers
    summary = summarise(results, overlay["transitions"] if meta["overlay_applied"] else None, meta)
    (a.out / "results.json").write_text(json.dumps({"meta": meta, "summary": summary, "results": results},
                                                   indent=1, default=str) + "\n")
    (a.out / "report.md").write_text(report_md(results, meta, overlay["transitions"] if meta["overlay_applied"]
                                               else None))
    sc = [r for r in results if r["class"] in ("A", "H")]
    k = [r for r in results if r["class"] == "K"]
    print(f"[{REVISION}] {sum(r['correct'] for r in sc)}/{len(sc)} scored correct, "
          f"{sum(r['class'] == 'G' for r in results)} probes, "
          f"{sum(r['conformance'] == 'pass' for r in k)}/{len(k)} conformance checks pass, "
          f"{sum(r['r1']['correct'] for r in sc)}/{len(sc)} under r1 on the same answers, "
          f"{len(summary['changes'])} changed, {len(summary['unattributed'])} unattributed, "
          f"in {meta['seconds']} s -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
