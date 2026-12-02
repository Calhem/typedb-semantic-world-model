#!/bin/zsh
# LABS-1.072: regression of the compatibility gate (a816f7d) against the DI-32/DI-38 validation outputs (831df8f,
# LABS-1.071; valid files: the repeat where a step was repeated). Expected: every answer identical (0 changes).
NEW=<worktree>/wm-gate
B=<scratch>/di32
OUT=<scratch>/l1072/regress
mkdir -p $OUT; : > $OUT/status.txt
R="uv run --offline python -I"
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
cd $NEW
log "start new=$(git rev-parse --short HEAD)"
base() { [[ -f $B/validate-rerun/$1 ]] && echo $B/validate-rerun/$1 || echo $B/validate/$1; }
for db in wm-probe-pre-e-mp-u wm-probe-stage-e; do
  ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-$db.json > $OUT/snap-$db.log 2>&1; log "snap $db rc=$?"
  ${=R} probes/di32_attribute.py $(base snap-new-$db.json) $OUT/snap-$db.json --json $OUT/attr-snap-$db.json > $OUT/attr-snap-$db.txt 2>&1; log "attr snap $db rc=$?"
done
${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-gate-new --build > $OUT/build.log 2>&1; log "build fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-gate-new --out $OUT/snap-fresh.json > $OUT/snap-fresh.log 2>&1; log "snap fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db wm-probe-gate-new --drop; log "dropped wm-probe-gate-new rc=$?"
${=R} probes/di32_attribute.py $B/validate/snap-fresh-new.json $OUT/snap-fresh.json --fresh --json $OUT/attr-fresh.json > $OUT/attr-fresh.txt 2>&1; log "attr fresh rc=$?"
${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-pre-e-mp-u --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-up.out.txt 2>&1; log "views-up rc=$?"
${=R} probes/pre_e_d_impact.py $NEW --db wm-probe-stage-e --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-stage-e.out.txt 2>&1; log "views-stage-e rc=$?"
uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$?"
uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$?"
uv run --offline python -m probes.e2_contract_diagnostics --json $OUT/dx.json > $OUT/dx.log 2>&1; log "dx rc=$?"
for db in wm-probe-stage-e wm-probe-pre-e-mp-u; do
  ${=R} probes/di32_identity_sweep.py $NEW --db $db --out $OUT/ident-$db.json > $OUT/ident-$db.log 2>&1; log "identity sweep $db rc=$?"
  ${=R} probes/di32_attribute.py $B/validate/ident-new-$db.json $OUT/ident-$db.json --json $OUT/attr-ident-$db.json > $OUT/attr-ident-$db.txt 2>&1; log "attr ident $db rc=$?"
  ${=R} probes/di25_spatial_sweep.py $NEW --db $db --out $OUT/sweep-$db.json > $OUT/sweep-$db.log 2>&1; log "sweep $db rc=$?"
  ${=R} probes/di32_attribute.py $(base sweep-new-$db.json) $OUT/sweep-$db.json --json $OUT/attr-sweep-$db.json > $OUT/attr-sweep-$db.txt 2>&1; log "attr sweep $db rc=$?"
done
log DONE
