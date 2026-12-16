#!/bin/sh
# Performance re-measurement on the crash server (functions with TL-P-1 shapes may panic on first execution).
# Run under the timing lock.
H=$(cd "$(dirname "$0")/.." && pwd)
URL=http://127.0.0.1:8008; RS="$HOME/.docker/bin/docker start wm-e3-crash"
P="python3 -I $H/tools/perf_run.py --url $URL --restart-cmd \"$RS\" --out $H/perf/results/timings.jsonl"
mkdir -p $H/perf/results
date -u
for s in 1 2 3 4 5 6; do
  echo "## exp2 identity seed $s"
  eval $P --database b0-tlp-perf --schema $H/perf/data/exp2-s$s/schema.tql --data $H/perf/data/exp2-s$s/data.tql --plan $H/perf/plans/exp2-identity.json --warmup 1 --reps 3
done
for s in 11 12; do
  echo "## exp3 question context seed $s"
  eval $P --database b0-tlp-perf --schema $H/perf/data/exp3-s$s/schema.tql --data $H/perf/data/exp3-s$s/data.tql --plan $H/perf/plans/exp3-context-s$s.json --warmup 1 --reps 3
done
echo "## PI-10"
for pl in pi10-q1-pairs-nested-negation pi10-q2-single-stream; do
  eval $P --database b0-tlp-perf --schema $H/perf/data/e2-m-length-1/schema.tql --data $H/perf/data/e2-m-length-1/data.tql --plan $H/perf/plans/$pl.json --warmup 2 --reps 15
done
date -u
echo "## TL-P-5 resource exhaustion (crash server, 2 GB cap)"
python3 -I $H/tools/run_repro.py --url $URL --database b0-tlp-oom --schema $H/repro/TL-P-5/schema.tql --data $H/repro/TL-P-5/data.tql --query $H/repro/TL-P-5/query.tql --runs 1 --tx-timeout-ms 15000 --restart-cmd "$RS" --log-cmd "$HOME/.docker/bin/docker inspect wm-e3-crash --format 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}} FinishedAt={{.State.FinishedAt}}'; $HOME/.docker/bin/docker logs --tail 5 wm-e3-crash" --jsonl $H/repro/TL-P-5/result-3.14.1.jsonl
date -u
