"""Evaluator revision e2-r2: summary and report. The r1 summary (`evaluation.e2r1.report`, which keeps the frozen
summary of scored questions and probes and adds the conformance checks) over the r2 results, plus:

- `r1_same_answers`: the same summary over the r1 outcome of the same answers, so r1 and r2 are side by side;
- `changes`: every question whose outcome differs, with each changed fact and the rule it is attributed to;
- `unattributed`: the changes no rule explains (an evaluator defect: LABS-1.078 item 83);
- `concealed`: anything r1 reports that r2 would hide (an evaluator defect: items 71-72);
- `rules_applied`, `refusals_available` and `transitions_not_applied`: what this revision provides (P8, R-8, R-9).
"""

import json

from evaluation.e2r1 import report as r1report
from evaluation.e2r2 import DERIVED_FROM, REVISION


def _brief(o):
    if "probe" in o:
        return f"probe {o['probe']}"
    return (f"{'correct' if o['correct'] else 'incorrect'}; failures {', '.join(o['failures']) or 'none'}; "
            f"agreement {o['agreement']}")


def summarise(results, transitions=None, meta=None):
    out = r1report.summarise(results, transitions)
    out["evaluator_revision"] = REVISION
    out["derived_from"] = DERIVED_FROM
    scored = [r for r in results if r["class"] in ("A", "H")]
    out["r1_same_answers"] = {
        "scored": len(scored), "correct": sum(r["r1"]["correct"] for r in scored),
        "evidence_failures": sum(1 for r in scored if r["r1"]["failures"] and r["r1"]["correct"]),
        "note": "the r1 outcome of the same answers (evidence re-extracted by the frozen extractors, R-8 refusals as "
                "the execution errors r1 records)"}
    out["r2"] = {"scored": len(scored), "correct": sum(r["correct"] for r in scored),
                 "evidence_failures": sum(1 for r in scored if r["failures"] and r["correct"])}
    out["changes"] = {r["id"]: {"r1": _brief(r["r1"]), "r2": _brief(_r2(r)), "attribution": r["attribution"]}
                      for r in results if r.get("changed")}
    out["unattributed"] = sorted(r["id"] for r in results if "unattributed" in (r.get("attribution") or {}).values())
    out["concealed"] = {r["id"]: r["concealed"] for r in results if r.get("concealed")}
    out["criteria"] = out["criteria"] + [{"criterion": "every r1/r2 difference attributed to a rule (r2)",
                                          "value": len(out["unattributed"]), "threshold": "= 0",
                                          "verdict": "pass" if not out["unattributed"] else "fail"},
                                         {"criterion": "nothing r1 reports is hidden by r2 (wrong made correct, "
                                                       "forbidden or alternative-as-support removed, forbidden or "
                                                       "fabricated failure removed)",
                                          "value": len(out["concealed"]), "threshold": "= 0",
                                          "verdict": "pass" if not out["concealed"] else "fail"}]
    if meta:
        out["refusals_available"] = meta.get("refusals_available")
        out["transitions_not_applied"] = meta.get("transitions_not_applied")
        out["rules_applied"] = meta.get("rules_applied")
    return out


def _r2(r):
    from evaluation.e2r2.score import outcome
    return outcome(r)


def report_md(results, meta, transitions=None):
    base = r1report.report_md(results, meta, transitions)
    s = summarise(results, transitions, meta)
    a, b = s["r1_same_answers"], s["r2"]
    lines = ["", f"## Evaluator revision {REVISION}", "",
             f"Derived from {DERIVED_FROM['revision']} (`{DERIVED_FROM['manifest']}`). Everything above is the r1 "
             "summary over the r2 results.", "",
             "| Same answers | Scored | Correct | Correct but with evidence failures |", "|---|---|---|---|",
             f"| r1 | {a['scored']} | {a['correct']} | {a['evidence_failures']} |",
             f"| r2 | {b['scored']} | {b['correct']} | {b['evidence_failures']} |", "",
             f"R-8 refusals provided by this revision: `{json.dumps(s.get('refusals_available'))}`. "
             f"Transitions not applied (capability not implemented here): "
             f"{', '.join(x['probe'] for x in s.get('transitions_not_applied') or []) or 'none'}.", "",
             f"## Changes from r1 on the same answers ({len(s['changes'])}; unattributed: "
             f"{', '.join(s['unattributed']) or 'none'})", "", "| Question | r1 | r2 | Changed facts and rules |",
             "|---|---|---|---|"]
    for qid, c in s["changes"].items():
        facts = "; ".join(f"`{k}` {v}" for k, v in c["attribution"].items())
        lines.append(f"| {qid} | {c['r1']} | {c['r2']} | {facts[:900]} |")
    return base + "\n".join(lines) + "\n"
