#!/bin/zsh
# LABS-1.075 items 98-115: boundary regression against a baseline: the stored snapshots in BASEDIR (retained databases
# and the migrated copy) and the code of BASEREV (the fresh build, in the base worktree).
# Never run alongside another database-using run. Usage: regress-boundary2.sh <revision> <name> <rule set> <basedir> <baserev>
REV=$1; NAME=$2; RULES=$3; BASEDIR=$4; BASEREV=$5
SCR=<scratch>
REPO=<repo>
B=$BASEDIR; OUT=$SCR/l1075/$NAME; mkdir -p $OUT; : > $OUT/status.txt
BASE=<worktree-base>; NEW=<worktree>; G=<worktree-suite>
R="uv run --offline python -I"; A="python3 -I $SCR/l1075/attr_part.py"; C="python3 -I $SCR/l1075/snap2sweep.py"
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
git -C $BASE checkout -q --detach $BASEREV; (cd $BASE && uv sync -q --offline > /dev/null 2>&1)
git -C $NEW checkout -q --detach $REV; (cd $NEW && uv sync -q --offline > /dev/null 2>&1)
git -C $REPO worktree add --detach $G $REV > /dev/null 2>&1 || git -C $G checkout -q --detach $REV
(cd $G && uv venv -q --python 3.13 > /dev/null 2>&1; uv sync -q --offline > /dev/null 2>&1)
log "new=$(git -C $NEW rev-parse --short HEAD) suite=$(git -C $G rev-parse --short HEAD) base=$(git -C $BASE rev-parse --short HEAD) clean: $(git -C $NEW status --short | wc -l | tr -d ' ')/$(git -C $G status --short | wc -l | tr -d ' ')/$(git -C $BASE status --short | wc -l | tr -d ' ')"
cd $NEW
# 1. the full suite, four configurations
for sel in 1 0; do for prof in 0 1; do
  (cd $G && WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $OUT/suite-sel$sel-prof$prof.log 2>&1); log "suite sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)"
done; done
# 2. retained databases, read only: 106,752 answers and 398 views each
for db in wm-probe-stage-e wm-probe-pre-e-mp-u; do
  ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-$db.json > $OUT/snap-$db.log 2>&1; log "snap $db rc=$?"
  ${=C} $B/snap-$db.json $db $OUT/old-$db.json > /dev/null; ${=C} $OUT/snap-$db.json $db $OUT/new-$db.json > /dev/null
  ${=A} $OUT/old-$db.json $OUT/new-$db.json $RULES $OUT/attr-$db.json > $OUT/attr-$db.txt 2>&1; log "attr $db rc=$? $(cat $OUT/attr-$db.txt | head -c 600)"
  ${=R} probes/pre_e_d_impact.py $NEW --db $db --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-$db.out.txt 2>&1; log "views $db rc=$? $(tail -2 $OUT/views-$db.out.txt | tr '\n' ' ')"
done
# 3. a fresh build, both code versions on the same database, then dropped
F=wm-probe-di36-fresh
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop > /dev/null 2>&1
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --build > $OUT/build.log 2>&1; log "build fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $BASE --db $F --out $OUT/snap-fresh-base.json > $OUT/snap-fresh-base.log 2>&1; log "snap fresh (base code) rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --out $OUT/snap-fresh.json > $OUT/snap-fresh.log 2>&1; log "snap fresh (new code) rc=$?"
${=C} $OUT/snap-fresh-base.json $F $OUT/old-fresh.json > /dev/null; ${=C} $OUT/snap-fresh.json $F $OUT/new-fresh.json > /dev/null
${=A} $OUT/old-fresh.json $OUT/new-fresh.json $RULES $OUT/attr-fresh.json > $OUT/attr-fresh.txt 2>&1; log "attr fresh rc=$? $(cat $OUT/attr-fresh.txt | head -c 600)"
${=R} probes/pre_e_d_impact.py $NEW --db $F --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-fresh.out.txt 2>&1; log "views fresh rc=$? $(tail -2 $OUT/views-fresh.out.txt | tr '\n' ' ')"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop; log "dropped $F rc=$?"
# 4. a migrated disposable copy, compared with DI-28's snapshot of the same copy, then dropped
CP=wm-copy-pre-e-mp-u-migrated
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --drop > /dev/null 2>&1
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --json $OUT/copy-mp-u.json > $OUT/copy-mp-u.log 2>&1; log "copy+migrate rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $CP --out $OUT/snap-copy-mp-u.json > $OUT/snap-copy-mp-u.log 2>&1; log "snap copy rc=$?"
${=C} $B/snap-copy-mp-u.json $CP $OUT/old-copy.json > /dev/null; ${=C} $OUT/snap-copy-mp-u.json $CP $OUT/new-copy.json > /dev/null
${=A} $OUT/old-copy.json $OUT/new-copy.json $RULES $OUT/attr-copy.json > $OUT/attr-copy.txt 2>&1; log "attr copy rc=$? $(cat $OUT/attr-copy.txt | head -c 600)"
${=R} probes/pre_e_d_impact.py $NEW --db $CP --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-copy.out.txt 2>&1; log "views copy rc=$? $(tail -2 $OUT/views-copy.out.txt | tr '\n' ' ')"
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $CP --drop > /dev/null 2>&1; log "dropped $CP rc=$?"
log DONE
