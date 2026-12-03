"""Evaluator revision e2-r1: summary and report. The scored questions (A, H) and the gap probes (G) are summarised by
the frozen `evaluation.e2.report` exactly as before, over the r1 results without the conformance checks, so every
frozen number and acceptance criterion keeps its meaning and its denominator. Two sections are added:

- `conformance`: the class K checks, each with its verdict and the probe it supersedes. Never counted in the scored
  numbers or as probe passes.
- `retired`: the gap probes the revision no longer schedules, with their frozen definitions' hashes and the reason.
"""

import json

from evaluation.e2 import report as frozen
from evaluation.e2r1 import DERIVED_FROM, REVISION


def summarise(results, transitions=None):
    out = frozen.summarise([r for r in results if r["class"] != "K"])
    k = [r for r in results if r["class"] == "K"]
    out["evaluator_revision"] = REVISION
    out["derived_from"] = DERIVED_FROM
    out["conformance"] = {
        "checks": len(k), "passed": sum(r["conformance"] == "pass" for r in k),
        "failed": sum(r["conformance"] == "fail" for r in k),
        "fabricated_derivations": sum(len(r.get("fabricated") or []) for r in k),
        "by_check": {r["id"]: {"conformance": r["conformance"], "failures": r["failures"],
                               "supersedes_probe": r["supersedes_probe"], "resolves": r["resolves"]} for r in k},
        "note": "conformance checks of implemented capabilities; not probe passes, not in the scored numbers"}
    out["retired"] = (transitions or {}).get("retired", [])
    # the frozen criterion counts scored questions and probes; r1 adds a row that also counts the conformance checks,
    # so that a fabrication in a K check is never outside the acceptance criteria
    fab = sum(len(r.get("fabricated") or []) for r in results)
    out["criteria"] = out["criteria"] + [{"criterion": "fabricated derivations, conformance checks included (r1)",
                                          "value": fab, "threshold": "= 0", "verdict": "pass" if fab == 0 else "fail"}]
    return out


def report_md(results, meta, transitions=None):
    base = frozen.report_md([r for r in results if r["class"] != "K"], meta)
    s = summarise(results, transitions)
    c = s["conformance"]
    lines = ["", f"## Evaluator revision {REVISION}", "",
             f"Derived from the final freeze `{DERIVED_FROM['freeze_commit']}` (corpus `{DERIVED_FROM['corpus_sha256']}`)"
             f"; overlay applied: {meta.get('overlay_applied')}. Probe values are compared totally and type-sensitively "
             "(EF-2). Everything above is the frozen summary over the r1 schedule.", "",
             "## Conformance checks (class K; never scored above, never counted as probe passes)", "",
             f"{c['checks']} checks: {c['passed']} pass, {c['failed']} fail; fabricated derivations "
             f"{c['fabricated_derivations']}.", "", "| Id | Supersedes | Checks | Result | Failures | Wrong fields |",
             "|---|---|---|---|---|---|"]
    for r in results:
        if r["class"] == "K":
            lines.append(f"| {r['id']} | {r['supersedes_probe']} | {r['resolves']} | {r['conformance']} | "
                         f"{', '.join(r['failures']) or '–'} | `{json.dumps(r.get('wrong_fields'))[:200]}` |")
    if s["retired"]:
        lines += ["", "## Gap probes retired by this revision (frozen definitions unchanged)", "",
                  "| Probe | Gap | Superseded by | Why |", "|---|---|---|---|"]
        lines += [f"| {r['probe']} | {r['gap']} | {r['superseded_by']} | {r['why']} |" for r in s["retired"]]
    return base + "\n".join(lines) + "\n"
