#!/bin/sh
# Run each bisect probe (read transaction) on the PRIVATE server, restarting it after a panic.
P=$(cd "$(dirname "$0")/.." && pwd)
for f in "$@"; do
  echo "== $(basename $f)"
  $P/private.sh python3 -I $P/tlp/run_probe.py $P/manifest.json $f read 2>&1 | grep -v "^TypeDB HTTP" | cut -c1-700
done
