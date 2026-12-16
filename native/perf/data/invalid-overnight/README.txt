INVALID timing records (kept for the record). Overnight run 2026-12-16: the machine entered Clamshell Sleep at
01:32:47Z (pmset log) during the identity step (01:25:47-02:05:30Z), so that step's timings are invalid; the context,
measure and negation steps failed at start (02:22Z, during a DarkWake) with "connection refused" from the crash
server. caffeinate -ims does not prevent clamshell sleep. All four steps were rerun on 2026-12-16 with the lid open.
Valid steps of that run (overhead, anchor, compare-*, recursion: 01:16-01:25:46Z) lie inside the Wake window
01:05:11-01:32:47Z.
