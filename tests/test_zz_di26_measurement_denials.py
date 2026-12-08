"""DI-26 (LABS-1.076 items 50-56): measured content and its denials.

26-A (D-CM-6, DX-4; v0.2 §5.3): an accepted denial of a compared measurement's reported content, in force at t (without
t: over an overlapping valid time), from the same or a nearer world, disputes it: `compare_measurements` is DISPUTED,
the measurement's `disputed_by` names the denial and the denial is listed in `denials` (with `denies`). Unreviewed or
rejected denials dispute nothing; a denial of an unaccepted measurement disputes nothing that is compared.
26-B (SD-MEA-1): with t, `measurements` keeps every attestation in force at t, denials too (`polarity` False, never
usable); the measured attestation's own acceptance and usability are unchanged.
Temporal kinds: a bounded interval, an instant (DI-33), until superseded; a denial outside the measurement's valid
time disputes nothing. Defect tests (`test_defect_*`) fail at the preceding executable revision. Both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import Status

B = ("acc", "den", "unrev", "rej", "unacc", "inst", "pers", "apart", "clash")
FX = {"id": "di26-denials", "profiles": ["organisation"], "steps": [
    *[{"op": "entity", "kind": "physical-object", "id": i} for i in ("inspector", "auditor") + B],
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"}, {"op": "define_unit", "id": "kg", "dimension": "mass"},
    {"op": "define_quality_kind", "id": "mass", "dimension": "mass"},
    *[{"op": "measure", "id": f"m-{b}", "world": "w", "bearer": b, "quality": "mass", "value": 1.5, "unit": "kg",
       "uncertainty": 0.01, "start": "T3", "end": "T4"} for b in ("acc", "den", "unrev", "rej", "apart", "clash")],
    {"op": "measure", "id": "m-clash2", "world": "w", "bearer": "clash", "quality": "mass", "value": 2.0, "unit": "kg",
     "uncertainty": 0.01, "start": "T3", "end": "T4"},
    {"op": "measure", "id": "m-unacc", "world": "w", "bearer": "unacc", "quality": "mass", "value": 1.5, "unit": "kg",
     "uncertainty": 0.01, "start": "T3", "end": "T4", "attester": "inspector"},
    {"op": "measure", "id": "m-inst", "world": "w", "bearer": "inst", "quality": "mass", "value": 1.5, "unit": "kg",
     "uncertainty": 0.01, "start": "T3"},
    {"op": "measure", "id": "m-pers", "world": "w", "bearer": "pers", "quality": "mass", "value": 1.5, "unit": "kg",
     "uncertainty": 0.01, "start": "T3", "persists": True}]}

# bearer -> (denial interval, verdict on the denial: None = unreviewed)
DENIALS = {"den": (("T3", "T5"), "accepted"), "unrev": (("T3", "T5"), None), "rej": (("T3", "T5"), "rejected"),
           "unacc": (("T3", "T5"), "accepted"), "inst": (("T3", "T4"), "accepted"),
           "pers": (("T5", "T6"), "accepted"), "apart": (("T5", "T6"), "accepted")}


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    wm, loaded.denials = loaded.wm, {}
    for b, ((s, e), v) in DENIALS.items():
        m = [x for x in wm.measurements("w", b, "mass", perspective="inspector" if b == "unacc" else "system")
             if x["attestation"] == loaded.contents[f"m-{b}"]][0]
        lo, hi = m["range"]
        den = wm.deny("w", "has-quality", {"bearer": b, "quality": "mass", "unit": m["unit"]},
                      params={"lower": lo, "upper": hi, "coverage-level": m["coverage_level"]}, start=T(s), end=T(e),
                      attester="auditor")
        if v:
            wm.accept(den, verdict=v, holder="system")
        loaded.denials[b] = den
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def m_(L, b):
    return L.contents[f"m-{b}"]


def compare(wm, b, t=None):
    return wm.compare_measurements("w", b, "mass", T(t) if t else None)


# ---- 26-A: an accepted denial disputes the compared measurement ---------------------------------------------------------
@pytest.mark.parametrize("t", [None, "T3h15"])
def test_defect_an_accepted_denial_disputes_the_measurement(wm, L, t):
    c = compare(wm, "den", t)
    d = L.denials["den"]
    assert c["status"] == Status.DISPUTED                      # pre-26-A: ASSERTED (no t), NOT_YET_KNOWN (t)
    assert [(m["attestation"], m["disputed_by"]) for m in c["measurements"]] == [(m_(L, "den"), [d])]
    assert [(x["attestation"], x["acceptance"], x["usable"], x["denies"]) for x in c["denials"]] == \
        [(d, "accepted", False, [m_(L, "den")])]


@pytest.mark.parametrize("t", [None, "T3"])
def test_defect_an_instant_measurement_is_disputed_by_a_denial_covering_it(wm, L, t):
    c = compare(wm, "inst", t)
    assert c["status"] == Status.DISPUTED
    assert c["measurements"][0]["disputed_by"] == [L.denials["inst"]]


def test_until_superseded_is_disputed_only_while_the_denial_is_in_force(wm, L):
    d = L.denials["pers"]
    before = compare(wm, "pers", "T4")
    assert (before["status"], before["denials"], before["measurements"][0]["disputed_by"]) == (Status.ASSERTED, [], [])
    assert compare(wm, "pers", "T5h15")["status"] == Status.DISPUTED
    assert compare(wm, "pers")["measurements"][0]["disputed_by"] == [d]


def test_a_denial_outside_the_valid_time_disputes_nothing(wm, L):
    c = compare(wm, "apart")
    assert (c["status"], c["measurements"][0]["disputed_by"]) == (Status.ASSERTED, [])
    assert [(x["attestation"], x["denies"]) for x in c["denials"]] == [(L.denials["apart"], [])]


@pytest.mark.parametrize("b,acceptance", [("unrev", "unreviewed"), ("rej", "rejected")])
def test_unreviewed_and_rejected_denials_dispute_nothing(wm, L, b, acceptance):
    c = compare(wm, b)
    assert (c["status"], c["measurements"][0]["disputed_by"]) == (Status.ASSERTED, [])
    assert [(x["attestation"], x["acceptance"], x["denies"]) for x in c["denials"]] == [(L.denials[b], acceptance, [])]


def test_a_denial_of_an_unaccepted_measurement_disputes_nothing_compared(wm, L):
    c = compare(wm, "unacc")
    assert (c["status"], c["measurements"]) == (Status.UNKNOWN, [])
    assert [a["attestation"] for a in c["alternatives"]] == [m_(L, "unacc")]
    assert [(x["attestation"], x["denies"]) for x in c["denials"]] == [(L.denials["unacc"], [])]


def test_an_incompatible_pair_is_unchanged(wm, L):
    c = compare(wm, "clash")
    assert c["status"] == Status.DISPUTED and [p["relation"] for p in c["pairs"]] == ["incompatible"]
    assert [m["disputed_by"] for m in c["measurements"]] == [[], []] and c["denials"] == []


# ---- 26-B: t is valid time, denials kept --------------------------------------------------------------------------------
def test_defect_measurements_at_t_keeps_a_denial_in_force(wm, L):
    at = {m["attestation"]: m for m in wm.measurements("w", "den", "mass", T("T3h15"))}
    d, m = L.denials["den"], m_(L, "den")
    assert set(at) == {m, d}                                   # pre-26-B: the denial is left out
    assert (at[d]["polarity"], at[d]["usable"], at[d]["acceptance"]) == (False, False, "accepted")
    assert (at[m]["polarity"], at[m]["usable"], at[m]["acceptance"]) == (True, True, "accepted")   # unchanged


def test_measurements_at_t_by_temporal_kind(wm, L):
    def ids(b, t):
        return sorted(x["attestation"] for x in wm.measurements("w", b, "mass", T(t)))
    assert ids("den", "T4h15") == [L.denials["den"]]          # the measurement ended at T4, the denial is in force
    assert ids("inst", "T3") == sorted([m_(L, "inst"), L.denials["inst"]])
    assert ids("inst", "T3h15") == [L.denials["inst"]]        # an instant holds at its instant only
    assert ids("pers", "T4") == [m_(L, "pers")]
    assert ids("pers", "T5h15") == sorted([m_(L, "pers"), L.denials["pers"]])
    assert ids("acc", "T5") == []                             # nothing in force: silent attestations are left out


def test_without_t_every_attestation_is_listed_as_before(wm, L):
    every = wm.measurements("w", "den", "mass")
    assert sorted(x["attestation"] for x in every) == sorted([m_(L, "den"), L.denials["den"]])
