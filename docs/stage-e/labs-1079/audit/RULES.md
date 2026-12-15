# Rules for every E3 audit agent (LABS-1.079)

Repository (read-only checkout, production code identical to the validated revision `7249684`):
`<repo>`
(call it WT). The project is USWM, a "universal semantic world model" built on TypeDB 3.14.1: Python package
`src/worldmodel`, schema in `schema/` (core + domain profiles), tests in `tests/`, evaluation harnesses in
`evaluation/`, `benchmark/`, `scripts/`.

Audit output directory: `<audit>`
(call it OUT). Write ONLY there.

Hard rules:
1. **Read-only.** Do not edit, create or delete anything in WT, and do not run git commands that change any repository
   (no commit, checkout, reset, stash, worktree add/remove, branch). `git log/show/diff/blame/grep` are fine.
   Do not refactor or optimise anything; this is an audit.
2. **Databases.** TypeDB runs at 127.0.0.1:1735 (driver; user admin, password `password`) and HTTP at 127.0.0.1:8006.
   NEVER write to, drop or modify any existing database. The retained ones (`wm-probe-*`, `wm-reference-*`,
   `wm-eval-*`, `wm-test-*`) are read-only; you may only open read transactions on them, and prefer your own copies.
   Experiments create disposable databases named `wm-e3a-<yourtag>-<n>` and delete exactly those when finished
   (list what you created; delete only those names).
3. **One database run at a time on this machine.** Wrap EVERY command that touches TypeDB (experiments, scripts,
   timings, pytest) like this, run from the main repository (it holds the lock tool):
   `cd <main-repo> && uv run --offline python scripts/wm_exclusive.py --label e3a-<tag> -- <command>`
   If it exits 3 (lock held by someone else), wait 30-60 s and retry; never bypass the lock.
   Run timing measurements under `caffeinate -ims`, and after any timing run check the Mac did not sleep:
   `pmset -g log | awk '$4=="Sleep"||$4=="Wake"||$4=="DarkWake"' | tail -5` (a run overlapping a Sleep is invalid; repeat it).
4. **Python.** System python3 is 3.9; for project code use `uv run --offline python` inside WT (Python 3.13; the first
   call may create WT/.venv offline, that is fine). Run any script that reads untrusted data with `-I`.
   Put your own scripts and experiment files in OUT, not in WT.
5. **Evidence.** Every substantive finding cites `path:line` in WT. Every claim that TypeDB "cannot" do something
   needs the TypeQL attempted, the version (3.14.1), the observed result (error text, wrong answer, or measured cost)
   and a minimal reproduction script in OUT. "Probably not possible" is not evidence.
6. **Semantics are binding.** The approved semantic contracts (`benchmark/e2/spec/reader-contracts.md`, `docs/readers/`)
   define required behaviour. You may challenge implementation choices freely, but a proposal that would change an
   answer a contract requires must be flagged as "needs owner semantic decision", not presented as a simplification.
7. **Privacy.** Reports may be published in a public repository: write paths as `<repo>/...` (relative to WT), never
   home directories or temporary-directory paths, and no personal names or e-mail addresses.
8. Do not use the network except the local TypeDB.
