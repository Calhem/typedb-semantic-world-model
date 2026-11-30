"""DI-37 (LABS-1.067): which writers refuse an explicit end. Minimal reproduction, run from a checkout:

    uv run --offline python docs/stage-e/e2-clarified/repros/di37_explicit_end_writers.py

Loads a small synthetic fixture with the E2 loader (a throwaway wm-eval-* database, dropped afterwards), then calls
each writer through the public API with a start only, with a start and an explicit end, and with an explicit end and
until_superseded=False (the caller-side workaround, shown only to locate the fault). `depend` is a control: a writer
with the same default that guards it. No reader is called; nothing is kept.
"""
import json
import sys

sys.path[:0] = [".", "src"]
from evaluation.loader import T, drop, load  # noqa: E402

FX = {"id": "repro-di37", "description": "synthetic", "profiles": [], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "physical-object", "id": "unit"},
    {"op": "entity", "kind": "physical-object", "id": "other"},
    {"op": "entity", "kind": "category", "id": "primed"},
    {"op": "entity", "kind": "occurrence", "id": "o-a"}, {"op": "entity", "kind": "occurrence", "id": "o-b"},
    {"op": "account", "id": "acc", "world": "w", "roles": {"patient": "unit"}, "start": "T1", "end": "T2"}]}

L = load(FX)
wm = L.wm
writers = {
    "claim_cause": lambda **kw: wm.claim_cause("w", "o-a", "o-b", **kw),
    "claim_effect": lambda **kw: wm.claim_effect("w", "acc", "initiates", "classified-as",
                                                 {"classified": "unit", "class": "primed"}, **kw),
    "describe_occurrence": lambda **kw: wm.describe_occurrence("w", "acc", "o-a", **kw),
    "depend (control)": lambda **kw: wm.depend("w", "unit", "other", **kw),
}
cases = {"start only": {"start": T("T3")},
         "start and end": {"start": T("T3"), "end": T("T5")},
         "start, end, until_superseded=False": {"start": T("T3"), "end": T("T5"), "until_superseded": False}}
out = {}
try:
    for w, call in writers.items():
        for label, kw in cases.items():
            try:
                call(**kw)
                out.setdefault(w, {})[label] = "written"
            except Exception as e:                          # report, never hide
                out.setdefault(w, {})[label] = f"{type(e).__name__}: {e}"
finally:
    drop(L)
print(json.dumps(out, indent=1))
