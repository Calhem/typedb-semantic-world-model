#!/bin/sh
# Run under perf/locked.sh: the minimal panic probes on the PRIVATE server, then the overfetch measurement (shared
# server, disposable wm-e3a-perf-* databases created and dropped by the loader).
<audit>/py-independent/tlp/bisect.sh <audit>/py-independent/tlp/bisect/m*.tql
echo "=== overfetch start $(date -u +%FT%TZ)"
cd <audit>/../wt && uv run --offline python -I <audit>/perf/overfetch.py --root <audit>/perf/rev-7249684 --out <audit>/perf/data/overfetch-7249684.json
echo "=== overfetch end $(date -u +%FT%TZ)"
pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -2
