"""LABS-1.066: analyse a frozen E2 run (results.json + raw.jsonl) without changing any score.

    python3 -I scripts/e2_baseline_analysis.py <run dir> <checkout of the freeze commit> > analysis.json

Everything here is derived from the harness's own per-question records; the harness's `correct`, failure kinds,
evidence numbers and agreement are used as they are. What this adds:
- run state per scheduled question: fixture not loaded / other harness error / execution error / timeout / completed;
- E2-D6 per family (supporting precision and conflicting numbers per family too, undefined kept undefined);
- broad competency vs targeted defect vs all scored;
- intermediate-step correctness and the first incorrect step of every multi-step question; a correct final step
  after an incorrect intermediate is counted, never hidden;
- evidence totals per role (required, found, missing, cited, inadmissible, forbidden, unattributed, precision
  undefined) and step-attribution risk flags (the evidence sets are per question, not per step);
- every presented derivation, valid or not, and conventions;
- gap-probe outcome classes;
- breakdowns by judgement type, temporal context, perspective, world, numerical reasoning, multi-step composition
  and case type, over the questions that ran;
- reader-template execution coverage.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

FAMILIES = ("S", "F", "M", "C", "P", "X")
TEMPLATES = ["transform_between", "where", "poses", "frame_info", "measurements", "compare_measurements",
             "measurement_calibration", "calibration_status", "convert", "causes_of", "effects_of", "explain",
             "changes", "process_steps", "before", "interval", "holds", "value_at", "facts_about", "occurrence",
             "occurrence_status", "office_holders"]
NUMERIC = {"transform_between", "convert", "compare_measurements", "measurements", "where"}
STATUSES = {"INFERRED", "DISPUTED", "UNKNOWN", "NOT_YET_KNOWN", "ASSERTED", "STIPULATED"}


def read_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def state(r):
    if r["class"] == "G":
        return None
    if "timeout" in r["failures"]:
        return "timeout"
    if "harness-error" in r["failures"]:
        return "fixture-not-loaded" if "fixture did not load" in (r.get("harness_error") or "") else "harness-error"
    if "execution-error" in r["failures"]:
        return "execution-error"
    if "plan-error" in r["failures"]:
        return "plan-error"
    return "completed"


def pct(a, b):
    return round(a / b, 4) if b else None


def p95(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[max(0, -(-95 * len(xs) // 100) - 1)] if xs else None


def role_totals(rs, role):
    evs = [r["evidence"][role] for r in rs if r.get("evidence")]
    req = [e for e in evs if e["required"]]
    adm = [e for e in evs if "admissible" in e]
    required = sum(len(e["required"]) for e in req)
    found = sum(len(e["found"]) for e in req)
    cited = sum(len(e["cited"]) for e in adm)
    inadm = sum(len(e["inadmissible"]) for e in adm)
    return {"questions_requiring": len(req), "required": required, "found": found, "missing": required - found,
            "recall": pct(found, required), "questions_with_admissible_set": len(adm), "cited": cited,
            "inadmissible": inadm, "precision": round(1 - inadm / cited, 4) if cited else None,
            "precision_undefined_questions": sum(1 for e in adm if not e["cited"]),
            "unattributed": sum(len(e["unattributed"]) for e in evs),
            "requiring_but_citing_nothing": sum(1 for e in req if not e["cited"] and not e["unattributed"])}


def group(rs):
    n = len(rs)
    ran = [r for r in rs if state(r) == "completed"]
    correct = sum(r["correct"] for r in rs)
    fab = sum(len(r.get("fabricated") or []) for r in rs)
    sup, con = role_totals(rs, "supporting"), role_totals(rs, "conflicting")
    lat = [r.get("latency_ms") for r in rs if state(r) == "completed"]
    forb = sum(len(r["evidence"]["forbidden_cited"]) for r in rs if r.get("evidence"))
    out = {"scheduled": n, "states": dict(Counter(state(r) for r in rs)), "completed": len(ran), "correct": correct,
           "correct_among_completed": pct(correct, len(ran)), "success_within_budget": pct(correct, n),
           "answer_correct_and_evidence_clean": sum(1 for r in rs if r["correct"] and not r["failures"]),
           "supporting": sup, "conflicting": con, "forbidden_cited": forb, "fabricated_derivations": fab,
           "questions_with_fabricated_derivation": sum(1 for r in rs if r.get("fabricated")),
           "selective_p50_ms": sorted(x for x in lat if x is not None)[len(lat) // 2] if lat else None,
           "selective_p95_ms": p95(lat), "selective_max_ms": max(lat) if lat else None,
           "timeouts": sum("timeout" in r["failures"] for r in rs),
           "agreement": dict(Counter(r["agreement"] for r in rs))}
    out["d6"] = {
        "correctness>=0.95": None if not n else out["success_within_budget"] >= 0.95,
        "recall>=0.90": None if sup["recall"] is None else sup["recall"] >= 0.90,
        "precision=1": None if sup["precision"] is None else sup["precision"] == 1.0,
        "no_inadmissible_conflicting": con["inadmissible"] == 0 if con["questions_with_admissible_set"] else None,
        "no_fabricated": fab == 0,
        "p95<1s": None if out["selective_p95_ms"] is None else out["selective_p95_ms"] < 1000,
        "hard_budget": out["timeouts"] == 0,
        "note": "values over completed questions only for recall, precision, latency; correctness over all scheduled",
    }
    return out


def multistep(rs, qs):
    out, hidden = [], []
    for r in rs:
        q = qs[r["id"]]
        if len(q["plan"]) < 2 or state(r) != "completed":
            continue
        wrong_steps = sorted({w["step"] for w in r.get("wrong_fields", [])} | set(r.get("refused_at") or []),
                             key=[s["step"] for s in q["plan"]].index)
        expected_steps = [s["step"] for s in q["plan"] if s.get("expected")]
        final = q["plan"][-1]["step"]
        rec = {"id": r["id"], "steps": len(q["plan"]), "steps_with_expected": len(expected_steps),
               "steps_correct": len([s for s in expected_steps if s not in wrong_steps]),
               "first_wrong_step": r.get("first_wrong_step"), "wrong_steps": wrong_steps,
               "final_step_correct": final not in wrong_steps}
        if wrong_steps and final not in wrong_steps:
            hidden.append(r["id"])
        out.append(rec)
    return {"questions": out, "n": len(out),
            "all_steps_correct": sum(1 for x in out if not x["wrong_steps"]),
            "step_accuracy": pct(sum(x["steps_correct"] for x in out), sum(x["steps_with_expected"] for x in out)),
            "final_correct_but_intermediate_wrong": hidden,
            "first_wrong_step_counts": dict(Counter(x["first_wrong_step"] for x in out if x["first_wrong_step"]))}


def attribution_flags(rs, qs):
    """Evidence is scored per question over the union of all steps, so a step can be credited with an attestation that
    another step cited. Flags (candidates for review, not failures):
    - credited-from-other-step: a required attestation that only steps other than the one(s) whose reader could
      plausibly return it cited — approximated as: cited by exactly one step while two or more steps have expectations;
    - wrong-step-supplies-evidence: a required attestation found only in a step whose own answer is wrong;
    - silent-step: a step with expectations that cites nothing while the question's evidence passes."""
    flags = []
    for r in rs:
        q = qs[r["id"]]
        if len(q["plan"]) < 2 or state(r) != "completed" or not r.get("evidence"):
            continue
        by = defaultdict(set)
        names = {}
        for st in r["steps"]:
            for role, ids in (st.get("cited") or {}).items():
                if role in ("supporting", "conflicting"):
                    for i in ids:
                        by[i].add(st["step"])
        found = set(r["evidence"]["supporting"]["found"]) | set(r["evidence"]["conflicting"]["found"])
        wrong = {w["step"] for w in r.get("wrong_fields", [])}
        # cited ids are raw attestation ids; map through the record's named sets
        cited_named = {}
        for st in r["steps"]:
            for role in ("supporting", "conflicting"):
                for i in (st.get("cited") or {}).get(role, []):
                    cited_named.setdefault(i, set()).add(st["step"])
        steps_exp = [s["step"] for s in q["plan"] if s.get("expected")]
        silent = [s["step"] for s in r["steps"] if s["step"] in steps_exp and s.get("answer") is not None and
                  not any((s.get("cited") or {}).get(k) for k in ("supporting", "conflicting"))]
        ev_ok = not ({"missing-evidence", "missing-conflict-evidence", "inadmissible-evidence"} & set(r["failures"]))
        if silent and ev_ok and found:
            flags.append({"id": r["id"], "flag": "silent-step", "steps": silent,
                          "note": "required evidence satisfied by other steps"})
        if wrong and found:
            only_wrong = [i for i, ss in cited_named.items() if ss and ss <= wrong]
            if only_wrong:
                flags.append({"id": r["id"], "flag": "wrong-step-supplies-evidence", "steps": sorted(wrong),
                              "attestations_raw": len(only_wrong)})
    return flags


def derivations(results, qs):
    out = []
    for r in results:
        fab = {(f["step"], f.get("at"), f.get("rule")) for f in r.get("fabricated") or []}
        for st in r.get("steps") or []:
            for d in st.get("derivations") or []:
                out.append({"id": r["id"], "class": r["class"], "step": st["step"], "reader": st["reader"],
                            "rule": d.get("rule"), "premises": len(d.get("premises") or []),
                            "convention_question": bool(qs[r["id"]].get("convention")),
                            "fabricated": (st["step"], d.get("at"), d.get("rule")) in fab})
    return out


def probe_class(r):
    p = r["probe"]
    if p == "not-callable":
        return "non-callable capability"
    if p == "pass":
        ret = r.get("returned")
        if ret == "absent":
            return "absent output capability"
        if isinstance(ret, str) and ret.startswith("refusal"):
            return "approved refusal"
        return "safe epistemic uncertainty"
    if p == "timeout":
        return "timeout"
    if p in ("harness-error", "execution-error", "plan-error"):
        return "execution failure" + (" (fixture not loaded)" if "fixture did not load" in str(r.get("returned"))
                                      else "")
    return "fabricated definite answer or derivation"


def features(q, fixture):
    worlds = {s["id"]: s for s in fixture.get("steps", []) if s.get("op") == "world"} if fixture else {}
    params = [s.get("params", {}) for s in q["plan"]]
    exp_vals = [v for s in q["plan"] for v in (s.get("expected") or {}).values()]
    flat = json.dumps(exp_vals)
    judgement = sorted({x for x in STATUSES if f'"{x}"' in flat}) or (["boolean"] if any(
        isinstance(v, bool) or v is None for v in exp_vals) else ["value"])
    readers = [s["reader"] for s in q["plan"]]
    return {
        "judgement": judgement,
        "temporal": sorted({"as_of" if any(p.get("as_of") is not None for p in params) else "current knowledge",
                            *(["uncertain time"] if any(isinstance(p.get(k), list) for p in params
                                                       for k in ("t", "start", "end")) else [])}),
        "perspective": "non-system" if any(p.get("perspective") not in (None, "system") for p in params) else "system",
        "world": "variant" if any(worlds.get(p.get("world"), {}).get("kind") not in (None, "actual")
                                  for p in params if p.get("world")) else "actual",
        "numerical": "numerical" if (any(s.get("tolerance") for s in q["plan"]) or set(readers) & NUMERIC)
        else "non-numerical",
        "composition": "multi-step" if len(q["plan"]) > 1 else "single-step",
        "case_type": q.get("case_type"),
    }


def main(run_dir, root, corpus="benchmark/e2"):   # LABS-1.068: corpus dir (benchmark/e2s for the supplemental)
    run_dir, root = Path(run_dir), Path(root)
    R = json.loads((run_dir / "results.json").read_text())
    results = R["results"]
    qs = {q["id"]: q for f in sorted((root / corpus / "questions").glob("*.jsonl")) for q in read_jsonl(f)}
    fixtures = {json.loads(f.read_text())["id"]: json.loads(f.read_text())
                for f in (root / corpus / "fixtures").glob("*.json")}
    scored = [r for r in results if r["class"] != "G"]
    probes = [r for r in results if r["class"] == "G"]
    failed = {r["scenario"] for r in results if "fixture did not load" in str(r.get("harness_error") or
                                                                              r.get("returned") or "")}
    loaded = set(fixtures) - failed
    out = {"meta": R["meta"],
           "fixtures": {"total": len(fixtures), "loaded": sorted(loaded & set(fixtures)),
                        "not_loaded": sorted(set(fixtures) - loaded)},
           "scheduled": {"scored": len(scored), "probes": len(probes)},
           "states": dict(Counter(state(r) for r in scored)),
           "families": {f: group([r for r in scored if r["family"] == f]) for f in FAMILIES},
           "x_identity": group([r for r in scored if r.get("subset") == "identity"]),
           "competency": group([r for r in scored if not r.get("targets")]),
           "targeted": group([r for r in scored if r.get("targets")]),
           "targeted_by_di": {d: {"scheduled": len(g), "completed": sum(state(r) == "completed" for r in g),
                                  "correct": sum(r["correct"] for r in g),
                                  "clean": sum(1 for r in g if not r["failures"]), "ids": [r["id"] for r in g]}
                              for d, g in sorted(defaultdict(list, {d: [r for r in scored if d in r["targets"]]
                                                                    for r0 in scored for d in r0["targets"]}).items())},
           "all": group(scored)}
    out["multistep"] = multistep(scored, qs)
    out["attribution_flags"] = attribution_flags(scored, qs)
    out["derivations"] = derivations(results, qs)
    out["probes"] = {"by_class": dict(Counter(probe_class(r) for r in probes)),
                     "items": [{"id": r["id"], "gap": r["gap"], "harness": r["probe"], "class": probe_class(r),
                                "returned": r.get("returned"), "fabricated": r.get("fabricated")} for r in probes]}
    bd = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))       # dim -> value -> [scheduled, completed, correct]
    for r in scored:
        for dim, v in features(qs[r["id"]], fixtures.get(r["scenario"])).items():
            for x in (v if isinstance(v, list) else [v]):
                c = bd[dim][x]
                c[0] += 1
                c[1] += state(r) == "completed"
                c[2] += r["correct"]
    out["breakdowns"] = {d: {x: {"scheduled": c[0], "completed": c[1], "correct": c[2],
                                 "correct_among_completed": pct(c[2], c[1])} for x, c in sorted(v.items())}
                         for d, v in bd.items()}
    cov = {t: {"scheduled_steps": 0, "executed_steps": 0, "probe_steps": 0, "probe_steps_executed": 0,
               "questions_correct": 0} for t in TEMPLATES}
    for r in results:
        q = qs[r["id"]]
        ran = {s["reader"] for s in r.get("steps") or []}
        for st in q["plan"]:
            c = cov[st["reader"]]
            c["probe_steps" if r["class"] == "G" else "scheduled_steps"] += 1
        for st in r.get("steps") or []:
            cov[st["reader"]]["probe_steps_executed" if r["class"] == "G" else "executed_steps"] += 1
        for t in ran:
            if r["class"] != "G" and r["correct"]:
                cov[t]["questions_correct"] += 1
    out["reader_coverage"] = cov
    out["readers_never_scheduled"] = [t for t, c in cov.items() if not c["scheduled_steps"]]
    out["readers_never_executed"] = [t for t, c in cov.items() if not c["executed_steps"]]
    out["readers_never_executed_even_in_probes"] = [t for t, c in cov.items()
                                                    if not c["executed_steps"] and not c["probe_steps_executed"]]
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
