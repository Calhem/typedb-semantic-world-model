# Supplemental corpus against DI-25 (LABS-1.070)

**Production revision `fcb83ad`** (DI-25 on `4c1277b`). Executed with the unchanged supplemental freeze (commit
`f9aee19`, `benchmark/e2s/FREEZE.json`, corpus `117932e1132474fe3bed86670682e1ba0923e6f81e40df2d5a8b2ef356ff7eb3`,
verified before and after). Gold commit `f9aee19`.

**17/29** scored correct, both probes safe. That equals DI-37 ([../di37-db3b21f/](../di37-db3b21f/)) and the
pre-correction run ([../supplemental-f9aee19/](../supplemental-f9aee19/)). All 31 answers are identical to DI-37's
(`comparison-di37.json`); the corpus has no DI-25 question. Reported separately, never pooled into the 192.

SHA-256 at commit time:
- results.json f20de4fb5e1ee98116a234e9fade7205a3eaba526c43888f11685c42d79326b7
- raw.jsonl 98fc73d3d8f0a9d8048d7814d59b6f3d2681904a084f5342dc6d0c5924f5ae1c
- report.md abb16f5f01f4aa1c2ee347db5fe8ff3663ca92cc87d9e67bddf9248fc40c5d8a
- names.json 0467bff80ec103aa12534faadee95fdfb6300f5f9d0b52716657aa11fec12bcf

Reproduce as in [../di37-db3b21f/README.md](../di37-db3b21f/README.md), with `fcb83ad`.
