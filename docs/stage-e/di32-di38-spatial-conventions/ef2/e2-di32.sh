#!/bin/zsh
# LABS-1.071 frozen E2: both corpora (the harness answers each on the selective path, then full-load) at 831df8f.
# The E2 call below aborted at G-S-05 (EF-2); the E2 results were then produced by ef2_execute.py with the same arguments.
W=<clean detached checkout at 831df8f, Python 3.13>
OUT=<scratch>/di32/e2
mkdir -p $OUT; : > $OUT/status.txt
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> $OUT/status.txt; }
cd $W
log "head $(git rev-parse --short HEAD) src-diff-vs-831df8f: $(git diff --stat 831df8f -- src schema ontology evaluation benchmark | tail -1)"
python3 -I scripts/e2_freeze_verify.py . benchmark/e2/FREEZE-final.json >> $OUT/status.txt 2>&1; log "final freeze before rc=$?"
python3 -I scripts/e2_freeze_verify.py . benchmark/e2s/FREEZE.json >> $OUT/status.txt 2>&1; log "supplemental freeze before rc=$?"
log "e2 start"
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2/questions/S.jsonl benchmark/e2/questions/F.jsonl benchmark/e2/questions/M.jsonl benchmark/e2/questions/C.jsonl benchmark/e2/questions/P.jsonl benchmark/e2/questions/X.jsonl benchmark/e2/questions/XI.jsonl --fixtures benchmark/e2/fixtures --out $OUT/e2 --gold-commit f183dde > $OUT/e2-stdout.txt 2>&1; log "e2 end rc=$?"
log "e2s start"
uv run --offline python scripts/e2_execute.py --root . --questions benchmark/e2s/questions/*.jsonl --fixtures benchmark/e2s/fixtures --out $OUT/e2s --gold-commit f9aee19 > $OUT/e2s-stdout.txt 2>&1; log "e2s end rc=$?"
python3 -I scripts/e2_freeze_verify.py . benchmark/e2/FREEZE-final.json >> $OUT/status.txt 2>&1; log "final freeze after rc=$?"
python3 -I scripts/e2_freeze_verify.py . benchmark/e2s/FREEZE.json >> $OUT/status.txt 2>&1; log "supplemental freeze after rc=$?"
log DONE
