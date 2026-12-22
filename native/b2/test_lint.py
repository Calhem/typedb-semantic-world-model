"""The engine-defect check (lint.py): on the library's own files, on functions and queries, and that nothing reaches the
server without it.

The texts that must be refused are engine crash forms, so they are not in this repository: the last test reads them
from the file named by WM_PRIVATE_LINT_CASES and is skipped without it (the B2.3 review records its result)."""
import inspect
import json
import os
from pathlib import Path

import pytest

from native.b2 import lint, readers, transport

HERE = Path(__file__).resolve().parent
PRIVATE = os.environ.get("WM_PRIVATE_LINT_CASES")


def test_the_hand_written_library_has_no_tl_p_11_form():
    for f in [*sorted((HERE / "library").glob("*.tql")), *sorted((HERE.parent / "b1/library").glob("*.tql"))]:
        assert lint.tlp11_sites(f.read_text()) == [], f.name


def test_calls_whose_columns_are_all_used_or_whose_arguments_come_from_outside_pass():
    text = """fun f($r: integer) -> { string }:
  match
    { $r > 0; let $a, $b in g($r); $b == "x"; let $s = $a; } or { $r == 0; let $s = "none"; };
  return { $s };"""
    assert lint.tlp11_sites(text) == []


def test_functions_and_the_query_after_them_are_checked_apart():
    text = 'with fun f($x: integer) -> { integer }:\n  match let $y = $x;\n  return { $y };\nmatch let $z in f(1);\nselect $z;'
    bodies = lint._bodies(text)
    assert [n for n, _ in bodies] == ["f", "query"] and "select $z" in bodies[1][1] and "return" in bodies[0][1]


def test_a_subquery_does_not_see_its_siblings_and_strings_are_not_code():
    text = lint._mask('fetch { "a": [ match $x isa t; ], "b": [ match $y isa t, has n "} or { $x"; ] };')
    _, brackets = lint._groups(text)
    seen = lint._in_scope(text, brackets, text.index("$y"))
    assert "$y" in seen and "$x" not in seen


def test_a_disjunction_is_the_chain_of_its_own_branches():
    text = "match { $a; } or { { $b; } or { $c; }; }; not { $d; };"
    braces, _ = lint._groups(text)
    assert sorted(len(c) for c in lint._chains(text, braces)) == [2, 2]


def test_install_applies_the_check_before_writing():
    src = inspect.getsource(readers.NativeReaders.install)
    assert src.index("lint.check(text)") < src.index("TransactionType.SCHEMA")


@pytest.mark.parametrize("method", ["ask", "documents"])
def test_a_refused_query_never_reaches_the_server(method, monkeypatch):
    class NoDriver:
        def transaction(self, *a):
            raise AssertionError("the query was sent")

    def refuse(text, what="native library"):
        raise lint.EngineDefectForm(what)
    monkeypatch.setattr(lint, "check", refuse)
    lint._check_shape.cache_clear()
    t = transport.DriverTransport(NoDriver(), "db")
    with pytest.raises(lint.EngineDefectForm):
        getattr(t, method)("match $x isa refused-query-shape;")
    assert t.requests == 0


def test_native_code_opens_transactions_only_in_the_checked_places():
    """Every query goes through DriverTransport; the others are install's own schema write and
    roundtrips.py, which measures the connection with fixed queries of its own."""
    sites = {f.name: f.read_text().count(".transaction(") for f in HERE.glob("*.py") if not f.name.startswith("test_")}
    assert {n: c for n, c in sites.items() if c} == {"transport.py": 2, "readers.py": 1, "roundtrips.py": 1}


@pytest.mark.skipif(not PRIVATE, reason="crash forms are kept privately (WM_PRIVATE_LINT_CASES)")
def test_the_private_crash_forms_are_refused_and_their_controls_allowed():
    cases = json.loads(Path(PRIVATE).read_text())
    for name, text in cases["refused"].items():
        assert lint.tlp11_sites(text), name
    for name, text in cases["allowed"].items():
        assert lint.tlp11_sites(text) == [], name
