# LABS-1.085: B2, native readers (experimental)

Branch `feature/e3-b2-native`, from the approved B2 plan (`feature/e3-b2-plan`, f826a18). Not for merging into `main`.
The experimental readers are disabled by default. Production code, schema and frozen evaluations are unchanged.

| Record | What it is |
|---|---|
| [../e3-architectural-objective.md](../e3-architectural-objective.md) | **the E3 architectural objective** (owner, 2026-12-21): a TypeDB world model with no mandatory Python dependency for semantic reasoning |
| [incident-2026-12-17-oom.md](incident-2026-12-17-oom.md) | the retained server's out-of-memory kill, its restart, the read-only verification of its 15 databases, how it relates to R-1, and the **memory budget** for all later experiments |
| [retained-verification/](retained-verification/) | the verification scripts' outputs, and `retained_verify.py` |
| `native/b2/membudget.py` | checks the memory budget before an experiment container starts |
| [decision-2026-12-18-b2.0.md](decision-2026-12-18-b2.0.md) | the owner's decision after B2.0: B2 resumes, G4 amended for experimental work only |
| [b2.0.md](b2.0.md) | B2.0: the native reader module, the driver transport checked against production, and the deletion register |
| [b2.1.md](b2.1.md) | B2.1: native `visible` and `identity`; correctness, cost, stress gates, deletion register |
| [b2.2.md](b2.2.md) | B2.2a: native `holds` (8,974 questions, 0 different); **B2 stopped for review**: the experimental server was killed for memory at 8 clients |
| [decision-2026-12-21-b2.2a.md](decision-2026-12-21-b2.2a.md) | Owner decision: `holds` accepted; controlled 8-client retest at 2.5 GB; 4 clients as the experimental ceiling |
| [incident-2026-12-21-b2dev-oom.md](incident-2026-12-21-b2dev-oom.md) | A 1 GiB test server killed for memory while loading fixtures; **B2 stopped for review**; nothing retained affected |
| [decision-2026-12-21-b2.2b.md](decision-2026-12-21-b2.2b.md) | the owner's decision after B2.2: accepted as experimental; B2.3 proceeds; the production guard correction goes on a separate branch |
| [incident-2026-12-21-b23-panic.md](incident-2026-12-21-b23-panic.md) | Two experimental server panics during B2.3 development at the site of the known engine defect TL-P-1, the second with its workaround in place: **B2.3 stopped for review**; nothing retained affected |
| [incident-2026-12-22-judgement-memory.md](incident-2026-12-22-judgement-memory.md) | the `judgement` recheck stopped by the memory watchdog, and why it was first reported as finished |
| [production-discrepancies.md](production-discrepancies.md) | production behaviour that the native readers brought to light, registered without changing production or any comparison rule (PD-1: a constraint entry listed twice) |
| `docs/stage-e/labs-1084/typedb-findings-register.md` | the findings register: R-1 updated, I-1 added |

**Schema compatibility (SYR16): closed.** The owner chose option C: production keeps the role name `value`, and TypeDB
3.14.1 is the validated version. The separately labelled compatibility variant and the TypeDB 3.8.3 test are on
`feature/compat-reserved-value-role` (72a4e06), which is not merged into production.
