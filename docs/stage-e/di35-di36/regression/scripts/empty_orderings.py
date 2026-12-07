"""LABS-1.075 items 91-93 (36-C): the orderings D-33-D removes from the retained databases. Read-only: no write, no
install, no migration.

For each database and world, the event descriptions with at least one admissible (system) account that is an explicitly
empty interval are paired with every other description with an admissible account in that world, and `before` is
answered in both directions by the code of CHECKOUT. Run it at the revision before 36-C and at 36-C, then compare: an
ordering is lost where the old answer was True or False and the new one is None.

    uv run --offline python -I empty_orderings.py CHECKOUT OUT.json DB [DB ...]
"""
import json
import sys
from pathlib import Path

CO = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(CO / "src"), str(CO)]
from worldmodel import WorldModel, connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402
from worldmodel.model import READ  # noqa: E402
from worldmodel.semantics import temporal_kind, usable  # noqa: E402

SYSTEM = "system"


def worlds(wm):
    with wm._reading() as tx:
        return sorted({q.opt(r, "id") for r in q.rows(tx, "match $w isa world, has wm-id $id;", {})})


def main(out, dbs):
    driver = connect()
    res = {}
    for db in dbs:
        wm = WorldModel(driver, db)
        per = {"worlds": {}}
        for w in worlds(wm):
            descs = {}
            for a in wm._load(w, None, types=["event"]).values():
                if a.polarity and usable(a, SYSTEM, None):
                    descs.setdefault(a.content, []).append(temporal_kind(a))
            empty = sorted(d for d, ks in descs.items() if "empty-interval" in ks)
            if not empty:
                continue
            pairs = {}
            for d in empty:
                for x in sorted(descs):
                    if x == d:
                        continue
                    pairs[f"{d} < {x}"] = wm.before(w, d, x)
                    pairs[f"{x} < {d}"] = wm.before(w, x, d)
            per["worlds"][w] = {"descriptions": len(descs), "empty": {d: descs[d] for d in empty}, "before": pairs}
        res[db] = per
    json.dump({"checkout": str(CO.name), "databases": res}, open(out, "w"), indent=1, default=str)
    print(json.dumps({db: {w: len(v["before"]) for w, v in r["worlds"].items()} for db, r in res.items()}))


if __name__ == "__main__":
    main(sys.argv[2], sys.argv[3:])
