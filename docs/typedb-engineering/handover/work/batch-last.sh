#!/bin/sh
H=$(cd "$(dirname "$0")/.." && pwd); D=$HOME/.docker/bin/docker
URL=http://127.0.0.1:8008; RS="$D start wm-e3-crash"
date -u
echo "## breakdowns"
python3 -I $H/tools/perf_run.py --url $URL --restart-cmd "$RS" --out $H/perf/results/timings-breakdown.jsonl --database b0-tlp-perf --schema $H/perf/data/exp3-s11/schema.tql --data $H/perf/data/exp3-s11/data.tql --plan $H/perf/plans/exp3-breakdown-s11-system-far-t7.json --warmup 1 --reps 5
python3 -I $H/tools/perf_run.py --url $URL --restart-cmd "$RS" --out $H/perf/results/timings-breakdown.jsonl --database b0-tlp-perf --schema $H/perf/data/exp2-s3/schema.tql --data $H/perf/data/exp2-s3/data.tql --plan $H/perf/plans/exp2-breakdown-system-far.json --warmup 1 --reps 3
date -u
echo "## TL-P-5 with memory (fresh server process)"
$D compose -f $H/../native/environments/e3-lab.compose.yaml up -d --force-recreate typedb-crash 2>&1 | tail -1
sleep 8
python3 -I $H/tools/memory_retention.py --url $URL --database b0-tlp-oom --schema $H/repro/TL-P-5/schema.tql --data $H/repro/TL-P-5/data.tql --mem-cmd "$D exec wm-e3-crash cat /sys/fs/cgroup/memory.stat" --steps $H/repro/TL-P-5/steps-memory.json --jsonl $H/repro/TL-P-5/result-memory-3.14.1.jsonl
$D inspect wm-e3-crash --format 'Running={{.State.Running}} OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}'
date -u
