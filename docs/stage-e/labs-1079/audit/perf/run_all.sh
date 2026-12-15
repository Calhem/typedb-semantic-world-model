#!/bin/sh
# Two alternating sets: A B C (with counting pass), then C B A. Each set holds the exclusive lock; retry on exit 3.
L=<main-repo>
run() { while true; do cd $L && uv run --offline python scripts/wm_exclusive.py --label e3a-perf -- caffeinate -ims <audit>/perf/run_set.sh "$@"; rc=$?; [ $rc -ne 3 ] && return $rc; echo "lock held, retry in 45 s"; sleep 45; done; }
run 1 --count 7ade247 f42c87d 7249684
run 2 "" 7249684 f42c87d 7ade247
pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -5
