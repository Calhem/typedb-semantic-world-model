#!/bin/sh
# LABS-1.078: verify every E2 evaluation freeze by the right procedure (docs/stage-e/labs-1078/freeze-reconciliation.md).
#
#   sh scripts/e2_freeze_verify_all.sh [<checkout root>]
#
# Current freezes (final, supplemental e2s, r1, and r2 once it exists) describe the files as they must be now: verified
# against the checkout. Historical freezes (original, clarified) describe the corpus at their own revision, which the
# approved LABS-1.067 and LABS-1.068 clarifications later changed: each is verified against an export of the commit that
# added it, and its manifest must be byte-identical there and in the checkout. Exits 1 if any check fails.
ROOT=${1:-.}
cd "$ROOT" || exit 1
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
fail=0
check() { if [ "$2" -eq 0 ]; then echo "ok    $1"; else echo "FAIL  $1"; fail=1; fi; }

for m in benchmark/e2/FREEZE-final.json benchmark/e2s/FREEZE.json; do
  python3 -I scripts/e2_freeze_verify.py . "$m" > /dev/null; check "$m (checkout)" $?
done
python3 -I scripts/e2r1_freeze.py verify . > /dev/null; check "benchmark/e2/FREEZE-r1.json (checkout)" $?
if [ -f benchmark/e2/FREEZE-r2.json ]; then
  python3 -I scripts/e2r2_freeze.py verify . > /dev/null; check "benchmark/e2/FREEZE-r2.json (checkout)" $?
fi

for pair in "benchmark/e2/FREEZE.json 1da2020" "benchmark/e2/FREEZE-clarified.json 510ea1b"; do
  set -- $pair
  added=$(git log --diff-filter=A --format=%h -- "$1" | tail -1)
  [ "$added" = "$2" ]; check "$1 added at $2 (found $added)" $?
  mkdir -p "$TMP/$2" && git archive "$2" | tar -x -C "$TMP/$2"
  cmp -s "$1" "$TMP/$2/$1"; check "$1 manifest unchanged since $2" $?
  python3 -I scripts/e2_freeze_verify.py "$TMP/$2" "$TMP/$2/$1" > /dev/null; check "$1 (at its revision $2)" $?
done
exit $fail
