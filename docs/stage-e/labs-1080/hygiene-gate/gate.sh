#!/bin/zsh
# LABS-1.080 F gate: hygiene branch vs unchanged main (9b77344). Run under wm_exclusive and caffeinate.
L=${0:A:h:h}; H=$L/hygiene; B=$L/base; O=$L/gate; ST=$O/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $ST; }
for w in $B $H; do (cd $w && uv sync -q --offline >/dev/null 2>&1); done
log "hygiene $(git -C $H rev-parse --short HEAD) dirty=$(git -C $H status --porcelain | wc -l | tr -d ' ') base $(git -C $B rev-parse --short HEAD)"
(cd $H && sh scripts/e2_freeze_verify_all.sh > $O/freezes-before.txt 2>&1); log "freezes before rc=$? ok=$(grep -c '^ok' $O/freezes-before.txt)"
for w in base hygiene; do
  cd $L/$w
  uv run --offline python -W ignore -m evaluation.run --out $O/$w/e1-original > $O/$w-e1o.log 2>&1; log "$w e1 original rc=$? $(tail -1 $O/$w-e1o.log | sed 's# -> .*##')"
  uv run --offline python -W ignore -m evaluation.run --revised --out $O/$w/e1-revised > $O/$w-e1r.log 2>&1; log "$w e1 revised rc=$? $(tail -1 $O/$w-e1r.log | sed 's# -> .*##')"
  uv run --offline python -W ignore -m evaluation.e2r2.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $O/$w/e2 --gold-commit f183dde > $O/$w-e2.log 2>&1; log "$w e2 rc=$? $(tail -1 $O/$w-e2.log | sed 's# -> .*##')"
  uv run --offline python -W ignore -m evaluation.e2r2.run --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $O/$w/e2s --gold-commit f9aee19 > $O/$w-e2s.log 2>&1; log "$w e2s rc=$? $(tail -1 $O/$w-e2s.log | sed 's# -> .*##')"
done
cd $H
for sel in 1 0; do for prof in 0 1; do
  WM_SELECTIVE=$sel WM_PROFILES=$prof uv run --offline python -m pytest -q -p no:cacheprovider > $O/suite-sel$sel-prof$prof.log 2>&1; log "suite sel$sel-prof$prof rc=$? $(tail -1 $O/suite-sel$sel-prof$prof.log)"
done; done
(cd $H && sh scripts/e2_freeze_verify_all.sh > $O/freezes-after.txt 2>&1); log "freezes after rc=$? ok=$(grep -c '^ok' $O/freezes-after.txt)"
log DONE
