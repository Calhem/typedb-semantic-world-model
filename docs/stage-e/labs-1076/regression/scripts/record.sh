#!/bin/zsh
# copy a gate's results into the repository record: record.sh <gate dir name> <record name> [baseline gate dir]
setopt nullglob
S=<scratch-root>
G=$S/l1076/$1; R=<repo>/docs/stage-e/labs-1076/regression/$2
B=${3:-$S/l1075/36c-dbd126e}
mkdir -p $R
cp $G/status.txt $R/status-as-run.txt
for x in e2 e2s; do mkdir -p $R/$x; cp $G/$x/results.json $R/$x/; cp $G/$x/report.md $R/$x/ 2>/dev/null; done
python3 -I $S/l1076/compare_e2.py $B/e2/results.json $G/e2/results.json > $R/e2-compare.txt 2>&1
python3 -I $S/l1076/compare_e2.py $B/e2s/results.json $G/e2s/results.json > $R/e2s-compare.txt 2>&1
cp $G/dx.json $R/ 2>/dev/null
for f in focus-sel1 focus-sel0 sweep tsweep e1-original e1-revised; do tail -1 $G/$f.log; done > $R/logs-tail.txt 2>/dev/null
[ -f $G/SUPERSEDED.txt ] && cp $G/SUPERSEDED.txt $R/
sed -i '' -e "s#$S/l1076#<scratch>#g" -e "s#$S/l1075#<scratch-1075>#g" -e "s#<worktree>#<worktree>#g" -e "s#/Use[r]s/[^ ]*#<path>#g" $R/*.txt $R/*.md 2>/dev/null
gzip -f $R/e2/results.json $R/e2s/results.json
