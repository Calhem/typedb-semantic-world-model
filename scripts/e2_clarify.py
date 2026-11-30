"""LABS-1.067: apply the approved E2 corpus clarifications to the frozen corpus, recording each change.

    python3 -I scripts/e2_clarify.py <checkout root>

Applies only the corpus (fixture, gold and text) clarifications approved in LABS-1.067. The harness corrections
(CL-5 to CL-8) are code changes in evaluation/e2 and are recorded separately. Every file is checked against the
original freeze (benchmark/e2/FREEZE.json, freeze commit 1da2020) before it is changed, so the script applies to the
original frozen content only and refuses to run twice. Each change is written to
benchmark/e2/clarified/corpus-changes.jsonl with its original and revised content.

Numbering follows LABS-1.067 (the 1.066 register numbers are given as `was`).
"""
import hashlib
import json
import sys
from pathlib import Path

FIX = "benchmark/e2/fixtures/"
QS = "benchmark/e2/questions/"

# CL-9: the stored role label of each occurrence's description, from the writer that recorded it (fixture op):
# `account` writes an event description (relation `event`), `act_in_office` an official act (relation
# `official-act`) (docs/core-0.4/pre-e-increment-d-design.md section 3.3; contracts occurrence section 5, ER-5).
STORED_LABEL = {"account": "event", "act_in_office": "official-act"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dump_fixture(d):
    return json.dumps(d, indent=1) + "\n"                     # the frozen fixtures' exact form (checked below)


def main(root):
    root = Path(root)
    freeze = json.loads((root / "benchmark/e2/FREEZE.json").read_text())
    frozen = {p: h for g in freeze["files"].values() for p, h in g.items()}
    changes, files = [], {}

    def load(path):
        if path not in files:
            raw = (root / path).read_bytes()
            if sha(raw) != frozen[path]:
                sys.exit(f"{path} differs from the original freeze: clarifications apply to frozen content only")
            files[path] = raw.decode()
        return files[path]

    def record(cl, was, path, item, original, revised, why, affected, kind):
        changes.append({"clarification": cl, "was": was, "kind": kind, "file": path, "item": item,
                        "original": original, "revised": revised, "justification": why, "affected": affected})

    # ---- fixtures -------------------------------------------------------------------------------------------
    def fixture(name):
        path = FIX + name + ".json"
        raw = load(path)
        d = json.loads(raw)
        assert dump_fixture(d) == raw, f"{path}: not in the frozen JSON form"
        return path, d

    def step(d, sid):
        hits = [i for i, s in enumerate(d["steps"]) if s.get("id") == sid]
        assert len(hits) == 1, sid
        return hits[0]

    # CL-2 (was CL-1): same-as is timeless; remove the interval from sa-crate
    path, d = fixture("e2-f-workshop")
    i = step(d, "sa-crate")
    before = dict(d["steps"][i])
    d["steps"][i] = {k: v for k, v in before.items() if k not in ("start", "end", "until_superseded")}
    files[path] = dump_fixture(d)
    record("CL-2", "CL-1", path, f"step {i} (sa-crate)", before, d["steps"][i],
           "Identity (same-as) is timeless content (ontology v0.2 3.4, given in the author pack; ID-3), and the "
           "writer refuses an interval on same-as. The step's own content (the two names it identifies) is "
           "unchanged; only the invalid interval is removed.",
           ["all 20 scored F questions and 3 probes on e2-f-workshop become executable; F-002 and F-009 cite sa-crate"],
           "fixture")

    # CL-3 (was CL-2): declare the `measurement` category that `measure` requires
    cat = {"op": "entity", "kind": "category", "id": "measurement"}
    for name in ("e2-m-calib-1", "e2-m-length-1", "e2-m-mass-1", "e2-m-thermal-1", "e2-x-lab-1"):
        path, d = fixture(name)
        assert d["steps"][0]["op"] == "world" and not any(s.get("id") == "measurement" for s in d["steps"])
        d["steps"].insert(1, cat)
        files[path] = dump_fixture(d)
        record("CL-3", "CL-2", path, "new step 1 (after the world)", None, cat,
               "`measure` records the activity under the category `measurement`, which must be declared "
               "(qualities.py; the library's own lab example and the harness self-test fixtures declare it). The "
               "author pack's fixture format omits the precondition. A declaration only: no measurement, value, "
               "time, attester or acceptance changes, and every later step keeps its order.",
               [f"every question and probe on {name}"], "fixture")

    # CL-4 (was CL-3): declare the perspective fleet-desk, as the fixture's description states it
    path, d = fixture("e2-xi-chain-1")
    i = step(d, "s12")
    persp = {"op": "entity", "kind": "social-object", "id": "fleet-desk", "name": "fleet desk"}
    assert d["steps"][i - 1]["id"] == "auditor-r" and d["steps"][i - 1]["kind"] == "social-object"
    d["steps"].insert(i, persp)
    files[path] = dump_fixture(d)
    record("CL-4", "CL-3", path, f"new step {i} (after the other perspectives, before s12)", None, persp,
           "The description names fleet-desk as 'a second perspective' that accepts the system's links and the two "
           "membership assertions; its steps list it in accepted_by but none declares it. Declared like the "
           "scenario's other perspectives (harbour-office, auditor-r: social-object with a name). No acceptance "
           "changes.", ["X-101", "X-102", "X-103", "X-104", "X-113"], "fixture")

    # CL-1 (was CL-4, option a): e2-c-plant is unchanged. Recorded so the register is complete.
    record("CL-1", "CL-4", FIX + "e2-c-plant.json", "step cc-sleet (claim_cause with start T20, end T22)", None, None,
           "Retained as authored: the explicit end is the intended temporal semantics, and the writer's refusal is "
           "the implementation defect DI-37. No workaround; the fixture's questions stay implementation-blocked.",
           ["all 10 scored C questions and 1 probe on e2-c-plant (implementation-blocked)"], "no change")

    # ---- questions ------------------------------------------------------------------------------------------
    qfiles = {}

    def questions(fam):
        path = QS + fam + ".jsonl"
        if path not in qfiles:
            raw = load(path)
            rows = [json.loads(line) for line in raw.splitlines()]
            assert "".join(json.dumps(q) + "\n" for q in rows) == raw, f"{path}: not in the frozen JSONL form"
            qfiles[path] = rows
        return path, qfiles[path]

    def question(fam, qid):
        path, rows = questions(fam)
        hit = [q for q in rows if q["id"] == qid]
        assert len(hit) == 1, qid
        return path, hit[0]

    # CL-9: occurrence role paths by stored label; players by their names (form only, same players)
    writers = {}
    for name in ("e2-x-plant-1", "e2-x-proc-1"):
        _, d = fixture(name) if FIX + name + ".json" not in files else (None, json.loads(files[FIX + name + ".json"]))
        for s in d["steps"]:
            if s.get("occurrence"):
                writers.setdefault(s["occurrence"], set()).add(s["op"])
    for fam in ("X",):
        path, rows = questions(fam)
        for q in rows:
            for st in q["plan"]:
                if st["reader"] != "occurrence":
                    continue
                ops = writers.get(st["params"]["occurrence"], set())
                assert len(ops) == 1 and next(iter(ops)) in STORED_LABEL, (q["id"], ops)
                rel = STORED_LABEL[next(iter(ops))]
                exp = st["expected"]
                new = {}
                for k, v in exp.items():
                    if k.startswith("roles."):
                        role, rest = k[len("roles."):].split(".", 1)
                        nk = f"roles.{rel}:{role}.{rest}"
                        if rest == "resolved.players":
                            nk += "[*].names"
                            nv = [[p] for p in v]           # each expected player, as that player's names
                        else:
                            nv = v
                        record("CL-9", "CL-9", path, f"{q['id']} {st['step']} expected", {k: v}, {nk: nv},
                               "Occurrence answers key `roles` by stored role label (contracts occurrence section 5, "
                               f"ER-5; the `{next(iter(ops))}` writer stores `{rel}:<role>`), and each "
                               "`resolved.players` entry is an object with `names`, `accounts` and `status` "
                               "(docs/stage-e/e1-reconciliation-design.md R1). Path form only: the same role, the "
                               "same players and the same judgement are expected.", [q["id"]], "gold path")
                        new[nk] = nv
                    else:
                        new[k] = v
                st["expected"] = new
                assert not any(k.startswith("roles.") for k in (st.get("tolerance") or {}))

    # CL-10: targeting metadata. X-013 does not exercise DI-35 (acc-prime-2 has no accepted account, so explain
    # drops it by D-EX-3); it does exercise DI-29 (provenance of the initiating claim). P-024 is unchanged: its trap
    # needs a mirror case, which is a new question (not authorised; proposed for the supplemental evaluation).
    path, q = question("X", "X-013")
    before = list(q["targets"])
    q["targets"] = ["DI-29"]
    record("CL-10", "CL-10", path, "X-013 targets", before, q["targets"],
           "Targeting metadata only. The fixture cannot expose DI-35 here (reproduction "
           "x013_di35_unreviewed.py: DI-35 appears only when acc-prime-2 is the system's own account, which would "
           "change the scenario). The question's required evidence includes the initiating claim eff-flush, so it "
           "tests DI-29 (initiating-claim provenance). Question, plan, gold and evidence sets are unchanged.",
           ["X-013"], "targeting metadata")
    record("CL-10", "CL-10", QS + "P.jsonl", "P-024", None, None,
           "Not changed. P-024 passes its DI-36 trap only because the tie-break picks the clerk's account; the "
           "remedy (a mirror case) is a new question, which LABS-1.067 does not authorise. Its DI-36 result is "
           "reported as not reliably exercised.", ["P-024"], "no change")

    # CL-11: wording only
    path, q = question("X", "X-012")
    old = ("The initiating claim's attestation may be cited (B0 provenance), so eff-fit-1 is admissible, "
           "not required.")
    new = ("A conforming answer lists the accepted initiating claim's attestation (explain §2, §6: the B0 "
           "provenance requirement), and the claim judgement 'accepted' rests on it, so eff-fit-1 is required "
           "(verification resolution).")
    assert q["justification"].count(old) == 1
    before = q["justification"]
    q["justification"] = before.replace(old, new)
    record("CL-11", "CL-11", path, "X-012 justification", old, new,
           "The justification contradicted the question's own required_evidence, which the blind verification set "
           "(resolution X-012). Text only; no scored field changes.", ["X-012"], "wording")

    for p, rows in qfiles.items():
        files[p] = "".join(json.dumps(q) + "\n" for q in rows)
    for p, text in files.items():
        (root / p).write_text(text)
    out = root / "benchmark/e2/clarified/corpus-changes.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in changes))
    print(json.dumps({"changes": len(changes), "files": sorted(p for p in files if (root / p).read_bytes() is not None
                                                                and sha((root / p).read_bytes()) != frozen[p])},
                     indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
