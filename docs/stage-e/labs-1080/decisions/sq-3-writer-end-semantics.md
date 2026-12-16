# SQ-3: writer semantics for omitted, unknown and until-superseded ends

**Status: proposal (LABS-1.080 G). Nothing implemented.** Source: E3 review §6 SQ-3. Engineering audit EA-12.

## 1. Question

Every attestation records an end basis: `stated`, `unknown`, `until-superseded` or `instant` (`model.py:943-944`).
The domain writers give a default of "until superseded", but they recognise "no end" in two different ways:

| Guard | Writers | Effect of an explicit `end=None` |
|---|---|---|
| `if "end" not in attest` | `grant` (`agency.py:33`); `depend` (`model.py:2011`); `connect` (`mechanical.py:56`); `_until` in `organisation.py:72-75` (`employ`, `appoint`, `declare_exclusive`, `authorise`); `_until` in `laboratory.py:56-59` (`interpret`) | no default, so the end basis is **unknown** |
| `if attest.get("end") is None` (DI-37) | `describe_occurrence` (`dynamics.py:150`), `claim_effect` (`:164`), `claim_cause` (`:718`) | default, so the end basis is **until-superseded** |
| `if end is not None: attest["end"] = end` | `calibrate` (`laboratory.py:198-206`, end is a named parameter) | until-superseded |
| `until_superseded=end is None` (hard-coded) | `declare_existence` (`model.py:1840-1844`) | until-superseded. `unknown` **cannot be requested** |
| no default | generic `attest` (`model.py:904+`) | unknown |

The same call shape therefore writes different epistemic content depending on the writer. Which meaning should
omitted, `None` and "unknown" have?

## 2. Affected contracts and code

**Contracts:**
- `benchmark/e2/spec/reader-contracts.md` §0.2: the end bases, and how readers use them (`until-superseded` holds
  until a superseding claim; `unknown` gives UNKNOWN / `end_unknown` after the start).
- `docs/readers/compatibility-notes.md`: **CC-15**, the precedent for a "writer default" class of change, applied to
  new writes only.

**Decisions:**
- `docs/core-0.4/deferred-issues.md:864-881` (DI-37): "default `until_superseded` only when no end is given, as the
  other writers do".
- `docs/stage-e/di37-explicit-end/README.md`.

**Tests:** `tests/test_dynamics_explicit_end.py:69-75` pins `end=None` to mean until-superseded for the three dynamics
writers. No test pins the opposite for the other eight writers (checked with `grep -rn "end=None" tests`).

## 3. Counterexamples

Script: [sq3_end_default.py](sq3_end_default.py). Output: [sq3_end_default.out](sq3_end_default.out). It runs on a
disposable LAB database, which is deleted. The end basis is written under three call shapes: (a) no end, (b)
`end=None`, (c) `until_superseded=False`:

| Writer | (a) | (b) | (c) |
|---|---|---|---|
| grant, depend, connect, employ, appoint, authorise, declare_exclusive, interpret | until-superseded | **unknown** | unknown |
| calibrate, describe_occurrence, claim_cause, claim_effect | until-superseded | until-superseded | unknown |
| declare_existence | until-superseded | until-superseded | **refused**: `TypeError: … attest() got multiple values for keyword argument 'until_superseded'` |
| attest (generic) | unknown | unknown | unknown |

What a reader sees: a grant written as (a) or as (b), each alone in its own world, then
`capable(ann, weld, T20)`:
- (a) gives `established`, ASSERTED;
- (b) gives `not established`, UNKNOWN.

A caller who forwards an optional end (`end=maybe_end`) therefore silently downgrades a capability to UNKNOWN.

Corpus and callers: no production, evaluation or script caller passes an explicit `end=None` (grep over `src`,
`evaluation`, `scripts`). The E1/E2 loader never emits `end: None` (`evaluation/loader.py` `_interval`). The frozen
corpora are therefore unaffected by any choice below.

## 4. Proposed rule

**R-SQ3.** One helper, used by every writer (for example, `semantics.end_arguments(default)`):

1. **Omitted end and `end=None` mean the same thing:** the writer's documented default. That is `until-superseded` for
   every domain writer (they all document "or until superseded"), and `unknown` for the generic `attest`.
2. **Unknown is said explicitly**, with `until_superseded=False`. Optionally a clearer keyword can be added
   (`end_basis="unknown"`), accepted by every writer, `declare_existence` included.
3. **A stated end** (`end=...`) always means `stated`. **An instant** (`instant=True`) always means `instant`. Giving
   either together with `until_superseded=True` is refused, as now.
4. `declare_existence` accepts `until_superseded` (or `end_basis`), so "it exists from s, end unknown" can be written.
   This adds expressiveness and removes the `TypeError`.

Schema-level option (not recommended now): make `end-basis` a mandatory attribute (`@card(1..1)`, see D-2) with
`@values("stated","unknown","until-superseded","instant")`. This constrains what is stored, not what the writer
**means** by omission, so the writer rule is still needed.

## 5. Expected behavioural changes

- **Answers:** only for callers of the eight `"end" not in attest` writers that pass `end=None`. Their attestations
  become `until-superseded` instead of `unknown`, so `holds` / `capable` / `value_at` after the start become
  established instead of UNKNOWN. No E1 or E2 question, and no current caller, does this.
- **Tests:** none of the current tests would break. Add one parametrised test per writer (the DI-37 test pattern,
  extended to all thirteen domain writers and the three call shapes).
- **Contracts:** add a writer section to §0.2 ("omitted and None are the writer default; unknown is explicit"), and a
  CC entry of class "writer default", new writes only.

## 6. Migration and compatibility

- **No data migration.** Stored end bases are facts about what was written; they are not reinterpreted (as CC-15).
  Existing `unknown` records written through `end=None` stay unknown. They cannot be told apart from deliberate
  unknowns, which is exactly why the rule should be fixed before a public release.
- **API.** The change is backwards-compatible for every call that omits `end`. It differs only for explicit
  `end=None` on eight writers.

## 7. Recommendation and open points

**Recommendation:** adopt R-SQ3 (omitted = None = writer default; unknown explicit; one helper; `declare_existence`
can express unknown).
- It matches the DI-37 decision already taken for three writers.
- It removes a silent downgrade.
- It changes no frozen answer.

Owner decisions needed:
1. Should the explicit spelling be `until_superseded=False` (today's) or a new `end_basis=` keyword? The keyword is
   clearer and lets the same argument carry `instant`.
2. Should the generic `attest` keep `unknown` as its default? This is recommended: it is the honest default for a
   claim with no end, and changing it would change many fixture answers.
