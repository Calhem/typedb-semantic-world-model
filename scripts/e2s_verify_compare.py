"""LABS-1.068: compare the supplemental authors' gold with the blind verifiers' independent answers.

    python3 -I scripts/e2s_verify_compare.py <verifier answers.jsonl> [...] > verification.json

For every question in benchmark/e2s/questions: each expected path (numbers within the question's own tolerance for
that path, otherwise exact; lists as multisets, as the harness compares) and each evidence and premise set (as sets).
A field is `agree`, `disagree` or `verifier-ambiguous`. Nothing is changed; disagreements go to adjudication.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation.e2.values import matches  # noqa: E402

SETS = ("required_evidence", "admissible_evidence", "required_conflict_evidence", "admissible_conflict_evidence",
        "forbidden_evidence", "admissible_premises")


def main(files):
    V = {}
    for f in files:
        for line in Path(f).read_text().splitlines():
            if line.strip():
                a = json.loads(line)
                V[a["id"]] = a
    out, summary = [], {"questions": 0, "fields": 0, "agree": 0, "disagree": 0, "verifier-ambiguous": 0,
                        "not verified": []}
    for f in sorted((REPO / "benchmark/e2s/questions").glob("*.jsonl")):
        for line in f.read_text().splitlines():
            q = json.loads(line)
            if q["id"] not in V:
                summary["not verified"].append(q["id"])
                continue
            v = V[q["id"]]
            summary["questions"] += 1
            rows = []
            for st in q["plan"]:
                for path, exp in (st.get("expected") or {}).items():
                    got = (v.get("expected") or {}).get(st["step"], {}).get(path, "MISSING")
                    tol = (st.get("tolerance") or {}).get(path)
                    if got == "AMBIGUOUS" or (isinstance(got, str) and got.startswith("AMBIGUOUS")):
                        r = "verifier-ambiguous"
                    else:
                        r = "agree" if matches(exp, got, tol, path in set(st.get("ordered", []))) else "disagree"
                    rows.append({"field": f"{st['step']}:{path}", "author": exp, "verifier": got, "result": r})
            if q["class"] == "G":
                rows.append({"field": "probe.accept", "author": q.get("probe", {}).get("accept"),
                             "verifier": v.get("probe_accept"), "result": "agree" if not v.get("probe_accept") or
                             set(v["probe_accept"]) == set(q.get("probe", {}).get("accept") or []) else "disagree"})
            for k in SETS:
                if k in q or k in v:
                    a, b = set(q.get(k, [])), set(v.get(k, []))
                    if k.startswith("admissible_") and k != "admissible_premises":   # the harness adds the required set
                        req = k.replace("admissible_", "required_")
                        a, b = a | set(q.get(req, [])), b | set(v.get(req, []))
                    a, b = sorted(a), sorted(b)
                    rows.append({"field": k, "author": a, "verifier": b, "result": "agree" if a == b else "disagree"})
            for r in rows:
                summary["fields"] += 1
                summary[r["result"]] += 1
            out.append({"id": q["id"], "fields": rows,
                        "disagreements": [r for r in rows if r["result"] != "agree"],
                        "verifier_reasoning": v.get("reasoning"), "verifier_ambiguous": v.get("ambiguous")})
    print(json.dumps({"summary": summary, "questions": out}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
