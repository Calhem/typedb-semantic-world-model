#!/bin/zsh
# LABS-1.081 control: unchanged main (9b77344) against itself, three E2 runs, to show which result fields vary
# between two loads of the same code.
L=${0:A:h:h}; O=$L/gate; cd $L/base
for i in 1 2 3; do
  uv run --offline python -W ignore -m evaluation.e2r2.run --questions benchmark/e2/questions/{S,F,M,C,P,X,XI}.jsonl --fixtures benchmark/e2/fixtures --out $O/control$i/e2 --gold-commit f183dde > $O/control$i.log 2>&1; echo "control$i rc=$? $(tail -1 $O/control$i.log | sed 's# -> .*##')"
done
git -C $L/base status --short | head -3
