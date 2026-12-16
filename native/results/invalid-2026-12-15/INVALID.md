# Invalid timed run (kept as a record)

Started 2026-12-15 18:28:11 UTC under the timing lock (`wm_exclusive.py --label b0-pin`, `caffeinate -ims`); ended
2026-12-16 01:15:31 UTC. The machine entered Sleep at 18:54:32 ('Clamshell Sleep') and slept or dark-woke repeatedly
through the night (`pmset -g log`), so the run overlaps Sleep and its timings are invalid. Answers: 56 match,
PI-09 and ST-13 MISMATCH (expected: native-partial), CA-01 error (AUT3 invalid token after the sleep), CA-02 error
(TSV17). Superseded by the rerun in `native/results/`.
