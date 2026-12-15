#!/bin/sh
# usage: run_set.sh <set> <count-flag-or-empty> rev rev rev ; run under wm_exclusive and caffeinate -ims
set -e
SET=$1; COUNT=$2; shift 2
cd <repo>
for r in "$@"; do
  echo "=== set $SET rev $r start $(date -u +%FT%TZ)"
  uv run --offline python -I <audit>/perf/instrument.py --root <audit>/perf/rev-$r --out <audit>/perf/data/set$SET-$r.jsonl --rounds 3 $COUNT
  echo "=== set $SET rev $r end $(date -u +%FT%TZ)"
done
