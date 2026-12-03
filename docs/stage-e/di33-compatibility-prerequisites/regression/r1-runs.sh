#!/bin/zsh
# LABS-1.072: evaluator revision e2-r1 (commit e490835) against three production revisions, both corpora.
# Each run: a clean detached worktree at the production revision, Python 3.13, with the r1 files added from e490835
# (new paths only; no frozen file touched). Freezes verified before and after.
REPO=<repo>
EVAL=e490835
OUT=<scratch>/l1072/r1
mkdir -p $OUT; : > $OUT/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
verify() { for m in benchmark/e2/FREEZE-final.json benchmark/e2s/FREEZE.json; do python3 -I scripts/e2_freeze_verify.py . $m > /dev/null; log "$1 $m rc=$?"; done; python3 -I scripts/e2r1_freeze.py verify . > /dev/null; log "$1 FREEZE-r1 rc=$?"; }
for P in fcb83ad 831df8f a816f7d; do
  W=<worktree>/wm-r1-$P
  git -C $REPO worktree remove --force $W 2>/dev/null
  git -C $REPO worktree add --detach $W $P > /dev/null 2>&1
  cd $W
  git checkout $EVAL -- evaluation/e2r1 benchmark/e2/revisions benchmark/e2/FREEZE-r1.json scripts/e2r1_freeze.py
  log "$P head $(git rev-parse --short HEAD) src-diff-vs-$P: $(git diff --stat $P -- src schema ontology evaluation/e2 evaluation/loader.py | tail -1)"
  uv venv -q --python 3.13 > /dev/null 2>&1; log "$P python $(.venv/bin/python -V)"
  verify "$P before"
  log "$P e2 start"
  uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $OUT/$P/e2 --gold-commit f183dde > $OUT/$P-e2-stdout.txt 2>&1; log "$P e2 end rc=$? $(tail -1 $OUT/$P-e2-stdout.txt)"
  log "$P e2s start"
  uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $OUT/$P/e2s --gold-commit f9aee19 > $OUT/$P-e2s-stdout.txt 2>&1; log "$P e2s end rc=$? $(tail -1 $OUT/$P-e2s-stdout.txt)"
  verify "$P after"
done
log DONE
