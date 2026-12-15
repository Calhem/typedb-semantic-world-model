#!/bin/zsh
# Usage: run.sh exp_name   (runs <OUT>/nat-experiments/<exp_name>.py under the TypeDB lock; output to <exp_name>.out)
# Retries every 45 s while the lock is held by someone else (exit 3), as RULES.md requires.
W=${0:A:h:h:h}
unset VIRTUAL_ENV
cd "${WM_REPO:?set WM_REPO to the main typedb-semantic-world-model checkout}" || exit 1
while true; do
  uv run --offline python scripts/wm_exclusive.py --label e3a-nat -- \
    uv run --project $W/wt --offline python -I -W ignore $W/audit/nat-experiments/$1.py > $W/audit/nat-experiments/$1.out 2>&1
  rc=$?
  [[ $rc -ne 3 ]] && break
  sleep 45
done
echo "exit $rc" >> $W/audit/nat-experiments/$1.out
