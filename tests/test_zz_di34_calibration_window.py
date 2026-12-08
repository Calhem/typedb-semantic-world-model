"""DI-34 (LABS-1.076 items 61-65; SD-MEA-6): calibration is judged throughout an uncertain activity start window.

Established only if established at every instant of the window (both bounds and every validity transition of the
instrument's calibration claims inside it); never at one bound. Otherwise not established: DISPUTED when a dispute was
found (preserved), else "not established" (UNKNOWN), support empty; `in_force` the certificates established throughout;
`window` lists each judged instant. A certain start is judged at that instant, as before (no `window`). Defect tests
(`test_defect_*`) fail at the preceding executable revision. Both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel import laboratory as lab
from worldmodel.semantics import Status

INSTR = ("gap", "disp", "exp", "one", "two", "exact")
FX = {"id": "di34-window", "profiles": ["laboratory"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"},
    {"op": "define_unit", "id": "pascal", "dimension": "pressure", "si_factor": 1},
    {"op": "define_quality_kind", "id": "pressure", "dimension": "pressure"},
    *[{"op": "entity", "kind": "physical-object", "id": f"v-{i}"} for i in INSTR],
    *[{"op": "entity", "kind": "physical-object", "id": f"g-{i}"} for i in INSTR],
    {"op": "entity", "kind": "physical-object", "id": "qa"},
    *[{"op": "certificate", "id": f"c-{c}", "reference": f"REF-{c}"} for c in
      ("gap-a", "gap-b", "disp", "exp", "one", "two-a", "two-b", "exact")],
    # a gap inside the window [T8, T16]: a [T2, T10), b from T14 (SU-M-06's pattern)
    {"op": "calibrate", "id": "cal-gap-a", "world": "w", "certificate": "c-gap-a", "instrument": "g-gap", "start": "T2",
     "end": "T10"},
    {"op": "calibrate", "id": "cal-gap-b", "world": "w", "certificate": "c-gap-b", "instrument": "g-gap", "start": "T14",
     "until_superseded": True},
    # an accepted denial from T12 inside the window [T10, T14] (SU-M-07's pattern)
    {"op": "calibrate", "id": "cal-disp", "world": "w", "certificate": "c-disp", "instrument": "g-disp", "start": "T2",
     "until_superseded": True},
    {"op": "deny", "id": "den-disp", "world": "w", "type": "calibration-of",
     "roles": {"certificate": "c-disp", "calibrated": "g-disp"}, "start": "T12", "until_superseded": True,
     "attester": "qa", "accepted_by": ["system"]},
    # expiry inside the window [T9, T13] (M-022's pattern)
    {"op": "calibrate", "id": "cal-exp", "world": "w", "certificate": "c-exp", "instrument": "g-exp", "start": "T1",
     "end": "T11"},
    # established throughout: one certificate; two overlapping certificates
    {"op": "calibrate", "id": "cal-one", "world": "w", "certificate": "c-one", "instrument": "g-one", "start": "T2",
     "until_superseded": True},
    {"op": "calibrate", "id": "cal-two-a", "world": "w", "certificate": "c-two-a", "instrument": "g-two", "start": "T2",
     "end": "T12"},
    {"op": "calibrate", "id": "cal-two-b", "world": "w", "certificate": "c-two-b", "instrument": "g-two", "start": "T10",
     "until_superseded": True},
    {"op": "calibrate", "id": "cal-exact", "world": "w", "certificate": "c-exact", "instrument": "g-exact",
     "start": "T1", "end": "T11"},
    *[{"op": "measure", "id": f"m-{i}", "world": "w", "bearer": f"v-{i}", "quality": "pressure", "value": 100.0,
       "unit": "pascal", "uncertainty": 0.5, "start": start, "instrument": f"g-{i}", "calibration": "REF-x"}
      for i, start in (("gap", ["T8", "T16"]), ("disp", ["T10", "T14"]), ("exp", ["T9", "T13"]),
                       ("one", ["T8", "T16"]), ("two", ["T8", "T16"]), ("exact", "T9"))]]}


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


def attested(wm, i):
    (row,) = lab.measurement_calibration(wm, "w", f"v-{i}", "pressure")
    return row["attested"]


def ids(L, *names):
    return sorted(a for n in names for a in L.written[n])


def test_defect_a_gap_inside_the_window_is_not_established(wm, L):
    a = attested(wm, "gap")                  # pre-DI-34: established, judged at the window's earliest bound T8
    assert (a["holds"], a["status"], a["judgement"], a["support"], a["in_force"]) == \
        (None, Status.UNKNOWN, "not established", [], [])
    assert [(j["at"], j["judgement"]) for j in a["window"]["judgements"]] == \
        [(T("T8"), "established"), (T("T10"), "expired"), (T("T14"), "established"), (T("T16"), "established")]


def test_defect_a_dispute_inside_the_window_is_preserved(wm, L):
    a = attested(wm, "disp")                 # pre-DI-34: established at T10
    assert (a["status"], a["judgement"], a["support"], a["in_force"]) == (Status.DISPUTED, "disputed", [], [])
    assert [j["judgement"] for j in a["window"]["judgements"]] == ["established", "disputed", "disputed"]


def test_defect_an_expiry_inside_the_window_is_not_established(wm, L):
    a = attested(wm, "exp")
    assert (a["status"], a["judgement"], a["support"]) == (Status.UNKNOWN, "not established", [])


def test_established_throughout_by_one_certificate(wm, L):
    a = attested(wm, "one")
    assert (a["holds"], a["judgement"], a["support"], a["in_force"]) == (True, "established", ids(L, "cal-one"),
                                                                         ["c-one"])


def test_established_throughout_by_overlapping_certificates(wm, L):
    a = attested(wm, "two")
    assert (a["holds"], a["judgement"], a["support"]) == (True, "established", ids(L, "cal-two-a", "cal-two-b"))
    assert a["in_force"] == []               # neither certificate is established throughout on its own


def test_a_certain_start_is_judged_at_that_instant_as_before(wm, L):
    a = attested(wm, "exact")
    assert (a["judgement"], a["in_force"], "window" in a) == ("established", ["c-exact"], False)
    assert a == lab.calibration_status(wm, "w", "g-exact", T("T9"))
