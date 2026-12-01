"""LABS-1.069: compare an execution of a frozen E2 corpus against a production correction with the pre-correction
execution of the same corpus. Analysis only: nothing is rescored, and the frozen results are read, never changed.

    uv run --offline python -I scripts/e2_correction_compare.py <before dir> <after dir> > comparison.json

Both directories hold `results.json` and `raw.jsonl` from `scripts/e2_execute.py` on the same corpus (same freeze).
For every question (scored and probe) it reports the outcome before and after, and sorts each into:
- `newly_executable`: not run before (its fixture did not load), run now; split into correct and incorrect (probes:
  their probe outcome);
- `previously_executable`: run in both; the raw reader answers of both paths are compared with generated
  attestation ids masked. `identical`, `order_only` (the same answer once lists are sorted and, in a `reason` field,
  the two sides of compare_measurements' symmetric incomparability reasons are unordered, SYMMETRIC_REASONS: ids
  are generated, so the order they impose is arbitrary) or `changed`
  (listed for investigation, with the outcome before and after);
- `still_not_run`.
It also reports path agreement and selective-path latency for the previously executable questions in both runs.
"""
import ast
import json
import re
import statistics
import sys
from pathlib import Path

ATT = re.compile(r"att:[0-9a-f]{6,}")
# The only reasons whose two sides may be swapped: compare_measurements' incomparability reasons
# (worldmodel.qualities._incomparable), whose tests are symmetric in the two measurements; the order of the sides
# follows the measurements' order, which follows generated ids. Every other string, including any other
# "... (X vs Y)" text, stays as it is (LABS-1.070).
SYMMETRIC_REASONS = {"different coverage levels": "number", "different measurement conditions": "list"}


def load_results(d):
    return {r["id"]: r for r in json.loads((Path(d) / "results.json").read_text())["results"]}


def load_raw(d):
    return {json.loads(x)["id"]: json.loads(x) for x in (Path(d) / "raw.jsonl").read_text().splitlines()}


def outcome(r):
    if r["class"] == "G":
        if r.get("probe") == "harness-error" and "did not load" in str(r.get("returned")):
            return ("not run",)
        return ("probe", r.get("probe"))
    if r.get("failure") == "harness-error" and "did not load" in str(r.get("harness_error", "")):
        return ("not run",)
    return ("correct" if r["correct"] else "incorrect", tuple(r["failures"]))


def _side(text, kind):
    """`text` parsed as one side of a symmetric reason (a number or None; a list of condition tuples), else None."""
    try:
        v = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None
    ok = (v is None or isinstance(v, (int, float))) if kind == "number" else isinstance(v, list)
    return (v,) if ok else None


def symmetric_reason(text):
    """The reason with its two sides in a fixed order, if it is a known symmetric reason; else the text unchanged.
    Every " vs " split is tried, and the reason is reordered only when exactly one split gives two valid sides."""
    for prefix, kind in SYMMETRIC_REASONS.items():
        head = prefix + " ("
        if text.startswith(head) and text.endswith(")"):
            body = text[len(head):-1]
            splits = [(body[:i], body[i + 4:]) for i in range(len(body)) if body.startswith(" vs ", i)]
            valid = [(a, b) for a, b in splits if _side(a, kind) and _side(b, kind)]
            if len(valid) == 1:
                return f"{head}{' vs '.join(sorted(valid[0]))})"
    return text


def canon(v, key=None):
    if isinstance(v, dict):
        return {k: canon(x, k) for k, x in v.items()}
    if isinstance(v, list):
        return sorted((canon(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if key == "reason" and isinstance(v, str):    # only a pair's reason field, only the known symmetric reasons
        return symmetric_reason(v)
    return v


def answers(run, order_free=False):
    if not run or "run" not in run:
        return None
    out = []
    for s in run["run"]["steps"]:
        a = json.loads(ATT.sub("att:*", json.dumps(s.get("answer"), sort_keys=True, default=str)))
        out.append(json.dumps(canon(a) if order_free else a, sort_keys=True))
    return out


def same(b, a, order_free):
    return all(answers(b[p], order_free) == answers(a[p], order_free) for p in ("selective", "full"))


def main(before, after):
    B, A = load_results(before), load_results(after)
    braw, araw = load_raw(before), load_raw(after)
    assert B.keys() == A.keys(), "the two runs are not of the same corpus"
    rows = []
    summary = {"questions": len(B),
               "scored_correct": {"before": sum(1 for r in B.values() if r["class"] != "G" and r["correct"]),
                                  "after": sum(1 for r in A.values() if r["class"] != "G" and r["correct"])},
               "newly_executable": [], "previously_executable": {"identical": 0, "order_only": [], "changed": []},
               "still_not_run": [], "outcome_changed": []}
    lat = {"before": [], "after": []}
    agree = {"before": {}, "after": {}}
    for qid in B:
        b, a = outcome(B[qid]), outcome(A[qid])
        row = {"id": qid, "family": B[qid]["family"], "class": B[qid]["class"], "scenario": B[qid]["scenario"],
               "targets": A[qid].get("targets"), "before": b, "after": a}
        if b != a:
            summary["outcome_changed"].append(qid)
        if b[0] == "not run" and a[0] != "not run":
            row["group"] = "newly_executable"
            summary["newly_executable"].append(qid)
        elif b[0] == "not run":
            row["group"] = "still_not_run"
            summary["still_not_run"].append(qid)
        else:
            row["group"] = "previously_executable"
            if same(braw[qid], araw[qid], False):
                row["answers"] = "identical"
                summary["previously_executable"]["identical"] += 1
            elif same(braw[qid], araw[qid], True):
                row["answers"] = "order_only"
                summary["previously_executable"]["order_only"].append(qid)
            else:
                row["answers"] = "changed"
                summary["previously_executable"]["changed"].append(qid)
            for k, R in (("before", B), ("after", A)):
                agree[k][R[qid].get("agreement")] = agree[k].get(R[qid].get("agreement"), 0) + 1
                if R[qid].get("latency_ms") is not None and not R[qid].get("latency_censored"):
                    lat[k].append(R[qid]["latency_ms"])
        rows.append(row)
    summary["newly_executable_outcomes"] = {q: next(r["after"] for r in rows if r["id"] == q)
                                            for q in summary["newly_executable"]}
    summary["previously_executable_agreement"] = agree
    summary["previously_executable_selective_latency_ms"] = {
        k: {"n": len(v), "median": round(statistics.median(v), 1), "p90": round(sorted(v)[int(0.9 * (len(v) - 1))], 1),
            "max": round(max(v), 1)} if v else None for k, v in lat.items()}
    print(json.dumps({"summary": summary, "questions": rows}, indent=1, default=list))


if __name__ == "__main__":
    main(*sys.argv[1:3])
