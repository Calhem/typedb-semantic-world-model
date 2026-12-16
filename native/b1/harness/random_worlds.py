"""Random worlds that mix every feature the core judgement depends on. Writes native/fixtures/nx-random-N.json (seeded).

    python3 native/b1/harness/random_worlds.py

The authored fixtures hold no doubt or hypothesis and almost no uncertain time, so a library that ignored those rules
would pass on them. Here few names, few values and many statements make collisions common: stances, denials, uncertain
start and end windows, unknown ends, acceptance, rejection and retraction by two perspectives, corrections nobody
accepted, two nested branches, identity links with denials, places (one-value slot), classes, parts, and offices under
an attested constraint."""
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "fixtures"


def world(n):
    rng = random.Random(f"nx-random:{n}")
    people, things, places = ["ana", "bo", "cy"], [f"u{i}" for i in range(6)], ["yard", "dock", "shed"]
    steps = [{"op": "entity", "kind": k, "id": i} for k, ids in
             (("person", people), ("social-object", ["auditor"]), ("physical-object", things), ("place", places),
              ("category", ["cat-hot", "cat-cold"]), ("organisation", ["acme"]), ("social-role", ["chief", "clerk"]))
             for i in ids]
    steps.append({"op": "world", "id": "w", "kind": "actual"})
    worlds, written, k = ["w"], [], 0

    def time(after=1):
        d = rng.randint(after, 20)
        return (f"T{d}", d) if rng.random() < 0.6 else ([f"T{d}", f"T{min(d + rng.randint(1, 4), 24)}"], min(d + 4, 24))

    def content():
        r = rng.random()
        if r < 0.2:
            return "same-as", {"same": rng.sample(things, 2) if rng.random() < 0.8 else rng.sample(people, 2)}
        if r < 0.45:
            return "located-at", {"located": rng.choice(things[:3]), "place": rng.choice(places)}
        if r < 0.6:
            return "part-of", {"part": rng.choice(things[:3]), "whole": rng.choice(things[3:])}
        if r < 0.72:
            return "classified-as", {"classified": rng.choice(things[:3]), "class": rng.choice(["cat-hot", "cat-cold"])}
        if r < 0.8:
            return "existence", {"existent": rng.choice(things[:3])}
        if r < 0.94:
            return "office-holding", {"classified": rng.choice(people), "class": rng.choice(["chief", "clerk"]), "context": "acme"}
        return "exclusive-office", {"office": rng.choice(["chief", "clerk"]), "context": "acme"}

    for step in range(130):
        if step in (60, 95):
            b = f"v{len(worlds)}"
            steps.append({"op": "mark", "name": f"m-{b}"})
            steps.append({"op": "world", "id": b, "kind": "hypothetical", "base": worlds[-1], "branch_at": "T12",
                          **({"knowledge_at": f"@m-{b}"} if rng.random() < 0.5 else {})})
            worlds.append(b)
        if written and rng.random() < 0.3:
            steps.append({"op": "accept", "target": rng.choice(written)[0], "holder": rng.choice(["system", "system", "auditor"]),
                          "verdict": rng.choice(["accepted", "accepted", "rejected", "retracted"])})
            continue
        k += 1
        w = rng.choice(worlds)
        type, roles = content()
        s = {"op": "deny" if rng.random() < 0.22 else "attest", "id": f"r{k}", "world": w, "type": type, "roles": roles,
             "attester": rng.choice([*people, "auditor"])}
        if rng.random() < 0.65:
            s["accepted_by"] = rng.choice([["system"], ["system", "auditor"], ["auditor"]])
        roll = rng.random()
        s["stance"] = "stipulates" if w != "w" and roll < 0.4 else rng.choice(["doubts", "hypothesises"]) if roll < 0.55 and \
            roll >= 0.4 else "believes" if roll < 0.65 else "asserts"
        if type == "same-as":
            s["until_superseded"] = True
        else:
            s["start"], d = time()
            e = rng.random()
            if e < 0.5:
                s["until_superseded"] = True
            elif e < 0.9 and d < 23:
                s["end"], _ = time(d + 1) if d < 19 else ("T24", 24)
        same = [x for x in written if x[1] == w]
        if same and rng.random() < 0.15 and s["op"] == "attest":
            old = rng.choice(same)                      # only its own attester may correct a claim (E3)
            s.update(op="correct", target=old[0], attester=old[2])
            s.pop("stance")
        steps.append(s)
        written.append((s["id"], w, s["attester"]))
    return {"id": f"nx-random-{n}", "description": "A random world: see native/b1/harness/random_worlds.py.",
            "profiles": ["organisation"], "steps": steps}


for n in range(1, 9):
    (OUT / f"nx-random-{n}.json").write_text(json.dumps(world(n), indent=1) + "\n")
