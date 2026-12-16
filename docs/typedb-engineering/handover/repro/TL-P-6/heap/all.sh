#!/bin/zsh
# all.sh HANDOVER: every soak on a fresh server process; then the two most demanding with the allocator tuned.
cd ${0:A:h}; H=$1
run() { echo "### $1 x$2 [$3]"; python3 soak.py $H soak-$3.jsonl $1 $2 > out-$3-$1.txt 2>&1; $DOCKER inspect wm-e3-heap --format '{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}'; tail -2 out-$3-$1.txt; $DOCKER logs wm-e3-heap 2>&1 | grep -o 'panic.location="[^"]*"' | sort | uniq -c; }
for m in "dbcycle 25" "shapes 120" "parallel 12"; do set -- ${=m}; sh start.sh; sleep 5; run $1 $2 default; done
for m in "recompile 25" "parallel 12"; do set -- ${=m}; sh start.sh -e MALLOC_ARENA_MAX=2 -e MALLOC_TRIM_THRESHOLD_=134217728; sleep 5; run $1 $2 tuned; done
echo ALLDONE
