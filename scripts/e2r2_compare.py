"""LABS-1.078 E (specification §4): each e2-r2 retrospective run beside the historical r1 run of the same revision.

    python3 -I scripts/e2r2_compare.py <repo> <revisions file> <runs directory> <out.json>

The revisions file has one line per revision: `<name> <commit> <historical r1 directory>`, where the directory holds
`e2/` and `e2s/` (a regression record) or is `benchmark/e2/results/r1-*` (its e2s twin under benchmark/e2s/results).
The runs directory holds `<name>-<commit>/{e2,e2s}/results.json` written by `python -m evaluation.e2r2.run`.

For each revision and corpus:
- **reproduction**: the r1 outcome of the r2 run's answers (`record["r1"]`) against the historical r1 result, question by
  question (verdict, failures, agreement, cited supporting and conflicting ids, conformance; the probe result for a
  probe). A difference here is not an r2 effect but a difference between two executions (for example a timeout), and
  is listed for explanation. A question on one side only is marked when a transition (a retired probe or a conformance
  check) explains it;
- **r1 -> r2**: the changed questions with their attribution, and the unattributed and concealed ones (both must be
  none);
- the r2 run's criteria and the historical r1 run's, side by side.
"""
import gzip
import json
import sys
from pathlib import Path


def load(d):
    for f in (d / "results.json", d / "results.json.gz"):
        if f.exists():
            return json.load(gzip.open(f) if f.suffix == ".gz" else f.open())
    return None


def historical(repo, h):
    d = repo / h
    if (d / "e2").exists():
        return {"e2": d / "e2", "e2s": d / "e2s"}
    return {"e2": d, "e2s": Path(str(d).replace("benchmark/e2/results", "benchmark/e2s/results"))}


def transition_ids(repo):
    ids = set()
    for o in ("r1", "r2"):
        t = json.loads((repo / "benchmark" / "e2" / "revisions" / o / "transitions.json").read_text())
        ids |= {x for r in t.get("retired", []) for x in (r["probe"], r["superseded_by"])}
    return ids


def view(r):
    """The comparable outcome of a historical r1 record."""
    if r["class"] == "G":
        return {"probe": r.get("probe")}
    ev = r.get("evidence") or {}
    return {"correct": r.get("correct"), "failures": r.get("failures"), "agreement": r.get("agreement"),
            "supporting": (ev.get("supporting") or {}).get("cited"),
            "conflicting": (ev.get("conflicting") or {}).get("cited"), "conformance": r.get("conformance")}


def view_r1(o):
    """The same view of the r1 outcome recorded in an r2 record."""
    if "probe" in o:
        return {"probe": o["probe"]}
    return {"correct": o["correct"], "failures": o["failures"], "agreement": o["agreement"],
            "supporting": o["supporting"]["cited"], "conflicting": o["conflicting"]["cited"],
            "conformance": o.get("conformance")}


def criteria(res):
    return {c["criterion"]: [c["value"], c["verdict"]] for c in res["summary"]["criteria"]}


def compare(new, old, transitions):
    s = new["summary"]
    out = {"rules_applied": new["meta"].get("rules_applied"), "refusals_available": new["meta"].get("refusals_available"),
           "transitions_applied": new["meta"].get("transitions_applied"), "scored": s["r2"]["scored"],
           "r1_same_answers_correct": s["r1_same_answers"]["correct"], "r2_correct": s["r2"]["correct"],
           "changes": s["changes"], "unattributed": s["unattributed"], "concealed": s.get("concealed", {}),
           "r2_criteria": criteria(new)}
    if old is None:
        return out
    nr, orr = {r["id"]: r for r in new["results"]}, {r["id"]: r for r in old["results"]}
    repro = []
    for qid in sorted(set(orr) | set(nr)):
        if qid not in nr or qid not in orr:
            repro.append({"id": qid, "only_in": "historical r1" if qid in orr else "r2 run",
                          "explained_by_transition": qid in transitions})
            continue
        a, b = view(orr[qid]), view_r1(nr[qid]["r1"])
        if a != b:
            repro.append({"id": qid, "historical_r1": a, "r1_on_these_answers": b})
    out.update(r1_historical_correct=sum(bool(r.get("correct")) for r in old["results"] if r["class"] in ("A", "H")),
               r1_historical_criteria=criteria(old), reproduction=repro)
    return out


def main(argv):
    repo, revs, runs, dest = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3])
    transitions = transition_ids(repo)
    report = {}
    for line in revs.read_text().splitlines():
        if not line.strip():
            continue
        name, rev, hist = line.split()
        run = runs / f"{name}-{rev}"
        hd = historical(repo, hist) if hist != "-" else {}
        entry = {"revision": rev}
        for corpus in ("e2", "e2s"):
            new = load(run / corpus)
            old = load(hd[corpus]) if corpus in hd else None
            entry[corpus] = {"missing": True} if new is None else compare(new, old, transitions)
        report[name] = entry
    dest.write_text(json.dumps(report, indent=1, default=str) + "\n")
    for name, e in report.items():
        parts = []
        for c in ("e2", "e2s"):
            x = e[c]
            if x.get("missing"):
                parts.append(f"{c}: missing")
                continue
            repro = [r for r in x.get("reproduction", []) if not r.get("explained_by_transition")]
            parts.append(f"{c}: r1hist {x.get('r1_historical_correct')} r1same {x['r1_same_answers_correct']} "
                         f"r2 {x['r2_correct']}/{x['scored']} changed {len(x['changes'])} "
                         f"unattributed {len(x['unattributed'])} concealed {len(x['concealed'])} repro-diff {len(repro)}")
        print(name, e["revision"], " | ".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
