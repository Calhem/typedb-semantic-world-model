# Incident: experimental server panic during B2.3 development (2026-12-21)

**What happened.** At 14:56:23 UTC the experimental server `wm-b2-mem` (TypeDB CE 3.14.1, 2.5 GiB limit) stopped with
exit code 1. It was not killed for memory (`OOMKilled` false; the watchdog's last reading was 476 MB). The server log
shows a panic in the query executor: `internal error: entered unreachable code` at `executor/instruction/checker.rs:493:83`.

**What was running.**
- A first smoke test of a draft native `value_at` on one stress world.
- The production guard branch's test suite, which was 3% in. The same suite had passed twice before on this server,
  so it is not the likely trigger.

**Cause.** The panic is at one of the two sites of **TL-P-1**, a confirmed critical engine defect already in the
register: a read query panics the server when a function is consumed and also negated. TL-P-1's workaround is that
readers never call a function inside an inline disjunction; they call a helper function that contains the branch.
The draft value query called a function inside an inline disjunction branch, so it broke the workaround. This is a
recurrence of a known defect, not a new one. The exact query is kept out of this public record, as with other crash
reproductions. It was not run again.

**What changed.**
- The B2.3 value readers follow the workaround. The branch on a statement's decision is inside generated helper
  functions (`wm_slot_*_value_*`, the same pattern as `wm_judged`).
- Co-referring names are bound through a helper (`wm_subject_ids`), not an inline `{ ... } or { call }`.

**State afterwards.**
- The retained server `wm-typedb` was unaffected: running, not OOM-killed, no restarts.
- The experimental server was restarted through the launcher. Its five stress-world databases were intact.
- The interrupted test run left one test database of its own, which was deleted. The guard suite was then run again.
- Nothing was committed from the draft.
