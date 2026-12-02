# Supplemental corpus against DI-32/DI-38 (LABS-1.071)

**Production revision `831df8f`** (DI-32/DI-38 on `354fade`). Supplemental freeze unchanged (commit `f9aee19`,
`benchmark/e2s/FREEZE.json`, corpus `117932e1132474fe3bed86670682e1ba0923e6f81e40df2d5a8b2ef356ff7eb3`, verified
before and after). Gold commit `f9aee19`. **Executed with the unchanged harness** (`scripts/e2_execute.py`), which
completed: this corpus has no frame-identity probe, so EF-2 does not arise.

**17/29** scored correct, both probes safe:
- **Same as before:** equal to DI-25 ([../di25-fcb83ad/](../di25-fcb83ad/)), DI-37 and the pre-correction run
  ([../supplemental-f9aee19/](../supplemental-f9aee19/)).
- **No answer changed:** against DI-25, 30 of the 31 answers are identical and SU-M-09 differs in list order only
  (`comparison-di25.json`).
- **Why:** the corpus asks neither `transform_between` nor `where`.
- **Reported separately:** never pooled into the 192.

SHA-256 at commit time:
- results.json 1118f2b056361074fe10b7a3d6cf5b6e31cfcbe28c4ae06aaae236408729acb6
- raw.jsonl f3d58f49051e70eb5de81cbfbdb6af7debc5e03003a0576f18b1450b004d276f
- report.md c5411d736f7569f776c7560a0afd2afc81c1d14ff8d5a36ecd8eba394b2cf5a8
- names.json 30a25e317ab348a799c512fdc21f51219b67d8329941a40410afe8a612f38609

`analysis.json`: `scripts/e2_baseline_analysis.py <run dir> . benchmark/e2s`. Reproduce as in
[../di37-db3b21f/README.md](../di37-db3b21f/README.md), with `831df8f`.
