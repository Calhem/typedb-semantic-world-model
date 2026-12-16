"""TL-P-8 pipeline (crash server, under the timing lock via run_all.sh step `tlp8`):
1. extract.py: build the USWM identity fixtures (names 20 seeds 1-3, names 40 seed 1), record pass/fail of the
   original failing queries, and dump each link graph with its judgement flags;
2. make_data.py: write self-contained data-<n>-<seed>-<persp>.tql (no USWM code);
3. reduce.sh: run the minimal schema/query and the reduction variants with the handover's run_repro.py."""
import os, subprocess, sys, time
from pathlib import Path
D = Path(__file__).resolve().parent
T = os.environ.get("HANDOVER_TOOLS", str(D.parents[2] / "docs/typedb-engineering/handover/tools"))
py = sys.executable
subprocess.run([py, "-I", str(D / "extract.py"), "--names", "20", "--seeds", "1", "2", "3"], check=True)
subprocess.run([py, "-I", str(D / "extract.py"), "--names", "40", "--seeds", "1"], check=True)
for g in sorted(D.glob("graph-*.json")):
    for p in ("system", "bob"):
        out = D / f"data-{g.stem[6:]}-{p}.tql"
        out.write_text(subprocess.run([py, "-I", str(D / "make_data.py"), "--graph", str(g), "--persp", p],
                                      capture_output=True, text=True, check=True).stdout)
for seed in (1, 2, 3):
    (D / f"data-syn-20-{seed}.tql").write_text(subprocess.run(
        [py, "-I", str(D / "make_data.py"), "--synthetic", "--names", "20", "--seed", str(seed)],
        capture_output=True, text=True, check=True).stdout)
subprocess.run(["zsh", str(D / "reduce.sh"), T], check=True)
time.sleep(60)   # settle after any restart before the next timed step
