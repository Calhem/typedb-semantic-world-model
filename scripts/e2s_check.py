"""LABS-1.068: static and writer-only validation of supplemental E2 material (no evaluation reader is called).

    uv run --offline python -I scripts/e2s_check.py <dir with questions*.jsonl and fixtures/> [--load]

Static: the question checker (evaluation/e2/check.py) and the fixture lint of scripts/e2_corpus_check.py. With --load:
every fixture is loaded with the harness loader into a throwaway database and dropped (writers only).
Targets written as authoring labels (`B-DI-nn`, `B-DI-30a`, `B-ID5-desirability`) are accepted here; they are mapped to
DI ids when the corpus is assembled.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "src"), str(REPO / "scripts")]
from evaluation.e2 import check as C  # noqa: E402
import e2_corpus_check as CC  # noqa: E402


def main(d, load=False):
    d = Path(d)
    fixtures = {json.loads(f.read_text())["id"]: json.loads(f.read_text()) for f in sorted((d / "fixtures").glob("*.json"))}
    problems = []
    for fid, fx in fixtures.items():
        problems += [f"fixture {fid}: {p}" for p in CC.lint_fixture(fx)]
    qfiles = sorted(d.glob("questions*.jsonl")) + sorted(d.glob("questions/*.jsonl"))
    problems += [f"{Path(f).name}:{n} {qid}: {p}" for f, n, qid, p in C.check(qfiles, fixtures)]
    out = {"fixtures": len(fixtures), "questions": sum(1 for f in qfiles for _ in f.read_text().splitlines()),
           "static_problems": problems}
    if load:
        import evaluation.loader as ld
        res = {}
        for fid, fx in fixtures.items():
            try:
                L = ld.load(fx)
                res[fid] = {"loaded": True, "attestations_written": sum(len(v) for v in L.written.values())}
                ld.drop(L)
            except Exception as e:
                res[fid] = {"loaded": False, "error": f"{type(e).__name__}: {' '.join(str(e).split())[:400]}"}
        out["load"] = res
    print(json.dumps(out, indent=1))
    return 0 if not problems and all(r["loaded"] for r in out.get("load", {}).values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], "--load" in sys.argv))
