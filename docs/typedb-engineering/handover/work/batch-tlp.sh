#!/bin/sh
# TL-P-1 minimisation, conditions and avoidance on the crash server. Run under the timing lock.
H=$(cd "$(dirname "$0")/.." && pwd); cd "$H/work"
URL=http://127.0.0.1:8008; RS="$HOME/.docker/bin/docker start wm-e3-crash"
R="$H/tools/rate.sh"; LOG="$H/results/tlp-batch.jsonl"
F="$H/repro/TL-P-1/fixture-export/e2-x-core-1"
date -u
echo "## ladder (20 fresh runs each)"
for d in L0-schema-fn L1-one-attestation L2-flat-min-inside L3-one-disjunction L4-neg-branch-assigns L5-no-attributes-data L7-bool-stream L8-inlined L10-eq-false; do
  echo "$d $($R $URL "$RS" 20 L/$d/schema.tql L/$d/data.tql $LOG L/$d/query.tql)"; done
echo "## L6 minimal (100 fresh runs)"
echo "L6 $($R $URL "$RS" 100 L/L6-entity-only/schema.tql L/L6-entity-only/data.tql $LOG L/L6-entity-only/query.tql)"
echo "## avoidance, minimal (200 fresh runs each)"
for d in L6agg L6inline; do echo "$d $($R $URL "$RS" 200 V/$d/schema.tql V/$d/data.tql $LOG V/$d/query.tql)"; done
echo "## avoidance, full fixture PI-02a.q1 (control 30, candidates 200)"
echo "pi02a-original $($R $URL "$RS" 30 $F/schema.tql $F/data.tql $LOG V/pi02a-original.tql)"
for q in pi02a-agg pi02a-inline; do echo "$q $($R $URL "$RS" 200 $F/schema.tql $F/data.tql $LOG V/$q.tql)"; done
echo "## conditions on L6"
printf 'match let $a, $v in deciding(2026-11-10T09:00:00Z);\nselect $a, $v;\n' > L/L6-call-only.tql
echo "warm-up-other-query $(python3 -I $H/tools/run_repro.py --url $URL --database b0-tlp-cond --schema L/L6-entity-only/schema.tql --data L/L6-entity-only/data.tql --query L/L6-entity-only/query.tql --runs 30 --fresh-each-run --quiet --pre-query L/L6-call-only.tql --restart-cmd "$RS" --jsonl $LOG | grep SUMMARY | cut -c1-300)"
echo "sleep-20s-after-load $(python3 -I $H/tools/run_repro.py --url $URL --database b0-tlp-cond --schema L/L6-entity-only/schema.tql --data L/L6-entity-only/data.tql --query L/L6-entity-only/query.tql --runs 10 --fresh-each-run --quiet --sleep-after-setup 20 --restart-cmd "$RS" --jsonl $LOG | grep SUMMARY | cut -c1-300)"
echo "same-db-repeat-100 $(python3 -I $H/tools/run_repro.py --url $URL --database b0-tlp-cond --schema L/L6-entity-only/schema.tql --data L/L6-entity-only/data.tql --query L/L6-entity-only/query.tql --runs 100 --quiet --restart-cmd "$RS" --jsonl $LOG | grep SUMMARY | cut -c1-300)"
echo "## restart test"
python3 -I $H/tools/restart_test.py --url $URL --restart-cmd "$RS" --schema L/L6-entity-only/schema.tql --data L/L6-entity-only/data.tql --query L/L6-entity-only/query.tql --cycles 10 --prefix b0-tlp-restart
date -u
