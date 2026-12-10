# Stage E3 preparation (LABS-1.078 items 105-121)

**Status: preparation only.** No E3 refactoring, optimisation, schema redesign or migration was done, and Stage F has
not begun. The programme is [../labs-1077/stage-e3-programme.md](../labs-1077/stage-e3-programme.md). This record adds
the owner's latency decision, three registered investigations, a measured baseline and the E3-A reviewer brief
([e3a-reviewer-brief.md](e3a-reviewer-brief.md)).

## 1. Latency costs accepted for E2 (item 105)

The owner accepted both measured costs for E2 (LABS-1.078). Neither changes a threshold: the E2-D6 criterion remains
a selective p95 under 1000 ms, with a 5 s hard budget.

| Change | Measure (alternating A/B, three rounds, 192 scored questions) | Accepted |
|---|---|---|
| DI-39 | E2 selective p95 317 → 427 ms, max 816 → 999 ms. Concentrated in M (250 → 389), P (174 → 248) and X (454 → 629), the readers whose listings now judge every link | yes, for E2 |
| DI-29 | E2 selective p95 396 → 410 ms, p50 unchanged; no family beyond run-to-run noise | yes, for E2 |

## 2. Investigations registered for E3

| Id | Priority | Investigation | Origin |
|---|---|---|---|
| **E3-INV-1** | **high** | DI-39 performance and native execution. The listing readers judge every context-visible describes link per answer in Python. Investigate whether the link judgement (DI-28 states: established, disputed, missing) can be computed by the database, as a TypeQL function or schema-level rule over `describes` attestations, acceptance and validity, and whether the per-account timing of 39-B can be pushed into queries. Measure against the A/B above | LABS-1.077 §2.3; this record §1 |
| **E3-INV-2** | lower | DI-29 performance. The provenance fields are assembled in Python from records the readers already fetch. Confirm the cost stays within noise as data grows, and whether the side sets (`for`/`against`) can come from the queries that decide the status | LABS-1.077 §3.6 |
| **E3-INV-3** | medium | Data contracts and type safety (the 29-D incident). DI-29 29-D indexed `e["sides"]` on frame edges, a key that only database-built edges carry. The resolver's existing input, synthetic edges in the LABS-1.008 tests, has no such key, so the change broke 7 existing tests in every configuration. The four-configuration suite caught it before merge. Investigate explicit internal data contracts (typed records, e.g. dataclasses or `TypedDict`s with required and optional fields) for the dictionaries passed between readers, the resolver, the judgement layer and the evaluators, and a static checker that would have reported the missing key | LABS-1.077 §3.3; `labs-1077/di29-run1-finding.md` |

These are inputs to E3-A, not approved changes. Each is decided by the owner after the audit.

## 3. Preliminary quantitative baseline (items 109-113)

Measured read-only on main at `3810813`: the integrated DI-29 revision, whose production code is identical to
`7249684`. Full tables: [e3-baseline.md](e3-baseline.md), raw figures in `e3-baseline.json`, generator `e3_baseline.py`
(method and definitions in its header).

| Measure | Value |
|---|---|
| Production Python (`src/worldmodel`, 28 files, example worlds excluded) | 6,633 code lines, 1,618 docstring lines, 502 functions |
| Functions with cyclomatic complexity > 10 / > 20 | 92 / 30 |
| Highest complexity | `dynamics.changes` 140, `dynamics._event_roles` 106, `schema_export.attribution.attribute` 84, `physical.where` 56, `compatibility.assess` 50, `model._question` 46 |
| TypeQL in schema files (`schema/**/*.tql`, 19 files) | 238 lines excluding comments and blank lines; 2 functions (`parts_in`, `frames_linked`) |
| TypeQL embedded in Python string literals | 110 literals, 198 lines, 45 of them in `model.py` |
| Example worlds (Python, reported apart) | 5 files, 633 code lines |
| Public interface | 57 readers, 45 writers, 30 administration and introspection methods (inventory in `e3-baseline.md`) |

**Readers by implementation module:**
- `model.py` 18 (holds, value_at, value_of, exists, facts_about, judgement, identity, history, parts, occurrence, …);
- `dynamics.py` 13 (causes_of, effects_of, explain, changes, before, interval, occurrence_status, …);
- `physical.py` 8 (where, poses, transform_between, frame_info, composition, …);
- `agency.py` 5;
- `qualities.py` 2 (measurements, compare_measurements);
- profile functions 11: mechanical 2, organisation 5, laboratory 4.

**Writers by module:** `model.py` 20, profile functions 11, `dynamics.py` 4, `physical.py` 3, `qualities.py` 3,
`agency.py` 2, `profiles.py` 2.

**What the numbers show.** The semantics live almost entirely in Python: judgement, identity, temporal reasoning,
constraint application, causal lifting, spatial chains and measurement comparison. TypeQL holds the vocabulary and two
traversal functions. The numbers describe where the logic is; they are not targets (item 119).

**Measurement limitations:**
- Line counts are of non-blank, non-comment tokens; docstrings are counted apart.
- The schema files put several declarations on one line, so their 238 lines understate the schema's size. TypeDB's own
  `schema()` text of the same full schema is 520 lines (`schema-export/`).
- Embedded TypeQL is detected heuristically: string literals with a TypeQL clause keyword and `isa` or a variable. Queries
  assembled from fragments across several literals or helpers may be counted in pieces or missed.
- Cyclomatic complexity is McCabe's count computed with Python's `ast`, not a third-party tool. It is comparable within
  this baseline, not necessarily with other tools' figures.
- The reader/writer classification is by call graph (`self.operation`, or a call to a writer). A method that writes only
  through a helper outside the mixins would be misclassified; none was found by inspection of the profile functions.

## 4. Static-analysis tools (item 112)

| Tool | State in the project | Limitation |
|---|---|---|
| ruff | not installed, not configured. A stray `.ruff_cache` and `# noqa` markers show it was run ad hoc | no agreed rule set, not part of the checks |
| mypy / pyright | not installed, not configured; the code has few type annotations | would not catch the 29-D class of error without typed records (E3-INV-3) |
| radon / lizard (complexity) | not installed | this baseline uses an `ast` implementation of McCabe's count |
| pytest (the four-configuration suite) | the established check | finds behavioural breaks (it caught 29-D) but not missing contracts in advance |
| `scripts/wm_exclusive.py`, freezes, regression attribution | project-specific | semantic regression only; no code-quality signal |

Choosing and configuring tools is an E3-A recommendation, not done here (item 120).

## 5. E3-A brief (items 114-118)

[e3a-reviewer-brief.md](e3a-reviewer-brief.md): the independent, read-only audit. Its primary objective is to maximise
native TypeDB implementation of USWM semantics. It requires concrete evidence for any claim that a capability cannot
be implemented natively, and includes a proposed Python-independent execution test.
