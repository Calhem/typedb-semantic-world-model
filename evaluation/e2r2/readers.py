"""Evaluator revision e2-r2: reader templates. The frozen templates (`evaluation.e2.readers.READERS`), with
- the r2 evidence extractors (`evidence.extract`, every rule on), and
- R-8 (EF-4): the documented refusals added to `changes`, `holds` and `value_at` (specification §1, R-8).

**R-8 and earlier revisions (P6; LABS-1.078 items 67-68).** A refusal is recognised only where the evaluated revision
documents it: its implementing commit must be the revision or an ancestor (P8), its exception class must exist in the
library's public API (`worldmodel`), and its message must match the documented text. Otherwise the refusal is not added, the exception
stays what r1 calls it (an execution error), and `available_refusals()` records which were added.
"""

import subprocess
from dataclasses import replace
from pathlib import Path

import worldmodel

from evaluation.e2.readers import READERS as FROZEN, Refusal  # the frozen module is read, never changed
from evaluation.e2r2.evidence import extract

ROOT = Path(__file__).resolve().parents[2]
# P8: each refusal's implementing commit (specification §1, R-8)
PREREQUISITES = {"inverted-window": "e435d5b", "incomplete-content": "c252a40", "half-specified-slot": "d1ea711"}


def is_ancestor(commit, root=ROOT):
    """Whether `commit` is the evaluated revision (HEAD of `root`) or one of its ancestors."""
    p = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "HEAD"], capture_output=True)
    if p.returncode not in (0, 1):
        raise RuntimeError(f"cannot decide whether {commit} is in the evaluated history: {p.stderr.decode()[:300]}")
    return p.returncode == 0


def _optional(cls_name, name, pattern, source, implemented=is_ancestor, module=worldmodel):
    """The refusal, if the evaluated revision implements it: its commit is an ancestor (P8) and its exception class is
    in the public API; else None."""
    cls = ValueError if cls_name == "ValueError" else getattr(module, cls_name, None)
    if not (isinstance(cls, type) and issubclass(cls, Exception)) or not implemented(PREREQUISITES[name]):
        return None
    return Refusal(name, cls, pattern, source, True)


INVERTED_WINDOW = _optional("ValueError", "inverted-window",
                            r"^changes: t1 \(.*\) is after t2 \(.*\); the window \(t1, t2\] must not be inverted$",
                            "SD-CAU-8 (DI-35 35-A)")


# anchored to the documented messages (worldmodel.model IncompleteContentError, SlotQuestionError)
INCOMPLETE_CONTENT = _optional("IncompleteContentError", "incomplete-content",
                               r"^'[^']+' content needs its mandatory role\(s\) .* \(mandatory: \[.*\]\): the question "
                               r"is malformed \(SD-CORE-1; nothing answered\)$", "SD-CORE-1 (DI-31)")
HALF_SPECIFIED = _optional("SlotQuestionError", "half-specified-slot",
                           r"^'[^']+': key_role=.*, value_role=.* name no declared functional slot \(half-specified; "
                           r"give both key_role and value_role, or neither; nothing answered\)$", "SD-CORE-2 (DI-27 27-C)")
# no-declared-slot (DI-27 27-A) is not added: no approved decision text establishes it and no question needs it
# (isolated review R8-c)

ADDED = {"changes": (INVERTED_WINDOW,), "holds": (INCOMPLETE_CONTENT,), "value_at": (HALF_SPECIFIED,)}
R8_NAMES = {"inverted-window", "incomplete-content", "half-specified-slot"}


def available_refusals():
    """{template: [refusal names added on this revision]}."""
    return {t: [r.name for r in rs if r is not None] for t, rs in ADDED.items()}


def active_evidence_rules(implemented=is_ancestor):
    """The extraction rules whose implementing commit is an ancestor of the evaluated revision (P8; R-6 always)."""
    from evaluation.e2r2.evidence import PREREQUISITES as RULE_COMMITS
    return frozenset(r for r, c in RULE_COMMITS.items() if c is None or implemented(c))


EVIDENCE = active_evidence_rules()   # the worker records `cited` with the rules of this revision (implementation re-check N-1)


def _template(name, r):
    # the added refusals come first: SlotQuestionError and IncompleteContentError are ValueErrors, and the frozen
    # value_at refusal no-single-slot matches a ValueError by message only; the anchored patterns cannot overlap it
    added = tuple(x for x in ADDED.get(name, ()) if x is not None)
    return replace(r, evidence=lambda a, _n=name: extract(_n, a, EVIDENCE), refusals=added + tuple(r.refusals))


READERS = {n: _template(n, r) for n, r in FROZEN.items()}
