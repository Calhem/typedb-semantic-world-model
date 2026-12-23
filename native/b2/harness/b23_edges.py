"""Combined answers: worlds where several decided statements match one question, which the 76 fixture worlds hardly
reach. Every reader's whole answer against production, on small worlds built here and deleted afterwards.

    WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:native/b2/harness uv run --offline python native/b2/harness/b23_edges.py

Shapes: a classification and an office-holding with the same players, each positive or denied, stipulated or asserted, one
of them undecided, disputed or in conflict under an exclusive office; the same quality in several ranges, one denied.
Answers are compared whole, by the same rule as everywhere: nothing is normalised away, so every difference counts as
different. A difference that is exactly the registered production discrepancy PD-1 (production's holds lists one
attested constraint twice; docs/stage-e/labs-1085/production-discrepancies.md) is also labelled so, and any other makes
the run fail. Writes native/b2/results/b23-edges.json."""
import json
from itertools import product

from b22_differential import norm_judgement
from b23_differential import norm, run
from common import RESULTS, guard

from evaluation import loader
from native.b2.readers import NativeReaders

U = {"start": "T3", "until_superseded": True, "accepted_by": ["system"]}
CLS = {"classified": "eve", "class": "foreman", "context": "mill"}


def world(name, *steps):
    ents = (("person", "eve"), ("person", "flo"), ("organisation", "mill"), ("social-role", "foreman"), ("quality-kind", "mass"),
            ("place", "yard"), ("place", "dock"), ("physical-object", "crate"))
    return {"id": name, "profiles": ["organisation"], "steps": [
        {"op": "world", "id": "w", "kind": "hypothetical" if any("stance" in s for s in steps) else "actual"}, *[{"op": "entity", "kind": k, "id": i} for k, i in ents], *steps]}


def said(i, type, roles, yes=True, **kw):
    return {"op": "attest" if yes else "deny", "id": i, "world": "w", "type": type, "roles": roles, **U, **kw}


def worlds():
    for a, b in product((True, False), repeat=2):
        yield world(f"pair-{int(a)}{int(b)}", said("c", "classified-as", CLS, a), said("o", "office-holding", CLS, b))
        yield world(f"pair-{int(a)}{int(b)}-stipulated", said("c", "classified-as", CLS, a, stance="stipulates"),
                    said("o", "office-holding", CLS, b))
    yield world("one-open", said("c", "classified-as", CLS), said("o", "office-holding", CLS, accepted_by=[]))
    yield world("one-ended", said("c", "classified-as", CLS), {**said("o", "office-holding", CLS), "until_superseded": False, "end": "T6"})
    yield world("one-disputed", said("c", "classified-as", CLS), said("o", "office-holding", CLS),
                said("o2", "office-holding", CLS, False))
    yield world("denied-and-conflict", said("c", "classified-as", CLS, False), said("o", "office-holding", CLS),
                said("o2", "office-holding", {**CLS, "classified": "flo"}),
                said("x", "exclusive-office", {"office": "foreman", "context": "mill"}))
    q = {"bearer": "crate", "quality": "mass"}
    yield world("ranges", *[said(f"q{i}", "has-quality", q, y, params={"lower": lo, "upper": lo + 1.0})
                            for i, (lo, y) in enumerate(((1.0, True), (2.0, True), (3.0, False)))])
    yield world("place", said("l1", "located-at", {"located": "crate", "place": "yard"}),
                said("l2", "located-at", {"located": "crate", "place": "yard"}, False),
                said("l3", "located-at", {"located": "crate", "place": "dock"}, stance="stipulates"))


def once(r):
    """The answer with a repeated constraint entry listed once: only to recognise PD-1, never to call it equal."""
    if r[0] != "answer" or not isinstance(r[1], dict) or "constraint_support" not in r[1]:
        return r
    out = []
    for e in r[1]["constraint_support"]:
        if e not in out:
            out.append(e)
    return (r[0], {**r[1], "constraint_support": out})


def main():
    guard()
    loader.PREFIX = "b2-edge-"
    drv, rows, bad = loader.connect(), [], []
    for fx in worlds():
        L = loader.load(fx, driver=drv)
        try:
            nat = NativeReaders(L.wm)
            nat.install()
            asks = []
            for a in L.wm.visible("w").values():
                for ty in L.wm.ancestors(a.ctype):
                    if ty in L.wm.proposition_types() and ty != "proposition":
                        asks += [("judgement", (ty, a.roles)), ("holds", (ty, a.roles))]
            asks += [(r, (s,)) for r in ("facts_about", "history") for s in ("eve", "flo", "foreman", "crate")]
            asks += [("value_at", ("located-at", "crate"))]
            asks = [json.loads(x) for x in dict.fromkeys(json.dumps(norm(a)) for a in asks)]
            for (reader, x), t in product(asks, ("T2", "T4", "T9")):
                pos = ("w", *x) if reader == "history" else ("w", *x, loader.T(t))
                form = norm_judgement if reader == "judgement" else norm
                want = run(lambda: form(getattr(L.wm, reader)(*pos)))
                got = run(lambda: form(getattr(nat, reader)(*pos)))
                known = "PD-1" if got != want and reader == "holds" and got == once(want) else None
                rows.append({"world": fx["id"], "reader": reader, "ask": x, "t": t, "same": got == want,
                             "registered": known})
                if got != want:
                    bad.append({**rows[-1], "production": want, "native": got})
        finally:
            loader.drop(L)
        print(fx["id"], sum(r["world"] == fx["id"] for r in rows), "asked,", len(bad), "different so far", flush=True)
    registered = sum(r["registered"] is not None for r in rows)
    (RESULTS / "b23-edges.json").write_text(json.dumps({"build": nat.build, "asked": len(rows), "different": len(bad),
        "of_which_registered_PD-1": registered, "differences": bad, "rows": rows}, indent=1) + "\n")
    print(len(rows), "asked,", len(bad), "different, of which registered as PD-1:", registered, flush=True)
    return len(bad) != registered


if __name__ == "__main__":
    raise SystemExit(main())
