#!/bin/zsh
# LABS-1.078 E: e2-r2 retrospective. Usage (under wm_exclusive and caffeinate): retro.sh <freeze commit> [<name> ...]
# For each revision in revisions.txt (or the names given): a clean detached worktree at the revision, only the r1/r2
# evaluator files added from the freeze commit (new paths; any change to an existing file aborts), freezes verified
# before and after, then E2 and e2s under e2-r2.
FREEZE=$1; shift
SCR=<scratch>
REPO=<repo>
WT=<worktree>
ADD=(evaluation/e2r1 evaluation/e2r2 benchmark/e2/revisions benchmark/e2/FREEZE-r1.json benchmark/e2/FREEZE-r2.json
     scripts/e2r1_freeze.py scripts/e2r2_freeze.py scripts/e2r2_null_equivalence.py scripts/e2r2_compare.py tests/test_zz_e2r2.py
     docs/stage-e/labs-1078/e2-r2)
STATUS=$SCR/retro-status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $STATUS; }
names=("$@")
while read -r name rev hist; do
  [[ ${#names} -gt 0 && ${names[(ie)$name]} -gt ${#names} ]] && continue
  OUT=$SCR/runs/$name-$rev; rm -rf $OUT; mkdir -p $OUT
  git -C $REPO worktree remove --force $WT > /dev/null 2>&1; rm -rf $WT
  git -C $REPO worktree add --detach $WT $rev > /dev/null 2>&1 || { log "$name worktree failed"; continue; }
  cd $WT
  before=$(git ls-files | wc -l | tr -d ' ')
  for p in $ADD; do git checkout -q $FREEZE -- $p 2>/dev/null; done
  changed=$(git diff --cached --name-only --diff-filter=MD HEAD | wc -l | tr -d ' ')
  added=$(git diff --cached --name-only --diff-filter=A HEAD | wc -l | tr -d ' ')
  if [[ $changed != 0 ]]; then log "$name $rev ABORT: $changed existing files would change"; git diff --cached --name-only --diff-filter=MD HEAD > $OUT/changed.txt; continue; fi
  uv venv -q --python 3.13 > /dev/null 2>&1; uv sync -q --offline > /dev/null 2>&1
  echo "$name $rev head=$(git rev-parse --short HEAD) added=$added changed=$changed" > $OUT/checkout.txt
  v() { for c in "python3 -I scripts/e2_freeze_verify.py . benchmark/e2/FREEZE-final.json" "python3 -I scripts/e2_freeze_verify.py . benchmark/e2s/FREEZE.json" "python3 -I scripts/e2r1_freeze.py verify ." "python3 -I scripts/e2r2_freeze.py verify ."; do eval $c > /dev/null 2>&1; echo -n "$? "; done; }
  fb=$(v)
  t0=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  uv run --offline python -W ignore -m evaluation.e2r2.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $OUT/e2 --gold-commit f183dde > $OUT/e2-stdout.txt 2>&1; r1=$?
  uv run --offline python -W ignore -m evaluation.e2r2.run --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $OUT/e2s --gold-commit f9aee19 > $OUT/e2s-stdout.txt 2>&1; r2=$?
  t1=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  fa=$(v)
  echo "$t0 $t1" > $OUT/window.txt
  log "$name $rev freezes-before[$fb] e2 rc=$r1 $(tail -1 $OUT/e2-stdout.txt | sed 's# -> .*##') | e2s rc=$r2 $(tail -1 $OUT/e2s-stdout.txt | sed 's# -> .*##') | freezes-after[$fa] window $t0..$t1"
  cd /
done < $SCR/revisions.txt
git -C $REPO worktree remove --force $WT > /dev/null 2>&1
log DONE
