#!/bin/zsh
# LABS-1.073 items 88-98: the frozen evaluator e2-r1 (unchanged) on the DI-33 revision, both corpora (the runner answers each question on both query paths).
# A clean detached worktree at the revision, Python 3.13. The five freezes are verified before and after each run.
# Usage: e2-runs-di33.sh <revision>
REPO=<repo>
P=$1
SCR=<scratch>
OUT=$SCR/l1073/r1
mkdir -p $OUT; : > $OUT/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
verify() {
  for m in benchmark/e2/FREEZE-final.json benchmark/e2s/FREEZE.json; do python3 -I scripts/e2_freeze_verify.py . $m > /dev/null; log "$1 $m rc=$?"; done
  python3 -I scripts/e2r1_freeze.py verify . > /dev/null; log "$1 FREEZE-r1 rc=$?"
}
W=<worktree>-r1-$P
git -C $REPO worktree remove --force $W 2>/dev/null
git -C $REPO worktree add --detach $W $P > /dev/null 2>&1
cd $W
log "$P head $(git rev-parse --short HEAD) clean: $(git status --short | wc -l | tr -d ' ') changes"
uv venv -q --python 3.13 > /dev/null 2>&1; log "$P python $(.venv/bin/python -V)"
verify "$P before"
# the runner runs every question on both query paths (selective and full) itself
log "$P e2 start"
uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $OUT/$P/e2 --gold-commit f183dde > $OUT/$P-e2-stdout.txt 2>&1; log "$P e2 end rc=$? $(tail -1 $OUT/$P-e2-stdout.txt)"
log "$P e2s start"
uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $OUT/$P/e2s --gold-commit f9aee19 > $OUT/$P-e2s-stdout.txt 2>&1; log "$P e2s end rc=$? $(tail -1 $OUT/$P-e2s-stdout.txt)"
verify "$P after"
log DONE
