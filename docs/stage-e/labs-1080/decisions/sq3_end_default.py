"""SQ-3 (LABS-1.080): what each public writer stores for (a) no end argument, (b) an explicit `end=None`, (c)
`until_superseded=False`, and what a reader then answers at a later time. Current library, disposable database
`b0-sem-sq3-<hex>` on the LAB server (deleted at the end). No production code is changed.

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/sq3_end_default.py
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from evaluation import loader  # noqa: E402
from worldmodel import laboratory as lab, mechanical as mech, organisation as org  # noqa: E402

loader.PREFIX = "b0-sem-"


def T(d):
    return datetime(2026, 11, d, 9, tzinfo=timezone.utc)


FX = {"id": "sq3", "profiles": ["organisation", "laboratory", "mechanical"], "steps": (
    [{"op": "world", "id": "w", "kind": "actual"},
     {"op": "entity", "kind": "person", "id": "ann"},
     {"op": "entity", "kind": "organisation", "id": "acme"},
     {"op": "entity", "kind": "social-role", "id": "manager"},
     {"op": "entity", "kind": "capability", "id": "weld"},
     {"op": "entity", "kind": "category", "id": "measurement"}] +
    [{"op": "entity", "kind": "physical-object", "id": x} for x in ("p1", "p2", "gauge")] +
    [{"op": "entity", "kind": "occurrence", "id": x} for x in ("o-a", "o-b")] +
    [{"op": "certificate", "id": "cert"},
     {"op": "define_unit", "id": "metre", "name": "metre", "dimension": "length", "si_factor": 1, "si_offset": 0},
     {"op": "define_quality_kind", "id": "length", "name": "length", "dimension": "length"},
     {"op": "measure", "id": "m", "world": "w", "bearer": "p1", "quality": "length", "value": 1.0, "unit": "metre",
      "uncertainty": 0.01, "start": "T1", "instrument": "gauge", "persists": True},
     {"op": "account", "id": "acc", "world": "w", "roles": {"patient": "p1"}, "start": "T1", "end": "T2"}])}


def writers(L):
    wm = L.wm
    record = wm.evidence_of(L.contents["m"])[0]
    return {
        "grant (agency)": lambda **kw: wm.grant("w", "ann", "weld", **kw),
        "depend (core)": lambda **kw: wm.depend("w", "p1", "p2", **kw),
        "connect (mechanical)": lambda **kw: mech.connect(wm, "w", "p1", "p2", **kw),
        "employ (organisation)": lambda **kw: org.employ(wm, "w", "acme", "ann", **kw),
        "appoint (organisation)": lambda **kw: org.appoint(wm, "w", "ann", "manager", "acme", **kw),
        "authorise (organisation)": lambda **kw: org.authorise(wm, "w", "acme", "ann", "weld", "acme", **kw),
        "declare_exclusive (organisation)": lambda **kw: org.declare_exclusive(wm, "w", "manager", "acme", **kw),
        "interpret (laboratory)": lambda **kw: lab.interpret(wm, "w", record, "classified-as",
                                                             {"classified": "p1", "class": "measurement"},
                                                             "system", **kw),
        "calibrate (laboratory)": lambda **kw: lab.calibrate(wm, "w", "cert", "gauge", **kw),
        "declare_existence (core)": lambda **kw: wm.declare_existence("w", "p2", **kw),
        "describe_occurrence (dynamics)": lambda **kw: wm.describe_occurrence("w", "acc", "o-a", **kw),
        "claim_cause (dynamics)": lambda **kw: wm.claim_cause("w", "o-a", "o-b", **kw),
        "claim_effect (dynamics)": lambda **kw: wm.claim_effect("w", "acc", "initiates", "classified-as",
                                                                 {"classified": "p1", "class": "measurement"}, **kw),
        "attest (core, generic)": lambda **kw: wm.attest("w", "classified-as", {"classified": "p2", "class": "weld"},
                                                         **kw),
    }


def main():
    L = loader.load(FX)
    wm = L.wm
    try:
        print(f"database {wm.database}\n")
        print("writer | (a) no end | (b) end=None | (c) until_superseded=False")
        cases = (("a", {"start": T(3)}), ("b", {"start": T(3), "end": None}),
                 ("c", {"start": T(3), "until_superseded": False}))
        written = {}
        for name, write in writers(L).items():
            row = []
            for tag, kw in cases:
                try:
                    aid = write(**kw)
                    written[(name, tag)] = aid
                    row.append(wm.visible("w")[aid].end_basis)
                except Exception as e:                 # noqa: BLE001 - report the refusal as data
                    row.append(f"refused: {type(e).__name__}: {str(e)[:70]}")
            print(f"{name} | " + " | ".join(row))
        print("\nreader consequence at T20 (grant written as (a) vs (b), each alone in its own world):")
        for tag, kw in (("a", {"start": T(3)}), ("b", {"start": T(3), "end": None})):
            w = wm.create_world(f"w-{tag}", id=f"w-{tag}")
            wm.grant(w, "ann", "weld", **kw)
            r = wm.capable(w, "ann", "weld", T(20))
            print(f"  ({tag}) capable(ann, weld, T20): judgement={r['judgement']} status={r.get('status')}")
    finally:
        loader.drop(L)
        print("dropped", wm.database)


if __name__ == "__main__":
    main()
