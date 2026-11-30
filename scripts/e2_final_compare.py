"""LABS-1.068: three-way comparison of the E2 executions (original 1da2020, clarified 510ea1b, final), attributing every
change between the clarified and the final run to a specific final clarification. Analysis only.

    uv run --offline python -I scripts/e2_final_compare.py <original dir> <clarified dir> <final dir> \
        <clarified checkout> <final checkout> > comparison-final.json

Attribution (clarified -> final):
- a question whose corpus entry changed (benchmark/e2/clarified/corpus-changes-final.jsonl: GE-2, GE-3, CL-6) is
  rescored with its clarified (previous) version on the final raw outputs: if that restores the clarified outcome,
  the change is credited to that clarification;
- a question on a fixture that did not load in the clarified run and loads now: CL-12;
- a question that stopped with a plan error in the clarified run and not now: H-E (selector resolution);
- anything else changed is reported as unattributed (none expected).
Reader answers are compared for every question executed in both runs (generated ids masked).
"""
import json
import re
import sys
from pathlib import Path

ATT = re.compile(r"att:[0-9a-f]{6,}")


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


def masked(run):
    if not run or "run" not in run:
        return None
    return [ATT.sub("att:*", json.dumps(s.get("answer"), sort_keys=True)) for s in run["run"]["steps"]]


def questions(root):
    return {json.loads(x)["id"]: json.loads(x) for f in sorted((Path(root) / "benchmark/e2/questions").glob("*.jsonl"))
            for x in f.read_text().splitlines()}


def main(orig, clar, final, clar_root, final_root):
    sys.path[:0] = [str(Path(final_root).resolve()), str(Path(final_root).resolve() / "src")]
    from evaluation.e2 import score as SC
    O, C, F = load_results(orig), load_results(clar), load_results(final)
    craw, fraw = load_raw(clar), load_raw(final)
    names = json.loads((Path(final) / "names.json").read_text())
    cq, fq = questions(clar_root), questions(final_root)
    fixtures = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
                for p in (Path(final_root) / "benchmark/e2/fixtures").glob("*.json")}
    changes = [json.loads(x) for x in (Path(final_root) / "benchmark/e2/clarified/corpus-changes-final.jsonl")
               .read_text().splitlines()]
    changed_q = {}
    for c in changes:
        for a in c["affected"]:
            changed_q.setdefault(a, set()).add(c["clarification"])
    rows, checks = [], {"answers_identical": 0, "answers_differ": [], "unattributed": []}
    for qid in O:
        o, c, f = outcome(O[qid]), outcome(C[qid]), outcome(F[qid])
        row = {"id": qid, "family": O[qid]["family"], "class": O[qid]["class"], "scenario": O[qid]["scenario"],
               "targets": F[qid].get("targets"), "original": o, "clarified": c, "final": f}
        if c[0] != "not run" and f[0] != "not run":
            same = masked(craw[qid]["selective"]) == masked(fraw[qid]["selective"]) and \
                masked(craw[qid]["full"]) == masked(fraw[qid]["full"])
            row["answers_identical_to_clarified"] = same
            if same:
                checks["answers_identical"] += 1
            else:
                checks["answers_differ"].append(qid)
        if c == f:
            row["clarified_to_final"] = "unchanged"
        else:
            why = set()
            if c[0] == "not run":
                why.add("CL-12")
            if C[qid].get("plan_error") and not F[qid].get("plan_error"):
                why.add("H-E")
            if qid in changed_q:
                n = names.get(fraw[qid]["scenario"], {"names": {}, "recorded": []})
                back = outcome(SC.score(cq[qid], fraw[qid]["selective"], fraw[qid]["full"], n["names"],
                                        set(n["recorded"]), 5, fraw[qid].get("full_reason"),
                                        fixture=fixtures.get(fraw[qid]["scenario"])))
                if back == c:
                    why |= changed_q[qid]
                row["rescored_with_clarified_question"] = back
            row["clarified_to_final"] = "changed"
            row["attributed_to"] = sorted(why)
            if not why:
                checks["unattributed"].append(qid)
        rows.append(row)
    print(json.dumps({"checks": checks, "questions": rows}, indent=1, default=list))


if __name__ == "__main__":
    main(*sys.argv[1:6])
