"""Evaluator revision e2-r2: scoring, the r1 comparison on the same answers, and attribution.

r2 changes only how answers are read (specification §1, P1), so it scores with the r1 scorer (`evaluation.e2r1.score`,
which calls the frozen scorer for every class A and H question) over the same path runs, with the steps' evidence
extracted by the r2 rules. To report r1 and r2 side by side without a second execution, each question is also scored
**as r1 would score these same answers**:
- the steps' evidence is re-extracted with no rule (`evidence.extract(..., frozenset())`, the frozen extractors);
- a step that r2 records as an R-8 refusal becomes the execution error r1 records for that exception (the same message
  text, `"<Exception>: <message>"`), and the plan ends there, as in the frozen plan runner.

**Attribution (LABS-1.078 items 82-83).** Every difference between the r1 and r2 outcome of a question is attributed
by scoring the same answers with each rule alone. A difference is attributed to a rule when that rule alone reproduces
it; a difference reproduced by no single rule, or by more than one, is reported `unattributed` and is an evaluator
defect. The outcome compared is the verdict (`correct`, the failure kinds), the evidence by role (cited supporting,
conflicting and alternative ids, recall, precision, forbidden and alternative-as-support), the refusal, the agreement
and, for a probe or conformance check, its result.
"""

from evaluation.e2r1 import score as r1
from evaluation.e2r2.evidence import EVIDENCE_RULES, extract
from evaluation.e2.evidence import as_lists
from evaluation.e2r2.readers import R8_NAMES

RULES = EVIDENCE_RULES + ("R-8",)


def _step_as(st, rules):
    """One recorded step as the given rules would record it: (step, error message or None)."""
    ans = st.get("answer")
    if isinstance(ans, dict) and ans.get("refused") is True:
        if ans.get("refusal") in R8_NAMES and "R-8" not in rules:
            out = {k: v for k, v in st.items() if k not in ("answer", "cited", "derivations")}
            out["error"] = ans.get("message")
            return out, ans.get("message")
        return st, None
    if "answer" not in st or st.get("reader") is None:
        return st, None
    try:
        cited = as_lists(extract(st["reader"], ans, rules))
    except KeyError:                                        # a self-test template: its own extractor, unchanged
        return st, None
    return {**st, "cited": cited}, None


def path_as(path, rules):
    """A path result ({"run": ...} or a timeout or harness error) as the given rules would record it."""
    if not isinstance(path, dict) or "run" not in path:
        return path
    run = path["run"]
    steps = []
    out = {k: v for k, v in run.items() if k != "steps"}
    for st in run.get("steps", []):
        s, err = _step_as(st, rules)
        steps.append(s)
        if err is not None:
            # D-1: r1 stops at the converted refusal; a later step's error or plan error belongs to the r2 run only
            out.pop("plan_error", None)
            out["error"] = {"step": st["step"], "message": err}
            break
    out["steps"] = steps
    return {**path, "run": out}


def outcome(rec):
    """The parts of a scored record that r2 may change, for comparison."""
    if rec.get("class") == "G":
        return {"probe": rec.get("probe"), "passed": rec.get("passed"), "returned": repr(rec.get("returned"))}
    ev = rec.get("evidence") or {}
    o = {"correct": rec.get("correct"), "failures": rec.get("failures"), "agreement": rec.get("agreement"),
         "refused_at": [s["step"] for s in rec.get("steps", []) if isinstance(s.get("answer"), dict)
                        and s["answer"].get("refused") is True],
         "conformance": rec.get("conformance")}
    for role in ("supporting", "conflicting"):
        r = ev.get(role) or {}
        o[role] = {"cited": r.get("cited"), "recall": r.get("recall"), "precision": r.get("precision")}
    o.update(alternatives=ev.get("alternatives"), forbidden_cited=ev.get("forbidden_cited"),
             alternative_as_support=ev.get("alternative_as_support"))
    return o


def facts(o):
    """An outcome as atomic facts: (field, element) for list fields, (field, value) for the others."""
    out = set()
    for k, v in o.items():
        if isinstance(v, dict):
            for kk, vv in v.items():
                if isinstance(vv, list):
                    out |= {(f"{k}.{kk}", repr(x)) for x in vv}
                else:
                    out.add((f"{k}.{kk}", repr(vv)))
        elif isinstance(v, list):
            out |= {(k, repr(x)) for x in v}
        else:
            out.add((k, repr(v)))
    return out


def attribute(base, now, single, combined=None):
    """Each changed fact ("+field=value" added, "-field=value" removed) -> the one rule whose single-rule outcome makes
    the same change. A fact that no single rule, or more than one, makes alone (a recall moved by two rules that each
    add an id) is attributed to a combination: the rules attributed elsewhere in the question with the rules that each
    make that fact, but only when scoring with exactly that combination reproduces the r2 outcome (`combined(rules)`);
    otherwise "unattributed" (implementation review D-2)."""
    b, n = facts(base), facts(now)
    s = {r: facts(o) for r, o in single.items()}
    out, who_of = {}, {}
    for sign, f in [("+", f) for f in sorted(n - b)] + [("-", f) for f in sorted(b - n)]:
        key = f"{sign}{f[0]}={f[1]}"
        who_of[key] = [r for r, fr in s.items() if (f in fr) == (sign == "+")]
        out[key] = who_of[key][0] if len(who_of[key]) == 1 else None
    open_ = [k for k, w in out.items() if w is None]
    if open_:
        rules = {w for w in out.values() if w is not None} | {r for k in open_ for r in who_of[k]}
        ok = bool(rules) and combined is not None and combined(frozenset(rules)) == now
        for k in open_:
            out[k] = "+".join(sorted(rules)) if ok else "unattributed"
    return out


def score_as(q, sel, full, names, recorded, budget, full_reason, fixture, rules):
    return r1.score(q, path_as(sel, rules), path_as(full, rules) if full is not None else None, names, recorded,
                    budget, full_reason, fixture=fixture)


def score(q, sel, full, names, recorded, budget, full_reason=None, fixture=None, rules=None):
    """The r2 record of a question, with `r1` (the r1 outcome of the same answers), `changed` (whether it differs)
    and `attribution` ({"+field=value" or "-field=value": rule, a "R-a+R-b" combination, or "unattributed"}).
    `rules` are the rules active on the evaluated revision (P8; `active_rules()`), by default all."""
    rules = frozenset(RULES if rules is None else rules)
    args = (q, sel, full, names, recorded, budget, full_reason, fixture)
    rec = score_as(*args, rules)
    base = outcome(score_as(*args, frozenset()))
    now = outcome(rec)
    changed = base != now
    attribution = {}
    if changed:
        attribution = attribute(base, now, {r: outcome(score_as(*args, frozenset({r}))) for r in sorted(rules)},
                                lambda rs: outcome(score_as(*args, rs)))
    # a documented refusal may make an answer correct (R-8 is about verdicts); evidence extraction may not (item 71),
    # so correctness is compared against the outcome with R-8 alone
    refused = outcome(score_as(*args, rules & {"R-8"})) if changed and "R-8" in rules else base
    rec.update(r1=base, changed=changed, attribution=attribution, concealed=concealed(base, now, refused))
    return rec


def concealed(base, now, refused=None):
    """What r2 would hide relative to r1 on the same answers (LABS-1.078 items 71-72; implementation review D-3): a
    wrong answer made correct by extraction (against the outcome with R-8 alone, `refused`), a forbidden id or an alternative-as-support no longer reported, or a forbidden-evidence or
    fabricated-derivation failure removed. Any entry is an evaluator defect."""
    out = []
    ref = base if refused is None else refused
    if "correct" in ref and ref.get("correct") is False and now.get("correct") is True:
        out.append("incorrect answer made correct by evidence extraction")
    for k in ("forbidden_cited", "alternative_as_support"):
        gone = [x for x in base.get(k) or [] if x not in (now.get(k) or [])]
        out += [f"{k} removed: {x!r}" for x in gone]
    for f in ("forbidden-evidence", "fabricated-derivation"):
        if f in (base.get("failures") or []) and f not in (now.get("failures") or []):
            out.append(f"{f} failure removed")
    if "probe" in base and base.get("probe") == "fabricated-derivation" and now.get("probe") != base.get("probe"):
        out.append("fabricated-derivation probe result changed")
    return out


def active_rules(implemented=None):
    """The rules applied on the evaluated revision (P8): an extraction rule whose implementing commit is an ancestor
    (R-6 always), and R-8 when at least one refusal is available."""
    from evaluation.e2r2.readers import ADDED, PREREQUISITES as REFUSAL_COMMITS, active_evidence_rules, is_ancestor
    implemented = implemented or is_ancestor
    out = set(active_evidence_rules(implemented))
    # R-8 when a refusal is available: its class is present (ADDED) and its commit is implemented (re-check N-2)
    if any(r is not None and implemented(REFUSAL_COMMITS[r.name]) for rs in ADDED.values() for r in rs):
        out.add("R-8")
    return frozenset(out)
