# Incident: experimental server panics during B2.3 development (2026-12-21)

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

## Second panic, with the workaround in place: B2.3 stopped

**What happened.** At 15:16:03 UTC the experimental server panicked again at the same site
(`executor/instruction/checker.rs:493:83`). Exit code 1; not OOM-killed (watchdog peak 308 MB).

**What was running.** The value readers had been rewritten to follow TL-P-1's workaround. In a six-question smoke test
on one stress world, the first question matched production. The server panicked on the second: a value question asked
from the value's side, such as what is at a place. That form keeps a slot's holders to the question's own players
inside a generated helper function.

**What this means.** TL-P-1's documented workaround does not cover every query shape. The trigger is not isolated, and
was not run again. Isolating it would mean crashing a disposable server on purpose. **B2.3 is stopped for the owner's
decision.** The draft native value readers are not committed.

**State afterwards.**
- The retained server `wm-typedb` is unaffected: running, not OOM-killed.
- The experimental server is left stopped. Its databases are disposable copies of fixture worlds.

## Resolution: isolated as a separate defect, TL-P-11 (2026-12-21, authorised investigation)

The owner authorised controlled crash reproduction on a dedicated, disposable server. The server was `wm-b2-crash`:
1.5 GiB, its own volume, started only through the launcher, with every run under the memory watchdog. The retained
server was not touched.

**Correction.** Both panics above came from one function in the draft library, not from the query shapes named
above.
- **The function:** `wm_value_outcome`, which gives a value question its status. It is called by both the forward
  and the reverse value question.
- **The first panic** was not a break of TL-P-1's workaround.
- **The second** was not caused by the reverse question's own query, which never panicked when run alone.

**Finding.**
- The trigger is a separate engine defect, registered as **TL-P-11**: inside a disjunction branch, a function call
  that leaves one of the callee's returned columns unused, with an argument bound only in that branch.
- It needs no negation, so it is not TL-P-1's shape, and TL-P-1's workaround does not prevent it.
- It panics at the same line as one of TL-P-1's two sites. Whether they share a cause is for TypeDB to say.
- Measured on a standalone minimal form, outside USWM: 26 of 40 first executions on fresh databases panicked.
- The reproduction, reduction, controls, server logs and environment are in a confidential engineering package,
  not in this repository.

**Fix.**
- The draft `wm_value_outcome` called a one-column helper, `wm_basis_status`, instead of `wm_status`. (Since
  2026-12-23 `wm_value_outcome` makes no such call and the helper is gone.)
- Same world and query, fresh database each run: 0 of 60 panicked, against 14 of 20 before.
- `NativeReaders.install` now refuses a library containing the form (`native/b2/lint.py`).
- The committed B2.2 library has one similar call, in `wm_declared_rivals`. It binds its arguments outside the branch
  and was stressed directly: 0 of 40.

**B2.3** resumes with the fixed library. The value readers stay uncommitted until their differentials pass.
