"""DI-27 (LABS-1.076 items 45-49): value readers and their declared slots.

27-A and 27-C, established refusals (`SlotQuestionError`, a ValueError):
- 27-C (SD-CORE-2): `value_at` with only one of `key_role` and `value_role` is malformed (it answered UNKNOWN);
- 27-A (D-VA-3, DX-6; DI-19 report §1, "the value readers refuse a type with no declared slot, such as
  office-holding"): explicit roles on a type with no declared slot that an attested constraint governs are refused.
  The value readers apply declared slots only, so on such a type an exclusive office's holders were listed as
  undisputed. Kept as questions (A0 LABS-1.003; reader contracts evidence-core §2.1): the other side of a declared
  slot (what is at a place), and explicit roles on a non-functional type that no constraint governs (employment).
Unchanged: `value_at` without roles on a type with exactly one one-role slot; `value_of`; an established negative
answer (another value holds: INFERRED False in `holds`) stays distinct from insufficient information (UNKNOWN).

Defect tests (`test_defect_*`) fail at the preceding executable revision. Both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel import SlotQuestionError
from worldmodel.semantics import Status

U = {"start": "T3", "until_superseded": True}

FX = {"id": "di27-slots", "profiles": ["organisation"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    *[{"op": "entity", "kind": k, "id": i} for k, i in (
        ("person", "ann"), ("person", "bo"), ("person", "cy"), ("organisation", "depot"), ("social-role", "foreman"),
        ("physical-object", "seal"), ("physical-object", "ring"), ("place", "bay-n"), ("place", "bay-s"))],
    # an exclusive office held by two people: DISPUTED through the attested constraint
    {"op": "declare_exclusive", "id": "x-fm", "world": "w", "office": "foreman", "context": "depot", **U},
    {"op": "appoint", "id": "ap-ann", "world": "w", "holder": "ann", "office": "foreman", "context": "depot", **U},
    {"op": "appoint", "id": "ap-bo", "world": "w", "holder": "bo", "office": "foreman", "context": "depot", **U},
    # located-at has a declared slot (located -> place)
    {"op": "attest", "id": "loc-seal", "world": "w", "type": "located-at", "roles": {"located": "seal",
                                                                                  "place": "bay-n"}, **U},
    {"op": "attest", "id": "loc-ring", "world": "w", "type": "located-at", "roles": {"located": "ring",
                                                                                  "place": "bay-n"}, **U},
    # employment: non-functional, no declared slot, no attested constraint
    {"op": "attest", "id": "emp-cy", "world": "w", "type": "employment", "roles": {"employer": "depot",
                                                                                "employee": "cy"}, **U}]}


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


def ids(L, *names):
    return tuple(sorted(a for n in names for a in L.written[n]))


# ---- 27-C: a half-specified role pair ----------------------------------------------------------------------------------
def test_defect_key_role_without_value_role_is_refused(wm):
    with pytest.raises(SlotQuestionError, match="half-specified") as e:
        wm.value_at("w", "located-at", "seal", T("T10"), key_role="located")         # pre-27-C: UNKNOWN
    assert e.value.reason == "half-specified"
    with pytest.raises(SlotQuestionError, match="half-specified"):
        wm.value_at("w", "located-at", "bay-n", T("T10"), value_role="located")


# ---- 27-A: a type with no declared slot -------------------------------------------------------------------------------
def test_defect_explicit_roles_on_a_type_with_no_declared_slot_are_refused(wm, L):
    with pytest.raises(SlotQuestionError, match="no-declared-slot"):
        wm.value_at("w", "office-holding", "foreman", T("T10"), key_role="class", value_role="classified")
    # pre-27-A: ASSERTED, both holders. The office's holders are judged where the constraint applies:
    h = wm.holds("w", "office-holding", {"classified": "ann", "class": "foreman", "context": "depot"}, T("T10"))
    assert h.status == Status.DISPUTED


def test_asking_by_the_other_side_of_a_declared_slot_is_kept(wm, L):
    at = wm.value_at("w", "located-at", "bay-n", T("T10"), key_role="place", value_role="located")
    assert (at.status, at.values, at.support) == (Status.ASSERTED, ("ring", "seal"), ids(L, "loc-ring", "loc-seal"))
    assert wm.value_at("w", "located-at", "seal", T("T10"), key_role="located", value_role="place").values == ("bay-n",)


def test_the_single_slot_default_and_unknown_roles_are_unchanged(wm):
    assert wm.value_at("w", "located-at", "seal", T("T10")).values == ("bay-n",)
    from worldmodel import UnknownRoleError
    with pytest.raises(UnknownRoleError):
        wm.value_at("w", "located-at", "seal", T("T10"), key_role="thing", value_role="place")


def test_an_established_negative_stays_distinct_from_insufficient_information(wm, L):
    no = wm.holds("w", "located-at", {"located": "seal", "place": "bay-s"}, T("T10"))
    assert (no.status, no.holds, no.support) == (Status.INFERRED, False, ids(L, "loc-seal"))
    unknown = wm.holds("w", "located-at", {"located": "seal", "place": "bay-s"}, T("T1"))
    assert unknown.holds is None and unknown.status in (Status.UNKNOWN, Status.NOT_YET_KNOWN)


def test_explicit_roles_on_an_unconstrained_non_functional_type_are_kept(wm, L):
    a = wm.value_at("w", "employment", "cy", T("T10"), key_role="employee", value_role="employer")
    assert (a.status, a.values, a.support) == (Status.ASSERTED, ("depot",), ids(L, "emp-cy"))
