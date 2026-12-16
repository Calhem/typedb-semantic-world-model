"""D-6 (LABS-1.080): prototype of a successor to answer-level path agreement, as a TEST-SIDE tool (no evaluator,
production or test change).

A record-level differential oracle: for every (world, subject, valid time, knowledge time) drawn from a fixture, judge
every content about the subject (`_contents` over every proposition type: the canonical records every reader builds
on) once with the selective loader and once from the full load (`selective = False`), and compare each record's
class, judgement, reasons, status, support and conflicts. It targets exactly the defect class path agreement can
detect (the selective path loading too little: D6, F-5) but over every subject and time of the fixture instead of
the ~200 questions, and it keeps working after the full-load branches leave the readers (the full load is
`visible()`, which stays as a test helper).

Disposable `b0-sem-d6-*` databases on the LAB server, deleted at the end. Not a timing run.

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/d6_record_oracle.py
"""

import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from evaluation import loader  # noqa: E402
from evaluation.loader import T  # noqa: E402

loader.PREFIX = "b0-sem-d6-"
FIXTURES = [("e2", "e2-x-proc-1"), ("e2", "e2-f-disputes"), ("e2", "e2-x-slot-1"), ("e1", "id-4"),
            ("e1", "temp-3")]


def snapshot(wm, world, subject, t, as_of, types):
    out = []
    for r in wm._contents(world, subject, types, t, as_of, "system"):
        out.append((r.type, str(sorted((k, sorted(v)) for k, v in r.stated_roles.items())), r.judgement.value, tuple(r.reasons), str(r.status),
                    tuple(sorted(r.support_ids)), tuple(sorted(getattr(r, "conflict_ids", ()) or ()))))
    return sorted(out)


def times_of(fx):
    ts = set()
    for s in fx["steps"]:
        for k in ("start", "end", "at", "branch_at"):
            v = s.get(k)
            if isinstance(v, str) and v.startswith("T"):
                ts.add(v)
    days = sorted({int(x[1:].split("h")[0]) for x in ts})
    probe = sorted({d for x in days for d in (x - 1, x, x + 1) if d >= 1})
    step = max(1, len(probe) // 6)                    # at most about six valid times per fixture: a prototype
    return [T(f"T{d}") for d in probe[::step]]


def main():
    grand = {"comparisons": 0, "mismatches": 0}
    for corpus, fid in FIXTURES:
        path = REPO / f"benchmark/{corpus}/fixtures/{fid}.json"
        if not path.exists():
            print(f"{fid}: fixture not found, skipped")
            continue
        fx = json.loads(path.read_text())
        L = loader.load(fx)
        wm = L.wm
        try:
            types = tuple(sorted(wm.proposition_types()))
            worlds = sorted({s["id"] for s in fx["steps"] if s.get("op") == "world"})
            subjects = sorted({s["id"] for s in fx["steps"] if s.get("op") in ("entity", "certificate")})
            marks = [None] + sorted(L.marks.values())
            ts = times_of(fx)
            n = bad = 0
            t0 = time.perf_counter()
            for w in worlds:
                for subj in subjects:
                    for as_of in marks:
                        for t in ts:
                            wm.selective = True
                            a = snapshot(wm, w, subj, t, as_of, types)
                            wm.selective = False
                            b = snapshot(wm, w, subj, t, as_of, types)
                            wm.selective = True
                            n += 1
                            if a != b:
                                bad += 1
                                if bad <= 3:
                                    print(f"  MISMATCH {fid} {w} {subj} t={t.date()} as_of={as_of}: "
                                          f"{sorted(set(a) ^ set(b))[:2]}")
            grand["comparisons"] += n
            grand["mismatches"] += bad
            print(f"{fid}: {len(worlds)} worlds x {len(subjects)} subjects x {len(marks)} knowledge times x "
                  f"{len(ts)} valid times = {n} record-set comparisons, {bad} mismatches, "
                  f"{time.perf_counter() - t0:.0f} s")
        finally:
            loader.drop(L)
    print(f"\ntotal: {grand}")


if __name__ == "__main__":
    main()
