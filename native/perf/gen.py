"""LABS-1.080 D: parameterised synthetic world generator, written ONLY through the production writers (WorldModel.create,
add_entity, create_world, attest, deny, accept), into a disposable `b0-perf-*` database.

Dimensions (DI-9 shapes: Core 0.3 benchmark objects/places/moves, LABS-1.054 worlds and perspectives scales):
  things        records: subjects with a located-at history (records ~ things * history * (1 + conflict))
  history       temporal history length: consecutive located-at segments per thing (4 h each, last until-superseded)
  conflict      conflicting-evidence density: per segment, probability of a rival located-at by `bob` (accepted by
                system with p 0.5) and, with probability conflict/2, a denial by bob that system accepts
  perspectives  extra perspective agents ag0..ag{n-1}; each reviews (accepts 2:1 / rejects) 30% of attestations
  worlds        branching depth: a chain of hypothetical worlds actual <- v1 <- v2 ..., each stipulating locations
                for things//4 things (cross-world filler; questions are asked in the actual world)
  idchain       identity-chain length: aliases a0..aL of one thing, linked a_i = a_{i+1} by accepted same-as, one
                located-at fact per alias; with conflict > 0 one link is also denied by bob and the denial accepted
  parts         part-of tree (binary) over m0..m{parts-1}; with probability conflict an edge is denied by bob
Valid times: an hour grid from BASE. Recorded (transaction) times: a deterministic clock, one step per operation.
"""
import random
from datetime import datetime, timedelta, timezone

from worldmodel.model import WorldModel

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)
FAR = datetime(9999, 1, 1, tzinfo=timezone.utc)


def h(n):
    return BASE + timedelta(hours=n)


DEFAULTS = dict(things=20, history=3, conflict=0.2, perspectives=1, worlds=0, idchain=0, parts=15, seed=1, chunk=40)


class Clock:
    def __init__(self):
        self.t = BASE - timedelta(days=1)

    def __call__(self):
        self.t += timedelta(seconds=37)
        return self.t


def build(drv, name, **kw):
    p = {**DEFAULTS, **kw}
    rnd = random.Random(p["seed"])
    clock = Clock()
    wm = WorldModel.create(name, driver=drv, clock=clock, replace=True)
    w = wm.create_world("actual", id="w")
    info = {"params": p, "world": w, "agents": ["system", "bob"] + [f"ag{i}" for i in range(p["perspectives"])]}
    pending = []          # writer thunks, flushed in operations of `chunk` writes

    stamps = []

    def flush():
        while pending:
            part, pending[:] = pending[:p["chunk"]], pending[p["chunk"]:]
            with wm.operation():
                for f in part:
                    f()
            stamps.append(clock.t)

    with wm.operation():
        wm.add_entity("social-object", "bob", id="bob")
        for a in info["agents"][2:]:
            wm.add_entity("social-object", a, id=a)
    n_places = max(4, p["things"] // 5)
    things = [f"x{i}" for i in range(p["things"])]
    places = [f"pl{i}" for i in range(n_places)]
    parts = [f"m{i}" for i in range(p["parts"])]
    aliases = [f"a{i}" for i in range(p["idchain"] + 1)] if p["idchain"] else []
    with wm.operation():
        for x in things + parts + aliases:
            wm.add_entity("physical-object", x, id=x)
        for pl in places:
            wm.add_entity("place", pl, id=pl)
    atts = []                       # (id, attester)

    def attest(*a, **k):
        def f():
            atts.append((wm.attest(*a, **k), k.get("attester", "system")))
        pending.append(f)

    def deny_accepted(*a, **k):
        def f():
            d = wm.deny(*a, **k)
            atts.append((d, k.get("attester", "system")))
            wm.accept(d, "accepted", holder="system")
        pending.append(f)

    H = p["history"]
    for x in things:
        for i in range(H):
            pl = rnd.choice(places)
            s, e = h(4 * i), h(4 * i + 4)
            kw2 = {"start": s, "until_superseded": True} if i == H - 1 else {"start": s, "end": e}
            attest(w, "located-at", {"located": x, "place": pl}, attester="system", **kw2)
            if rnd.random() < p["conflict"]:
                rival = rnd.choice([q for q in places if q != pl])
                accept_it = rnd.random() < 0.5

                def f(x=x, rival=rival, s=s, e=e, accept_it=accept_it):
                    a = wm.attest(w, "located-at", {"located": x, "place": rival}, attester="bob",
                                  start=s + timedelta(hours=1), end=e)
                    atts.append((a, "bob"))
                    if accept_it:
                        wm.accept(a, "accepted", holder="system")
                pending.append(f)
            if rnd.random() < p["conflict"] / 2:
                deny_accepted(w, "located-at", {"located": x, "place": pl}, attester="bob", start=s + timedelta(hours=2),
                              end=e)
    for i in range(1, len(parts)):
        whole = parts[(i - 1) // 2]
        attest(w, "part-of", {"whole": whole, "part": parts[i]}, attester="system", start=h(0), until_superseded=True)
        if rnd.random() < p["conflict"]:
            deny_accepted(w, "part-of", {"whole": whole, "part": parts[i]}, attester="bob", start=h(6),
                          until_superseded=True)
    for i in range(len(aliases) - 1):
        attest(w, "same-as", {"same": [aliases[i], aliases[i + 1]]}, attester="system")
    for i, a in enumerate(aliases):
        attest(w, "located-at", {"located": a, "place": places[i % n_places]}, attester="system", start=h(4 * i),
               until_superseded=True)
    if aliases and p["conflict"] > 0 and len(aliases) > 2:
        j = rnd.randrange(len(aliases) - 1)
        deny_accepted(w, "same-as", {"same": [aliases[j], aliases[j + 1]]}, attester="bob")
    flush()
    mid = stamps[len(stamps) // 2]          # knowledge time: about half of the main facts recorded, no reviews yet
    # perspectives review a sample of everything written so far (reviews recorded after `mid`)
    for ag in info["agents"][2:]:
        for a, _ in rnd.sample(atts, int(0.3 * len(atts))):
            pending.append(lambda a=a, ag=ag: wm.accept(a, rnd.choice(["accepted", "accepted", "rejected"]), holder=ag))
    # worlds: a chain of hypothetical variants with stipulated locations (filler)
    base = w
    worlds = [w]
    for d in range(p["worlds"]):
        with wm.operation():
            v = wm.create_world(f"v{d + 1}", kind="hypothetical", base=base, branch_at=h(2), id=f"v{d + 1}")
        worlds.append(v)
        for x in rnd.sample(things, max(1, len(things) // 4)):
            attest(v, "located-at", {"located": x, "place": rnd.choice(places)}, start=h(3), until_superseded=True)
        base = v
    flush()
    info.update(things=things, places=places, parts=parts, aliases=aliases, worlds=worlds, mid=mid,
                horizon=4 * H, n_attestations=len(atts), last=clock.t, wm=wm)
    return info
