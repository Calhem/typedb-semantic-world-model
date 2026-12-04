"""Run every replay of replay_plan.json (or the tags given) with replay_runner.py, each in its own worktree's venv.

    python3 -I replay_all.py <plan.json> <worktrees dir> <scratch dir> [tag ...]

<worktrees dir>/wm-replay-<commit> must be a detached worktree at <commit> with `.venv` (uv venv --python 3.13 &&
uv sync --offline). Writes <scratch>/log-<tag>.jsonl, out-<tag>.txt (the builder's stdout) and err-<tag>.txt.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
plan, trees, scratch = sys.argv[1], sys.argv[2], sys.argv[3]
only = set(sys.argv[4:])
for run in json.load(open(plan))["runs"]:
    if only and run["tag"] not in only:
        continue
    wt = os.path.join(trees, "wm-replay-" + run["commit"])
    argv = [a.replace("<worktree>", wt) for a in run["argv"]]
    cmd = [os.path.join(wt, ".venv", "bin", "python"), "-I", os.path.join(HERE, "replay_runner.py"), wt, run["tag"],
           os.path.join(scratch, f"log-{run['tag']}.jsonl")] + argv
    with open(os.path.join(scratch, f"out-{run['tag']}.txt"), "w") as out, \
            open(os.path.join(scratch, f"err-{run['tag']}.txt"), "w") as err:
        rc = subprocess.call(cmd, stdout=out, stderr=err, cwd=scratch)
    tail = open(os.path.join(scratch, f"err-{run['tag']}.txt")).read().strip().splitlines()[-1:]
    print(run["tag"], run["commit"], " ".join(run["argv"][1:2]), "rc", rc, tail, flush=True)
