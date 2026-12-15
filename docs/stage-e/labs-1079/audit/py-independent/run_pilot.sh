#!/bin/sh
# Run every pilot query file on the PRIVATE server (one file per call, so a server panic is contained and the server
# restarted). Usage: run_pilot.sh <out.json> <reps> files...   Run under perf/locked.sh and caffeinate -ims.
P=$(cd "$(dirname "$0")" && pwd); OUTF=$1; REPS=$2; shift 2
for f in "$@"; do
  $P/private.sh python3 -I $P/http_run.py --manifest $P/manifest.json --out $OUTF --reps $REPS $f 2>&1 | grep -v "^  File\|^    \|^Traceback\|^\s*~\|^\s*\^" | cut -c1-700
done
pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -2
