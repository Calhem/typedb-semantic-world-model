"""The question set of the B1 differential test, with the production reader's answers. Writes results/questions/<id>.json.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 uv run --offline python native/b1/harness/questions.py [ID ...]

Three sources, each asked through the unchanged public reader `WorldModel.holds`:
- asked:     every holds() and judgement() question that running E1, E2 and e2s sends;
- judged:    every content those runs judge inside any other reader (where, causes_of, capable ...), asked as holds();
- generated: for each stored content, random worlds, perspectives, knowledge times and valid times (every interval
             end, one second either side, and midpoints), plus contents that are not stored (a swapped player, an
             optional role left out, the supertype). Seeded, so the set is the same on every run."""
import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(Path(__file__).resolve().parent)]
from databases import OUT as DATABASES, guard  # noqa: E402

PER_CONTENT, PER_DB = 12, 160


def fixture_path(i, suite):
    return ROOT / {"e1": "benchmark/e1/fixtures", "e2": "benchmark/e2/fixtures", "e2s": "benchmark/e2s/fixtures",
                   "nx": "native/fixtures"}[suite] / f"{i}.json"


def iso(t):
    return t.isoformat() if isinstance(t, datetime) else None


def plain(e):
    """One evidence entry as JSON: windows as [earliest, latest], times in ISO format."""
    win = lambda w: None if w is None else [iso(w.earliest), iso(w.latest)]      # noqa: E731
    return {**e, "start": win(e["start"]), "end": win(e["end"]), "recorded_at": iso(e["recorded_at"])}


def main():
    guard()
    from evaluation import loader, run as e1
    from evaluation.e2.names import fixture_names
    from evaluation.e2.plan import run_plan
    from evaluation.check import questions as e1_questions
    from worldmodel import WorldModel
    from worldmodel.judgement import JudgementMixin
    from worldmodel.semantics import TIMELESS
    dbs = json.loads(DATABASES.read_text())
    out = DATABASES.parent / "questions"
    out.mkdir(exist_ok=True)
    asked = {}                                              # fixture -> questions of its evaluation set
    e1_by = {}
    for _, _, q in e1_questions():
        if q["template"] == "move":                         # the one template that writes
            continue
        e1_by.setdefault(q["scenario"], []).append(q)
    for d in ("benchmark/e2/questions", "benchmark/e2s/questions"):
        for f in sorted((ROOT / d).glob("*.jsonl")):
            for line in f.read_text().splitlines():
                if line.strip():
                    q = json.loads(line)
                    asked.setdefault(q.get("fixture") or q.get("scenario"), []).append(q)
    drv = loader.connect()
    seen, real_holds, real_judgement, real_records = {}, WorldModel.holds, WorldModel.judgement, JudgementMixin._records

    def note(source, world, type, roles, t, as_of, perspective):
        roles = {r: sorted([v] if isinstance(v, str) else v) for r, v in roles.items() if v}
        key = json.dumps([world, type, roles, "timeless" if t is TIMELESS else iso(t), iso(as_of), perspective], sort_keys=True)
        seen.setdefault(key, (source, world, type, roles, t, as_of, perspective))

    def holds(self, world, type, roles, t, as_of=None, perspective="system"):
        note("asked", world, type, roles, t, as_of, perspective)
        return real_holds(self, world, type, roles, t, as_of, perspective)

    def judgement(self, world, type, roles, t, as_of=None, perspective="system", **kw):
        note("asked", world, type, roles, t, as_of, perspective)
        return real_judgement(self, world, type, roles, t, as_of, perspective, **kw)

    def records(self, *a, **kw):
        recs = real_records(self, *a, **kw)
        for r in recs.values():
            if r.context[0] is not None and self.is_a(r.key[0], "proposition"):
                w, t, k, p = r.context
                note("judged", w, r.key[0], dict(r.key[1]), t, k, p)
        return recs

    total = {}
    for i, x in dbs.items():
        if sys.argv[1:] and i not in sys.argv[1:]:
            continue
        fx = json.loads(fixture_path(i, x["suite"]).read_text())
        wm = WorldModel.open(x["database"], driver=drv)
        L = loader.Loaded(i, wm, {k: datetime.fromisoformat(v) for k, v in x["marks"].items()}, x["written"], x["contents"])
        seen.clear()
        WorldModel.holds, WorldModel.judgement, JudgementMixin._records = holds, judgement, records
        errors = 0
        try:
            names = fixture_names(L, fx)[0] if x["suite"] != "nx" else None
            for q in e1_by.get(i, []) if x["suite"] == "e1" else []:
                e1.ask_one(L, q, e1.ADAPTERS[q["template"]], True)
            for q in asked.get(i, []):
                r = run_plan(L, q, True, names=names)
                errors += "plan_error" in r
        finally:
            WorldModel.holds, WorldModel.judgement, JudgementMixin._records = real_holds, real_judgement, real_records
            wm.selective = True
        rng = random.Random(f"b1:{i}")
        with wm._reading() as tx:
            worlds = sorted(r.get("i").get_value() for r in tx.query("match $w isa world, has wm-id $i;").resolve())
        atts = {}
        for w in worlds:
            atts.update(wm.visible(w))
        props = {}
        for a in atts.values():
            if wm.is_a(a.ctype, "proposition"):
                props.setdefault(a.content, []).append(a)
        people = sorted({"system"} | {a.attester for a in atts.values()})
        known = [None, *sorted({*L.marks.values(), *(a.recorded_at for a in atts.values())})]
        gen = []
        for key in sorted(props):
            its = props[key]
            a = its[0]
            ends = sorted({t for b in its for win in (b.start, b.end) if win for t in (win.earliest, win.latest) if t})
            times = sorted({t + timedelta(seconds=s) for t in ends for s in (-1, 0, 1)}
                           | {p + (n - p) / 2 for p, n in zip(ends, ends[1:])}) or [datetime.fromisoformat("2026-11-05T09:00:00+00:00")]
            for _ in range(PER_CONTENT):
                roles, ctype, why = {r: list(v) for r, v in a.roles.items()}, a.ctype, "generated"
                roll = rng.random()
                if roll < 0.12:                             # a player of the same role in another content of the type
                    r = rng.choice(sorted(roles))
                    other = sorted({v for b in atts.values() if b.ctype == a.ctype for v in b.roles.get(r, [])})
                    roles[r] = [rng.choice(other)] + roles[r][1:]
                elif roll < 0.18:
                    opt = [r for r in roles if r not in wm.mandatory_roles(ctype)]
                    if opt:
                        roles.pop(rng.choice(sorted(opt)))
                elif roll < 0.22 and len(wm.ancestors(ctype)) > 2 and wm.ancestors(ctype)[1] != "proposition":
                    ctype = wm.ancestors(ctype)[1]
                gen.append((why, rng.choice(worlds), ctype, roles, TIMELESS if rng.random() < 0.04 else rng.choice(times),
                            rng.choice(known) if rng.random() < 0.4 else None, rng.choice(people) if rng.random() < 0.5 else "system"))
        rng.shuffle(gen)
        for g in gen[:PER_DB]:
            note(*g)
        rows = []
        for source, w, type, roles, t, as_of, p in seen.values():
            rec = {"source": source, "world": w, "type": type, "roles": roles, "t": None if t is TIMELESS else iso(t),
                   "timeless": t is TIMELESS, "as_of": iso(as_of), "perspective": p}
            try:
                ans = wm.holds(w, type, roles, t, as_of, p)
                rec["answer"] = {"status": ans.status.value, "holds": ans.holds, "support": sorted(ans.support),
                                 "conflicts": sorted(ans.conflicts), "alternatives": sorted(ans.alternatives),
                                 "constraint_support": [{"constraint": e["constraint"], "key": {r: list(v) for r, v in e["key"].items()},
                                                          "value_role": e["value_role"], "support": sorted(e["support"])}
                                                         for e in ans.constraint_support],
                                 "evidence": [plain(e) for e in ans.evidence]}
            except Exception as e:
                rec["error"] = f"{e.__class__.__name__}: {str(e)[:200]}"
            rows.append(rec)
        (out / f"{i}.json").write_text(json.dumps(rows, indent=0, sort_keys=True) + "\n")
        c = {s: sum(r["source"] == s for r in rows) for s in ("asked", "judged", "generated")}
        total = {k: total.get(k, 0) + v for k, v in c.items()}
        print(i, c, "refused", sum("error" in r for r in rows), "plan errors", errors, flush=True)
    print("total", total)


if __name__ == "__main__":
    main()
