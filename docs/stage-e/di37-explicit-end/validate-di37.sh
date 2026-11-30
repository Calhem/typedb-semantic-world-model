#!/bin/zsh
# LABS-1.069 (DI-37): correctness validation. NEW = the DI-37 branch checkout, PRE = a391763 (pre-correction main).
NEW=<repo>          # the DI-37 branch checkout
PRE=<worktree>      # a worktree at a391763
OUT=<run dir>
mkdir -p $OUT; : > $OUT/status.txt
R="uv run --offline python -I"
log() { echo "$(date +%H:%M:%S) $*" >> $OUT/status.txt; }
log "start new=$(git -C $NEW rev-parse --short HEAD) pre=$(git -C $PRE rev-parse --short HEAD)"
(
  cd $NEW
  for sel in 1 0; do for prof in 0 1; do
    WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider tests > $OUT/suite-sel$sel-prof$prof.log 2>&1
    echo "sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)" >> $OUT/suite-summary.txt
  done; done
  log "suite done"
) &
(
  for db in wm-probe-pre-e-mp-u wm-probe-stage-e; do
    (cd $PRE && ${=R} probes/pre_e_b_snapshot.py $PRE --db $db --out $OUT/snap-pre-$db.json > $OUT/snap-pre-$db.log 2>&1); log "snap pre $db rc=$?"
    (cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-new-$db.json > $OUT/snap-new-$db.log 2>&1); log "snap new $db rc=$?"
    (cd $NEW && ${=R} probes/pre_e_b_diff.py $OUT/snap-pre-$db.json $OUT/snap-new-$db.json > $OUT/diff-$db.out.txt 2>&1); log "diff $db rc=$?"
  done
  # fresh builds (writers exercised): pre and new code each build the reference data into their own new database
  (cd $PRE && ${=R} probes/pre_e_b_snapshot.py $PRE --db wm-probe-di37-pre --build > $OUT/build-pre.log 2>&1); log "build pre rc=$?"
  (cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di37-new --build > $OUT/build-new.log 2>&1); log "build new rc=$?"
  (cd $PRE && ${=R} probes/pre_e_b_snapshot.py $PRE --db wm-probe-di37-pre --out $OUT/snap-fresh-pre.json > $OUT/snap-fresh-pre.log 2>&1); log "snap fresh pre rc=$?"
  (cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di37-new --out $OUT/snap-fresh-new.json > $OUT/snap-fresh-new.log 2>&1); log "snap fresh new rc=$?"
  (cd $NEW && ${=R} probes/pre_e_b_diff.py $OUT/snap-fresh-pre.json $OUT/snap-fresh-new.json > $OUT/diff-fresh.out.txt 2>&1); log "diff fresh rc=$?"
  (cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di37-pre --drop && ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di37-new --drop); log "dropped the two di37 build databases rc=$?"
  log "snapshots done"
) &
(
  cd $NEW
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-pre-e-mp-u --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-up.out.txt 2>&1; log "views-up rc=$?"
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-stage-e --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-fresh.out.txt 2>&1; log "views-fresh rc=$?"
  uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$?"
  uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$?"
)
wait
log DONE
