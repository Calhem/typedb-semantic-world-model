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


def test_native_readers_define_no_reader_yet():
    from native.b2.readers import NativeReaders
    assert not [n for n in switch.READERS if callable(getattr(NativeReaders, n, None))]
