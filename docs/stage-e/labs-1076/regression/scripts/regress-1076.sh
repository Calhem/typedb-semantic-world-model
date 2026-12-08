#!/bin/zsh
# LABS-1.076 programme boundary: four-configuration suite; the two retained databases (read only), a fresh build and a
# migrated disposable copy, each snapshotted (106,752 answers) with the programme-start code (BASEREV, the INFRA-1
# merge, before DI-31) and the boundary code (REV), attributed by attr_1076.py; the 398 occurrence views on all four.
# Never run alongside another database-using run. Usage: regress-1076.sh <revision> <name> <baserev>
REV=$1; NAME=$2; BASEREV=$3
SCR=<scratch>
REPO=<path>
OUT=$SCR/$NAME; mkdir -p $OUT; : > $OUT/status.txt
BASE=<base-worktree>; NEW=<worktree>; G=<suite-worktree>
R="uv run --offline python -I"; A="python3 -I $SCR/attr_1076.py"; C="python3 -I $SCR/snap2sweep.py"
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
git -C $BASE checkout -q --detach $BASEREV; (cd $BASE && uv sync -q --offline > /dev/null 2>&1)
git -C $NEW checkout -q --detach $REV; (cd $NEW && uv sync -q --offline > /dev/null 2>&1)
git -C $G checkout -q --detach $REV; (cd $G && uv sync -q --offline > /dev/null 2>&1)
log "new=$(git -C $NEW rev-parse --short HEAD) suite=$(git -C $G rev-parse --short HEAD) base=$(git -C $BASE rev-parse --short HEAD) clean: $(git -C $NEW status --short | wc -l | tr -d ' ')/$(git -C $G status --short | wc -l | tr -d ' ')/$(git -C $BASE status --short | wc -l | tr -d ' ')"
for sel in 1 0; do for prof in 0 1; do
  (cd $G && WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $OUT/suite-sel$sel-prof$prof.log 2>&1); log "suite sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)"
done; done
both() {  # both <db> <label>: snapshot with both codes, attribute, views
  (cd $BASE && ${=R} probes/pre_e_b_snapshot.py $BASE --db $1 --out $OUT/snap-$2-base.json > $OUT/snap-$2-base.log 2>&1); log "snap $2 (base code) rc=$?"
  (cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db $1 --out $OUT/snap-$2.json > $OUT/snap-$2.log 2>&1); log "snap $2 (new code) rc=$?"
  ${=C} $OUT/snap-$2-base.json $1 $OUT/old-$2.json > /dev/null; ${=C} $OUT/snap-$2.json $1 $OUT/new-$2.json > /dev/null
  ${=A} $OUT/old-$2.json $OUT/new-$2.json $OUT/attr-$2.txt > /dev/null 2>&1; log "attr $2 rc=$? $(head -1 $OUT/attr-$2.txt | head -c 400) $(sed -n 2,12p $OUT/attr-$2.txt | tr '\n' ' ' | head -c 900)"
  (cd $NEW && ${=R} probes/pre_e_d_impact.py $NEW --db $1 --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-$2.out.txt 2>&1); log "views $2 rc=$? $(tail -2 $OUT/views-$2.out.txt | tr '\n' ' ')"
}
both wm-probe-stage-e stage-e
both wm-probe-pre-e-mp-u mp-u
F=wm-probe-l1076-fresh
(cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop > /dev/null 2>&1)
(cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db $F --build > $OUT/build.log 2>&1); log "build fresh rc=$?"
both $F fresh
(cd $NEW && ${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop); log "dropped $F rc=$?"
CP=wm-copy-pre-e-mp-u-migrated
(cd $NEW && ${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --drop > /dev/null 2>&1)
(cd $NEW && ${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --json $OUT/copy-mp-u.json > $OUT/copy-mp-u.log 2>&1); log "copy+migrate rc=$?"
both $CP copy
(cd $NEW && ${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --drop > /dev/null 2>&1); log "dropped $CP rc=$?"
log DONE
