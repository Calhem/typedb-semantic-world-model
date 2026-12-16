"""SQ-1 (LABS-1.080): the two "does description D describe occurrence O" rules, side by side, on the current library.

Loads a small world into a disposable database `b0-sem-sq1-<hex>` on the LAB server and prints, for each case, what the
per-attestation rule (`descriptions`, `occurrences_of`, `occurrence()['descriptions']`, `process_steps`) and the
canonical rule (`describes_link`, `link_state`; the DI-39 `description_links` / `occurrence_links` fields) answer.
No production code is changed; the database is deleted at the end.

Run from the repository root:
  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/sq1_describes_rules.py
"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from evaluation import loader  # noqa: E402
from evaluation.loader import T, drop, load  # noqa: E402
from worldmodel.semantics import TIMELESS  # noqa: E402

loader.PREFIX = "b0-sem-"

OCC = ["o-ok", "o-dis", "o-end", "o-late", "o-var", "P"]
# (link step id, description, occurrence, extra)
LINKS = [
    ("lk-ok", "d-ok", "o-ok", {}),                                                    # established control
    ("lk-dis", "d-dis", "o-dis", {}),                                                 # asserted ...
    ("lk-dis-deny", "d-dis", "o-dis", {"polarity": False, "attester": "auditor",      # ... and denied, both accepted
                                        "accepted_by": ["system"]}),
    ("lk-dis2", "d-dis2", "o-dis", {}),                                               # o-dis's other, established link
    ("lk-end", "d-end", "o-end", {"end": "T5"}),                                      # explicit end (DI-37): [T1, T5)
    ("lk-late", "d-late", "o-late", {"start": "T20"}),                                # in effect from T20 only
    ("lk-var", "d-var", "o-var", {}),                                                 # base world asserts ...
    # the variant world h is created after these links (so it inherits them) and then stipulates a denial of lk-var
]
FX = {"id": "sq1", "profiles": ["organisation"], "steps": (
    [{"op": "entity", "kind": "person", "id": p} for p in ("alice", "auditor")] +
    [{"op": "entity", "kind": "category", "id": "action"}] +
    [{"op": "entity", "kind": "occurrence", "id": o} for o in OCC] +
    [{"op": "world", "id": "w", "kind": "actual"}] +
    [{"op": "declare_existence", "id": f"ex-{o}", "world": "w", "thing": o, "start": "T1", "end": "T30"} for o in OCC] +
    # accounts: d-dis starts early (T5), d-dis2 late (T12); o-ok's account starts at T10
    [{"op": "account", "id": d, "world": "w", "roles": {"actor": "alice"}, "start": s, "end": e, "kind": "action"}
     for d, s, e in (("d-ok", "T10", "T11"), ("d-dis", "T5", "T6"), ("d-dis2", "T12", "T13"),
                     ("d-end", "T7", "T8"), ("d-late", "T8", "T9"), ("d-var", "T9", "T10"))] +
    [{"op": "describe_occurrence", "id": i, "world": x.pop("world", "w"), "description": d, "occurrence": o,
      "start": x.pop("start", "T1"), **({} if "end" in x else {"until_superseded": True}), **x}
     for i, d, o, x in [(i, d, o, dict(x)) for i, d, o, x in LINKS]] +
    [{"op": "world", "id": "h", "kind": "hypothetical", "base": "w", "branch_at": "T2"},
     {"op": "describe_occurrence", "id": "lk-var-deny", "world": "h", "description": "d-var", "occurrence": "o-var",
      "polarity": False, "start": "T1", "until_superseded": True}] +
    # a process P with every occurrence as a step, from T1 until superseded
    [{"op": "attest", "id": f"po-{o}", "world": "w", "type": "part-of", "roles": {"whole": "P", "part": o},
      "start": "T1", "until_superseded": True} for o in OCC if o != "P"])}


def emulate_steps(wm, world, process, t, at):
    """process_steps' listing order, recomputed with `descriptions` = descriptions whose describes link is ESTABLISHED
    (canonical record at `at`), and the same span and sort rule as process_steps (dynamics.py:1114-1134)."""
    from worldmodel.dynamics import _Memo, _representative
    from worldmodel.judgement import Judgement
    memo = _Memo(wm, world, None, "system")
    steps = []
    for s in wm.process_steps(world, process, t):
        o = s["occurrence"]
        descs = sorted({d for d, oo, rec in wm._links(world, o, "occurrence", at, None, "system", memo)
                        if rec.judgement is Judgement.ESTABLISHED})
        spans = [_representative(wm._admissible_accounts(world, d, None, "system")) for d in descs]
        span = min((x for x in spans if x and x[0]), key=lambda x: x[0].earliest, default=None)
        steps.append((o, descs, span[0].earliest if span else None))
    far = max((x[2] for x in steps if x[2]), default=None)
    return [(o, d, str(s.date()) if s else None) for o, d, s in sorted(steps, key=lambda x: (x[2] or far, x[0]))]


def main():
    L = load(FX)
    wm = L.wm
    t = T("T15")
    try:
        print(f"database {wm.database}; question time t = T15\n")
        print("case | world | per-attestation: descriptions(o) | canonical: describes_link(d, o, t).state "
              "| canonical at TIMELESS (DI-39 listing, _description_links(at=None) visible set)")
        for world, d, o in (("w", "d-ok", "o-ok"), ("w", "d-dis", "o-dis"), ("w", "d-dis2", "o-dis"),
                            ("w", "d-end", "o-end"), ("w", "d-late", "o-late"), ("w", "d-var", "o-var"),
                            ("h", "d-var", "o-var")):
            per = wm.descriptions(world, o)
            occs = wm.occurrences_of(world, d)
            st = wm.describes_link(world, d, o, t)["state"]
            from worldmodel.dynamics import _Memo, link_state
            memo = _Memo(wm, world, None, "system")
            tl = {oo: link_state(rec) for dd, oo, rec in wm._links(world, d, "description", TIMELESS, None,
                                                                    "system", memo)}
            print(f"{d}->{o} | {world} | descriptions={per} occurrences_of({d})={occs} | {st} | timeless={tl}")
        print()
        view = wm.occurrence("w", "o-dis")
        print("occurrence('w','o-dis'): descriptions =", view["descriptions"],
              "| accounts =", [(a["description"], a["describes"], a["account"]) for a in view["accounts"]])
        view = wm.occurrence("h", "o-var")
        print("occurrence('h','o-var'): descriptions =", view["descriptions"],
              "| accounts =", [(a["description"], a["describes"], a["account"]) for a in view["accounts"]])
        print()
        print("process_steps('w', 'P', T15): order, descriptions, start, and the DI-39 description_links states")
        for s in wm.process_steps("w", "P", t):
            print(f"  {s['occurrence']}: descriptions={s['descriptions']} start={s['start'].earliest if s['start'] else None}"
                  f" links={[(x['description'], x['state']) for x in s['description_links']]}")
        print()
        print("emulated process_steps order if `descriptions` used only ESTABLISHED links (no library change):")
        for label, at in (("at t (option A1)", t), ("timeless (option A2)", TIMELESS)):
            print(" ", label, emulate_steps(wm, "w", "P", t, at))
        print()
        print("actions_of('w', 'alice'): occurrences (per-attestation) vs occurrence_links (canonical at account start)")
        for a in sorted(wm.actions_of("w", "alice"), key=lambda a: a["event"]):
            print(f"  {a['event']}: occurrences={a['occurrences']} links="
                  f"{ {o: (r['state'] if r else None) for o, r in a['occurrence_links'].items()} }")
    finally:
        drop(L)
        print("\ndropped", wm.database)


if __name__ == "__main__":
    main()
