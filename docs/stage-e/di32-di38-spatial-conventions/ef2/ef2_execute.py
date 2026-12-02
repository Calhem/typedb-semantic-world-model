"""EF-2 measurement wrapper (LABS-1.071). NOT the frozen evaluator, and not a scoring change to it.

With DI-32/DI-38 the identity answer reports `basis: {"convention": "frame-identity"}` (an authorised additive field,
D-32-1). The frozen gap probe G-S-05 selects `basis` and tests `returned in accept`; a dict is unhashable, so the
frozen harness raises TypeError and aborts the whole run at G-S-05 (evaluator limitation EF-2, recorded in the
LABS-1.071 review). The frozen files are left unchanged.

This wrapper runs the frozen harness exactly as `scripts/e2_execute.py` does, with one difference, confined to gap
probes: inside `probe`, a selected value that is a dict or a list is turned into its canonical JSON text before the
`in accept` test. Every value the frozen code could already compare (str, number, bool, None) is passed through
unchanged, so every question that the frozen harness scores without raising is scored identically; only a probe that
would raise gets a result (for G-S-05, the text is not in ["absent"], so `fabricated-answer`).

    cd <checkout of the production revision>
    uv run --offline python -I <this script> --root . --questions ... --fixtures ... --out <run dir> --gold-commit ...
"""
import json
import runpy
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[args.index("--root") + 1]).resolve()
sys.path[:0] = [str(root), str(root / "src")]
import evaluation.e2.score as S  # noqa: E402

_select, _probe = S.select, S.probe


def _comparable_select(*a, **k):
    v = _select(*a, **k)
    return json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v


def probe(*a, **k):
    S.select = _comparable_select
    try:
        return _probe(*a, **k)
    finally:
        S.select = _select


S.probe = probe
sys.argv = [str(root / "scripts" / "e2_execute.py")] + args
runpy.run_path(str(root / "scripts" / "e2_execute.py"), run_name="__main__")
