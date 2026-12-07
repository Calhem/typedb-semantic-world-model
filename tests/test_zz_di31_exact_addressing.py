"""DI-31 (LABS-1.076 items 36-44): `holds` (and `judgement`) address exact content (SD-CORE-1).

31-A, exact content identity:
- a question addresses the content whose type is the asked type or a subtype (polymorphism) and whose role bindings
  are exactly those given, under the perspective's identity: an omitted optional role addresses the content without
  it, never "any content with these players" (D-HO-1);
- a set-valued role is addressed by its whole set, in any order;
- identity resolution is kept: an alias addresses its group's content;
- several decided records that one question addresses (the asked type and a subtype with the same bindings) are
  combined, never picked by load order (D-HO-2): agreeing records give their shared answer citing all of them;
  disagreeing records are DISPUTED, citing both sides;
- functional exclusivity is kept: another value in a declared slot still excludes the content (INFERRED, False).

Defect tests (`test_defect_*`) fail at the preceding executable revision, where the given roles were a subset filter
and the first decided record in load order was returned. The reader tests run on both query paths."""

import pytest

from evaluation.loader import T, drop, load
from worldmodel.semantics import Status

U = {"start": "T3", "until_superseded": True}

FX = {"id": "di31-exact", "profiles": ["organisation", "mechanical"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    *[{"op": "entity", "kind": k, "id": i} for k, i in (
        ("person", "arno"), ("person", "bex"), ("person", "cal"), ("person", "dee"), ("organisation", "depot"),
        ("category", "certified"), ("social-role", "foreman"), ("physical-object", "shaft"),
        ("physical-object", "hub"), ("physical-object", "key"), ("place", "bay-a"), ("place", "bay-b"),
        ("physical-object", "box"))],
    # arno: certified in the depot only; bex: certified with no context
    {"op": "grant", "id": "gr-arno", "world": "w", "holder": "arno", "concept": "certified", "context": "depot", **U},
    {"op": "grant", "id": "gr-bex", "world": "w", "holder": "bex", "concept": "certified", **U},
    # a set-valued role: shaft and hub are connected
    {"op": "connect", "id": "cn-1", "world": "w", "a": "shaft", "b": "hub", **U},
    # identity: "cal" and "dee" are one person (accepted)
    {"op": "attest", "id": "sa-cal", "world": "w", "type": "same-as", "roles": {"same": ["cal", "dee"]}},
    {"op": "grant", "id": "gr-cal", "world": "w", "holder": "cal", "concept": "certified", **U},
    # polymorphism: an office-holding is a classified-as with the same bindings
    {"op": "appoint", "id": "ap-cal", "world": "w", "holder": "cal", "office": "foreman", "context": "depot", **U},
    # a declared slot: the box is at bay-a, so at bay-b is excluded
    {"op": "attest", "id": "loc-box", "world": "w", "type": "located-at", "roles": {"located": "box", "place": "bay-a"},
     **U}]}

# two records one question addresses (a classification and an office-holding with the same bindings), written in both
# orders: in pair "office-denied" the subtype is denied, in pair "class-denied" the asked type is
PAIRS = {"office-denied": (("grant", True), ("appoint", False)), "class-denied": (("grant", False), ("appoint", True))}


def two_records(pair, reverse):
    steps = [{"op": "world", "id": "w", "kind": "actual"},
             *[{"op": "entity", "kind": k, "id": i} for k, i in (("person", "eve"), ("organisation", "mill"),
                                                                ("social-role", "foreman"))]]
    for op, positive in (reversed(PAIRS[pair]) if reverse else PAIRS[pair]):
        if op == "grant":
            steps.append({"op": "grant", "id": "c-cls", "world": "w", "holder": "eve", "concept": "foreman",
                          "context": "mill", "polarity": positive, **U})
        else:
            steps.append({"op": "appoint", "id": "c-off", "world": "w", "holder": "eve", "office": "foreman",
                          "context": "mill", "polarity": positive, **U})
    return {"id": f"di31-two-{pair}-{int(reverse)}", "profiles": ["organisation"], "steps": steps}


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
    return sorted(a for n in names for a in L.written[n])


def holds(wm, type, roles, t="T10"):
    return wm.holds("w", type, roles, T(t))


# ---- 31-A: exact identity ----------------------------------------------------------------------------------------------
def test_defect_an_omitted_optional_role_addresses_the_content_without_it(wm):
    a = holds(wm, "classified-as", {"classified": "arno", "class": "certified"})
    assert a.holds is None and a.status in (Status.UNKNOWN, Status.NOT_YET_KNOWN)     # pre-31-A: ASSERTED, True
    assert a.support == ()


def test_the_exact_content_with_and_without_its_optional_role_holds(wm, L):
    a = holds(wm, "classified-as", {"classified": "arno", "class": "certified", "context": "depot"})
    assert (a.status, a.holds, list(a.support)) == (Status.ASSERTED, True, ids(L, "gr-arno"))
    b = holds(wm, "classified-as", {"classified": "bex", "class": "certified"})
    assert (b.status, b.holds, list(b.support)) == (Status.ASSERTED, True, ids(L, "gr-bex"))
    c = holds(wm, "classified-as", {"classified": "bex", "class": "certified", "context": "depot"})
    assert c.holds is None and c.support == ()


def test_defect_a_set_valued_role_is_addressed_by_its_whole_set(wm, L):
    for pair in (["shaft", "hub"], ["hub", "shaft"]):
        a = holds(wm, "connected-to", {"endpoint": pair})
        assert (a.status, a.holds, list(a.support)) == (Status.ASSERTED, True, ids(L, "cn-1"))
    one = holds(wm, "connected-to", {"endpoint": ["shaft"]})
    assert one.holds is None and one.support == ()                                    # pre-31-A: True
    other = holds(wm, "connected-to", {"endpoint": ["shaft", "key"]})
    assert other.holds is None


def test_identity_resolution_is_kept(wm, L):
    a = holds(wm, "classified-as", {"classified": "dee", "class": "certified"})
    assert (a.status, a.holds, list(a.support)) == (Status.ASSERTED, True, ids(L, "gr-cal"))


def test_polymorphism_is_kept(wm, L):
    roles = {"classified": "cal", "class": "foreman", "context": "depot"}
    for type in ("classified-as", "office-holding"):
        a = holds(wm, type, roles)
        assert (a.status, a.holds, list(a.support)) == (Status.ASSERTED, True, ids(L, "ap-cal"))
    assert holds(wm, "office-holding", {"classified": "cal", "class": "certified"}).holds is None   # not a subtype


def test_functional_exclusivity_is_kept(wm, L):
    a = holds(wm, "located-at", {"located": "box", "place": "bay-b"})
    assert (a.status, a.holds) == (Status.INFERRED, False) and list(a.support) == ids(L, "loc-box")


def test_defect_judgement_addresses_the_same_content(wm):
    from worldmodel.judgement import Judgement
    assert wm.judgement("w", "classified-as", {"classified": "arno", "class": "certified"},
                        T("T10")).judgement is not Judgement.ESTABLISHED
    assert wm.judgement("w", "classified-as", {"classified": "bex", "class": "certified"},
                        T("T10")).judgement is Judgement.ESTABLISHED


# ---- 31-A: no load-order selection --------------------------------------------------------------------------------------
@pytest.mark.parametrize("selective", [True, False], ids=["selective", "full"])
@pytest.mark.parametrize("pair,expected,cited", [
    ("office-denied", (Status.ASSERTED, True), ["c-cls"]),       # a subtype's denial does not deny the asked content
    ("class-denied", (Status.DISPUTED, None), ["c-cls", "c-off"])])  # the subtype asserts what the asked type denies
def test_defect_several_records_are_combined_not_picked_by_load_order(driver, selective, pair, expected, cited):
    answers = set()
    for reverse in (False, True):
        loaded = load(two_records(pair, reverse), driver)
        try:
            loaded.wm.selective = selective
            a = loaded.wm.holds("w", "classified-as", {"classified": "eve", "class": "foreman", "context": "mill"},
                                T("T10"))
            assert sorted(a.support) == sorted(x for c in cited for x in loaded.written[c])
            answers.add((a.status, a.holds))
        finally:
            drop(loaded)
    assert answers == {expected}             # pre-31-A: the first decided record in load order, so the orders differ
