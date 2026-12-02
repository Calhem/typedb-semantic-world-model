#!/bin/zsh
# LABS-1.071 (DI-32/DI-38): validation. NEW = worktree at the DI-32 commit; BASE = worktree at the DI-25 merge (354fade);
# DI25 = the DI-25 validation's run dir (snapshots, sweeps and E1 output taken with the DI-25 code on the same, unchanged
# kept databases; src identical to 354fade).
NEW=<worktree at 831df8f>
BASE=<worktree at 354fade>
DI25=<scratch>/di25
OUT=<scratch>/di32/validate
mkdir -p $OUT; : > $OUT/status.txt; : > $OUT/suite-summary.txt
R="uv run --offline python -I"
log() { echo "$(date +%H:%M:%S) $*" >> $OUT/status.txt; }
log "start new=$(git -C $NEW rev-parse --short HEAD) base=$(git -C $BASE rev-parse --short HEAD)"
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
    ${=R} probes/di32_attribute.py $DI25/validate/snap-new-$db.json $OUT/snap-new-$db.json --json $OUT/attr-snap-$db.json > /dev/null 2>&1; log "attr snap $db rc=$?"
  done
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di32-new --build > $OUT/build-new.log 2>&1; log "build new rc=$?"
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di32-new --out $OUT/snap-fresh-new.json > $OUT/snap-fresh-new.log 2>&1; log "snap fresh new rc=$?"
  ${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-di32-new --drop; log "dropped wm-probe-di32-new rc=$?"
  ${=R} probes/di32_attribute.py $DI25/validate/snap-fresh-new.json $OUT/snap-fresh-new.json --fresh --json $OUT/attr-fresh.json > /dev/null 2>&1; log "attr fresh rc=$?"
  log "snapshots done"
) &
(
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-pre-e-mp-u --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-up.out.txt 2>&1; log "views-up rc=$?"
  ${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-stage-e --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-stage-e.out.txt 2>&1; log "views-stage-e rc=$?"
  uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$?"
  uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$?"
  uv run --offline python -m probes.e2_contract_diagnostics --json $OUT/dx-new.json > $OUT/dx-new.log 2>&1; log "dx new rc=$?"
  for db in wm-probe-stage-e wm-probe-pre-e-mp-u; do
    for side in base new; do
      CO=$NEW; [[ $side == base ]] && CO=$BASE
      ${=R} probes/di32_identity_sweep.py $CO --db $db --out $OUT/ident-$side-$db.json > $OUT/ident-$side-$db.log 2>&1; log "identity sweep $side $db rc=$?"
    done
    ${=R} probes/di32_attribute.py $OUT/ident-base-$db.json $OUT/ident-new-$db.json --json $OUT/attr-ident-$db.json > /dev/null 2>&1; log "attr ident $db rc=$?"
  done
  for db in wm-probe-stage-e wm-probe-pre-e-mp-u; do
    ${=R} probes/di25_spatial_sweep.py $NEW --db $db --out $OUT/sweep-new-$db.json > $OUT/sweep-new-$db.log 2>&1; log "sweep new $db rc=$?"
    ${=R} probes/di32_attribute.py $DI25/sweep/new-$db.json $OUT/sweep-new-$db.json --json $OUT/attr-sweep-$db.json > /dev/null 2>&1; log "attr sweep $db rc=$?"
  done
)
wait
log DONE
