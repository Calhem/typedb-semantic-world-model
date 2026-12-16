#!/bin/sh
H=$(cd "$(dirname "$0")/.." && pwd); D=$HOME/.docker/bin/docker
date -u
$D compose -f $H/../native/environments/e3-lab.compose.yaml up -d --force-recreate typedb-crash 2>&1 | tail -1
sleep 8
python3 -I $H/tools/memory_retention.py --url http://127.0.0.1:8008 --database b0-tlp-mem --schema $H/repro/TL-P-5/schema.tql --data $H/repro/TL-P-5/data.tql --mem-cmd "$D exec wm-e3-crash cat /sys/fs/cgroup/memory.stat" --steps $H/repro/TL-P-6/steps-recreate.json --jsonl $H/repro/TL-P-6/result-recreate-3.14.1.jsonl
$D inspect wm-e3-crash --format 'Running={{.State.Running}} OOMKilled={{.State.OOMKilled}}'
date -u
