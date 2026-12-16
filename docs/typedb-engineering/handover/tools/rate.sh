#!/bin/sh
# Estimate the panic rate of candidate queries on fresh databases (one database load per run).
# Usage: rate.sh <url> <restart-cmd> <runs> <schema.tql> <data.tql> <jsonl-log> query.tql...
# Prints the runner's SUMMARY line per query (panics = "died").
URL=$1; RESTART=$2; RUNS=$3; SCHEMA=$4; DATA=$5; LOG=$6; shift 6
HERE=$(cd "$(dirname "$0")" && pwd)
for q in "$@"; do
  python3 -I "$HERE/run_repro.py" --url "$URL" --database b0-tlp-rate --schema "$SCHEMA" --data "$DATA" --query "$q" \
    --runs "$RUNS" --fresh-each-run --quiet --restart-cmd "$RESTART" --jsonl "$LOG" \
  | grep '^SUMMARY\|SETUP FAILED' | sed 's/"died_on_runs": \[[0-9, ]*\]//' | cut -c1-400
done
