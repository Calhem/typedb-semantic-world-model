#!/bin/zsh
# LABS-1.073: the final revision, full suite in four configurations, then the frozen E2-r1 runs (each step after the last).
REV=$1
SCR=<scratch>
OUT=$SCR/l1073/final
mkdir -p $OUT; : > $OUT/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
G=<worktree>
git -C $G checkout -q --detach $REV; log "suite worktree at $(git -C $G rev-parse --short HEAD), $(git -C $G status --short | wc -l | tr -d ' ') changes"
for sel in 1 0; do for prof in 0 1; do
  (cd $G && WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $OUT/suite-sel$sel-prof$prof.log 2>&1); log "suite sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)"
done; done
cp $SCR/l1073/r1/status.txt $SCR/l1073/r1/status-74e9483.txt
zsh $SCR/e2-runs-di33.sh $REV; log "e2 runs done: $(grep -h 'e2 end\|e2s end\|rc=1' $SCR/l1073/r1/status.txt | sed 's#/private[^ ]*##' | tr '\n' ' ')"
log DONE
