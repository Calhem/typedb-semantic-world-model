"""DI-30 30-b (LABS-1.076 items 66-70; D-MC-5): the calibration reference check when the activity has no accepted time.

The check compares the stated reference text with the instrument's certificates and does not depend on time (d3 §3;
G-6). "no certificate recorded for the instrument" only when the instrument has none. With no accepted activity time
(an unreviewed measurement, for the system) the certificates are every one recorded for the instrument, none judged
("time unknown"), and the check gains `time`: "unknown". `attested` stays None: no calibration is established without
an accepted time (SD-MEA-6). An accepted measurement is checked exactly as before. Defect tests (`test_defect_*`) fail
at the preceding executable revision. Both query paths."""

import pytest

from evaluation.loader import drop, load
from worldmodel import laboratory as lab

FX = {"id": "di30-refcheck", "profiles": ["laboratory"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"},
    {"op": "define_unit", "id": "pascal", "dimension": "pressure", "si_factor": 1},
    {"op": "define_quality_kind", "id": "pressure", "dimension": "pressure"},
    {"op": "entity", "kind": "social-object", "id": "contractor"},
    *[{"op": "entity", "kind": "physical-object", "id": f"v-{i}"} for i in ("match", "other", "none", "acc")],
    *[{"op": "entity", "kind": "physical-object", "id": f"g-{i}"} for i in ("match", "other", "none", "acc")],
    {"op": "certificate", "id": "c-match", "reference": "CAL-1"},
    {"op": "calibrate", "id": "cal-match", "world": "w", "certificate": "c-match", "instrument": "g-match",
     "start": "T1", "until_superseded": True},
    {"op": "certificate", "id": "c-other", "reference": "CAL-2"},
    {"op": "calibrate", "id": "cal-other", "world": "w", "certificate": "c-other", "instrument": "g-other",
     "start": "T1", "until_superseded": True},
    {"op": "certificate", "id": "c-acc", "reference": "CAL-4"},
    {"op": "calibrate", "id": "cal-acc", "world": "w", "certificate": "c-acc", "instrument": "g-acc",
     "start": "T1", "until_superseded": True},
    # unreviewed (contractor's, accepted by nobody): no accepted activity time for the system
    *[{"op": "measure", "id": f"m-{i}", "world": "w", "bearer": f"v-{i}", "quality": "pressure", "value": 100.0,
       "unit": "pascal", "uncertainty": 0.5, "start": "T6", "instrument": f"g-{i}", "calibration": ref,
       "attester": "contractor"} for i, ref in (("match", "CAL-1"), ("other", "CAL-1"), ("none", "CAL-3"))],
    # the system's own: accepted, judged at T6 as before
    {"op": "measure", "id": "m-acc", "world": "w", "bearer": "v-acc", "quality": "pressure", "value": 100.0,
     "unit": "pascal", "uncertainty": 0.5, "start": "T6", "instrument": "g-acc", "calibration": "CAL-4"}]}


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


def row(wm, i):
    (r,) = lab.measurement_calibration(wm, "w", f"v-{i}", "pressure")
    return r


def test_defect_the_stated_reference_matches_a_certificate_without_an_accepted_time(wm, L):
    r = row(wm, "match")                     # pre-DI-30: "no certificate recorded for the instrument"
    assert (r["acceptance"], r["usable"], r["attested"]) == ("unreviewed", False, None)
    assert r["reference_check"] == {"check": "matches a certificate", "time": "unknown",
                                    "certificates": [{"certificate": "c-match", "judgement": "time unknown"}]}


def test_defect_a_different_reference_is_reported_as_such_without_an_accepted_time(wm, L):
    r = row(wm, "other")
    assert r["reference_check"] == {"check": "no certificate with the stated reference", "time": "unknown",
                                    "certificates": []}


def test_no_certificate_recorded_only_when_the_instrument_has_none(wm, L):
    r = row(wm, "none")
    assert r["reference_check"]["check"] == "no certificate recorded for the instrument"


def test_an_accepted_measurement_is_checked_as_before(wm, L):
    r = row(wm, "acc")
    assert r["acceptance"] == "accepted" and r["attested"]["judgement"] == "established"
    assert r["reference_check"] == {"check": "matches a certificate",
                                    "certificates": [{"certificate": "c-acc", "judgement": "established"}]}
