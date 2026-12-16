#!/bin/sh
H=$(cd "$(dirname "$0")/.." && pwd); cd "$H/work"
URL=http://127.0.0.1:8008; RS="$HOME/.docker/bin/docker start wm-e3-crash"
R="$H/tools/rate.sh"; LOG="$H/results/tlp-batch2.jsonl"
date -u
for d in L11-inl-from-only L12-inl-to-only L13-inl-no-param; do
  echo "$d $($R $URL "$RS" 20 L/$d/schema.tql L/$d/data.tql $LOG L/$d/query.tql)"; done
echo "L8 100: $($R $URL "$RS" 100 L/L8-inlined/schema.tql L/L8-inlined/data.tql $LOG L/L8-inlined/query.tql)"
date -u
for d in L8agg L8inline; do echo "$d $($R $URL "$RS" 200 V/$d/schema.tql V/$d/data.tql $LOG V/$d/query.tql)"; done
date -u
