"""DI-39 part 39-B (LABS-1.077, items 23-29): the profile readers judge "at the act's start" at every admissible
account's start (DI-36's `_admissible_accounts`, SD-CAU-10), never at the lowest-id (representative) account's. A
judgement is reported only when it is the same at every start; where the accounts disagree it is None and each start's
judgement is listed (`by_start`). The representative stays the compatibility presentation (`start`, `end`).

Identifier permutation: each scenario is written twice, identical except that the lowest attestation id is the early
account (P1, ids "a0-*") or the late one (P2, ids "z9-*"; generated ids are "att:<hex>"). Defect tests compare the two
and fail at the preceding revision (c28c1dc, 39-A), where the answer depends on which account has the lowest id.
Both query paths. Disposable databases only (wm-eval-*)."""

import pytest

from evaluation.loader import T, drop, load

PAIRS = ("p1", "p2")
FIRST = {"p1": "a0", "p2": "z9"}


def twice(make):
    return [s for p in PAIRS for s in make(p, FIRST[p])]


FX = {"id": "di39-account-timing", "profiles": ["organisation", "mechanical", "laboratory"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("alice", "bea", "auditor")] +
    [{"op": "entity", "kind": "category", "id": "action"}, {"op": "entity", "kind": "category", "id": "agent"},
     {"op": "entity", "kind": "category", "id": "measurement"},
     {"op": "entity", "kind": "organisation", "id": "acme"}, {"op": "entity", "kind": "social-role", "id": "manager"},
     {"op": "entity", "kind": "physical-object", "id": "gbx"}, {"op": "entity", "kind": "physical-object", "id": "b1"},
     {"op": "entity", "kind": "physical-object", "id": "b2"}, {"op": "entity", "kind": "physical-object", "id": "crate"},
     {"op": "entity", "kind": "physical-object", "id": "scale"},
     {"op": "world", "id": "w", "kind": "actual"},
     {"op": "define_unit", "id": "kilogram", "dimension": "mass", "si_factor": 1},
     {"op": "define_quality_kind", "id": "mass", "dimension": "mass"},
     {"op": "certificate", "id": "cert", "reference": "C-1"},
     {"op": "calibrate", "id": "cal", "world": "w", "certificate": "cert", "instrument": "scale", "start": "T11",
      "until_superseded": True}] +
    [{"op": "entity", "kind": "occurrence", "id": f"{o}-{p}"} for p in PAIRS
     for o in ("o-agree", "o-late", "o-link", "o-off", "o-rp")] +
    # agreement: the occurrence exists throughout, the link holds throughout
    twice(lambda p, f: [
        {"op": "declare_existence", "id": f"ex-agree-{p}", "world": "w", "thing": f"o-agree-{p}", "start": "T1",
         "end": "T30"},
        {"op": "account", "id": f"d-agree-{p}", "world": "w", "roles": {"actor": "alice"}, "start": "T12",
         "end": "T13", "kind": "action"},
        {"op": "account_again", "id": f"{f}-agree", "world": "w", "description": f"d-agree-{p}", "start": "T10",
         "end": "T11"},
        {"op": "describe_occurrence", "id": f"lk-agree-{p}", "world": "w", "description": f"d-agree-{p}",
         "occurrence": f"o-agree-{p}", "start": "T1", "until_superseded": True}]) +
    # status disagreement: the occurrence exists only from T11 (before creation it does not exist)
    twice(lambda p, f: [
        {"op": "declare_existence", "id": f"ex-late-{p}", "world": "w", "thing": f"o-late-{p}", "start": "T11",
         "end": "T30"},
        {"op": "account", "id": f"d-late-{p}", "world": "w", "roles": {"actor": "alice"}, "start": "T12",
         "end": "T13", "kind": "action"},
        {"op": "account_again", "id": f"{f}-late", "world": "w", "description": f"d-late-{p}", "start": "T10",
         "end": "T11"},
        {"op": "describe_occurrence", "id": f"lk-late-{p}", "world": "w", "description": f"d-late-{p}",
         "occurrence": f"o-late-{p}", "start": "T1", "until_superseded": True}]) +
    # link disagreement: the describes link is in effect only from T11
    twice(lambda p, f: [
        {"op": "declare_existence", "id": f"ex-link-{p}", "world": "w", "thing": f"o-link-{p}", "start": "T1",
         "end": "T30"},
        {"op": "account", "id": f"d-link-{p}", "world": "w", "roles": {"actor": "alice"}, "start": "T12",
         "end": "T13", "kind": "action"},
        {"op": "account_again", "id": f"{f}-link", "world": "w", "description": f"d-link-{p}", "start": "T10",
         "end": "T11"},
        {"op": "describe_occurrence", "id": f"lk-link-{p}", "world": "w", "description": f"d-link-{p}",
         "occurrence": f"o-link-{p}", "start": "T11", "until_superseded": True}]) +
    # an official act whose official holds the office only from T11
    [{"op": "appoint", "id": "ap", "world": "w", "holder": "bea", "office": "manager", "context": "acme",
      "start": "T11", "until_superseded": True}] +
    twice(lambda p, f: [
        {"op": "act_in_office", "id": f"act-{p}", "world": "w", "official": "bea", "office": "manager",
         "context": "acme", "start": "T12", "end": "T13"},
        {"op": "account_again", "id": f"{f}-act", "world": "w", "description": f"act-{p}", "start": "T10",
         "end": "T11"}]) +
    # a replacement: the occurrence exists only from T11
    twice(lambda p, f: [
        {"op": "declare_existence", "id": f"ex-rp-{p}", "world": "w", "thing": f"o-rp-{p}", "start": "T11",
         "end": "T30"},
        {"op": "replace_part", "id": f"rp-{p}", "world": "w", "assembly": "gbx", "removed": ["b1"], "fitted": "b2",
         "start": "T12", "end": "T13"},
        {"op": "account_again", "id": f"{f}-rp", "world": "w", "description": f"rp-{p}", "start": "T10",
         "end": "T11"},
        {"op": "describe_occurrence", "id": f"lk-rp-{p}", "world": "w", "description": f"rp-{p}",
         "occurrence": f"o-rp-{p}", "start": "T1", "until_superseded": True}]) +
    # a measurement whose activity gets a second account at T10, before the calibration (from T11)
    [{"op": "measure", "id": "meas", "world": "w", "bearer": "crate", "quality": "mass", "value": 1.5,
      "unit": "kilogram", "uncertainty": 0.01, "start": "T12", "end": "T13", "instrument": "scale",
      "calibration": "C-1"}])}


@pytest.fixture(scope="module")
def L(driver):
    loaded = load(FX, driver)
    act = loaded.wm.measurements("w", "crate", "mass")[0]["records"][0]["activities"][0]["activity"]
    loaded.wm.attest("w", event=act, start=T("T10"), end=T("T11"))           # a second admissible account
    loaded.activity = act
    yield loaded
    drop(loaded)


@pytest.fixture(params=[True, False], ids=["selective", "full"])
def wm(L, request):
    L.wm.selective = request.param
    yield L.wm
    L.wm.selective = True


def instant(spec):
    x = T(spec)
    return getattr(x, "earliest", x)


def ca(wm, d):
    return wm.check_action("w", d)


def strip(x):
    """An answer without its identifiers and presentation (the representative's start/end, account ids), for comparing
    the two permutations."""
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items()
                if k not in ("event", "start", "end", "usable_accounts", "occurrence", "support", "attestations",
                             "description", "applicable", "grants", "conflict")}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x


# ---- defects at the preceding revision (identifier order decides the answer) ----------------------------------------
@pytest.mark.parametrize("case", ["late", "link"])
def test_defect_check_action_does_not_depend_on_account_ids(wm, case):
    a, b = ca(wm, f"d-{case}-p1"), ca(wm, f"d-{case}-p2")
    assert [e["status"] for e in a["occurrences"]] == [e["status"] for e in b["occurrences"]]


def test_defect_official_act_does_not_depend_on_account_ids(wm):
    from worldmodel.organisation import official_act
    a, b = official_act(wm, "w", "act-p1"), official_act(wm, "w", "act-p2")
    assert a["office_held"] == b["office_held"]


# ---- 39-B: certainty across every admissible account -----------------------------------------------------------------
@pytest.mark.parametrize("p", PAIRS)
def test_agreement_is_certain_and_lists_each_start(wm, p):
    r = ca(wm, f"d-agree-{p}")
    (e,) = r["occurrences"]
    assert e["status"] == "accepted" and e["link"]["state"] == "established"
    assert [(x["at"], x["link"], x["status"]) for x in e["by_start"]] == [
        (instant("T10"), "established", "accepted"), (instant("T12"), "established", "accepted")]
    assert len(r["usable_accounts"]) == 2


@pytest.mark.parametrize("p", PAIRS)
def test_status_disagreement_preserves_uncertainty(wm, p):
    (e,) = ca(wm, f"d-late-{p}")["occurrences"]
    assert e["status"] is None and e["link"]["state"] == "established"
    assert [x["status"] for x in e["by_start"]] == ["denied", "accepted"]


@pytest.mark.parametrize("p", PAIRS)
def test_link_disagreement_gives_no_link_and_no_status(wm, p):
    (e,) = ca(wm, f"d-link-{p}")["occurrences"]
    assert e["status"] is None and e["link"] is None
    assert [x["link"] for x in e["by_start"]] == ["not in effect", "established"]


@pytest.mark.parametrize("p", PAIRS)
def test_actor_judgements_across_accounts(wm, p):
    (actor,) = ca(wm, f"d-agree-{p}")["actors"]
    assert [x["agent"] for x in actor["by_start"]] == [actor["by_start"][0]["agent"]] * 2   # the same at both starts
    assert actor["agent"] is not None


@pytest.mark.parametrize("p", PAIRS)
def test_official_act_disagreement_is_not_concluded(wm, p):
    from worldmodel.organisation import official_act
    r = official_act(wm, "w", f"act-{p}")
    assert r["office_held"] is None and r["by_official"]["bea"]["office_held"] is None
    assert [x["office_held"] for x in r["by_official"]["bea"]["by_start"]] == ["not yet effective", "established"]
    assert r["agent"] is not None                                    # agency is the same at both starts


def test_permutations_give_the_same_answers(wm):
    from worldmodel.organisation import official_act
    for case in ("agree", "late", "link"):
        assert strip(ca(wm, f"d-{case}-p1")) == strip(ca(wm, f"d-{case}-p2"))
    assert strip(official_act(wm, "w", "act-p1")) == strip(official_act(wm, "w", "act-p2"))


def test_presentation_stays_the_representative(wm):
    for p in PAIRS:
        r = ca(wm, f"d-late-{p}")
        assert r["start"] == wm.interval("w", f"d-late-{p}")[0]   # the lowest-id account: compatibility only


@pytest.mark.parametrize("p", PAIRS)
def test_replacement_judges_every_admissible_start(wm, p):
    from worldmodel.mechanical import replacement
    (e,) = replacement(wm, "w", f"rp-{p}", T("T20"))["occurrences"]
    assert e["status"] is None and [x["status"] for x in e["by_start"]] == ["denied", "accepted"]


def test_measurement_calibration_is_judged_across_every_activity_account(wm, L):
    from worldmodel.laboratory import measurement_calibration
    (row,) = measurement_calibration(wm, "w", "crate", "mass")
    assert row["attested"]["judgement"] == "not established"      # T10: before the calibration; T12: in force
    assert {j["judgement"] for j in row["attested"]["window"]["judgements"]} >= {"established"}
