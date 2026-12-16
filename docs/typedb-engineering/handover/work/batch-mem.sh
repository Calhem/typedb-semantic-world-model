#!/bin/sh
# TL-P-6 memory retention (fresh crash-server process) and the checker.rs:493 variant. Run under the timing lock.
H=$(cd "$(dirname "$0")/.." && pwd); D=$HOME/.docker/bin/docker
URL=http://127.0.0.1:8008; RS="$D start wm-e3-crash"
date -u
echo "## recreate the crash server (fresh process, 2 GB cap)"
$D compose -f $H/../native/environments/e3-lab.compose.yaml up -d --force-recreate typedb-crash 2>&1 | tail -2
sleep 8
$D inspect wm-e3-crash --format 'Memory={{.HostConfig.Memory}} StartedAt={{.State.StartedAt}}'
echo "## TL-P-6 memory retention"
python3 -I $H/tools/memory_retention.py --url $URL --database b0-tlp-mem --schema $H/repro/TL-P-5/schema.tql --data $H/repro/TL-P-5/data.tql --mem-cmd "$D exec wm-e3-crash cat /sys/fs/cgroup/memory.stat" --steps $H/repro/TL-P-6/steps.json --jsonl $H/repro/TL-P-6/result-3.14.1.jsonl
$D inspect wm-e3-crash --format 'Running={{.State.Running}} OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}'
$D start wm-e3-crash >/dev/null 2>&1; sleep 6
echo "## TL-P-1 at checker.rs:493 (value_at template, fresh database each run)"
$H/tools/rate.sh $URL "$RS" 20 $H/repro/TL-P-1-493/schema.tql $H/repro/TL-P-1-493/data.tql $H/repro/TL-P-1-493/result-3.14.1.jsonl $H/repro/TL-P-1-493/query-part0.tql $H/repro/TL-P-1-493/query-part1.tql
$D logs wm-e3-crash 2>&1 | grep "A panic occurred" | sed 's/.*panic.location=/location=/' | sort | uniq -c
date -u
