#!/bin/zsh
# temporal sweep baselines at the DI-28 merge and at each DI-35 part, then the 35-C part two gate
SCR=<scratch>
REPO=<repo>
OUT=$SCR/l1075/tsweeps; mkdir -p $OUT; : > $OUT/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
cd <worktree-base>; log "base $(git rev-parse --short HEAD)"
uv run --offline python -I $REPO/probes/di35_temporal_sweep.py <worktree-base> --out $OUT/tsweep-4c4143f.json > $OUT/4c4143f.log 2>&1; log "4c4143f rc=$? $(tail -1 $OUT/4c4143f.log | sed 's# -> .*##')"
cd <worktree>
for rev in e435d5b e44e06a 3aa75d5; do
  git checkout -q --detach $rev; uv sync -q --offline > /dev/null 2>&1
  uv run --offline python -I $REPO/probes/di35_temporal_sweep.py <worktree> --out $OUT/tsweep-$rev.json > $OUT/$rev.log 2>&1; log "$rev rc=$? $(tail -1 $OUT/$rev.log | sed 's# -> .*##')"
done
log "gate 35c2"
FOCUS_TESTS="tests/test_zz_di35a_claim_time.py tests/test_zz_di35b_change_semantics.py tests/test_zz_di35c_explain.py tests/test_zz_di35c_alternatives.py tests/test_dynamics_explicit_end.py tests/test_zz_di33_instant.py" zsh $SCR/l1075/gate.sh dae3228 35c2
log "DONE"
