# SQ-2: explicit temporal query modes, timeless versus at a time

**Status: proposal (LABS-1.080 G). Nothing implemented.** Source: E3 review §6 SQ-2. Engineering audit EA-10.

## 1. Question

The library has two ways of saying "judge this content without a valid time".

- **`TIMELESS`** (`<repo>/src/worldmodel/semantics.py:198-213`). A marker that is not a time. `verdict(a, TIMELESS)`
  returns the polarity and ignores the interval (`semantics.py:216-230`). `undecided` treats every accepted claim as
  begun (`judgement.py:172`). Comparing it with a time raises `TypeError`, so an interval filter cannot silently slip
  in. It implements SD-CAU-7.
- **`FAR`** (`<repo>/src/worldmodel/qualities.py:27`). A real instant, 2200-01-01, commented "judgement time for
  timeless link contents". `measurements` judges a record's `reports` and `produced` links at `t or FAR`
  (`qualities.py:226`, `:229`). Because FAR is a time, intervals **are** applied. An ended link reads as `denied`, and a
  link with an unknown end reads as `not established`.

Should the library have one explicit notion of query time, with named modes, and should FAR go?

## 2. Affected contracts and code

**Contracts:**
- `benchmark/e2/spec/reader-contracts.md` §0.11:
  - **SD-CAU-7** (line 228): "Timeless claims are judged independently of valid time; knowledge-time visibility,
    acceptance, perspective, world and supersession still apply".
  - **SD-MEA-1** (line 216): `t` in the measurement readers is valid time.
- Part C `measurements` §2, row `[*].records[*].report` (line 1230): "whether the `reports` claim is accepted"
  [E stage-c].
- `docs/readers/causal.md` "DI-35 35-A" and `docs/readers/compatibility-notes.md` CC-3: the precedent that turned
  causal claims timeless.

**Code using TIMELESS today:**
- `dynamics.py:238` (initiates/terminates);
- `:598` (the DI-39 listing of a description's links);
- `:675` (causal and effect claims);
- `:1015` (`causes`);
- `judgement.py:172`.

**Code using FAR:** `qualities.py:226`, `:229`. These are the only uses (`grep -n "2200\|9999\|FAR" src/worldmodel`).

**Implicit fourth mode: unjudged listing.** Some per-attestation listings never judge at all (`descriptions`,
`occurrences_of`; see SQ-1).

## 3. Counterexamples

Script: [sq2_timeless.py](sq2_timeless.py). Output: [sq2_timeless.out](sq2_timeless.out). It runs on a disposable
LAB database, which is deleted.

| Measurement | `report` at t=None (FAR) | at T15 | at T25 | under TIMELESS |
|---|---|---|---|---|
| m-a: its source ends the `reports` link at T20 | **denied** | accepted | denied | accepted |
| m-b: its source restates the link with no end (end basis `unknown`) | **not established** | not established | not established | accepted |

`semantics.verdict` on m-a's ended restatement: `verdict(rec, FAR)=False`, `verdict(rec, T15)=True`,
`verdict(rec, TIMELESS)=True`.

Here is what goes wrong:
- A caller who passes **no** time (the E2 questions pass none, because "questions pass no `t`", line 1216) gets an
  answer for the year 2200. That is an arbitrary instant that no contract names.
- The contract field means "is the claim accepted". FAR answers a different question: "does the claim still hold in
  2200".
- For an unknown end, FAR also answers "not established" even though every claim is accepted. That is the DI-35 defect
  pattern that CC-3 corrected for causal claims.

## 4. Proposed rule

**R-SQ2-1: an explicit time mode for every judgement.** The judgement core (`_contents` / `_records`, and in future the
native `judged` functions) takes one of these modes:

| Mode | Meaning | Interval use |
|---|---|---|
| `At(t)` | valid time t | intervals and end bases apply (half-open `[start, end)`) |
| `TIMELESS` | the content is judged by acceptance only (SD-CAU-7) | none. Polarity decides |
| `Unjudged` (listing only) | every visible attestation with its own judgement, no aggregate (DI-39 link fields) | n/a |

`t=None` in a public reader is never silently converted to an instant. Each reader's contract says which mode it uses
when no t is given. Today the readers with an optional t are:
- `measurements` / `compare_measurements` / `measurement_calibration`: SD-MEA-1, where t selects measurements;
- `occurrence`: no t.

**R-SQ2-2: link contents that the contracts define as "accepted" use TIMELESS.** Concretely:
- `measurements.records[*].report` and `.activities` are judged TIMELESS, whatever t is. A record's `reports` link is
  provenance, like a causal claim; it is not a state of the world at t.
- `FAR` is removed.
- A measurement **selected** by t is still selected by valid time (SD-MEA-1 unchanged).

**R-SQ2-3: no sentinel date anywhere** (library or native).
- A native judgement needs two functions, `judged_at($c,$w,$p,$k,$t)` and `judged_timeless($c,$w,$p,$k)`. Not one
  function fed a far-future literal.
- The native audit's prototypes use `FAR = 9999-01-01` for the **knowledge** time when `as_of` is None
  (`labs-1079/audit/nat-experiments/exp1_holds.py:89`). That is a different axis, "everything recorded so far", and it
  is acceptable there. Even so, a production version should express it as a function without the `$k` bound, or as
  the transaction's own snapshot, never as a magic date.

## 5. Expected behavioural changes

**Frozen corpus:**
- E2 sweep (`sq2_timeless.out`): every frozen E2 step that calls `measurements`, `compare_measurements` or
  `measurement_calibration` was checked. That is 50 question steps and 185 listed measurement records, comparing the
  reader's `report` label with the label under TIMELESS. **0 differences.**
- No E2 gold expects `report`.
- No E1 template reads it.

**Contract answers that would change:** only `records[*].report` (and `activities`) for a `reports` or `produced` link
that has an explicit end, or an end basis of `unknown`. Under R-SQ2-2 it becomes `accepted`, where today it is
`denied` / `not established` at t=None or after the end. The CC entry would be the measurement analogue of CC-3.

**Tests.** None found that pin a FAR-judged `report` (`grep -rn "report\"\]" tests`). This must be confirmed with the
full suite at implementation time.

## 6. Migration and compatibility

- **No data migration.** The behaviour is read-time only.
- **Public API.** Internal callers pass `TIMELESS` today. A public mode type (`At`, `TIMELESS`) would be additive.
  `t=None` keeps meaning whatever each reader's contract says.

## 7. Recommendation and open points

**Recommendation:** adopt R-SQ2-1 to R-SQ2-3.
- Remove FAR and judge `report` / `produced` TIMELESS (zero frozen-corpus change). Introduce the explicit mode type
  before B1 (the native judgement core), so the native functions are born with two entry points instead of a sentinel.
- Owner decision needed: is a record's `reports` link timeless content (like a causal claim, SD-CAU-7), or should it
  be judged at the **measurement's** valid time when t is given?
  - The second reading is also defensible: "did the source report it at the time it was measured".
  - The contract text "whether the `reports` claim is accepted" supports timeless.
- Open point: should `At(t)` carry an optional "closed end" flag? The current intervals are half-open by contract
  (`in_interval`), and no reader needs one today, so this is not proposed.
