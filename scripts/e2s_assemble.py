"""LABS-1.068: assemble the supplemental E2 corpus (benchmark/e2s/) from the isolated authors' output, and build the
blinded verification packets.

    python3 -I scripts/e2s_assemble.py assemble <author out dir> [<author out dir> ...]
    python3 -I scripts/e2s_assemble.py blind <question ids file or 'all'> <verifier workdir>

assemble (mechanical, recorded in benchmark/e2s/assembly-log.json):
- fixture ids `e2s-…` are renamed `e2-sup-…` (the corpus lint requires the `e2-` prefix); every `scenario` follows;
- authoring target labels map to DI ids: `B-DI-nn` -> `DI-nn`, `B-DI-30a`/`B-DI-30b` -> `DI-30` (the part is kept in
  `notes`), `B-ID5-desirability` -> no DI target (recorded as `subset: "identity"` probes in family X);
- questions go to benchmark/e2s/questions/<family>.jsonl, fixtures to benchmark/e2s/fixtures/, calculation sheets to
  benchmark/e2s/calc/, and each author's allocation and ambiguity records to benchmark/e2s/authoring/<author>/.
No expected value, evidence set or fixture fact is changed.

blind: writes, for a verifier, the pack, the fixtures and the questions with every expected value replaced by null,
every evidence and premise set emptied, and `justification`, `uncertainty`, `notes`, `targets`, `case_type` and
`calc` removed. The verifier fills in the values independently.
"""
import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E2S = REPO / "benchmark" / "e2s"
SETS = ("required_evidence", "admissible_evidence", "required_conflict_evidence", "admissible_conflict_evidence",
        "forbidden_evidence", "admissible_premises")


def rename(fid):
    return "e2-sup-" + fid[len("e2s-"):] if fid.startswith("e2s-") else fid


def map_targets(q):
    out, notes = [], []
    for t in q.get("targets") or []:
        m = re.fullmatch(r"B-DI-(\d+)([ab]?)", t)
        if m:
            out.append(f"DI-{m.group(1)}")
            if m.group(2):
                notes.append(f"targets DI-{m.group(1)}{m.group(2)} (the part of DI-{m.group(1)} it covers)")
        elif t == "B-ID5-desirability":
            notes.append("ID-5 desirability probe (no DI target)")
        else:
            raise SystemExit(f"{q['id']}: unknown target label {t!r}")
    return sorted(set(out)), notes


def assemble(dirs):
    log = []
    for d in map(Path, dirs):
        author = d.parent.name
        for f in sorted((d / "fixtures").glob("*.json")):
            fx = json.loads(f.read_text())
            new = rename(fx["id"])
            log.append({"author": author, "fixture": fx["id"], "renamed": new})
            fx["id"] = new
            (E2S / "fixtures").mkdir(parents=True, exist_ok=True)
            (E2S / "fixtures" / f"{new}.json").write_text(json.dumps(fx, indent=1) + "\n")
        for line in (d / "questions.jsonl").read_text().splitlines():
            q = json.loads(line)
            q["scenario"] = rename(q["scenario"])
            if "targets" in q:
                t, notes = map_targets(q)
                log.append({"author": author, "question": q["id"], "targets": q["targets"], "mapped": t})
                if t:
                    q["targets"] = t
                else:
                    del q["targets"]
                if notes:
                    q["notes"] = "; ".join(filter(None, [q.get("notes"), *notes]))
            p = E2S / "questions" / f"{q['family']}.jsonl"
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a") as fh:
                fh.write(json.dumps(q) + "\n")
        for c in sorted((d / "calc").glob("*.md")) if (d / "calc").exists() else []:
            (E2S / "calc").mkdir(parents=True, exist_ok=True)
            shutil.copy(c, E2S / "calc" / c.name)
        rec = E2S / "authoring" / author
        rec.mkdir(parents=True, exist_ok=True)
        for name in ("allocation.md", "ambiguities.md"):
            if (d / name).exists():
                shutil.copy(d / name, rec / name)
    lp = E2S / "assembly-log.json"
    old = json.loads(lp.read_text()) if lp.exists() else []
    lp.write_text(json.dumps(old + log, indent=1) + "\n")
    print(f"{len(log)} assembly records")


def blind(ids, workdir):
    w = Path(workdir)
    (w / "fixtures").mkdir(parents=True, exist_ok=True)
    shutil.copytree(E2S / "author-pack", w / "pack", dirs_exist_ok=True)
    wanted = None if ids == "all" else set(Path(ids).read_text().split())
    qs, scen = [], set()
    for f in sorted((E2S / "questions").glob("*.jsonl")):
        for line in f.read_text().splitlines():
            q = json.loads(line)
            if wanted is not None and q["id"] not in wanted:
                continue
            for k in ("justification", "uncertainty", "notes", "targets", "case_type", "calc"):
                q.pop(k, None)
            for k in SETS:
                if k in q:
                    q[k] = []
            for st in q.get("plan", []):
                if "expected" in st:
                    st["expected"] = {k: None for k in st["expected"]}
            if "probe" in q:
                q["probe"] = {"path": q["probe"].get("path"), "accept": None}
            qs.append(q)
            scen.add(q["scenario"])
    (w / "questions-blind.jsonl").write_text("".join(json.dumps(q) + "\n" for q in qs))
    for s in scen:
        shutil.copy(E2S / "fixtures" / f"{s}.json", w / "fixtures" / f"{s}.json")
    print(f"{len(qs)} blinded questions, {len(scen)} fixtures -> {w}")


if __name__ == "__main__":
    if sys.argv[1] == "assemble":
        assemble(sys.argv[2:])
    else:
        blind(sys.argv[2], sys.argv[3])
