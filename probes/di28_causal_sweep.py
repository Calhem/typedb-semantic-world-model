"""DI-28 (LABS-1.074 item 55): a focused causal sweep. The reference corpus (106,752 answers) exercises lifting only
through established links, so this sweep covers the conditions it does not: missing, denied, disputed, unreviewed and
not-in-effect links, competing descriptions, knowledge times, perspectives and hypothetical worlds.

    python -I probes/di28_causal_sweep.py CHECKOUT --out OUT.json [--paths selective,full]

It loads every E2 and supplemental fixture that states causes, effects or describes links (and the three DX lifting
diagnostics) into disposable databases (wm-eval-*), and calls `causes_of` on every occurrence and description and
`effects_of` on every description, for every world, a spread of valid times, every knowledge-time mark and every
attester's perspective. With the DI-28 code it also records each describes link's state in each context (for
`probes/di28_attribute.py --sweep`). Nothing else is written; each database is dropped afterwards.
"""

import argparse
import json
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--out", required=True)
ap.add_argument("--paths", default="selective,full")
a = ap.parse_args()
CO = Path(a.checkout).resolve()
sys.path[:0] = [str(CO / "src"), str(CO)]

from evaluation.loader import T, drop, load  # noqa: E402
from evaluation.e2.values import normalise  # noqa: E402

CAUSAL = {"claim_cause", "claim_effect", "describe_occurrence"}


def fixtures():
    out = []
    for d in ("benchmark/e2/fixtures", "benchmark/e2s/fixtures"):
        for p in sorted((CO / d).glob("*.json")):
            fx = json.loads(p.read_text())
            if any(s.get("op") in CAUSAL for s in fx["steps"]):
                out.append(fx)
    from probes import e2_contract_diagnostics as dx
    for c in dx.CASES:
        if c["id"] in ("DX-8", "DX-9", "DX-10"):
            out.append(c["fn"].fixture)
    return out


def times_of(fx):
    specs = set()
    for s in fx["steps"]:
        for k in ("start", "end", "at", "branch_at"):
            v = s.get(k)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and x.startswith("T"):
                    specs.add(x)
    ts = sorted({T(x) for x in specs} | {T("T15"), T("T20")})
    if len(ts) > 6:                                        # a spread: first, last and evenly between
        ts = sorted({ts[round(i * (len(ts) - 1) / 5)] for i in range(6)})
    return ts


def iso(x):
    return x.isoformat() if x is not None else None


answers, links, agree = {}, {}, {"compared": 0, "different": []}
paths = a.paths.split(",")
t0 = time.perf_counter()
for fx in fixtures():
    L = load(fx)
    try:
        wm = L.wm
        steps = fx["steps"]
        worlds = [s["id"] for s in steps if s.get("op") == "world"]
        occs = sorted({s["id"] for s in steps if s.get("op") == "entity" and s.get("kind") == "occurrence"})
        descs = sorted({s["id"] for s in steps if s.get("op") in ("account", "record_event", "act_in_office",
                                                                  "replace_part", "take_sample")}
                       | {s["description"] for s in steps if s.get("op") == "describe_occurrence"})
        persps = ["system"] + sorted({s["attester"] for s in steps if s.get("attester") not in (None, "system")})[:3]
        marks = [None] + sorted(L.marks.values())
        for w in worlds:
            for t in times_of(fx):
                for as_of in marks:
                    for p in persps:
                        ctx = [w, iso(t), iso(as_of), p]
                        per_path = {}
                        for path in paths:
                            wm.selective = path == "selective"
                            got = {}
                            for x in occs + descs:
                                for reader in (("causes_of", "effects_of") if x in descs else ("causes_of",)):
                                    try:
                                        v = normalise(getattr(wm, reader)(w, x, t, as_of=as_of, perspective=p))
                                    except Exception as e:     # an error is an answer too
                                        v = {"error": f"{type(e).__name__}: {e}"}
                                    got[json.dumps([fx["id"], reader, ctx, x])] = v
                            per_path[path] = got
                        first = per_path[paths[0]]
                        answers.update(first)
                        for other in paths[1:]:
                            for k, v in first.items():
                                agree["compared"] += 1
                                if per_path[other][k] != v:
                                    agree["different"].append(k)
                        wm.selective = True
                        if hasattr(wm, "describes_link"):          # the DI-28 code: record the link states
                            from worldmodel.dynamics import _Memo, link_state
                            memo = _Memo(wm, w, as_of, p)
                            table = {}
                            for d in descs:
                                for dd, o, rec in wm._links(w, d, "description", t, as_of, p, memo):
                                    table.setdefault(dd, {})[o] = link_state(rec)
                            links[json.dumps([fx["id"]] + ctx)] = table
    finally:
        drop(L)
    print(f"{fx['id']}: {len(answers)} answers so far, {time.perf_counter() - t0:.0f} s", file=sys.stderr, flush=True)

agree["different"] = agree["different"][:50]
Path(a.out).write_text(json.dumps({"checkout": str(CO.name), "paths": paths, "answers": answers, "links": links,
                                   "path_agreement": agree}, indent=0, sort_keys=True, default=str))
print(f"{len(answers)} answers, path agreement {agree['compared'] - len(agree['different'])}/{agree['compared']}, "
      f"{time.perf_counter() - t0:.0f} s -> {a.out}", file=sys.stderr)
