#!/bin/zsh
# LABS-1.070 (DI-25): validation. NEW = worktree at the DI-25 commit; BASE = the DI-37 validation's snapshots, taken
# with the DI-37 code (db3b21f; src and probes identical to 4c1277b) on the same, unchanged kept databases.
NEW=<worktree>      # at the DI-25 commit
BASE=<DI-37 run dir>
OUT=<run dir>
mkdir -p $OUT; : > $OUT/status.txt; : > $OUT/suite-summary.txt
R="uv run --offline python -I"
log() { echo "$(date +%H:%M:%S) $*" >> $OUT/status.txt; }
log "start new=$(git -C $NEW rev-parse --short HEAD)"
cd $NEW
(
  for sel in 1 0; do for prof in 0 1; do
    WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider tests > $OUT/suite-sel$sel-prof$prof.log 2>&1
    echo "sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)" >> $OUT/suite-summary.txt
  done; done
  log "suite done"
) &
(
  for db in wm-probe-pre-e-mp-u wm-probe-stage-e; do
    ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-new-$db.json > $OUT/snap-new-$db.log 2>&1; log "snap new $db rc=$?"
    ${=R} probes/pre_e_b_diff.py $BASE/snap-new-$db.json $OUT/snap-new-$db.json --json $OUT/diff-$db.json > $OUT/diff-$db.out.txt 2>&1; log "diff $db rc=$?"
  done
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di25-new --build > $OUT/build-new.log 2>&1; log "build new rc=$?"
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di25-new --out $OUT/snap-fresh-new.json > $OUT/snap-fresh-new.log 2>&1; log "snap fresh new rc=$?"
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di25-new --drop; log "dropped wm-probe-di25-new rc=$?"
  log "snapshots done"
) &
(
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-pre-e-mp-u --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-up.out.txt 2>&1; log "views-up rc=$?"
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-stage-e --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-stage-e.out.txt 2>&1; log "views-stage-e rc=$?"
  uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$?"
  uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$?"
)
wait
log DONE
