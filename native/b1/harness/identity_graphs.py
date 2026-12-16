"""Identity graphs of 5, 10, 20 and 40 names, with conflicts. Writes native/fixtures/nx-identity-N.json (seeded).

    python3 native/b1/harness/identity_graphs.py

Each world holds two groups of N names: `a`, whose links agree, and `b`, with one accepted denial between two members
that other links join (ID-5: the group must not merge). Extra links close cycles. The auditor has also accepted a denial
inside `a`, and one link of `b` is only the auditor's, so the groups differ per perspective; a late link adds a name
only after a mark, so they differ per knowledge time. Contents are stated under random names: places (some agree under
two names, some compete for the one-place slot), parts, classes, and a denial under another name."""
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "fixtures"


def graph(n):
    rng = random.Random(f"nx-identity:{n}")
    steps = [{"op": "entity", "kind": "social-object", "id": i} for i in ("tracker", "clerk", "auditor")]
    steps += [{"op": "entity", "kind": "physical-object", "id": f"{g}{i}"} for g in "ab" for i in range(n)]
    steps += [{"op": "entity", "kind": "physical-object", "id": i} for i in ("rig-a", "rig-b", "spare")]
    steps += [{"op": "entity", "kind": "place", "id": i} for i in ("yard", "dock")]
    steps += [{"op": "entity", "kind": "category", "id": i} for i in ("cat-hot", "cat-cold")]
    steps.append({"op": "world", "id": "w", "kind": "actual"})
    k = [0]

    def say(op, type, roles, by=("system",), start=None, who="tracker"):
        k[0] += 1
        s = {"op": op, "id": f"s{k[0]}", "world": "w", "type": type, "roles": roles, "until_superseded": True,
             "attester": who, "accepted_by": list(by)}
        if start:
            s["start"] = start
        steps.append(s)

    both, late = ("system", "auditor"), []
    for g in "ab":
        links = set()
        for i in range(1, n):                           # half chain, half random tree
            j = i - 1 if i % 2 else rng.randrange(i)
            links.add((j, i))
        while len(links) < n - 1 + max(1, n // 5):      # cycles
            links.add(tuple(sorted(rng.sample(range(n), 2))))
        for i, j in sorted(links):
            say("attest", "same-as", {"same": [f"{g}{i}", f"{g}{j}"]}, both)
        free = [(i, j) for i in range(n) for j in range(i + 1, n) if (i, j) not in links]
        i, j = rng.choice(free)
        say("deny", "same-as", {"same": [f"{g}{i}", f"{g}{j}"]}, ("auditor",) if g == "a" else both, who="clerk")
        m = lambda: f"{g}{rng.randrange(n)}"      # noqa: E731, B023
        say("attest", "located-at", {"located": m(), "place": "yard"}, both, "T1")
        say("attest", "located-at", {"located": m(), "place": "yard"}, both, "T1", "clerk")
        say("attest", "located-at", {"located": m(), "place": "dock"}, both, "T6", "clerk")
        for _ in range(3):
            say("attest", "part-of", {"part": m(), "whole": f"rig-{g}"}, both, "T1")
        say("deny", "part-of", {"part": m(), "whole": f"rig-{g}"}, both, "T4", "clerk")
        say("attest", "classified-as", {"classified": m(), "class": "cat-hot"}, both, "T2")
        say("attest", "classified-as", {"classified": m(), "class": "cat-cold"}, (), "T2", "clerk")
        late.append((m(), g))
    steps.append({"op": "mark", "name": "m-before-late"})
    say("attest", "same-as", {"same": [late[0][0], "spare"]}, both)
    say("attest", "part-of", {"part": "spare", "whole": "rig-b"}, both, "T1")
    return {"id": f"nx-identity-{n}", "description": f"Two groups of {n} names for one thing each: one agrees, one holds "
            "an accepted denial and must not merge. Contents are stated under random names.", "profiles": [], "steps": steps}


for n in (5, 10, 20, 40):
    (OUT / f"nx-identity-{n}.json").write_text(json.dumps(graph(n), indent=1) + "\n")
