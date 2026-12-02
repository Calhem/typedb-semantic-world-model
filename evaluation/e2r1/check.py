"""Evaluator revision e2-r1: the question checker. The frozen `evaluation.e2.check.problems_of` checks every question;
r1 adds only:

- **Class K** (a conformance check, benchmark/e2/revisions/r1/conformance.jsonl) is checked exactly as a class H
  question (`score.as_scored`), and must also name the gap probe it supersedes (`supersedes_probe`, a probe the overlay
  retires), the approved decision it checks (`resolves`) and say what it checks (`conformance`).
- **The approved-but-unimplemented list** is the frozen `blocked.json` list without the decisions the overlay records as
  implemented (`transitions.json`, `implemented`): SD-SPA-1 and SD-SPA-2, by DI-32/DI-38.
- **A probe specification is validated before the frozen checks**, so that a malformed one is a reported problem rather
  than an exception (the frozen check builds a set from `accept`, which raises on a list or dict inside it).
"""

import json
from pathlib import Path

from evaluation.e2 import check as frozen
from evaluation.e2r1.score import as_scored, probe_spec_problems

OVERLAY = Path(__file__).resolve().parents[2] / "benchmark" / "e2" / "revisions" / "r1"


def read_overlay(directory=OVERLAY):
    """{"conformance": [questions], "transitions": {...}} from an overlay directory."""
    d = Path(directory)
    questions = [json.loads(line) for line in (d / "conformance.jsonl").read_text().splitlines() if line.strip()]
    return {"conformance": questions, "transitions": json.loads((d / "transitions.json").read_text())}


def unimplemented(transitions, frozen_entries=None):
    """The frozen unimplemented list without the entries of decisions recorded as implemented."""
    done = {(x["id"], x["di"]) for x in transitions.get("implemented", [])}
    entries = frozen.load_unimplemented() if frozen_entries is None else frozen_entries
    return [e for e in entries if (e["id"], e["di"]) not in done]


def problems_of(q, fixtures, seen, transitions, selftest=False, blocked=None, frozen_unimplemented=None):
    unimpl = unimplemented(transitions, frozen_unimplemented)
    if not isinstance(q, dict):
        return [f"a question must be an object, not {type(q).__name__}"]
    if q.get("class") == "G":
        bad = probe_spec_problems(q.get("probe"))
        if bad:
            seen.add(q.get("id"))
            return bad
    if q.get("class") == "K":
        out = []
        retired = {r["probe"]: r for r in transitions.get("retired", [])}
        r = retired.get(q.get("supersedes_probe"))
        if r is None:
            out.append(f"supersedes_probe {q.get('supersedes_probe')!r} is not a probe the revision retires "
                       f"({sorted(retired)})")
        elif r.get("superseded_by") != q.get("id") or r.get("gap") != q.get("resolves"):
            out.append(f"{q.get('id')} does not match the registered transition of {r['probe']} "
                       f"(superseded by {r.get('superseded_by')}, gap {r.get('gap')})")
        if not isinstance(q.get("resolves"), str) or not q["resolves"].startswith("SD-"):
            out.append("resolves must name the approved decision checked (SD-...)")
        if not isinstance(q.get("conformance"), str) or not q["conformance"].strip():
            out.append("conformance must say what the check requires")
        if "gap" in q:
            out.append("a conformance check has no gap (it is not a gap probe)")
        return out + frozen.problems_of(as_scored(q), fixtures, seen, selftest, blocked, unimpl)
    return frozen.problems_of(q, fixtures, seen, selftest, blocked, unimpl)


def schedule(question_paths, overlay):
    """[(file, line, question)]. The overlay applies to the corpus it was written for: when the questions contain its
    retired probes, they are left out of the schedule (their frozen definitions are not changed) and the conformance
    checks are added; when they contain none of them (another corpus, e.g. the supplemental one), the schedule is the
    questions unchanged. Some but not all of them is an error."""
    retired = {r["probe"] for r in overlay["transitions"].get("retired", [])} if overlay else set()
    rows = list(frozen.read_questions(question_paths))
    found = {q.get("id") for _, _, q in rows if isinstance(q, dict)} & retired
    if not found:
        return rows
    if found != retired:
        raise ValueError(f"the overlay retires {sorted(retired)} but these questions hold only {sorted(found)}")
    return [r for r in rows if r[2].get("id") not in retired] + \
        [("benchmark/e2/revisions/r1/conformance.jsonl", i, q) for i, q in enumerate(overlay["conformance"], 1)]


def applies(question_paths, overlay):
    """Whether the overlay's retirements and conformance checks apply to these questions."""
    retired = {r["probe"] for r in overlay["transitions"].get("retired", [])}
    return bool(retired & {q.get("id") for _, _, q in frozen.read_questions(question_paths)})


def check(question_paths, fixtures, overlay=None, selftest=False, blocked=None, frozen_unimplemented=None):
    """[(file, line, id, problem)] over the r1 schedule."""
    transitions = overlay["transitions"] if overlay else {}
    seen, out = set(), []
    for f, n, q in schedule(question_paths, overlay):
        out += [(f, n, q.get("id") if isinstance(q, dict) else None, p)
                for p in problems_of(q, fixtures, seen, transitions, selftest, blocked, frozen_unimplemented)]
    return out
