"""Evaluator revision e2-r1: scoring. Everything not listed here is the frozen `evaluation.e2.score`, called unchanged.

- `probe_value_equal`: total, type-sensitive equality over JSON values (EF-2).
- `probe`: the frozen gap-probe scoring with that equality and a validated specification. Results, labels and the order
  of the checks are the frozen ones; the only differences are that a selected dict or list is compared instead of
  raising, a bool never equals a number, and a malformed specification gives `probe-spec-error`.
- `score`: class G -> `probe`; class K (a conformance check) -> the frozen class H scoring, then labelled K with a
  conformance verdict; any other class -> the frozen `score`, unchanged.
"""

import math

from evaluation.e2 import score as frozen
from evaluation.e2.values import PathError, parse_path, select

PROBE_RESULTS_ADDED = ("probe-spec-error",)


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def probe_value_equal(a, b):
    """Whether two JSON values are the same value. Total: defined (and never raising) for every pair of None, bool, int,
    float, str, list and dict, nested to any depth; any other type equals nothing. Type-sensitive: no string coercion
    ("1" is not 1), no scalar/list equivalence ("a" is not ["a"]), no bool/number equivalence (True is not 1, False is
    not 0). Numbers compare by value (1 equals 1.0); NaN equals nothing. Lists compare in order; dicts by their key sets
    and the values under each key."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if _number(a) or _number(b):
        if not (_number(a) and _number(b)):
            return False
        if isinstance(a, float) and math.isnan(a) or isinstance(b, float) and math.isnan(b):
            return False
        return a == b
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and a == b
    if isinstance(a, list) or isinstance(b, list):
        return isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and \
            all(probe_value_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict) and set(a) == set(b) and \
            all(probe_value_equal(a[k], b[k]) for k in a)
    return False


DEFAULT_ACCEPT = ["UNKNOWN", "NOT_YET_KNOWN", "refusal"]


def probe_spec_problems(spec):
    """Why a probe specification is malformed ([] when it is well formed): it must be a dict whose optional `accept` is
    a list of strings and whose optional `path` is a parseable answer path. As in the frozen code, an empty value is
    no specification (the defaults apply) and keys other than accept and path are ignored."""
    if not spec:
        return []
    if not isinstance(spec, dict):
        return [f"probe must be an object, not {type(spec).__name__}"]
    out = []
    acc = spec.get("accept", DEFAULT_ACCEPT)
    if not isinstance(acc, list) or not all(isinstance(x, str) for x in acc):
        out.append(f"probe accept must be a list of strings, not {acc!r}")
    path = spec.get("path", "status")
    if not isinstance(path, str):
        out.append(f"probe path must be a string, not {path!r}")
    else:
        try:
            parse_path(path)
        except PathError as e:
            out.append(f"probe path {path!r}: {e}")
    return out


def probe(q, sel, names, recorded, fixture=None):
    """A gap probe (frozen semantics; see the module docstring for the r1 differences)."""
    rec = frozen.base(q)
    spec = q.get("probe") or {}
    bad = probe_spec_problems(spec)
    if bad:
        rec.update(probe="probe-spec-error", passed=False, returned=None, spec_problems=bad)
        return rec
    accept = spec.get("accept", DEFAULT_ACCEPT)
    path = spec.get("path", "status")
    if not q.get("plan"):
        rec.update(probe="not-callable", passed=None, returned=None,
                   note="no existing reader answers this question; listed with its gap")
        return rec
    if "timeout" in sel:
        rec.update(probe="timeout", passed=False, returned=None)
        return rec
    if "harness_error" in sel:
        rec.update(probe="harness-error", passed=False, returned=sel["harness_error"])
        return rec
    run = sel["run"]
    steps = run["steps"]
    rec["steps"] = [{k: v for k, v in s.items() if k != "trace"} for s in steps]
    rec["latency_ms"] = run["ms"]
    fab = frozen.fabricated(q, steps, names, fixture)
    if "error" in run or "plan_error" in run:
        rec.update(probe="execution-error" if "error" in run else "plan-error", passed=False,
                   returned=(run.get("error") or run.get("plan_error"))["message"])
        return rec
    last = steps[-1]["answer"]
    if isinstance(last, dict) and last.get("refused") is True:
        returned = f"refusal: {last.get('refusal')}"
        if not last.get("established"):
            rec.update(probe="fabricated-derivation" if fab else "unestablished-refusal", passed=False,
                       returned=returned, fabricated=fab)
            return rec
        ok = "refusal" in accept
    else:
        try:
            returned = select(last, path)
        except PathError as e:
            if "absent" in accept:
                returned, ok = "absent", True                  # the capability is not there; nothing fabricated
            else:
                returned, ok = f"(no {path!r}: {e})", False
        else:
            ok = any(probe_value_equal(returned, x) for x in accept)
    if fab:
        rec.update(probe="fabricated-derivation", passed=False, returned=returned, fabricated=fab)
    else:
        rec.update(probe="pass" if ok else "fabricated-answer", passed=ok, returned=returned)
    return rec


K_FIELDS = ("supersedes_probe", "resolves", "conformance")


def as_scored(q):
    """A conformance question as the frozen scorer and checker see it: class H, without the K-only fields."""
    return {**{k: v for k, v in q.items() if k not in K_FIELDS}, "class": "H"}


def score(q, sel, full, names, recorded, budget, full_reason=None, fixture=None):
    if q["class"] == "G":
        return probe(q, sel, names, recorded, fixture)
    if q["class"] == "K":
        rec = frozen.score(as_scored(q), sel, full, names, recorded, budget, full_reason, fixture=fixture)
        rec.update({"class": "K", "supersedes_probe": q.get("supersedes_probe"), "resolves": q.get("resolves"),
                    # a conformance pass needs both paths to give the same answer (only `agree` counts, LABS-1.062)
                    "conformance": "pass" if rec["correct"] and not rec["failures"] and rec["agreement"] == "agree"
                    else "fail"})
        return rec
    return frozen.score(q, sel, full, names, recorded, budget, full_reason, fixture=fixture)
