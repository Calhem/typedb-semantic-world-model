"""Worlds that grow in one direction at a time: depth of the lineage, number of perspectives, number of statements.
Writes native/fixtures/nx-depth-N.json, nx-views-N.json and nx-size-N.json (seeded).

    python3 native/b1/harness/scale_worlds.py

- depth N: a chain of N worlds, each branching from the one before; facts, denials and overrides spread along it.
- views N: N people; each accepts, rejects or leaves open the same 40 claims, and corrects some of their own.
- size N:  N statements about N/8 things in one world, with the same mix of acceptance, denial and correction."""
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "fixtures"
PLACES = ["yard", "dock", "shed", "bay"]


def base(people, things):
    steps = [{"op": "entity", "kind": "social-object", "id": i} for i in people]
    steps += [{"op": "entity", "kind": "physical-object", "id": i} for i in things]
    steps += [{"op": "entity", "kind": "place", "id": i} for i in PLACES]
    steps += [{"op": "entity", "kind": "category", "id": i} for i in ("cat-hot", "cat-cold")]
    return steps + [{"op": "world", "id": "w", "kind": "actual"}]


def claim(rng, k, w, things, who, views, stipulate=False):
    r = rng.random()
    if r < 0.45:
        type, roles = "located-at", {"located": rng.choice(things), "place": rng.choice(PLACES)}
    elif r < 0.8:
        type, roles = "classified-as", {"classified": rng.choice(things), "class": rng.choice(["cat-hot", "cat-cold"])}
    else:
        a, b = rng.sample(things, 2)
        type, roles = "part-of", {"part": a, "whole": b}
    d = rng.randint(1, 18)
    s = {"op": "deny" if rng.random() < 0.15 else "attest", "id": f"c{k}", "world": w, "type": type, "roles": roles, "attester": who,
         "start": f"T{d}", "accepted_by": [v for v in views if rng.random() < 0.6]}
    if not s["accepted_by"]:
        s.pop("accepted_by")
    if stipulate and rng.random() < 0.4:
        s["stance"] = "stipulates"
    if rng.random() < 0.3:
        s["end"] = f"T{rng.randint(d + 1, 24)}"
    else:
        s["until_superseded"] = True
    return s


def depth(n):
    rng, things = random.Random(f"nx-depth:{n}"), [f"u{i}" for i in range(6)]
    steps, w, k = base(["clerk", "auditor"], things), "w", 0
    for level in range(n):
        if level:
            steps.append({"op": "mark", "name": f"m{level}"})
            steps.append({"op": "world", "id": f"v{level}", "kind": "hypothetical", "base": w, "branch_at": f"T{max(2, 24 - level)}"})
            w = f"v{level}"
        for _ in range(max(4, 48 // n)):
            k += 1
            steps.append(claim(rng, k, w, things, rng.choice(["clerk", "auditor"]), ["system", "auditor"], stipulate=level > 0))
    return steps


def views(n):
    rng, things = random.Random(f"nx-views:{n}"), [f"u{i}" for i in range(6)]
    people = [f"p{i}" for i in range(n)]
    steps = base(people, things)
    for k in range(1, 41):
        steps.append(claim(rng, k, "w", things, rng.choice(people), ["system"]))
    for p in people:
        for k in rng.sample(range(1, 41), 20):
            steps.append({"op": "accept", "target": f"c{k}", "holder": p, "verdict": rng.choice(["accepted", "accepted", "rejected", "retracted"])})
    return steps


def size(n):
    rng, things = random.Random(f"nx-size:{n}"), [f"u{i}" for i in range(n // 8)]
    steps = base(["clerk", "auditor"], things)
    return steps + [claim(rng, k, "w", things, rng.choice(["clerk", "auditor"]), ["system", "auditor"]) for k in range(1, n + 1)]


for name, make, sizes in (("depth", depth, (2, 4, 8, 12)), ("views", views, (2, 8, 24)), ("size", size, (200, 800, 2400))):
    for n in sizes:
        (OUT / f"nx-{name}-{n}.json").write_text(json.dumps({"id": f"nx-{name}-{n}", "description": f"Scale world ({name} {n}): see native/b1/harness/"
                                                             "scale_worlds.py.", "profiles": [], "steps": make(n)}, separators=(",", ":")) + "\n")
