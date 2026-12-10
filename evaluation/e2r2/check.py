"""Evaluator revision e2-r2: the schedule and the question checker (R-9, EF-5; specification §3).

r2 keeps r1's checker (`evaluation.e2r1.check.problems_of`) for every question, and r1's two transitions (G-S-04,
G-S-05), and adds its own transitions (benchmark/e2/revisions/r2/). Unlike r1, **every transition applies only on a
revision where its capability is implemented** (LABS-1.078 items 67-68): a transition records the production commit
that implemented it, and applies when that commit is an ancestor of (or is) the evaluated revision. On an earlier
revision the probe stays a probe, its frozen definition unchanged. Historical probe definitions are never edited.
"""

import json
from pathlib import Path

from evaluation.e2 import check as frozen
from evaluation.e2r1 import check as r1check
from evaluation.e2r2.readers import is_ancestor  # noqa: F401  (P8, shared with R-8)

ROOT = Path(__file__).resolve().parents[2]
OVERLAYS = (ROOT / "benchmark" / "e2" / "revisions" / "r1", ROOT / "benchmark" / "e2" / "revisions" / "r2")


def read_overlay(directories=OVERLAYS):
    """{"conformance": [...], "transitions": {"implemented": [...], "retired": [...]}, "source": {probe: overlay}}."""
    out = {"conformance": [], "transitions": {"implemented": [], "retired": []}, "source": {}}
    for d in directories:
        o = r1check.read_overlay(d)
        out["conformance"] += o["conformance"]
        for k in ("implemented", "retired"):
            out["transitions"][k] += o["transitions"].get(k, [])
        for r in o["transitions"].get("retired", []):
            out["source"][r["probe"]] = Path(d).name
    return out


def active(overlay, implemented=is_ancestor):
    """The overlay restricted to the transitions whose capability the evaluated revision implements. Each retired probe
    names its production commit (`production`); r1's transitions use their decisions' implementing commit."""
    impl = {(x["id"], x["di"]): x for x in overlay["transitions"]["implemented"]}
    by_gap = {}
    for x in overlay["transitions"]["implemented"]:
        by_gap.setdefault(x["id"], x)
    keep, dropped = [], []
    for r in overlay["transitions"]["retired"]:
        commit = r.get("production") or (by_gap.get(r["gap"]) or {}).get("production")
        if commit is None:
            raise ValueError(f"transition of {r['probe']} names no implementing production commit")
        (keep if implemented(commit) else dropped).append(r)
    kept_k = {r["superseded_by"] for r in keep}
    used_gaps = {(x["id"], x["di"]) for x in impl.values() if implemented(x["production"])}
    return {"conformance": [q for q in overlay["conformance"] if q["id"] in kept_k],
            "transitions": {"implemented": [impl[k] for k in sorted(used_gaps)], "retired": keep},
            "not_applied": [{"probe": r["probe"], "superseded_by": r["superseded_by"],
                             "why": "the capability is not implemented on the evaluated revision"} for r in dropped]}


def schedule(question_paths, overlay):
    """r1's schedule rule with the active overlay: on a corpus holding the active retired probes they are replaced by
    their conformance checks; on another corpus (e2s) the questions are unchanged."""
    retired = {r["probe"] for r in overlay["transitions"]["retired"]}
    rows = list(frozen.read_questions(question_paths))
    found = {q.get("id") for _, _, q in rows if isinstance(q, dict)} & retired
    if not found:
        return rows
    if found != retired:
        raise ValueError(f"the overlay retires {sorted(retired)} but these questions hold only {sorted(found)}")
    return [r for r in rows if r[2].get("id") not in retired] + [(*_line_of(q["id"]), q) for q in overlay["conformance"]]


def _line_of(qid, directories=OVERLAYS):
    """(file, line number) of a conformance check in its overlay file (implementation review D-10)."""
    for d in directories:
        f = Path(d) / "conformance.jsonl"
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if line.strip() and json.loads(line).get("id") == qid:
                return str(f.relative_to(ROOT)), n
    raise KeyError(qid)


def applies(question_paths, overlay):
    retired = {r["probe"] for r in overlay["transitions"]["retired"]}
    return bool(retired & {q.get("id") for _, _, q in frozen.read_questions(question_paths)})


def check(question_paths, fixtures, overlay, selftest=False, blocked=None, frozen_unimplemented=None):
    transitions = overlay["transitions"]
    seen, out = set(), []
    for f, n, q in schedule(question_paths, overlay):
        out += [(f, n, q.get("id") if isinstance(q, dict) else None, p)
                for p in r1check.problems_of(q, fixtures, seen, transitions, selftest, blocked, frozen_unimplemented)]
    return out


def frozen_line_problems(overlay, root=ROOT):
    """Every retired probe's frozen definition is unchanged: its line in the frozen corpus has the recorded hash."""
    import hashlib
    out = []
    for r in overlay["transitions"]["retired"]:
        lines = [ln for ln in (root / r["frozen_definition"]).read_text().splitlines()
                 if ln.strip() and json.loads(ln).get("id") == r["probe"]]
        if len(lines) != 1 or hashlib.sha256(lines[0].encode()).hexdigest() != r["frozen_line_sha256"]:
            out.append(f"{r['probe']}: frozen definition missing or changed")
    return out
