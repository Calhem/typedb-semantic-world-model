"""LABS-1.067: audit the clarified E2 corpus against the original freeze (item 24 and item 42).

    python3 -I scripts/e2_clarify_audit.py <original checkout> <clarified checkout>

Proves that the clarified corpus differs from the original frozen corpus only by the changes recorded in
benchmark/e2/clarified/corpus-changes.jsonl:
- fixtures: every step identical except the recorded steps (removed interval keys, added declarations); no step
  reordered, no fixture added or removed; descriptions unchanged;
- questions: the same ids, in the same order, with the same class, family, scenario, case type, difficulty,
  adversarial flag, derivation, convention, required/admissible/forbidden evidence of both roles, admissible
  premises, tolerances and probe criteria; plans with the same steps, readers and parameters; expected values the
  same (for CL-9 paths, the same players, judgement and role); text and targets changed only where recorded.
Prints a JSON report; exits 1 on any unrecorded difference.
"""
import json
import sys
from pathlib import Path

PROTECTED = ("class", "family", "subset", "scenario", "gap", "case_type", "difficulty", "adversarial", "derivation",
             "convention", "required_evidence", "admissible_evidence", "required_conflict_evidence",
             "admissible_conflict_evidence", "forbidden_evidence", "admissible_premises", "probe", "question",
             "competency", "depends_on")


def main(orig, clar):
    orig, clar = Path(orig), Path(clar)
    changes = [json.loads(x) for x in (clar / "benchmark/e2/clarified/corpus-changes.jsonl").read_text().splitlines()]
    bad, seen = [], {"fixture": 0, "gold path": 0, "targeting metadata": 0, "wording": 0}
    # ---- fixtures
    of = {p.name for p in (orig / "benchmark/e2/fixtures").glob("*.json")}
    cf = {p.name for p in (clar / "benchmark/e2/fixtures").glob("*.json")}
    if of != cf:
        bad.append(f"fixture set differs: {sorted(of ^ cf)}")
    for name in sorted(of & cf):
        a = json.loads((orig / "benchmark/e2/fixtures" / name).read_text())
        b = json.loads((clar / "benchmark/e2/fixtures" / name).read_text())
        if {k: v for k, v in a.items() if k != "steps"} != {k: v for k, v in b.items() if k != "steps"}:
            bad.append(f"{name}: fixture header differs")
        mine = [c for c in changes if c["file"].endswith("/" + name) and c["kind"] == "fixture"]
        added = [c["revised"] for c in mine if c["original"] is None]
        edited = {c["original"]["id"]: c["revised"] for c in mine if c["original"] is not None}
        rest = [s for s in b["steps"] if s not in added]
        if len(rest) != len(a["steps"]) or len(b["steps"]) != len(a["steps"]) + len(added):
            bad.append(f"{name}: step count {len(a['steps'])} -> {len(b['steps'])} with {len(added)} recorded additions")
            continue
        for x, y in zip(a["steps"], rest):
            if x == y:
                continue
            if x.get("id") in edited and edited[x["id"]] == y and \
                    {k: v for k, v in x.items() if k not in ("start", "end", "until_superseded")} == y:
                seen["fixture"] += 1
                continue
            bad.append(f"{name}: step {x.get('id')} differs without a record")
        seen["fixture"] += len(added)
    # ---- questions
    for qf in sorted((orig / "benchmark/e2/questions").glob("*.jsonl")):
        A = [json.loads(x) for x in qf.read_text().splitlines()]
        B = [json.loads(x) for x in (clar / "benchmark/e2/questions" / qf.name).read_text().splitlines()]
        if [q["id"] for q in A] != [q["id"] for q in B]:
            bad.append(f"{qf.name}: question ids or order differ")
            continue
        for x, y in zip(A, B):
            rec = [c for c in changes if c["affected"] == [x["id"]] and c["kind"] != "fixture"]
            for k in PROTECTED:
                if x.get(k) != y.get(k):
                    bad.append(f"{x['id']}: {k} changed")
            if set(x) != set(y):
                bad.append(f"{x['id']}: fields added or removed {sorted(set(x) ^ set(y))}")
            for k in set(x) - set(PROTECTED) - {"plan", "targets", "justification"}:
                if x.get(k) != y.get(k):
                    bad.append(f"{x['id']}: {k} changed")
            if x.get("targets") != y.get("targets"):
                if any(c["kind"] == "targeting metadata" and c["revised"] == y["targets"] for c in rec):
                    seen["targeting metadata"] += 1
                else:
                    bad.append(f"{x['id']}: targets changed without a record")
            if x.get("justification") != y.get("justification"):
                if any(c["kind"] == "wording" and y["justification"] == x["justification"].replace(c["original"], c["revised"])
                       for c in rec):
                    seen["wording"] += 1
                else:
                    bad.append(f"{x['id']}: justification changed without a record")
            if len(x["plan"]) != len(y["plan"]):
                bad.append(f"{x['id']}: plan length changed")
                continue
            for s, t in zip(x["plan"], y["plan"]):
                if {k: v for k, v in s.items() if k != "expected"} != {k: v for k, v in t.items() if k != "expected"}:
                    bad.append(f"{x['id']} {s['step']}: step changed outside expected")
                e, f = s.get("expected") or {}, t.get("expected") or {}
                if e == f:
                    continue
                if len(e) != len(f):
                    bad.append(f"{x['id']} {s['step']}: expected field count changed")
                for (k1, v1), (k2, v2) in zip(e.items(), f.items()):
                    if (k1, v1) == (k2, v2):
                        continue
                    ok = any(c["kind"] == "gold path" and c["original"] == {k1: v1} and c["revised"] == {k2: v2}
                             for c in rec)
                    # the same role (core name), the same field, the same value or the same players
                    role1, rest1 = k1[len("roles."):].split(".", 1) if k1.startswith("roles.") else (None, None)
                    lab, _, rest2 = k2[len("roles."):].partition(".") if k2.startswith("roles.") else ("", "", "")
                    core = lab.split(":", 1)[-1]
                    same = role1 == core and (
                        (rest2 == rest1 and v2 == v1) or
                        (rest2 == rest1 + "[*].names" and v2 == [[p] for p in v1]))
                    if ok and same:
                        seen["gold path"] += 1
                    else:
                        bad.append(f"{x['id']} {s['step']}: expected {k1} changed ({'recorded' if ok else 'unrecorded'}, "
                                   f"{'same meaning' if same else 'meaning differs'})")
    expected = {k: sum(c["kind"] == k for c in changes) for k in seen}
    out = {"differences_accounted": seen, "recorded_changes": expected,
           "unrecorded_or_semantic_differences": bad, "ok": not bad and seen == expected}
    print(json.dumps(out, indent=1))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
