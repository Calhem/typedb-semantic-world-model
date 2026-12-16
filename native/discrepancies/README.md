# The four discrepancies of the 60-question harness, explained (LABS-1.081 item 21)

The recorded B0 run (`native/results/`) matched 56 of 60. It is kept as it was. All four remaining questions now match
production with TypeQL alone, in the experimental library `shared-library/` (60 of 60; `shared-library/matrix.md`).
None of the four is a limit of what TypeQL can express. Production and the frozen evaluations are unchanged.

| Question | B0 result | Cause | Kind | Now |
|---|---|---|---|---|
| ST-13 (slot conflict seen by `holds`) | wrong: ASSERTED instead of DISPUTED | `wm_holds_answer` judged one content and never asked whether the slot had a rival value. `wm_located_conflicts` existed but was not called | gap in our library | matches |
| PI-09 (frame transform after a correction) | wrong: one extra transform | `wm_tf_edge` judged the edge by its roles, then read the parameters of every content of that class, so a corrected edge still offered its old parameters | gap in our library; the first correct version ran out of memory | matches: an edge's parameters count only if that exact content has a usable attestation that holds |
| CA-01 | no answer: 180 s timeout | repeated evaluation of nested functions (TL-P-9) | engine characteristic and formulation together | matches, 0.7 s |
| CA-02 | no answer: server out of memory | the same | the same | matches, 0.5 s |

PI-10 counts as a match, but the comparison reasons D-CM-3 and DI-26 are still not computed natively. Matches marked
`native-complete*` in the matrix still omit evidence detail.

## Three ways of writing the same judgement
| | Composed (B0) | Shared (`shared-library/`) | Staged (`staged.py`) |
|---|---|---|---|
| idea | small functions calling each other | the same functions, 17 of them made recursive by a redundant branch so that TypeDB shares their calls | one query in stages; each attestation judged once |
| semantic work | all in TypeDB | all in TypeDB | all in TypeDB (the client only decides whether to send the UNKNOWN / NOT_YET_KNOWN query) |
| coverage checked | 60 questions | 60 questions: 60 match | the 34 `holds` questions: status and truth value match 34 of 34; support and alternatives not covered |
| typical `holds` p50 | 130 ms to 23 s (4 queries) | 6-152 ms (4 queries) | 6-23 ms (1-2 queries); 50-126 ms in the identity fixtures, 341 ms for the slot question |
| production p50 | 7-38 ms | 7-38 ms | 7-38 ms |
| one server process | no: restarts needed | 8 loops of 60 questions, 480 of 480 correct, memory level at 313-324 MB, no panic | not soaked |
| reusable | yes | yes | the small primitives are reused; the stages are repeated text |

The staged and shared columns measure different amounts of work (status only, against status, support and
alternatives), so their times are not a like-for-like race.

Shared form against production, all 60 questions: median 3.5× slower; 11 at least as fast; worst PI-09 at 80× (750 ms)
and PI-08 at 25× (3.2 s). PI-08 varied from 1.1 to 7.6 s, and CA-02 from 0.5 to 39 s, between builds of the library
that differed in which functions were wrapped. Plan choice is therefore not yet predictable.

## A trap found on the way (TL-P-10)
The first ST-13 fix returned no row at all for contents that are not locations. A function whose body says
`$c isa located-at` narrows the caller's `$c` to that type, so the caller silently loses the others instead of getting
a count of 0. Rule for B1: a helper must accept every type its caller passes, and a test must check it.

## Files
`shared-library/make_library.py` generates `functions/` from `native/functions/`; `wrap.py` adds the branches;
`matrix.md`, `results.json` and `soak-8-loops.txt` are the results (2026-12-16 14:13-14:29 UTC, dev server, 1.5 GB,
timing lock held). `staged.py` + `staged-results.json`; `causal.py` + `causal-results.txt` (CA-01, CA-02 and PI-08 with the
B0 library, split into stages: all match, 72-82 s); `pi09.py` + `pi09-results.txt` (one hop per stage). The scripts need
the dev server and the databases that `harness/build.py` creates.
