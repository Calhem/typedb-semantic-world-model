"""LABS-1.068: apply the supplemental adjudication decisions to benchmark/e2s/questions, recording each change.

    python3 -I scripts/e2s_apply_adjudication.py <adjudication.jsonl>

Each decision sets one disputed field (an evidence or premise set, or `probe.accept`) to the adjudicated value. The
original (author) and final values are written to benchmark/e2s/verification/adjudication-applied.jsonl. Expected
answer values are never touched here (author and verifier agreed on all of them).
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QD = REPO / "benchmark/e2s/questions"
ALLOWED = {"required_evidence", "admissible_evidence", "required_conflict_evidence", "admissible_conflict_evidence",
           "forbidden_evidence", "admissible_premises", "probe.accept"}


def main(adj):
    decisions = [json.loads(x) for x in Path(adj).read_text().splitlines() if x.strip()]
    files = {f: [json.loads(x) for x in f.read_text().splitlines()] for f in sorted(QD.glob("*.jsonl"))}
    by_id = {q["id"]: q for qs in files.values() for q in qs}
    log = []
    for d in decisions:
        assert d["field"] in ALLOWED, d
        q = by_id[d["id"]]
        if d["field"] == "probe.accept":
            before = q["probe"]["accept"]
            q["probe"]["accept"] = d["decision"]
        else:
            before = q.get(d["field"])
            q[d["field"]] = sorted(d["decision"])
        log.append({"id": d["id"], "field": d["field"], "author": before, "final": d["decision"],
                    "chosen": d.get("chosen"), "contract_open": d.get("contract_open"), "basis": d.get("basis")})
    for f, qs in files.items():
        f.write_text("".join(json.dumps(q) + "\n" for q in qs))
    out = REPO / "benchmark/e2s/verification/adjudication-applied.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(x) + "\n" for x in log))
    print(f"{len(log)} decisions applied")


if __name__ == "__main__":
    main(sys.argv[1])
