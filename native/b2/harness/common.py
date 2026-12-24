"""Shared by the B2 harnesses: the experimental server guard, B1's fixture databases and question records."""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
B1 = ROOT / "native/b1"
RESULTS = ROOT / "native/b2/results"


def engine_errors():
    """What a lost connection or a failing server raises. Never an answer: a harness that records refusals must let
    these through, or a dead server reads as a wrong answer (stress kill, 2026-12-24) or, failing on both sides, as a match."""
    from typedb.driver import TypeDBDriverException

    from native.b2.transport import Interrupted
    return (TypeDBDriverException, Interrupted, OSError)


def guard():
    addr = os.environ.get("WM_TYPEDB_ADDRESS", "")
    if not addr or addr.endswith(":1735"):
        raise SystemExit("set WM_TYPEDB_ADDRESS to an experimental server (never 1735, the retained one)")
    return addr


def databases():
    return json.loads((B1 / "results/databases.json").read_text())


def questions(fixture, sources=("asked", "judged", "generated")):
    f = B1 / f"results/questions/{fixture}.json"
    return [q for q in json.loads(f.read_text()) if q["source"] in sources and "answer" in q] if f.exists() else []


def params(q, production=False):
    """The question's arguments. A timeless question is asked with production's TIMELESS marker; B1's client takes
    None for it (it spells it as the earliest instant)."""
    at = lambda s: datetime.fromisoformat(s) if s else None      # noqa: E731
    t = at(q["t"])
    if production and q.get("timeless"):
        from worldmodel.semantics import TIMELESS
        t = TIMELESS
    return q["world"], q["type"], q["roles"], t, at(q["as_of"]), q["perspective"]


def pct(xs, p):
    xs = sorted(xs)
    return round(xs[int(p * (len(xs) - 1))], 1) if xs else None
