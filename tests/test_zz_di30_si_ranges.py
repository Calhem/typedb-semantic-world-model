"""DI-30 30-a (LABS-1.076 items 66-70; D-ME-10): `measurements` reports every range in the dimension's SI unit.

has-quality content is reported in the SI unit (D-C-1; v0.2 §3.3). `measure` already stores SI; a generic statement
may state another unit of the dimension, and its range is converted (scale and offset), the stated range and unit kept
in `stated` (additive). An SI range is reported as stored, with no `stated`. Defect tests (`test_defect_*`) fail at the
preceding executable revision. Both query paths."""

import pytest

from evaluation.loader import drop, load

FX = {"id": "di30-si", "profiles": ["laboratory"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"},
    {"op": "define_unit", "id": "kilogram", "dimension": "mass", "si_factor": 1},
    {"op": "define_unit", "id": "gram", "dimension": "mass", "si_factor": 0.001},
    {"op": "define_unit", "id": "kelvin", "dimension": "temperature", "si_factor": 1},
    {"op": "define_unit", "id": "degree-celsius", "dimension": "temperature", "si_factor": 1, "si_offset": 273.15},
    {"op": "define_quality_kind", "id": "mass", "dimension": "mass"},
    {"op": "define_quality_kind", "id": "temperature", "dimension": "temperature"},
    {"op": "entity", "kind": "physical-object", "id": "crate"},
    {"op": "entity", "kind": "physical-object", "id": "scale"},
    {"op": "entity", "kind": "social-object", "id": "supplier"},
    {"op": "attest", "id": "stmt-g", "world": "w", "type": "has-quality",
     "roles": {"bearer": "crate", "quality": "mass", "unit": "gram"},
     "params": {"lower": 1480.0, "upper": 1520.0, "coverage-level": 0.95}, "start": "T3", "until_superseded": True,
     "attester": "supplier", "accepted_by": ["system"]},
    {"op": "attest", "id": "stmt-kg", "world": "w", "type": "has-quality",
     "roles": {"bearer": "crate", "quality": "mass", "unit": "kilogram"},
     "params": {"lower": 1.49, "upper": 1.51, "coverage-level": 0.95}, "start": "T3", "until_superseded": True,
     "attester": "supplier", "accepted_by": ["system"]},
    {"op": "attest", "id": "stmt-c", "world": "w", "type": "has-quality",
     "roles": {"bearer": "crate", "quality": "temperature", "unit": "degree-celsius"},
     "params": {"lower": 20.0, "upper": 22.0, "coverage-level": 0.95}, "start": "T3", "until_superseded": True,
     "attester": "supplier", "accepted_by": ["system"]},
    {"op": "measure", "id": "meas", "world": "w", "bearer": "crate", "quality": "mass", "value": 1.512,
     "unit": "kilogram", "uncertainty": 0.004, "k": 2, "start": "T5", "instrument": "scale"}]}


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def entry(wm, L, quality, name):
    (e,) = [e for e in wm.measurements("w", "crate", quality) if e["attestation"] in L.written[name]]
    return e


def test_defect_a_range_stated_in_grams_is_reported_in_kilograms(wm, L):
    e = entry(wm, L, "mass", "stmt-g")                 # pre-DI-30: (1480.0, 1520.0) "gram"
    assert e["unit"] == "kilogram" and e["range"] == pytest.approx((1.48, 1.52), abs=1e-12)
    assert e["stated"] == {"range": (1480.0, 1520.0), "unit": "gram"}


def test_defect_an_offset_unit_is_converted_with_its_offset(wm, L):
    e = entry(wm, L, "temperature", "stmt-c")
    assert e["unit"] == "kelvin" and e["range"] == pytest.approx((293.15, 295.15), abs=1e-9)
    assert e["stated"]["unit"] == "degree-celsius"


def test_an_si_range_is_reported_as_stored(wm, L):
    for name, rng in (("stmt-kg", (1.49, 1.51)), ("meas", (1.504, 1.52))):
        e = entry(wm, L, "mass", name)
        assert e["unit"] == "kilogram" and e["range"] == pytest.approx(rng, abs=1e-12) and "stated" not in e


def test_compare_measurements_lists_the_statement_in_si(wm, L):
    out = wm.compare_measurements("w", "crate", "mass")
    (s,) = [s for s in out["statements"] if s["attestation"] in L.written["stmt-g"]]
    assert s["unit"] == "kilogram" and s["range"] == pytest.approx((1.48, 1.52), abs=1e-12)
