"""The question set of B2.3 (value_at, value_of, facts_about, history). Writes native/b2/results/questions-b23/<id>.json.

    WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:native/b2/harness uv run --offline python \\
        native/b2/harness/b23_questions.py FIXTURE ...

Two sources, recorded as questions only (production answers them live in the differential):
- asked:     every call of the four readers that running E1, E2 and e2s makes, the calls other readers make inside
             (physical, agency, dynamics, laboratory) included;
- generated: per world, seeded: each declared single-value slot asked forward by its key players (value_at, value_of),
             backward by its value players (value_at with explicit roles), every role pair of types without a declared
             slot (value_at with explicit roles; refusals included), malformed questions (half-specified roles,
             unknown key roles), facts_about and history for players of visible contents and for a name nothing
             mentions, with valid times at interval ends (and one second either side) and midpoints, knowledge times
             and perspectives drawn as in B1's question set."""
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "native/b1/harness")]
from databases import OUT as DATABASES, guard  # noqa: E402
from questions import fixture_path, iso  # noqa: E402  (B1's question set: the same fixtures and paths)

OUT = ROOT / "native/b2/results/questions-b23"
PER_DB = {"value": 120, "facts": 40, "history": 40}
READERS = ("value_at", "value_of", "facts_about", "history")


def plain(x):
    if isinstance(x, datetime):
        return iso(x)
    if isinstance(x, dict):
        return {k: plain(v) for k, v in sorted(x.items())}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in (sorted(x) if isinstance(x, (set, frozenset)) else x)]
    return x


def main():
    guard()
    from evaluation import loader, run as e1
    from evaluation.e2.names import fixture_names
    from evaluation.e2.plan import run_plan
    from evaluation.check import questions as e1_questions
    from worldmodel import WorldModel
    from worldmodel.semantics import TIMELESS
    dbs = json.loads(DATABASES.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    asked, e1_by = {}, {}
    for _, _, q in e1_questions():
        if q["template"] != "move":
            e1_by.setdefault(q["scenario"], []).append(q)
    for d in ("benchmark/e2/questions", "benchmark/e2s/questions"):
        for f in sorted((ROOT / d).glob("*.jsonl")):
            for line in f.read_text().splitlines():
                if line.strip():
                    q = json.loads(line)
                    asked.setdefault(q.get("fixture") or q.get("scenario"), []).append(q)
    drv = loader.connect()
    seen = {}
    real = {r: getattr(WorldModel, r) for r in READERS}

    def note(source, reader, **kw):
        t = kw.get("t")
        kw = {k: ("timeless" if v is TIMELESS else plain(v)) for k, v in kw.items()}
        if t is TIMELESS:
            kw["t"] = None
            kw["timeless"] = True
        seen.setdefault(json.dumps([reader, kw], sort_keys=True), (source, reader, kw))

    def recorder(reader):
        names = {"value_at": ("world", "type", "subject", "t", "as_of", "perspective", "key_role", "value_role"),
                 "value_of": ("world", "type", "key", "t", "as_of", "perspective"),
                 "facts_about": ("world", "subject", "t", "as_of", "perspective"),
                 "history": ("world", "subject", "type", "as_of", "perspective")}[reader]

        def wrapped(self, *a, **kw):
            args = dict(zip(names, a), **kw)
            note("asked", reader, **args)
            return real[reader](self, *a, **kw)
        return wrapped

    total = {}
    for i, x in dbs.items():
        if i not in sys.argv[1:]:
            continue
        fx = json.loads(fixture_path(i, x["suite"]).read_text())
        wm = WorldModel.open(x["database"], driver=drv)
        L = loader.Loaded(i, wm, {k: datetime.fromisoformat(v) for k, v in x["marks"].items()}, x["written"],
                          x["contents"])
        seen.clear()
        for r in READERS:
            setattr(WorldModel, r, recorder(r))
        errors = 0
        try:
            names = fixture_names(L, fx)[0] if x["suite"] != "nx" else None
            for q in e1_by.get(i, []) if x["suite"] == "e1" else []:
                e1.ask_one(L, q, e1.ADAPTERS[q["template"]], True)
            for q in asked.get(i, []):
                errors += "plan_error" in run_plan(L, q, True, names=names)
        finally:
            for r in READERS:
                setattr(WorldModel, r, real[r])
            wm.selective = True
        n_asked = len(seen)
        rng = random.Random(f"b23:{i}")
        with wm._reading() as tx:
            worlds = sorted(r.get("i").get_value() for r in tx.query("match $w isa world, has wm-id $i;").resolve())
        atts = {}
        for w in worlds:
            atts.update(wm.visible(w))
        props = [a for a in atts.values() if wm.is_a(a.ctype, "proposition")]
        people = sorted({"system"} | {a.attester for a in atts.values()})
        known = [None, *sorted({*L.marks.values(), *(a.recorded_at for a in atts.values())})]
        ends = sorted({t for a in atts.values() for win in (a.start, a.end) if win for t in (win.earliest, win.latest)
                       if t})
        times = sorted({t + timedelta(seconds=s) for t in ends for s in (-1, 0, 1)}
                       | {p + (n - p) / 2 for p, n in zip(ends, ends[1:])}) or \
            [datetime.fromisoformat("2026-11-05T09:00:00+00:00")]
        players = sorted({v for a in atts.values() for ids in a.roles.values() for v in ids})
        ctx = lambda: dict(world=rng.choice(worlds), t=TIMELESS if rng.random() < 0.03 else rng.choice(times),  # noqa: E731
                           as_of=rng.choice(known) if rng.random() < 0.4 else None,
                           perspective=rng.choice(people) if rng.random() < 0.5 else "system")
        value = []
        for a in props:
            cons = wm._constraints(a.ctype)
            roles = sorted(a.roles)
            for decl, ks, v in cons:
                if v.startswith("@"):
                    continue
                key = {r: a.roles[r][0] for r in ks if a.roles.get(r)}
                if len(key) != len(ks):
                    continue
                if len(ks) == 1:
                    value.append(("value_at", dict(type=a.ctype, subject=key[ks[0]], **ctx())))
                    value.append(("value_at", dict(type=a.ctype, subject=key[ks[0]], key_role=ks[0], value_role=v, **ctx())))
                value.append(("value_of", dict(type=a.ctype, key=key, **ctx())))
                if a.roles.get(v):
                    value.append(("value_at", dict(type=a.ctype, subject=a.roles[v][0], key_role=v, value_role=ks[0],
                                                   **ctx())))
            if not cons and len(roles) >= 2:
                kr, vr = rng.sample(roles, 2)
                value.append(("value_at", dict(type=a.ctype, subject=a.roles[kr][0], key_role=kr, value_role=vr, **ctx())))
            if rng.random() < 0.05:                           # malformed: half-specified, or a key role the type lacks
                r0 = roles[0]
                value.append(("value_at", dict(type=a.ctype, subject=a.roles[r0][0], key_role=r0, **ctx())))
                value.append(("value_of", dict(type=a.ctype, key={"no-such-role": a.roles[r0][0]}, **ctx())))
            if rng.random() < 0.1 and a.roles:                # a player that is not in this content
                r0 = rng.choice(roles)
                value.append(("value_at", dict(type=a.ctype, subject=rng.choice(players), key_role=r0,
                                               value_role=rng.choice([r for r in roles if r != r0] or [r0]), **ctx())))
        rng.shuffle(value)
        gen = value[:PER_DB["value"]]
        subjects = players + ["b23-nobody"]
        for _ in range(PER_DB["facts"]):
            gen.append(("facts_about", dict(subject=rng.choice(subjects), **ctx())))
        types = sorted({a.ctype for a in atts.values()})
        for _ in range(PER_DB["history"]):
            c = ctx()
            c.pop("t")
            ty = rng.choice([None, None, *types, *({wm.ancestors(t)[1] for t in types if len(wm.ancestors(t)) > 1})])
            gen.append(("history", dict(subject=rng.choice(subjects), type=ty, **c)))
        for reader, kw in gen:
            note("generated", reader, **kw)
        rows = [{"source": s, "reader": r, **kw} for s, r, kw in seen.values()]
        (OUT / f"{i}.json").write_text(json.dumps(rows, indent=0, sort_keys=True) + "\n")
        c = {r: sum(q["reader"] == r for q in rows) for r in READERS}
        total = {k: total.get(k, 0) + v for k, v in c.items()}
        print(i, "asked", n_asked, c, "plan errors", errors, flush=True)
    print("total", total)


if __name__ == "__main__":
    main()
