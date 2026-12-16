"""SQ-1 (LABS-1.080): would consolidating the describes-link rule change any frozen E2 answer?

For every frozen E2 question (benchmark/e2/questions/*.jsonl, read-only) whose plan calls `process_steps` or
`occurrence`, load its fixture into a disposable `b0-sem-` database on the LAB server, run the current reader with the
question's parameters, and recompute what the reader's description-dependent fields would be if a description counted
only through an ESTABLISHED describes link (the canonical rule):
  A1: judged at the reader's valid time t (process_steps has a t);
  A2: judged timelessly (semantics.TIMELESS; the only option for `occurrence`, which takes no t).
Then compare the fields the question's gold reads. Also, per fixture, every (world, occurrence) named by a describes
step is compared under both rules with no time (A2). No production code is changed; every database is deleted.

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/sq1_corpus_sweep.py
"""

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from evaluation import loader  # noqa: E402
from evaluation.e2.plan import coerce  # noqa: E402
from worldmodel.dynamics import _Memo, _representative  # noqa: E402
from worldmodel.judgement import Judgement  # noqa: E402
from worldmodel.semantics import TIMELESS  # noqa: E402

loader.PREFIX = "b0-sem-"
QDIR, FDIR = REPO / "benchmark/e2/questions", REPO / "benchmark/e2/fixtures"
if "--e1" in sys.argv:          # E1: no reader-level questions on these fields; fixture-wide check only
    QDIR, FDIR = REPO / "benchmark/e1/no-questions", REPO / "benchmark/e1/fixtures"
READERS = {"process_steps", "occurrence"}


def established(wm, world, occ, at, as_of, persp):
    memo = _Memo(wm, world, as_of, persp)
    return sorted({d for d, _, rec in wm._links(world, occ, "occurrence", at, as_of, persp, memo)
                   if rec.judgement is Judgement.ESTABLISHED})


def steps_under(wm, p, at):
    """process_steps' (occurrence, descriptions, start) in listing order with descriptions = ESTABLISHED links at `at`."""
    world, as_of, persp = p["world"], p.get("as_of"), p.get("perspective", "system")
    rows = []
    for s in wm.process_steps(world, p["process"], p["t"], as_of, persp):
        descs = established(wm, world, s["occurrence"], at, as_of, persp)
        spans = [_representative(wm._admissible_accounts(world, d, as_of, persp)) for d in descs]
        span = min((x for x in spans if x and x[0]), key=lambda x: x[0].earliest, default=None)
        rows.append((s["occurrence"], descs, span[0] if span else None, span[1] if span else None))
    far = max((r[2].earliest for r in rows if r[2]), default=None)
    return sorted(rows, key=lambda r: (r[2].earliest if r[2] else far, r[0]))


def main():
    questions = []
    for f in sorted(QDIR.glob("*.jsonl")):
        questions += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    by_scn = {}
    for q in questions:
        for st in q["plan"]:
            if st["reader"] in READERS:
                by_scn.setdefault(q["scenario"], []).append((q, st))
    # every fixture with a describes link, for the fixture-wide check
    fixtures = {f.stem: json.loads(f.read_text()) for f in sorted(FDIR.glob("*.json"))}
    linked = {k for k, fx in fixtures.items() if any(s.get("op") == "describe_occurrence" or s.get("occurrence")
                                                      for s in fx["steps"])}
    print(f"questions calling process_steps/occurrence: {sum(len(v) for v in by_scn.values())} steps in "
          f"{len(by_scn)} scenarios; fixtures with describes links: {len(linked)}\n")
    total, changed = 0, []
    for scn in sorted(set(by_scn) | linked):
        L = loader.load(fixtures[scn])
        wm = L.wm
        try:
            for q, st in by_scn.get(scn, []):
                if any(isinstance(v, dict) for v in st["params"].values()):
                    print(f"{q['id']} {st['step']}: parameter from an earlier step; skipped")
                    continue
                total += 1
                p = coerce(L, st["params"])
                keys = sorted(st.get("expected") or {})
                if st["reader"] == "process_steps":
                    cur = wm.process_steps(p["world"], p["process"], p["t"], p.get("as_of"),
                                           p.get("perspective", "system"))
                    now = [(s["occurrence"], s["descriptions"], s["start"], s["end"]) for s in cur]
                    for label, at in (("A1@t", p["t"]), ("A2 timeless", TIMELESS)):
                        alt = steps_under(wm, p, at)
                        if alt != now:
                            diff = [(a, b) for a, b in zip(now, alt) if a != b]
                            changed.append((q["id"], label, keys))
                            print(f"{q['id']} [{label}] differs; gold reads {keys}")
                            for a, b in diff:
                                print(f"    now {a[0]} descs={a[1]} start={a[2]}  ->  {b[0]} descs={b[1]} start={b[2]}")
                else:
                    view = wm.occurrence(p["world"], p["occurrence"], p.get("as_of"), p.get("perspective", "system"))
                    alt = established(wm, p["world"], p["occurrence"], TIMELESS, p.get("as_of"),
                                      p.get("perspective", "system"))
                    if alt != view["descriptions"]:
                        changed.append((q["id"], "A2 timeless", keys))
                        print(f"{q['id']} occurrence.descriptions {view['descriptions']} -> {alt}; gold reads {keys}")
            # fixture-wide: every occurrence named by a describes step, in every world, no time
            worlds = sorted({s["id"] for s in fixtures[scn]["steps"] if s.get("op") == "world"})
            occs = sorted({s["occurrence"] for s in fixtures[scn]["steps"]
                           if s.get("op") == "describe_occurrence" or (s.get("occurrence") and s.get("op") != "claim_cause")
                           if isinstance(s.get("occurrence"), str)})
            print(f"  fixture {scn}: {len(by_scn.get(scn, []))} question steps; fixture-wide pairs checked: "
                  f"{len(worlds)} worlds x {len(occs)} occurrences")
            for w in worlds:
                for o in occs:
                    per = wm.descriptions(w, o)
                    alt = established(wm, w, o, TIMELESS, None, "system")
                    if per != alt:
                        print(f"  fixture {scn} world {w} occurrence {o}: per-attestation {per} vs established(timeless) {alt}")
        finally:
            loader.drop(L)
    print(f"\n{total} question steps checked; {len(changed)} (question, option) differences: {changed}")


if __name__ == "__main__":
    main()
