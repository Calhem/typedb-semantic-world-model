#!/bin/zsh
# Reduction of TL-P-8 on the CRASH server only (HTTP 8008). Run under the timing lock from <repo>:
#   zsh native/perf/tlp-immediate318/reduce.sh [handover-tools-dir]
# Needs data.tql (make_data.py) and the handover's tools/run_repro.py (+ tdbhttp.py).
set -u
D=${0:A:h}; T=${1:-$D/../../../docs/typedb-engineering/handover/tools}
U=http://127.0.0.1:8008; DB=b0-perf-tlp8
RS="$HOME/.docker/bin/docker start wm-e3-crash"; LG="$HOME/.docker/bin/docker logs --tail 4 wm-e3-crash"
OUT=$D/results-reduction.jsonl; RUNS=${RUNS:-5}
run(){ # label schema data query [extra]
  echo "== $1" | tee -a $D/reduction.log
  python3 -I $T/run_repro.py --url $U --database $DB --schema $2 --data $3 --query $4 --runs $RUNS \
    --restart-cmd "$RS" --log-cmd "$LG" --jsonl $OUT --quiet ${@:5} 2>&1 | tail -3 | tee -a $D/reduction.log
}
for dat in $D/data*.tql; do
  b=${dat:t:r}
  run "$b original" $D/schema.tql $dat $D/query.tql
  run "$b original fresh-each-run" $D/schema.tql $dat $D/query.tql --fresh-each-run
  run "$b inline query" $D/schema.tql $dat $D/reduction/q-inline.tql
  run "$b pairs only" $D/schema.tql $dat $D/reduction/q-pairs.tql
  for r in r1-one-call r2-no-not r3-stored-bad r4-reach-not-component; do
    run "$b $r" $D/reduction/$r.tql $dat $D/query.tql
  done
  run "$b r5-stream" $D/reduction/r5-stream.tql $dat $D/reduction/q-stream.tql
done
