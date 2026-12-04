#!/bin/zsh
# LABS-1.073 items 78-87, rerun at the fix-up revision: regression of DI-33 against the pre-DI-33 outputs of LABS-1.072 (a816f7d; 96e643a differs
# from it only in the compatibility gate and installation, no reader). Three groups, compared separately:
#   unmigrated retained databases (read only), a fresh build (dropped after), migrated disposable copies (wm-copy-*).
# Retained databases are never written: copies are made by export/import and only copies are migrated.
REV=$1
NEW=<worktree>
SCR=<scratch>
B=$SCR/l1072/regress
OUT=$SCR/l1073/regress2
mkdir -p $OUT; : > $OUT/status.txt
R="uv run --offline python -I"
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
cd $NEW
git checkout -q --detach $REV
log "start new=$(git rev-parse --short HEAD)"
echo '[]' > $OUT/no-instants.json

zsh <scratch>/e2-runs-di33.sh $REV; log "e2 runs done (see l1073/r1/status.txt)"
# 4. E1 and the E2 contract diagnostics
uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$?"
uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$?"
uv run --offline python -m probes.e2_contract_diagnostics --json $OUT/dx.json > $OUT/dx.log 2>&1; log "dx rc=$?"
# 3. a fresh build (the new writers), compared with the pre-DI-33 fresh build
F=wm-probe-di33-new
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop > /dev/null 2>&1
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --build > $OUT/build.log 2>&1; log "build fresh rc=$?"
${=R} probes/di33_instants.py $F --out $OUT/instants-fresh.json > /dev/null 2>&1; log "instants fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --out $OUT/snap-fresh.json > $OUT/snap-fresh.log 2>&1; log "snap fresh rc=$?"
${=R} probes/pre_e_d_impact.py $NEW --db $F --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-fresh.out.txt 2>&1; log "views fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop; log "dropped $F rc=$?"
${=R} probes/di33_attribute.py $B/snap-fresh.json $OUT/snap-fresh.json --fresh --instants $OUT/instants-fresh.json --json $OUT/attr-fresh.json > $OUT/attr-fresh.txt 2>&1; log "attr fresh rc=$?"

# full suite, four configurations, in its own detached worktree
G=<worktree>
git -C $G checkout -q --detach $REV
for sel in 1 0; do for prof in 0 1; do
  (cd $G && WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $OUT/suite-sel$sel-prof$prof.log 2>&1); log "suite sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)"
done; done
# 1. unmigrated retained databases (read only): expected 0 changes
for db in wm-probe-pre-e-mp-u wm-probe-stage-e; do
  ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-$db.json > $OUT/snap-$db.log 2>&1; log "snap $db rc=$?"
  ${=R} probes/di33_attribute.py $B/snap-$db.json $OUT/snap-$db.json --instants $OUT/no-instants.json --json $OUT/attr-snap-$db.json > $OUT/attr-snap-$db.txt 2>&1; log "attr snap $db rc=$?"
  ${=R} probes/pre_e_d_impact.py $NEW --db $db --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-$db.out.txt 2>&1; log "views $db rc=$?"
  ${=R} probes/di32_identity_sweep.py $NEW --db $db --out $OUT/ident-$db.json > $OUT/ident-$db.log 2>&1; log "identity sweep $db rc=$?"
  ${=R} probes/di33_attribute.py $B/ident-$db.json $OUT/ident-$db.json --instants $OUT/no-instants.json --json $OUT/attr-ident-$db.json > $OUT/attr-ident-$db.txt 2>&1; log "attr ident $db rc=$?"
  ${=R} probes/di25_spatial_sweep.py $NEW --db $db --out $OUT/sweep-$db.json > $OUT/sweep-$db.log 2>&1; log "sweep $db rc=$?"
  ${=R} probes/di33_attribute.py $B/sweep-$db.json $OUT/sweep-$db.json --instants $OUT/no-instants.json --json $OUT/attr-sweep-$db.json > $OUT/attr-sweep-$db.txt 2>&1; log "attr sweep $db rc=$?"
done

# 2. a migrated disposable copy of wm-probe-pre-e-mp-u (its 2 classified instants), compared with the unmigrated
#    baseline of the same database
C=wm-copy-pre-e-mp-u-migrated
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --drop > /dev/null 2>&1
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --json $OUT/copy-mp-u.json > $OUT/copy-mp-u.log 2>&1; log "copy+migrate mp-u rc=$?"
${=R} probes/di33_instants.py $C --out $OUT/instants-copy-mp-u.json > /dev/null 2>&1; log "instants copy rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $C --out $OUT/snap-copy-mp-u.json > $OUT/snap-copy-mp-u.log 2>&1; log "snap copy rc=$?"
${=R} probes/di33_attribute.py $B/snap-wm-probe-pre-e-mp-u.json $OUT/snap-copy-mp-u.json --instants $OUT/instants-copy-mp-u.json --json $OUT/attr-snap-copy-mp-u.json > $OUT/attr-snap-copy-mp-u.txt 2>&1; log "attr snap copy rc=$?"
${=R} probes/pre_e_d_impact.py $NEW --db $C --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-copy-mp-u.out.txt 2>&1; log "views copy rc=$?"
${=R} probes/di32_identity_sweep.py $NEW --db $C --out $OUT/ident-copy-mp-u.json > $OUT/ident-copy-mp-u.log 2>&1; log "identity sweep copy rc=$?"
${=R} probes/di33_attribute.py $B/ident-wm-probe-pre-e-mp-u.json $OUT/ident-copy-mp-u.json --instants $OUT/instants-copy-mp-u.json --json $OUT/attr-ident-copy-mp-u.json > $OUT/attr-ident-copy-mp-u.txt 2>&1; log "attr ident copy rc=$?"
${=R} probes/di25_spatial_sweep.py $NEW --db $C --out $OUT/sweep-copy-mp-u.json > $OUT/sweep-copy-mp-u.log 2>&1; log "sweep copy rc=$?"
${=R} probes/di33_attribute.py $B/sweep-wm-probe-pre-e-mp-u.json $OUT/sweep-copy-mp-u.json --instants $OUT/instants-copy-mp-u.json --json $OUT/attr-sweep-copy-mp-u.json > $OUT/attr-sweep-copy-mp-u.txt 2>&1; log "attr sweep copy rc=$?"
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --drop > /dev/null 2>&1; log "dropped $C rc=$?"

log DONE
