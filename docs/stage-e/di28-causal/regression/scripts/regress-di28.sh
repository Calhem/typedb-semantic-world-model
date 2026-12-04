#!/bin/zsh
# LABS-1.074 items 52-60: regression of DI-28 against the DI-33 baseline (a74f71f; its readers equal 74e9483's, whose
# outputs are in l1073/regress2). Every step runs after the last (never two database-using runs at once).
#   1. the full suite, four configurations (its own detached worktree)
#   2. retained databases, read only: the 106,752 answers (attributed, link states read from the database) and the 398 views
#   3. a fresh build, snapshotted by the baseline and the DI-28 code on the same database (no id noise), then dropped
#   4. a migrated disposable copy of wm-probe-pre-e-mp-u, compared with DI-33's snapshot of the same copy, then dropped
#   5. the focused causal sweep (baseline and DI-28 code), attributed
#   6. E1 (original, revised) and the E2 contract diagnostics
#   7. the frozen E2-r1 runs (both corpora), freezes verified before and after
# Spatial and identity sweeps are not rerun: DI-28 changes only dynamics.py's causal readers, which no spatial or
# identity reader calls (inventory, review section 5).
REV=$1
SCR=<scratch>
B=$SCR/l1073/regress2
OUT=$SCR/l1074/regress
BASE=<worktree-base>
NEW=<worktree-new>
G=<worktree-suite>
mkdir -p $OUT; : > $OUT/status.txt
R="uv run --offline python -I"
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
REPO=<repo>
git -C $REPO worktree add --detach $NEW $REV > /dev/null 2>&1 || git -C $NEW checkout -q --detach $REV
(cd $NEW && uv venv -q --python 3.13 > /dev/null 2>&1; uv sync -q --offline > /dev/null 2>&1)
log "new=$(git -C $NEW rev-parse --short HEAD) base=$(git -C $BASE rev-parse --short HEAD) clean: $(git -C $NEW status --short | wc -l | tr -d ' ') / $(git -C $BASE status --short | wc -l | tr -d ' ')"
cd $NEW

# 1. full suite
git -C $G checkout -q --detach $REV; log "suite worktree at $(git -C $G rev-parse --short HEAD), $(git -C $G status --short | wc -l | tr -d ' ') changes"
for sel in 1 0; do for prof in 0 1; do
  (cd $G && WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $OUT/suite-sel$sel-prof$prof.log 2>&1); log "suite sel$sel-prof$prof rc=$? $(tail -1 $OUT/suite-sel$sel-prof$prof.log)"
done; done

# 2. retained databases, read only
for db in wm-probe-stage-e wm-probe-pre-e-mp-u; do
  ${=R} probes/pre_e_b_snapshot.py $NEW --db $db --out $OUT/snap-$db.json > $OUT/snap-$db.log 2>&1; log "snap $db rc=$?"
  ${=R} probes/di28_attribute.py $B/snap-$db.json $OUT/snap-$db.json --db $db --checkout $NEW --json $OUT/attr-snap-$db.json > $OUT/attr-snap-$db.txt 2>&1; log "attr snap $db rc=$? $(grep -h unexpected_total $OUT/attr-snap-$db.txt)"
  ${=R} probes/pre_e_d_impact.py $NEW --db $db --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-$db.out.txt 2>&1; log "views $db rc=$?"
done

# 3. a fresh build, both code versions on the same database
F=wm-probe-di28-fresh
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop > /dev/null 2>&1
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --build > $OUT/build.log 2>&1; log "build fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $BASE --db $F --out $OUT/snap-fresh-base.json > $OUT/snap-fresh-base.log 2>&1; log "snap fresh (baseline code) rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --out $OUT/snap-fresh.json > $OUT/snap-fresh.log 2>&1; log "snap fresh (DI-28 code) rc=$?"
${=R} probes/di28_attribute.py $OUT/snap-fresh-base.json $OUT/snap-fresh.json --db $F --checkout $NEW --json $OUT/attr-snap-fresh.json > $OUT/attr-snap-fresh.txt 2>&1; log "attr snap fresh rc=$? $(grep -h unexpected_total $OUT/attr-snap-fresh.txt)"
${=R} probes/pre_e_d_impact.py $NEW --db $F --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-fresh.out.txt 2>&1; log "views fresh rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $F --drop; log "dropped $F rc=$?"

# 4. a migrated disposable copy (attestation ids kept by export/import), compared with DI-33's snapshot of the same copy
C=wm-copy-pre-e-mp-u-migrated
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --drop > /dev/null 2>&1
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --json $OUT/copy-mp-u.json > $OUT/copy-mp-u.log 2>&1; log "copy+migrate mp-u rc=$?"
${=R} probes/pre_e_b_snapshot.py $NEW --db $C --out $OUT/snap-copy-mp-u.json > $OUT/snap-copy-mp-u.log 2>&1; log "snap copy rc=$?"
${=R} probes/di28_attribute.py $B/snap-copy-mp-u.json $OUT/snap-copy-mp-u.json --db $C --checkout $NEW --json $OUT/attr-snap-copy-mp-u.json > $OUT/attr-snap-copy-mp-u.txt 2>&1; log "attr snap copy rc=$? $(grep -h unexpected_total $OUT/attr-snap-copy-mp-u.txt)"
${=R} probes/pre_e_d_impact.py $NEW --db $C --compare probes/pre_e_d_occurrence_baseline.json.gz > $OUT/views-copy-mp-u.out.txt 2>&1; log "views copy rc=$?"
${=R} probes/di33_copy_migrate.py wm-probe-pre-e-mp-u $C --drop > /dev/null 2>&1; log "dropped $C rc=$?"

# 5. focused causal sweep
${=R} probes/di28_causal_sweep.py $BASE --out $OUT/sweep-causal-base.json --paths selective,full > $OUT/sweep-causal-base.log 2>&1; log "causal sweep baseline rc=$? $(tail -1 $OUT/sweep-causal-base.log | sed 's# -> .*##')"
${=R} probes/di28_causal_sweep.py $NEW --out $OUT/sweep-causal.json --paths selective,full > $OUT/sweep-causal.log 2>&1; log "causal sweep DI-28 rc=$? $(tail -1 $OUT/sweep-causal.log | sed 's# -> .*##')"
${=R} probes/di28_attribute.py $OUT/sweep-causal-base.json $OUT/sweep-causal.json --sweep --json $OUT/attr-sweep-causal.json > $OUT/attr-sweep-causal.txt 2>&1; log "attr causal sweep rc=$? $(grep -h unexpected_total $OUT/attr-sweep-causal.txt)"

# 6. E1 and the diagnostics
uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$? $(tail -1 $OUT/e1-original.log)"
uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$? $(tail -1 $OUT/e1-revised.log)"
uv run --offline python -m probes.e2_contract_diagnostics --json $OUT/dx.json > $OUT/dx.log 2>&1; log "dx rc=$?"

# 7. frozen E2-r1
zsh $SCR/l1074/e2-runs-di28.sh $REV; log "e2 runs done: $(grep -h 'e2 end\|e2s end\|rc=1' $SCR/l1074/r1/status.txt | sed 's#/private[^ ]*##' | tr '\n' ' ')"
log DONE
