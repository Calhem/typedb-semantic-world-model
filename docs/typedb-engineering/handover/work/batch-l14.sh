#!/bin/sh
H=$(cd "$(dirname "$0")/.." && pwd); cd "$H/work"
URL=http://127.0.0.1:8008; RS="$HOME/.docker/bin/docker start wm-e3-crash"
R="$H/tools/rate.sh"; LOG="$H/results/tlp-batch3.jsonl"
date -u
echo "L14 100: $($R $URL "$RS" 100 L/L14-minimal/schema.tql L/L14-minimal/data.tql $LOG L/L14-minimal/query.tql)"
for d in L14agg L14inline; do echo "$d $($R $URL "$RS" 200 V/$d/schema.tql V/$d/data.tql $LOG V/$d/query.tql)"; done
date -u
