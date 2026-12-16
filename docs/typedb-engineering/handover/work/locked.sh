#!/bin/sh
# Run a command under the machine-wide timing lock, retrying every 60 s while it is held (exit 3).
MAIN=${WM_MAIN:?set WM_MAIN to the main checkout holding scripts/wm_exclusive.py}
while true; do
  (cd $MAIN && uv run --offline python scripts/wm_exclusive.py --label b0-tlp -- caffeinate -ims "$@"); rc=$?
  [ $rc -ne 3 ] && break
  sleep 60
done
pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -5
exit $rc
