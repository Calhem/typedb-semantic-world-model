#!/bin/zsh
# LABS-1.075 per-part gate: focused tests (both paths), causal sweep, E1 (both), frozen E2-r1 (both corpora, freezes
# verified before and after). Usage: gate.sh <revision> <part>. Never run two of these at once.
REV=$1; PART=$2
SCR=<scratch>
OUT=$SCR/l1075/$PART; mkdir -p $OUT; : > $OUT/status.txt
REPO=<repo>
NEW=<worktree>
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
git -C $REPO worktree add --detach $NEW $REV > /dev/null 2>&1 || git -C $NEW checkout -q --detach $REV
cd $NEW; uv venv -q --python 3.13 > /dev/null 2>&1; uv sync -q --offline > /dev/null 2>&1
log "rev $(git rev-parse --short HEAD) clean: $(git status --short | wc -l | tr -d ' ')"
FOCUS=(${=FOCUS_TESTS:-tests/test_zz_di35a_claim_time.py})
for sel in 1 0; do
  WM_SELECTIVE=$sel uv run --offline python -m pytest -q -p no:cacheprovider $FOCUS tests/test_zz_di28_causal.py tests/test_h_b*.py tests/test_k_d1_mechanical.py tests/test_zz_e2_decisions.py tests/test_zz_e2_evidence_roles.py > $OUT/focus-sel$sel.log 2>&1; log "focus sel$sel rc=$? $(tail -1 $OUT/focus-sel$sel.log)"
done
uv run --offline python -I probes/di28_causal_sweep.py $NEW --out $OUT/sweep.json --paths selective,full > $OUT/sweep.log 2>&1; log "sweep rc=$? $(tail -1 $OUT/sweep.log | sed 's# -> .*##')"
uv run --offline python -I $REPO/probes/di35_temporal_sweep.py $NEW --out $OUT/tsweep.json --paths selective,full > $OUT/tsweep.log 2>&1; log "tsweep rc=$? $(tail -1 $OUT/tsweep.log | sed 's# -> .*##')"
uv run --offline python -m evaluation.run --out $OUT/e1-original > $OUT/e1-original.log 2>&1; log "e1 original rc=$? $(tail -1 $OUT/e1-original.log | sed 's# -> .*##')"
uv run --offline python -m evaluation.run --revised --out $OUT/e1-revised > $OUT/e1-revised.log 2>&1; log "e1 revised rc=$? $(tail -1 $OUT/e1-revised.log | sed 's# -> .*##')"
uv run --offline python -m probes.e2_contract_diagnostics --json $OUT/dx.json > $OUT/dx.log 2>&1; log "dx rc=$?"
verify() {
  for m in benchmark/e2/FREEZE-final.json benchmark/e2s/FREEZE.json; do python3 -I scripts/e2_freeze_verify.py . $m > /dev/null; log "$1 $m rc=$?"; done
  python3 -I scripts/e2r1_freeze.py verify . > /dev/null; log "$1 FREEZE-r1 rc=$?"
}
verify before
uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $OUT/e2 --gold-commit f183dde > $OUT/e2-stdout.txt 2>&1; log "e2 rc=$? $(tail -1 $OUT/e2-stdout.txt | sed 's# -> .*##')"
uv run --offline python -m evaluation.e2r1.run --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $OUT/e2s --gold-commit f9aee19 > $OUT/e2s-stdout.txt 2>&1; log "e2s rc=$? $(tail -1 $OUT/e2s-stdout.txt | sed 's# -> .*##')"
verify after
log DONE
