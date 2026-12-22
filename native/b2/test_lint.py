"""The install-time engine-defect check (lint.py) on the library's own files, and that install applies it."""
import inspect
from pathlib import Path

from native.b2 import lint, readers

HERE = Path(__file__).resolve().parent


def test_the_hand_written_library_has_no_tl_p_11_form():
    for f in sorted((HERE / "library").glob("*.tql")):
        assert lint.tlp11_sites(f.read_text()) == [], f.name


def test_calls_whose_columns_are_all_used_or_whose_arguments_come_from_outside_pass():
    text = """fun f($r: integer) -> { string }:
  match
    { $r > 0; let $a, $b in g($r); $b == "x"; let $s = $a; } or { $r == 0; let $s = "none"; };
  return { $s };"""
    assert lint.tlp11_sites(text) == []


def test_install_applies_the_check_before_writing():
    src = inspect.getsource(readers.NativeReaders.install)
    assert src.index("lint.check(text)") < src.index("TransactionType.SCHEMA")
