"""LABS-1.067: compare the original and clarified E2 executions question by question, and attribute every changed
outcome to a specific clarification. Analysis only: it changes no recorded result.

    uv run --offline python -I scripts/e2_clarified_compare.py <original results dir> <clarified run dir> \
        <original freeze checkout> <clarified freeze checkout> > comparison.json

Method:
1. Outcome per question in each run (scored: not run / correct / the failure kinds; probes: the probe outcome).
2. Reader answers: for every question executed in both runs, the clarified raw answers are compared with the original
   raw answers on both paths, with generated attestation ids masked (they are random per load). Identical answers mean
   any changed outcome comes from the measurement, not from the implementation.
3. Counterfactual attribution: the clarified raw outputs are rescored with the clarified harness and corpus, then with
   each clarification switched off in turn (CL-5, CL-7, CL-8: the original harness function; CL-9 to CL-11: the original
   question). A clarification is credited with a change when switching it off alone restores a different outcome.
   With every clarification off, the rescoring must reproduce the original outcome (checked and reported).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ATT = re.compile(r"att:[0-9a-f]{6,}")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def questions(root):
    out = {}
    for f in sorted((Path(root) / "benchmark/e2/questions").glob("*.jsonl")):
        for line in f.read_text().splitlines():
            q = json.loads(line)
            out[q["id"]] = q
    return out


def fixtures(root):
    return {json.loads(f.read_text())["id"]: json.loads(f.read_text())
            for f in (Path(root) / "benchmark/e2/fixtures").glob("*.json")}


def outcome(r):
    if r["class"] == "G":
        return ("probe", r.get("probe"))
    if r.get("failure") == "harness-error" and "did not load" in str(r.get("harness_error", "")):
        return ("not run",)
    return ("correct" if r["correct"] else "incorrect", tuple(r["failures"]))


def masked(run):
    if not run or "run" not in run:
        return None
    return [ATT.sub("att:*", json.dumps(s.get("answer"), sort_keys=True)) for s in run["run"]["steps"]]


def main(orig_dir, clar_dir, orig_root, clar_root):
    orig_dir, clar_dir = Path(orig_dir), Path(clar_dir)
    sys.path[:0] = [str(Path(clar_root).resolve()), str(Path(clar_root).resolve() / "src")]
    from evaluation.e2 import evidence as EV, readers as RD, score as SC
    from evaluation.e2.plan import _derivations
    o_ev = load_module(Path(orig_root) / "evaluation/e2/evidence.py", "orig_evidence")
    o_rd = load_module(Path(orig_root) / "evaluation/e2/readers.py", "orig_readers")
    o_sc = load_module(Path(orig_root) / "evaluation/e2/score.py", "orig_score")

    O = {r["id"]: r for r in json.loads((orig_dir / "results.json").read_text())["results"]}
    C = {r["id"]: r for r in json.loads((clar_dir / "results.json").read_text())["results"]}
    oraw = {json.loads(x)["id"]: json.loads(x) for x in (orig_dir / "raw.jsonl").read_text().splitlines()}
    craw = {json.loads(x)["id"]: json.loads(x) for x in (clar_dir / "raw.jsonl").read_text().splitlines()}
    names = json.loads((clar_dir / "names.json").read_text())
    oq, cq = questions(orig_root), questions(clar_root)
    fx = fixtures(clar_root)
    changes = [json.loads(x) for x in (Path(clar_root) / "benchmark/e2/clarified/corpus-changes.jsonl")
               .read_text().splitlines()]
    fixture_cl = {}
    for c in changes:
        if c["kind"] == "fixture":
            fixture_cl.setdefault(Path(c["file"]).stem, set()).add(c["clarification"])
    question_cl = {}
    for c in changes:
        if c["kind"] in ("gold path", "targeting metadata", "wording"):
            for a in c["affected"]:
                question_cl.setdefault(a, set()).add(c["clarification"])

    HARNESS = ("CL-5", "CL-7", "CL-8")                    # CL-6 withdrawn (independent review)

    def extractors(off):
        ev = {"transform_between": (o_ev.ev_transform_between if "CL-7" in off else EV.ev_transform_between),
              "where": (o_ev.ev_where if "CL-8" in off else EV.ev_where)}
        dv = {"where": (o_rd.dv_where if "CL-8" in off else RD.dv_where)}
        return ev, dv

    def rerun(run, off):
        """The run with each step's cited evidence and derivations re-extracted from its answer."""
        if not run or "run" not in run:
            return run
        ev, dv = extractors(off)
        steps = []
        for s in run["run"]["steps"]:
            s = dict(s)
            if "answer" in s:
                r = RD.READERS[s["reader"]]
                refused = isinstance(s["answer"], dict) and s["answer"].get("refused") is True
                extractor = ev.get(s["reader"], r.evidence)
                s["cited"] = EV.as_lists(EV.Ev() if refused or extractor is None else extractor(s["answer"]))
                if not refused:
                    s["derivations"] = _derivations(r._replace(derivations=dv.get(s["reader"], r.derivations))
                                                    if hasattr(r, "_replace") else
                                                    _with(r, derivations=dv.get(s["reader"], r.derivations)),
                                                    s["answer"])
            steps.append(s)
        return {**run, "run": {**run["run"], "steps": steps}}

    def _with(r, **kw):
        import dataclasses
        return dataclasses.replace(r, **kw)

    def rescore(qid, off):
        raw = craw[qid]
        q = oq[qid] if (question_cl.get(qid, set()) & off) else cq[qid]
        sc = SC
        saved = (SC.by_name, SC.fabricated)
        try:
            if "CL-5" in off:
                SC.by_name = lambda x, n: x
            if False:                                   # CL-6 withdrawn: nothing to switch off
                SC.fabricated = o_sc.fabricated
            n = names.get(raw["scenario"], {"names": {}, "recorded": []})
            sel, full = rerun(raw["selective"], off), rerun(raw["full"], off)
            return outcome(sc.score(q, sel, full, n["names"], set(n["recorded"]), C[qid].get("budget", 5),
                                    raw.get("full_reason"), fixture=fx.get(raw["scenario"])))
        finally:
            SC.by_name, SC.fabricated = saved

    ALL = set(HARNESS) | {"CL-9", "CL-10", "CL-11"}
    rows, checks = [], {"rescore_matches_clarified": 0, "rescore_differs_from_clarified": [],
                        "all_off_matches_original": 0, "all_off_differs_from_original": []}
    for qid in O:
        o, c = outcome(O[qid]), outcome(C[qid])
        row = {"id": qid, "family": O[qid]["family"], "class": O[qid]["class"], "scenario": O[qid]["scenario"],
               "targets": C[qid].get("targets"), "original": o, "clarified": c}
        ran_o, ran_c = o[0] != "not run" and o[1:] != ("harness-error",), c[0] != "not run"
        if o[0] == "probe":
            ran_o = "fixture did not load" not in str(O[qid].get("returned") or "") and o[1] != "harness-error"
            ran_c = "fixture did not load" not in str(C[qid].get("returned") or "") and c[1] != "harness-error"
        if not ran_c:
            row["category"] = "still unexecuted"
        elif not ran_o:
            row["category"] = "previously unexecuted, now runs"
            row["attributed_to"] = sorted(fixture_cl.get(O[qid]["scenario"], set()))
        else:
            same_answers = masked(oraw[qid]["selective"]) == masked(craw[qid]["selective"]) and \
                masked(oraw[qid]["full"]) == masked(craw[qid]["full"])
            row["answers_identical_to_original"] = same_answers
            now = rescore(qid, set())
            if now == c:
                checks["rescore_matches_clarified"] += 1
            else:
                checks["rescore_differs_from_clarified"].append(qid)
            base = rescore(qid, ALL)
            if base == o:
                checks["all_off_matches_original"] += 1
            else:
                checks["all_off_differs_from_original"].append({"id": qid, "all_off": base, "original": o})
            if o == c:
                row["category"] = "unchanged"
            else:
                row["category"] = "changed"
                row["attributed_to"] = sorted(cl for cl in ALL if rescore(qid, {cl}) != c)
        rows.append(row)
    print(json.dumps({"checks": checks, "questions": rows}, indent=1, default=list))


if __name__ == "__main__":
    main(*sys.argv[1:5])
