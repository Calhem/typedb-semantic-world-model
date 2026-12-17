"""What the differential comparisons consist of: by source, by world, by answer and by the rule the question exercises.

    python3 native/b1/harness/breakdown.py [results/differential-canonical.json]

Reads results/questions/ (written by the differential run) and the fixtures. Writes results/breakdown.json and prints
Markdown tables. The rules overlap: one question can exercise several."""
import collections
import json
import sys
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
ROOT = B1.parents[1]
SUITES = {"E1": "benchmark/e1/fixtures", "E2": "benchmark/e2/fixtures", "e2s": "benchmark/e2s/fixtures", "reference (nx)": "native/fixtures"}
RULES = {
    "asked in a branched world": lambda q, f: q["world"] in f["branched"],
    "knowledge time in the past": lambda q, f: q["as_of"] is not None,
    "a perspective other than the system": lambda q, f: q["perspective"] != "system",
    "timeless question": lambda q, f: q["timeless"],
    "identity link asked about": lambda q, f: q["type"] == "same-as",
    "world that holds identity links": lambda q, f: f["identity"],
    "cites a denial or an ended claim (answer: no)": lambda q, f: q["answer"]["holds"] is False,
    "conflicting evidence (disputed)": lambda q, f: q["answer"]["status"] == "DISPUTED",
    "conflict: one value per slot": lambda q, f: bool(q["answer"]["conflicts"]) and not q["answer"]["constraint_support"],
    "conflict: attested constraint": lambda q, f: bool(q["answer"]["constraint_support"]),
    "unreviewed alternatives listed": lambda q, f: bool(q["answer"]["alternatives"]),
    "cites a claim whose source replaced it": lambda q, f: any(e["superseded_by_source"] for e in q["answer"]["evidence"]),
    "cites an uncertain start or end": lambda q, f: any(w and w[0] != w[1] for e in q["answer"]["evidence"] for w in (e["start"], e["end"])),
    "cites evidence from a base world": lambda q, f: any(e["world"] != q["world"] for e in q["answer"]["evidence"]),
    "several attestations cited": lambda q, f: len(q["answer"]["evidence"]) > 1,
    "nothing recorded (empty result)": lambda q, f: q["answer"]["status"] == "NOT_YET_KNOWN",
    "recorded but undecided": lambda q, f: q["answer"]["status"] == "UNKNOWN",
}


def main():
    run = json.loads((B1 / (sys.argv[1] if len(sys.argv) > 1 else "results/differential-canonical.json")).read_text())
    table, rules, status, types, refused = collections.defaultdict(collections.Counter), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    worlds, empty = collections.Counter(), []
    for suite, d in SUITES.items():
        for p in sorted((ROOT / d).glob("*.json")):
            if p.stem not in run["fixtures"]:
                continue
            steps = json.loads(p.read_text())["steps"]
            f = {"branched": {s["id"] for s in steps if s["op"] == "world" and s.get("base")}, "identity": any(s.get("type") == "same-as" or s["op"] == "same" for s in steps)}
            qs = json.loads((B1 / f"results/questions/{p.stem}.json").read_text())
            worlds[suite] += 1
            if not any("answer" in q for q in qs):
                empty.append(p.stem)
            for q in qs:
                if "error" in q:
                    refused[q["error"].split(":")[0]] += 1
                    continue
                table[suite][q["source"]] += 1
                status[q["answer"]["status"]] += 1
                types[q["type"]] += 1
                for r, test in RULES.items():
                    rules[r] += bool(test(q, f))
    out = {"worlds": worlds, "worlds_without_questions": empty, "by_source": table, "by_answer": status, "by_type": types, "by_rule": rules, "refused_by_production": refused,
           "total": sum(status.values()), "run": run["summary"]}
    assert out["total"] == run["summary"]["questions"], (out["total"], run["summary"]["questions"])
    (B1 / "results/breakdown.json").write_text(json.dumps(out, indent=1) + "\n")
    src = ("asked", "judged", "generated")
    print("| Source of worlds | Worlds | Asked by the evaluation | Judged inside other readers | Generated | Total |\n|---|---|---|---|---|---|")
    for s in SUITES:
        print(f"| {s} | {worlds[s]} | " + " | ".join(str(table[s][k]) for k in src) + f" | {sum(table[s].values())} |")
    print("| **Total** |", sum(worlds.values()), "|", " | ".join(str(sum(t[k] for t in table.values())) for k in src), "|", out["total"], "|")
    for title, c in (("Rule exercised", rules), ("Answer", status), ("Type of statement", types), ("Refused by production", refused)):
        print(f"\n| {title} | Comparisons |\n|---|---|")
        for k, v in c.items() if title == "Rule exercised" else c.most_common():
            print(f"| {k} | {v:,} |")
    print("\nworlds without a question:", empty)


if __name__ == "__main__":
    main()
