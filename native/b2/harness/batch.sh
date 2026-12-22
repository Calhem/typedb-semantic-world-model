#!/bin/sh
# batch.sh: compare one native reader with production over fixture worlds, a batch at a time, on the one experimental
# server, under the memory watchdog (LABS-1.085, owner decision of 2026-12-21, point 4).
#
#   NATIVE=<repo> CONTAINER=wm-b2-mem WM_TYPEDB_ADDRESS=127.0.0.1:1740 READER=judgement WM_NATIVE_BUILD=canonical \
#     sh native/b2/harness/batch.sh OUTPREFIX SIZE FIXTURE ...
#
# For each batch of SIZE worlds: restart the server (through expserver.py, so the budget and one-at-a-time checks run
# again) to begin from its resting memory; load the worlds and run the differential, each under `expserver.py guard`
# (stops at 80% of the limit, stops the server at 90%); record memory after each; delete the batch's databases.
# Any watchdog stop or failed step ends the whole run (exit 1): it is reported, never retried automatically.
# Writes native/b2/results/b22-OUTPREFIX-N.json per batch and native/b2/results/OUTPREFIX-batches.jsonl.
# STEP, when set, is run instead of the B2.2 differential, with the batch's worlds as its arguments: for example
# STEP="native/b2/harness/b23_questions.py" or STEP="native/b2/harness/b23_differential.py --reader value --out X-N".
# In STEP, "{n}" is replaced by the batch number.
set -u
out=$1; size=$2; shift 2
for f in "$@"; do              # one world per argument: a whole list in one argument would load it all at once
  case "$f" in *[[:space:]]*) echo "refused: '$f' is not one world (split the list into arguments)"; exit 1;; esac
done
D=~/.docker/bin/docker
cd "$NATIVE"
export PYTHONPATH=.:native/b2/harness
X="python3 -I native/b2/expserver.py"
log=native/b2/results/$out-batches.jsonl
port=${WM_TYPEDB_ADDRESS##*:}
mem() { $D exec "$CONTAINER" cat /sys/fs/cgroup/memory.current 2>/dev/null || echo 0; }
n=0
while [ $# -gt 0 ]; do
  n=$((n + 1)); batch=""
  i=0; while [ $i -lt "$size" ] && [ $# -gt 0 ]; do batch="$batch $1"; shift; i=$((i + 1)); done
  echo "== batch $n:$batch"
  $X stop "$CONTAINER" > /dev/null && $X start "$CONTAINER" --gib 2.5 --port "$port" > /dev/null || { echo "restart refused"; exit 1; }
  # wait until the server accepts connections (up to 120 s), not a fixed time: a restart can take longer than 8 s
  i=0; until uv run --offline python -c "import os,sys; sys.path.insert(0,'src'); from worldmodel import connect; connect(os.environ['WM_TYPEDB_ADDRESS']).databases.all()" > /dev/null 2>&1; do
    i=$((i + 1)); [ $i -lt 60 ] || { echo "server not ready after 120 s"; exit 1; }; sleep 2
  done
  sleep 3; rest=$(mem)
  # shellcheck disable=SC2086
  $X guard "$CONTAINER" -- uv run --offline python native/b1/harness/databases.py $batch > /dev/null 2> native/b2/results/.load-$$ \
    || { echo "load stopped or failed"; tail -3 native/b2/results/.load-$$; exit 1; }
  loaded=$(mem)
  # shellcheck disable=SC2086
  if [ -n "${STEP:-}" ]; then
    step=$(echo "$STEP" | sed "s/{n}/$n/g")
    # shellcheck disable=SC2086
    $X guard "$CONTAINER" --out native/b2/results/.guard-$$.json -- uv run --offline python $step $batch \
      2>&1 | grep -v '^ \|^{\|^}'
  else
  # shellcheck disable=SC2086
  $X guard "$CONTAINER" --out native/b2/results/.guard-$$.json -- uv run --offline python \
    native/b2/harness/b22_differential.py --reader "$READER" --install --edges --out "$out-$n" $batch \
    2>&1 | grep -v '^ \|^{\|^}'
  fi
  after=$(mem)
  g=$(python3 -c "import json;g=json.load(open('native/b2/results/.guard-$$.json'));print(g['peak_mb'], g['stopped'] or 'none', g['exit'])")
  peak=${g%% *}; rest_g=${g#* }; stopped=${rest_g%% *}; code=${rest_g#* }
  st=$($D inspect -f '{{.State.Status}} oom={{.State.OOMKilled}}' "$CONTAINER")
  echo "{\"batch\": $n, \"worlds\": \"$batch\", \"rest_mb\": $((rest / 1000000)), \"loaded_mb\": $((loaded / 1000000)), \"peak_mb\": $peak, \"watchdog\": \"$stopped\", \"exit\": $code, \"after_mb\": $((after / 1000000)), \"state\": \"$st\"}" >> "$log"
  tail -1 "$log"
  rm -f native/b2/results/.guard-$$.json native/b2/results/.load-$$
  [ "$st" = "running oom=false" ] || { echo "server not running"; exit 1; }
  [ "$stopped" = none ] && [ "$code" = 0 ] || { echo "differential stopped ($stopped) or failed (exit $code)"; exit 1; }
  # shellcheck disable=SC2086
  uv run --offline python - $batch <<'P'
import os, sys, json; sys.path.insert(0, "src")
from worldmodel import connect
d = connect(os.environ["WM_TYPEDB_ADDRESS"]); cur = json.load(open("native/b1/results/databases.json"))
for f in sys.argv[1:]:
    n = cur[f]["database"]
    if n.startswith("b1-") and d.databases.contains(n):
        d.databases.get(n).delete()
P
done
echo done
