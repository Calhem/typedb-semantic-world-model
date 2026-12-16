"""SQ-2 (LABS-1.080): "judge without a time" by FAR (qualities.py:27, a real instant in 2200) versus TIMELESS
(semantics.py:198-213, intervals ignored), on the current library.

Part 1 builds a small world in a disposable `b0-sem-sq2-<hex>` database on the LAB server: two persistent
measurements; m-a's `reports` link is ended by its source at T20 (wm.end), m-b's `reports` link is restated by its source
with no end (end basis "unknown"). It prints `measurements(...).records[*].report` with t=None (judged at
FAR), t=T15 and t=T25, and the label the same record would get under TIMELESS.
Part 2 sweeps every frozen E2 question step calling `measurements`, `compare_measurements` or
`measurement_calibration`: for every listed record it compares the `report` label as the reader computes it (t or
FAR) with the label under TIMELESS, and reports which gold fields would be affected.
No production code is changed; every database is deleted.

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/sq2_timeless.py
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
from evaluation.loader import T  # noqa: E402
from worldmodel.judgement import claim_label  # noqa: E402
from worldmodel.qualities import FAR  # noqa: E402
from worldmodel.semantics import TIMELESS  # noqa: E402

loader.PREFIX = "b0-sem-"

FX = {"id": "sq2", "profiles": ["organisation"], "steps": [
    {"op": "world", "id": "w", "kind": "actual"},
    {"op": "entity", "kind": "category", "id": "measurement"},
    {"op": "entity", "kind": "physical-object", "id": "mast"},
    {"op": "entity", "kind": "physical-object", "id": "gauge"},
    {"op": "define_unit", "id": "metre", "name": "metre", "dimension": "length", "si_factor": 1, "si_offset": 0},
    {"op": "define_quality_kind", "id": "length", "name": "length", "dimension": "length"},
    {"op": "measure", "id": "m-a", "world": "w", "bearer": "mast", "quality": "length", "value": 10.0,
     "unit": "metre", "uncertainty": 0.01, "start": "T10", "instrument": "gauge", "persists": True},
    {"op": "measure", "id": "m-b", "world": "w", "bearer": "mast", "quality": "length", "value": 10.02,
     "unit": "metre", "uncertainty": 0.01, "start": "T11", "instrument": "gauge", "persists": True},
]}


def labels(wm, world, entry, at, as_of=None, persp="system"):
    """{record: report label} for one measurements() entry, judging the reports link at `at`."""
    from worldmodel.keys import proposition_id
    pid = proposition_id(entry["content"])
    out = {}
    for r in entry["records"]:
        reps = [e for e in wm._contents(world, r["record"], ("reports",), at, as_of, persp)
                if pid in e.stated_roles.get("content", [])]
        out[r["record"]] = claim_label(reps[0]) if reps else "none"
    return out


def part1():
    L = loader.load(FX)
    wm = L.wm
    try:
        # m-a: the source ends its reports link at T20 (a superseding restatement with a stated end)
        rep_a = L.written["m-a"][-1]
        wm.end("w", rep_a, T("T20"))
        # m-b: the source restates its reports link with no end (end basis "unknown"), superseding the original
        rep_b = L.written["m-b"][-1]
        content_b = L.contents["m-b"]
        rec_b = wm.evidence_of(content_b)[0]
        from worldmodel.keys import proposition_id
        pid_b = proposition_id(wm._attestation(content_b)["content"])
        wm.attest("w", "reports", {"result": rec_b, "content": pid_b}, supersedes=rep_b, id="rep-b-unknown")
        print(f"database {wm.database}\n")
        print("measurement | t | reader's report label (t or FAR) | same record under TIMELESS")
        for t in (None, T("T15"), T("T25")):
            for e in wm.measurements("w", "mast", "length", t):
                name = {L.contents[k]: k for k in ("m-a", "m-b")}.get(e["attestation"], e["attestation"])
                cur = {r["record"]: r["report"] for r in e["records"]}
                print(f"{name} | {t.date() if t else None} | {cur} | {labels(wm, 'w', e, TIMELESS)}")
        print("\nsemantics.verdict on m-a's ended reports restatement: ", end="")
        from worldmodel.semantics import verdict
        rec = [a for a in wm._load("w", None, types=["reports"]).values() if a.end is not None][0]
        print(f"verdict(rec, FAR)={verdict(rec, FAR)}, verdict(rec, T15)={verdict(rec, T('T15'))}, "
              f"verdict(rec, TIMELESS)={verdict(rec, TIMELESS)}")
    finally:
        loader.drop(L)
        print("dropped", wm.database)


def part2():
    readers = {"measurements", "compare_measurements", "measurement_calibration"}
    questions = []
    for f in sorted((REPO / "benchmark/e2/questions").glob("*.jsonl")):
        questions += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    by_scn = {}
    for q in questions:
        for st in q["plan"]:
            if st["reader"] in readers and not any(isinstance(v, dict) for v in st["params"].values()):
                by_scn.setdefault(q["scenario"], []).append((q, st))
    n, diffs = 0, []
    for scn, items in sorted(by_scn.items()):
        L = loader.load(json.loads((REPO / f"benchmark/e2/fixtures/{scn}.json").read_text()))
        wm = L.wm
        try:
            for q, st in items:
                p = coerce(L, st["params"])
                persp, as_of, t = p.get("perspective", "system"), p.get("as_of"), p.get("t")
                for e in wm.measurements(p["world"], p["bearer"], p["quality"], t, as_of, persp):
                    n += 1
                    cur = {r["record"]: r["report"] for r in e["records"]}
                    tl = labels(wm, p["world"], e, TIMELESS, as_of, persp)
                    if cur != tl:
                        diffs.append((q["id"], st["reader"], e["attestation"], cur, tl,
                                      sorted(k for k in st.get("expected", {}) if "report" in k)))
        finally:
            loader.drop(L)
    print(f"\nE2 sweep: {sum(len(v) for v in by_scn.values())} question steps, {n} measurement entries checked; "
          f"{len(diffs)} entries whose report label differs under TIMELESS")
    for d in diffs:
        print("  ", d)


if __name__ == "__main__":
    part1()
    part2()
