"""LABS-1.068: apply the final approved E2 corpus clarifications (GE-2, GE-3 and CL-6 option A) to the clarified
corpus, recording each change.

    python3 -I scripts/e2_clarify_final.py <checkout root> <adjudicated premises.json>

Every file is checked against the clarified freeze (benchmark/e2/FREEZE-clarified.json, commit 510ea1b) before it is
changed, so the script applies to the clarified frozen content only and refuses to run twice. Each change is written
to benchmark/e2/clarified/corpus-changes-final.jsonl with its original and revised content. Harness and contract
changes (CL-8 text, CL-12, H-E) are code and documentation changes, recorded in the register.

- GE-2: `records[*].activities[*].instrument` in a `measurements` answer is a list of ids (contracts measurements,
  `[*].records[*].activities[*]` row: "ids"). Each expected instrument becomes the one-element list holding it: the
  same instrument, the same count of records and activities.
- GE-3: `facts_about` entries give `roles` as role -> list of players (contracts facts_about: `type`, `roles`, `params`
  "content", roles canonical; the answer shape of the content). Each expected player becomes the one-element list
  holding it.
- CL-6 (option A): `admissible_premises` authored blind for the nine gap probes that call `where` or
  `transform_between`, accepted only after author and verifier agreement or documented contract adjudication.
No permissive scalar/list equivalence is introduced: the comparison rule is unchanged, only the expected form.
"""
import hashlib
import json
import sys
from pathlib import Path

QS = "benchmark/e2/questions/"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(root, premises_file):
    root = Path(root)
    frozen = {p: h for g in json.loads((root / "benchmark/e2/FREEZE-clarified.json").read_text())["files"].values()
              for p, h in g.items()}
    premises = {p["id"]: p for p in json.loads(Path(premises_file).read_text())}
    changes, rows = [], {}

    def questions(path):
        if path not in rows:
            raw = (root / path).read_bytes()
            if sha(raw) != frozen[path]:
                sys.exit(f"{path} differs from the clarified freeze: final clarifications apply to frozen content only")
            rows[path] = [json.loads(x) for x in raw.decode().splitlines()]
            assert "".join(json.dumps(q) + "\n" for q in rows[path]) == raw.decode()
        return rows[path]

    def record(cl, path, item, original, revised, why, affected, kind):
        changes.append({"clarification": cl, "kind": kind, "file": path, "item": item, "original": original,
                        "revised": revised, "justification": why, "affected": affected})

    GE2 = ("`records[*].activities[*].instrument` is a list of ids (contracts measurements, the "
           "`[*].records[*].activities[*]` row: `start`, `end`, `operator`, `instrument`, type 'Window / ids'). The "
           "expected instrument is unchanged; it is written in the list form, one instrument per activity as before.")
    GE3 = ("`facts_about` reports each entry's `roles` as role -> list of players (contracts facts_about: `type`, "
           "`roles`, `params` are the content, roles canonical under identity; a content's role binds a list of players, "
           "ontology v0.2). The expected player is unchanged; it is written as the one-player list.")
    for path in (QS + "X.jsonl",):
        for q in questions(path):
            for st in q["plan"]:
                if "expected" not in st:
                    continue
                exp = st["expected"]
                new = {}
                for k, v in exp.items():
                    if st["reader"] == "measurements" and k.endswith(".records[*].activities[*].instrument"):
                        assert all(isinstance(a, list) and all(isinstance(x, str) for x in a) for a in v), (q["id"], k)
                        nv = [[[x] for x in acts] for acts in v]
                        record("GE-2", path, f"{q['id']} {st['step']} expected", {k: v}, {k: nv}, GE2, [q["id"]],
                               "gold form")
                        new[k] = nv
                    elif st["reader"] == "facts_about" and ".roles." in k:
                        assert isinstance(v, str), (q["id"], k)
                        record("GE-3", path, f"{q['id']} {st['step']} expected", {k: v}, {k: [v]}, GE3, [q["id"]],
                               "gold form")
                        new[k] = [v]
                    else:
                        new[k] = v
                st["expected"] = new

    # CL-6 option A: authored premise sets for the gap probes
    probes = {}
    for f in sorted((root / QS).glob("*.jsonl")):
        path = QS + f.name
        for q in questions(path):
            if q["class"] == "G" and any(s["reader"] in ("where", "transform_between") for s in q.get("plan", [])):
                probes[q["id"]] = (path, q)
    assert set(probes) == set(premises), (sorted(probes), sorted(premises))
    for qid, (path, q) in sorted(probes.items()):
        p = premises[qid]
        assert "admissible_premises" not in q, qid
        q["admissible_premises"] = sorted(p["admissible_premises"])
        record("CL-6", path, f"{qid} admissible_premises", None, q["admissible_premises"],
               "CL-6 option A (LABS-1.068): authored blind by an isolated author and an independent blind verifier from "
               "the approved contracts (§0.7, TB-20/21, WH-20 to WH-23, SD-SPA-2) and the fixture only; "
               f"{p['resolution']}. Reading: {p['reading']}. Basis (author): {p['basis']} Note: {p['citation_note']}.",
               [qid], "premise set")

    for path, qs in rows.items():
        (root / path).write_text("".join(json.dumps(q) + "\n" for q in qs))
    out = root / "benchmark/e2/clarified/corpus-changes-final.jsonl"
    out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in changes))
    print(json.dumps({"changes": len(changes), "by": {k: sum(c["clarification"] == k for c in changes)
                                                       for k in ("GE-2", "GE-3", "CL-6")}}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
