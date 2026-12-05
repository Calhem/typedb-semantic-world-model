# Current reader documentation

What the readers do **now**, on `main` and the current branch. This is kept apart from historical evaluation
documentation (LABS-1.074 item 17):
- `benchmark/e2/spec/reader-docs.md` is part of the **frozen** E2 specification. It records the readers' docstrings as
  they were when E2 was frozen and is never regenerated or edited (`tests/test_zz_e2r1.py` checks it).
- Review documents (`docs/stage-e/*-review.md`) describe each increment as it was at review.

When a reader's behaviour changes, update the page here, not the frozen spec.

| Page | Covers | Since |
|---|---|---|
| [temporal.md](temporal.md) | instants, empty intervals and open ends: what each says at a time t, and ordering | DI-33 (LABS-1.073) |
| [causal.md](causal.md) | when a causal claim crosses between a description and an occurrence (describes links), and the occurrence fields of effect claims and explanations | DI-28 (LABS-1.074) |
| [compatibility-notes.md](compatibility-notes.md) | intentional output and writer contract changes, for consumers of earlier revisions | LABS-1.075 |
