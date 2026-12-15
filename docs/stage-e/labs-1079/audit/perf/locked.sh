#!/bin/sh
# Run a command under the INFRA-1 exclusive lock (label e3a-perf), retrying every 45 s while another run holds it.
L=<main-repo>
while true; do
  (cd $L && uv run --offline python scripts/wm_exclusive.py --label e3a-perf -- "$@"); rc=$?
  [ $rc -ne 3 ] && exit $rc
  echo "lock held by another run; retrying in 45 s" >&2; sleep 45
done
