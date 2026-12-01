"""DI-33 supersession probe (LABS-1.071 item 67): does migrating an equal-ended record by ordinary supersession preserve
the record's semantics? Disposable: the database (wm-probe-di33-sup-*) is created here and dropped at the end; the
repository is not changed; production code is used read-only from <checkout>.

    uv run --offline python -I di33_supersession_probe.py <checkout> > supersession-probe.out.json

The migrated value itself plays no part in any property checked here (supersession, acceptance, visibility and world
inheritance never read the end basis), so the replacement carries a stand-in interval ([T, T+1h), stated) rather than
`instant`, which no writer accepts yet. What is measured is which record is in effect, for whom, by whose authority,
and what still refers to the original. Contexts: perspectives system (the migration operator's), cam (accepted the
original), tracker (the original's source) and auditor (never reviewed it); the actual world and a hypothetical
variant branched before the migration; knowledge time before and after the migration.

Cases:
- M0: a system migration attester supersedes the record (the approved "system migration attester" mechanics).
- M1: the replacement is written in the name of the original attester (what the writer allows; forged authority).
- M2: M1 plus acceptances of the replacement recorded for every perspective that had accepted the original (acceptance
  by proxy: the migration decides on the perspectives' behalf).
- Chains: a record already superseded by its source, and the replacement at the head of a chain.
- Denial: an accepted denial of the same content, before and after.
- References: acceptance relations, supersession links and the support an answer cites.
"""
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from worldmodel import CORE_MODULES, WorldModel, connect  # noqa: E402
from worldmodel.semantics import acceptance_state, superseded, usable  # noqa: E402


class Clock:
    def __init__(self):
        self.now = datetime(2030, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        self.now += timedelta(seconds=1)
        return self.now


T = datetime(2026, 11, 3, 9, tzinfo=timezone.utc)
LOC = ("located-at", {"located": "bar", "place": "p1"})
OTHER = ("located-at", {"located": "bar", "place": "p2"})
PERSPECTIVES = ("system", "cam", "tracker", "auditor")
out = {"about": __doc__.split("\n\n")[0], "cases": {}}


def state(wm, world, aid, as_of=None):
    """For each perspective: the record's acceptance, whether it is superseded for that perspective, and whether it
    is usable (what an answer may rest on)."""
    res = {}
    for p in PERSPECTIVES:
        a = wm.visible(world, as_of, p).get(aid)
        if a is None:
            res[p] = "invisible"
            continue
        res[p] = {"acceptance": acceptance_state(a, p, as_of), "superseded": superseded(a, p, as_of),
                  "usable": usable(a, p, as_of), "attester": a.attester, "successors": [r.id for r in a.superseded_by]}
    return res


def in_effect(wm, world, ids, as_of=None):
    """Per perspective: which of `ids` (original, replacement) an answer may rest on."""
    eff = {}
    for p in PERSPECTIVES:
        vis = wm.visible(world, as_of, p)
        eff[p] = [k for k, aid in ids.items() if aid in vis and usable(vis[aid], p, as_of)]
    return eff


driver = connect()
name = f"wm-probe-di33-sup-{uuid.uuid4().hex[:8]}"
clock = Clock()
try:
    wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES, clock=clock)
    w = wm.create_world("actual", id="w")
    for kind, n in (("physical-object", "bar"), ("place", "p1"), ("place", "p2"), ("physical-object", "cam"),
                    ("physical-object", "tracker"), ("social-object", "auditor"), ("social-object", "migration")):
        wm.add_entity(kind, n, id=n)

    # the equal-ended record (as a builder default would have written an instant): [T, T), by tracker
    r0 = wm.attest(w, *LOC, start=T, end=T, attester="tracker", id="r0")
    wm.accept(r0)                                   # system
    wm.accept(r0, holder="cam")
    # an existing chain: r1 superseded by its source with r2 (equal-ended)
    r1 = wm.attest(w, *OTHER, start=T - timedelta(days=1), end=T - timedelta(days=1), attester="tracker", id="r1")
    wm.accept(r1)
    r2 = wm.attest(w, *OTHER, start=T, end=T, attester="tracker", supersedes=r1, id="r2")
    wm.accept(r2)
    # a denial of r0's content by auditor, accepted by system
    d0 = wm.attest(w, *LOC, start=T, end=T, polarity=False, attester="auditor", id="d0")
    wm.accept(d0)
    branched = clock.now
    h = wm.create_world("plan", kind="hypothetical", base=w, branch_at=T + timedelta(days=1), knowledge_at=branched,
                        id="h")
    before = clock.now

    # M0: the approved mechanics, a system migration attester
    try:
        wm.attest(w, *LOC, start=T, end=T + timedelta(hours=1), attester="migration", supersedes=r0, id="m0")
        out["cases"]["M0 system migration attester supersedes"] = {"written": True}
    except ValueError as e:
        out["cases"]["M0 system migration attester supersedes"] = {"written": False, "refused": str(e)}

    # M1: the replacement in the original attester's name
    m1 = wm.attest(w, *LOC, start=T, end=T + timedelta(hours=1), attester="tracker", supersedes=r0, id="m1")
    after_m1 = clock.now
    ids = {"original": r0, "replacement": m1}
    out["cases"]["M1 replacement written in the original attester's name"] = {
        "replacement_attester": wm.visible(w)[m1].attester,
        "in_effect_actual_now": in_effect(wm, w, ids),
        "in_effect_actual_before_migration": in_effect(wm, w, ids, as_of=before),
        "in_effect_variant_now": in_effect(wm, h, ids),
        "original_state_now": state(wm, w, r0),
        "replacement_acceptances": {p: acceptance_state(wm.visible(w, None, p)[m1], p, None) for p in PERSPECTIVES},
    }

    # M2: M1 plus acceptance by proxy for every perspective that had accepted the original
    wm.accept(m1)
    wm.accept(m1, holder="cam")
    out["cases"]["M2 M1 plus acceptances recorded for the perspectives"] = {
        "in_effect_actual_now": in_effect(wm, w, ids),
        "in_effect_actual_after_m1_before_proxy": in_effect(wm, w, ids, as_of=after_m1),
        "in_effect_actual_before_migration": in_effect(wm, w, ids, as_of=before),
        "in_effect_variant_now": in_effect(wm, h, ids),
        "variant_sees_supersession": state(wm, h, r0)["system"],
        "acceptance_records_of_replacement": "written by the migration for holders system and cam",
        "cited_support_system_now": sorted(k for k, aid in ids.items()
                                           if usable(wm.visible(w)[aid], "system", None)),
        "denial_still_disputes": {
            "denial_usable_system": usable(wm.visible(w)[d0], "system", None),
            "same_content": wm.visible(w)[d0].content == wm.visible(w)[m1].content},
    }

    # chains: migrate r1 (already superseded by its source) and r2 (head of the chain)
    c1 = wm.attest(w, *OTHER, start=T - timedelta(days=1), end=T - timedelta(days=1) + timedelta(hours=1),
                   attester="tracker", supersedes=r1, id="c1")
    wm.accept(c1)
    c2 = wm.attest(w, *OTHER, start=T, end=T + timedelta(hours=1), attester="tracker", supersedes=r2, id="c2")
    wm.accept(c2)
    vis = wm.visible(w)
    out["cases"]["chains"] = {
        "r1_successors_after_migration": [r.id for r in vis[r1].superseded_by],
        "r1_in_effect": usable(vis[r1], "system", None), "c1_in_effect": usable(vis[c1], "system", None),
        "note_c1": "c1 replaces r1, which its source had already replaced with r2: the migration revives the "
                   "replaced claim's content as a usable record beside r2/c2 (a fork in the chain)",
        "r2_successors": [r.id for r in vis[r2].superseded_by], "c2_in_effect": usable(vis[c2], "system", None),
    }

    # references: what still names the original
    out["cases"]["references"] = {
        "acceptances_of_original": sorted({(h_, v) for h_, v, _ in
                                           [x for p in PERSPECTIVES for x in wm.visible(w, None, p)[r0].acceptances]}),
        "acceptances_of_replacement": sorted({(h_, v) for h_, v, _ in
                                              [x for p in PERSPECTIVES for x in wm.visible(w, None, p)[m1].acceptances]}),
        "note": "acceptance relations, supersession links, rests-on evidence links and any external citation (gold, "
                "fixtures, reference snapshots) keep naming r0; answers after M2 cite m1 instead",
    }
    out["database"] = "wm-probe-di33-sup-* (dropped)"
finally:
    if driver.databases.contains(name):
        driver.databases.get(name).delete()
    driver.close()
print(json.dumps(out, indent=1, default=str))
