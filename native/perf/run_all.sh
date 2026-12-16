#!/bin/zsh
# LABS-1.080 D: reproduce every measurement of native/perf (one command).
#   WM_MAIN=<main typedb-semantic-world-model checkout> zsh native/perf/run_all.sh [step ...]
# Steps (default all): overhead anchor compare recursion identity context measure negation
# Each step runs under the machine-wide timing lock (scripts/wm_exclusive.py in WM_MAIN; exit 3 = held: retry every
# 60 s) and caffeinate; `uptime` is logged before and after and the sleep log is checked afterwards.
# Lab server (127.0.0.1:1736): overhead, compare. Crash server (127.0.0.1:1737): identity, context, measure,
# negation (forms that may panic (TL-P-1) or exhaust the lab server's memory cap).
# Databases: b0-perf-* only, created and deleted by each step.
emulate -L zsh
P=${0:A:h}
REPO=${P:h:h}
MAIN=${WM_MAIN:?set WM_MAIN to the main checkout holding scripts/wm_exclusive.py}
LOG=$P/data/run.log
unset VIRTUAL_ENV
if (( $# )); then steps=($@); else steps=(overhead anchor compare recursion identity context measure negation); fi

locked() {   # label server command...
  local label=$1 server=$2; shift 2
  while true; do
    echo "== $label start $(date -u +%FT%TZ) $(uptime)" >> $LOG
    (cd $MAIN && uv run --offline python scripts/wm_exclusive.py --label b0-perf-$label -- \
      caffeinate -ims env B0_PERF_SERVER=$server zsh -c "cd $REPO && uv run --offline python -I -W ignore $*") \
      >> $P/data/$label.log 2>&1
    rc=$?
    echo "== $label end rc=$rc $(date -u +%FT%TZ) $(uptime)" >> $LOG
    [[ $rc -ne 3 ]] && break
    sleep 60
  done
  pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -3 >> $LOG
}

for s in $steps; do
  case $s in
    overhead) locked overhead lab native/perf/overhead.py ;;
    anchor) locked anchor lab native/perf/probe_anchor.py --history 3 12 48 --reps 7 ;;
    compare)
      locked compare-base lab native/perf/compare.py --dim base --values 0 --questions 10 --reps 3
      locked compare-things lab native/perf/compare.py --dim things --values 10 40 160 640 --questions 8 --reps 3 --audit-max 160
      locked compare-history lab native/perf/compare.py --dim history --values 1 4 16 64 --questions 8 --reps 3 --audit-max 16
      locked compare-conflict lab native/perf/compare.py --dim conflict --values 0 0.25 0.5 1.0 --questions 8 --reps 3 --audit-max 0.5
      locked compare-perspectives lab native/perf/compare.py --dim perspectives --values 1 4 16 --questions 8 --reps 3
      locked compare-worlds lab native/perf/compare.py --dim worlds --values 0 2 8 32 --questions 8 --reps 3
      locked compare-idchain lab native/perf/compare.py --dim idchain --values 2 4 8 16 --questions 8 --reps 3 --audit-max 8 ;;
    recursion) locked recursion crash native/perf/rc_recursion.py --parts 3 7 15 31 63 --reps 5 ;;
    identity) locked identity crash native/perf/rc_identity.py --names 5 10 20 40 --seeds 1 2 3 --reps 3 ;;
    context) locked context crash native/perf/rc_context.py --reps 3 ;;
    measure) locked measure crash native/perf/rc_measure.py --reps 15 ;;
    negation) locked negation crash native/perf/rc_negation.py --history 3 12 48 --reps 5 ;;
    tlp8) HANDOVER_TOOLS=${HANDOVER_TOOLS:-$REPO/docs/typedb-engineering/handover/tools} \
          locked tlp8 crash native/perf/tlp-immediate318/run_tlp8.py ;;
    tlp8b) HANDOVER_TOOLS=${HANDOVER_TOOLS:-$REPO/docs/typedb-engineering/handover/tools} \
          locked tlp8b crash native/perf/tlp-immediate318/run_tlp8b.py ;;
    identity2) locked identity2 crash native/perf/rc_identity.py --names 20 40 --seeds 1 2 3 --reps 3 --out rc_identity-20-40.json ;;
    recursion2) locked recursion2 crash native/perf/rc_recursion.py --parts 3 7 15 31 63 --reps 5 --out rc_recursion-r2.json ;;
    *) echo "unknown step $s" >&2; exit 2 ;;
  esac
done
