# Runs that failed, were invalid or ended in a crash

Kept so that nothing unfavourable is lost. Times are UTC. "Shared" and "plain" are the two builds (see `library.py`).

| When | What | Outcome | Cause | Record |
|---|---|---|---|---|
| 2026-12-16 | first version of the library, first question, 1.5 GB server | out-of-memory kill | a call tree of about 25,000 calls (TL-P-9) | handover §3.10; no file was kept |
| 2026-12-16 | about 80 library versions installed over 13 open databases, 1.5 GB | out-of-memory kill | memory adds up over versions and open databases | no file was kept |
| 2026-12-16 | one-hour soak, first and second attempt | invalid | the Mac slept | no result file; noted here |
| 2026-12-16 23:16 | one-hour soak, third attempt | invalid: slept 1,008 s. 124,484 judgements, 0 wrong | the Mac slept | `../earlier-library/stability-soak-invalid-slept.json` |
| 2026-12-17 13:06 | reader PI-08 with the judgement function inline in a disjunction | server panic `checker.rs:493:83` | TL-P-1 | `harness60.py` now calls a helper function |
| 2026-12-17 13:47 | plain build, all worlds on one 1.5 GB server | out-of-memory kill in the 10th world of that run; 1,093 answers equal before it | memory built up over about 40 worlds; the world alone peaks at 431 MB | `differential-canonical-oom-1500mb.json` |
| 2026-12-17 14:40 | plain build, identity group of 40 | 10 of 152 questions hit the 60 s limit; the other 142 equal | speed (TL-P-9) | `differential-canonical-oom2-1500mb.json` |
| 2026-12-17 14:44 | plain build, each rule over the 200-statement scale world, 2 GB | the server stopped and restarted | not confirmed: no panic in the log, so probably memory | this row |
| 2026-12-17 14:59 | plain build, continued | out-of-memory kill after 46 more worlds | memory built up, 1.59 GB at the end | `differential-canonical-oom2-1500mb.json` |
| 2026-12-17 | plain build, each rule, identity group of 40 | 20 queries hit the 120 s limit; no difference in the rest | speed (TL-P-9) | this row |
| 2026-12-17 | per-rule check, first version | 45 reported "extra" answers | a fault in the test: it left out statements stored only in another world. Production gives the native answer (4 checked by hand). The corrected test covers them | this row |
| 2026-12-17 | edge questions, first run | 1 real difference: a place name that is not stored | a fault in the library, fixed the same day | `../edges-*.json` after the fix |
| 2026-12-17 16:11 | shared build, 2,400-statement scale world | correct, but 2.1 s for a disputed slot | a function call and the records it selects stood in one stage; fixed by splitting them | `stability-scale-size-before-staging.json` |
| 2026-12-17 17:20 | parallel clients, both builds | stopped with an `IndexError` before any judgement | a fault in the test: it started asking before the restarted server was ready. It now waits for the server; repeated | this row |
| 2026-12-17 18:21 | kill test, plain build | invalid: 73 minutes instead of 2. 10 kills, 0 wrong | the Mac's lid was closed from 18:23 to 19:34; repeated | `stability-kill-canonical-slept-invalid.json` |

The plain-build rows above are from before that fix. Afterwards the plain build answered all 8,477 questions without a
timeout (`../differential-canonical.json`).

A separate crash, found with a deliberately broken query and not by the library, is reported to TypeDB privately.
