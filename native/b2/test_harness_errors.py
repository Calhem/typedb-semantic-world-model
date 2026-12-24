"""A lost connection is never recorded as a refusal, in any harness (stress kill, 2026-12-24)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "harness"))
from common import engine_errors  # noqa: E402


@pytest.mark.parametrize("module", ["b22_differential", "b23_differential"])
def test_engine_errors_pass_through(module):
    run = __import__(module).run

    def fail(e):
        raise e
    for cls in engine_errors():
        with pytest.raises(cls):
            run(lambda: fail(cls("connection lost")))
    assert run(lambda: fail(ValueError("no such slot"))) == ("refused", "ValueError", "no such slot")
