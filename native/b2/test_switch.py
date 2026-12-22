"""The switch: off by default, no silent fallback. No database needed.

    PYTHONPATH=. uv run --offline python -m pytest -q native/b2/test_switch.py"""
import pytest

from native.b2 import switch


class Production:
    def holds(self):
        return "production"

    def writer(self):
        return "written"


class Native:
    def holds(self):
        return "native"


def test_default_is_production_itself():
    p = Production()
    assert switch.switched(p, env={}) is p
    assert switch.switched(p, env={"WM_NATIVE_READERS": " , "}) is p


def test_enabled_reader_goes_native_and_the_rest_to_production():
    w = switch.switched(Production(), lambda p: Native(), env={"WM_NATIVE_READERS": "holds"})
    assert w.holds() == "native" and w.writer() == "written"


def test_unknown_reader_is_refused():
    with pytest.raises(ValueError, match="unknown readers"):
        switch.enabled({"WM_NATIVE_READERS": "holds,hold"})


def test_reader_without_native_version_is_refused():
    with pytest.raises(ValueError, match="no native version yet"):
        switch.switched(Production(), lambda p: Native(), env={"WM_NATIVE_READERS": "visible"})


# The readers that have a native version so far (one increment at a time).
DONE = {"visible", "identity", "holds", "judgement", "value_at", "value_of", "facts_about", "history"}


def test_native_readers_are_exactly_the_finished_increments():
    from native.b2.readers import NativeReaders
    assert {n for n in switch.READERS if callable(getattr(NativeReaders, n, None))} == DONE


def test_parse_datetime_matches_production():
    from datetime import datetime, timezone
    from native.b2.transport import parse_datetime
    assert parse_datetime("2030-01-01T00:00:01.123456789+00:00") == datetime(2030, 1, 1, 0, 0, 1, 123456, timezone.utc)
    assert parse_datetime("2030-01-01T02:00:00+02:00") == datetime(2030, 1, 1, tzinfo=timezone.utc)
    assert parse_datetime(None) is None


def test_native_identity_only_arranges_typedb_answers():
    from native.b2.readers import NativeIdentity
    links = [{"x": "a", "y": "b", "j": [{"j": "holds"}], "sup": [{"a": "s1", "d": 0}], "prop": []},
             {"x": "b", "y": "c", "j": [{"j": "does-not-hold"}], "sup": [{"a": "s2", "d": 1}], "prop": [{"a": "p1"}]}]
    groups = [{"xi": "a", "kind": "reach", "yi": "b"}, {"xi": "a", "kind": "members", "yi": "b"},
              {"xi": "b", "kind": "reach", "yi": "a"}, {"xi": "b", "kind": "members", "yi": "a"}]
    conflicts = [{"xi": "a", "n": 0}, {"xi": "b", "n": 0}]
    i = NativeIdentity(links, groups, conflicts)
    assert i.judged == {("a", "b"): ("established", ("s1",), 0), ("b", "c"): ("denied", ("s2",), 1)}
    assert i.members("a") == ["a", "b"] and i.canonical("b") == "a" and i.members("z") == ["z"]
    assert i.proposed == [("p1", "b", "c")] and i.conflicts == []
    assert i.links == [{"same": ["a", "b"], "judgement": "established", "support": ["s1"], "depth": 0, "merges": True}]


def test_transport_refuses_an_answer_read_on_a_closed_connection():
    """R-10: the driver ends a stream early, without an error, when it is closed during the read. The transport refuses
    any answer whose connection closed by the end of the read."""
    import pytest
    from native.b2.transport import DriverTransport, Interrupted

    class Rows:
        def is_concept_rows(self):
            return True

        def as_concept_rows(self):
            return iter(())                     # a stream the close ended early: no rows, no error

    class Tx:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def query(self, text):
            return type("Q", (), {"resolve": lambda s: Rows()})()

    class Driver:
        open = True

        def transaction(self, db, kind):
            return Tx()

        def is_open(self):
            return self.open

    d = Driver()
    t = DriverTransport(d, "db")
    assert t.ask("match ...;") == []
    d.open = False
    with pytest.raises(Interrupted):
        t.ask("match ...;")
