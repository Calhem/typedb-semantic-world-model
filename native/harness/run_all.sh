#!/bin/sh
# One command for the whole native harness (see native/README.md):
#   1. generate.py  renders native/questions/*.tql and manifest.json from questions-source.json (templating only)
#   2. build.py     recreates the scenario databases (b0-pin-*) with the worldmodel loader and times the frozen
#                   production reader on every question (the Python comparison)
#   3. run_native.py answers every question with TypeQL alone over HTTP, one manifest group per server lifetime
#   4. compare.py   checks native answers against the reader and the E2 gold; writes results.json and matrix.md
#
# Environment (all optional):
#   WM_TYPEDB_ADDRESS  driver address for build.py          (default 127.0.0.1:1738)
#   NATIVE_HTTP        HTTP API base for run_native.py      (default http://127.0.0.1:8009)
#   REPS               timed repetitions per query          (default 15)
#   RESTART_CMD        command that gives the server a fresh process between groups (default: none). Compiled-plan
#                      memory is never returned (native/INCIDENTS.md F-2), so without it the server must have room
#                      for all groups at once.
#   NATIVE_GROUPS          space-separated manifest groups to run (default: all)
# Timed runs must hold the machine's timing lock; see native/README.md for the wrapped command.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
NATIVE=$(dirname "$HERE")
REPO=$(dirname "$NATIVE")
OUT="$NATIVE/results"
mkdir -p "$OUT"
export WM_TYPEDB_ADDRESS="${WM_TYPEDB_ADDRESS:-127.0.0.1:1738}"
HTTP="${NATIVE_HTTP:-http://127.0.0.1:8009}"
REPS="${REPS:-15}"
LOG="$OUT/run-log.jsonl"
: > "$LOG"
note() { printf '{"time": "%s", "event": "%s"}\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" >> "$LOG"; echo "== $1"; }

wait_up() {
  i=0
  until python3 -I -c "import sys; sys.path.insert(0, '$HERE'); from typedb_http import Client; Client('$HTTP')" \
      2>/dev/null; do
    i=$((i + 1)); [ $i -gt 60 ] && { note "server did not come back"; exit 2; }; sleep 2
  done
}
restart() {
  if [ -n "${RESTART_CMD:-}" ]; then sh -c "$RESTART_CMD" > /dev/null; note "server restarted: $RESTART_CMD ($1)"; wait_up; fi
}

note "generate"
python3 -I "$HERE/generate.py"
restart "before build"
note "build (reps $REPS)"
(cd "$REPO" && uv run --offline python -I native/harness/build.py --manifest native/questions/manifest.json \
   --out "$OUT/build.json" --reps "$REPS" > "$OUT/build.log")
rm -f "$OUT/native.json"
ALL=$(python3 -I -c "
import json, sys
seen = []
for q in json.load(open('$NATIVE/questions/manifest.json'))['questions']:
    if q['group'] not in seen: seen.append(q['group'])
print(' '.join(seen))")
for g in ${NATIVE_GROUPS:-$ALL}; do
  restart "group $g"
  note "group $g"
  python3 -I "$HERE/run_native.py" --build "$OUT/build.json" --manifest "$NATIVE/questions/manifest.json" \
    --out "$OUT/native.json" --base "$HTTP" --reps "$REPS" --group "$g" || note "group $g stopped: server down"
done
note "compare"
python3 -I "$HERE/compare.py" --build "$OUT/build.json" --native "$OUT/native.json" \
  --manifest "$NATIVE/questions/manifest.json" --log "$LOG" --out "$OUT/results.json" --md "$OUT/matrix.md"
