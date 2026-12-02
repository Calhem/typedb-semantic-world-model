#!/bin/zsh
# Repeat of the validation steps that overlapped the Mac's clamshell sleep (00:04:53-00:42:10 UTC, 2026-12-02).
NEW=<worktree at 831df8f>
DI25=<scratch>/di25
OUT=<scratch>/di32/validate-rerun
mkdir -p $OUT; : > $OUT/status.txt; : > $OUT/suite-summary.txt
R="uv run --offline python -I"
log() { echo "$(date -u +%H:%M:%S) $*" >> $OUT/status.txt; }
log "start rerun new=$(git -C $NEW rev-parse --short HEAD)"
cd $NEW
(
  for cfg in "1 1" "0 0" "0 1"; do sel=${cfg% *}; prof=${cfg#* }
    WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider tests > $OUT/suite-sel$sel-prof$prof.log 2>&1
    echo "sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)" >> $OUT/suite-summary.txt
  done
  log "suite done"
) &
(
  db=wm-probe-pre-e-mp-u
  ${=R} probes/di25_spatial_sweep.py $NEW --db $db --out $OUT/sweep-new-$db.json > $OUT/sweep-new-$db.log 2>&1; log "sweep new $db rc=$?"
  ${=R} probes/di32_attribute.py $DI25/sweep/new-$db.json $OUT/sweep-new-$db.json --json $OUT/attr-sweep-$db.json > /dev/null 2>&1; log "attr sweep $db rc=$?"
  ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-new-$db.json > $OUT/snap-new-$db.log 2>&1; log "snap new $db rc=$?"
  ${=R} probes/di32_attribute.py $DI25/validate/snap-new-$db.json $OUT/snap-new-$db.json --json $OUT/attr-snap-$db.json > /dev/null 2>&1; log "attr snap $db rc=$?"
)
wait
log DONE
