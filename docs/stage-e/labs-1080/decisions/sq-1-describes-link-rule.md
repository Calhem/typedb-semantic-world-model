# SQ-1: one rule for "does description D describe occurrence O"

**Status: proposal (LABS-1.080 G). Nothing implemented.** Source: E3 review §6 SQ-1; engineering audit EA-9.

## 1. Question

The library decides whether a description D describes an occurrence O in two ways:

- **Per-attestation rule.** D describes O if **any single** visible `describes(D, O)` attestation is positive and
  usable for the perspective (`a.polarity and usable(a, perspective, as_of)`). This rule ignores:
  - valid time;
  - accepted denials;
  - nearer-world precedence.
- **Canonical rule (DI-28).** The canonical record of the content `describes(D, O)` is judged like any other content
  (world lineage, acceptance, supersession, polarity, valid time t). Its state is one of `established`, `disputed`,
  `denied`, `not in effect`, and so on. Only `established` lifts.

Should the canonical rule govern every such decision, and must any answers change?

## 2. Where the two rules are used

**Per-attestation rule.** Four sites, all in core listings:

| Site | Code | Used by |
|---|---|---|
| `descriptions(world, o)` | `<repo>/src/worldmodel/model.py:1776-1783` | `process_steps` (`dynamics.py:1114`): its `descriptions`, `start`/`end`, the listing order, `kinds`, `actors`, `usable_accounts`. Also `occurrence()` when `SCOPE_OCCURRENCE` is False (`model.py:1820`) |
| `occurrence()` O-3 path | `model.py:1813-1815` | `occurrence()['descriptions']` and `participants` |
| `_Memo.occurrences` | `dynamics.py:107-117` | `occurrences_of(..., _memo=)`. No current caller passes a memo |
| `occurrences_of(world, d)` | `dynamics.py:694-700` | `actions_of` (`dynamics.py:1143`), `measurements` (`qualities.py:238`, the activity's `occurrences`) |

**Canonical rule.** These are the sites:

| Site | Code |
|---|---|
| `link_state` | `dynamics.py:29-60` |
| `_links` (canonical records through `_contents`, identity class included) | `dynamics.py:560-572` |
| `describes_link` | `dynamics.py:574-585` |
| `_established_occurrences` | `dynamics.py:587-590` |
| `_description_links` (DI-39 listing fields) | `dynamics.py:593-605` |
| `_occurrence_entries` (every profile reader: `check_action` `agency.py:136`, `replacement` `mechanical.py:117`, sampling `laboratory.py:103`, `official_act` `organisation.py:254`) | `dynamics.py:607-640` |
| the compared accounts of `occurrence()` (ER-3, judged at the account's start) | `dynamics.py:806-818` |

**Out of scope.** `account_state` (`dynamics.py:119-125`) and `_admissible_accounts` (`dynamics.py:186-197`) also use
"positive and usable". There it applies to the description's **own** occurrence attestation (an account), not to the
describes link. SD-CAU-10 fixes that rule for accounts, and it is not part of SQ-1.

## 3. Affected contracts

**`benchmark/e2/spec/reader-contracts.md`:**
- Part A `occurrence`:
  - §2 row `descriptions`: "descriptions with a usable describes link", [E] v0.2 §3.2; ER-5 "(unchanged)";
  - §3 compared accounts (ER-3): describes link ESTABLISHED at the account's start;
  - §6 `descriptions`: "not cited";
  - local item **D-OC-2**, which already records that "`descriptions` uses usable links, while `accounts` uses
    ESTABLISHED canonical records".
- Part D `process_steps`:
  - §2 row `[i].descriptions`: "descriptions the perspective accepts as describing the step", [E] V02 §3.2; [D] D-PS-4;
  - §2 rows `[i].start`, `[i].end`;
  - §5 order, by interval start.
- Part C `measurements` §2: the `records[*].activities[*]` row. `occurrences` is not a contract field.
- Shared Stage B rules (Part D preamble): the four distinctions.

**`docs/readers/causal.md`, "Describes links":** "judged like any other content … only established lifts".

**Owner decisions:**
- LABS-1.077 items 16 and 20 (`docs/stage-e/labs-1077/decisions-labs-1077.md`):
  - listings report context-visible links with their canonical judgement;
  - a reader that draws a conclusion from a link requires ESTABLISHED.
- The DI-39 merge kept the **membership** of the core listings frozen and added link fields. This is pinned by
  `tests/test_zz_di39_listings.py:155-163` ("the frozen contract: usable positive links") and `:161-163`.
- DI-39 in `docs/core-0.4/deferred-issues.md:895-920`: "a listing is not a causal conclusion, so reporting a disputed
  link with its state may be preferable to hiding it".

## 4. Counterexamples on the current library

Script: [sq1_describes_rules.py](sq1_describes_rules.py). Output: [sq1_describes_rules.out](sq1_describes_rules.out).
It runs on a disposable LAB database, which is deleted. The question time is t = T15.

| Case | Per-attestation answer | Canonical state at T15 | Canonical, timeless |
|---|---|---|---|
| d-dis → o-dis: asserted, and an accepted denial | `descriptions(o-dis)` = [d-dis, d-dis2]; `occurrences_of(d-dis)` = [o-dis] | **disputed** | disputed |
| d-end → o-end: explicit end T5 (DI-37) | listed | **not in effect** | established |
| d-late → o-late: starts T20 | listed | **not in effect** | established |
| d-var → o-var in variant h, where h stipulates a denial of the inherited link | `descriptions` and `occurrences_of` list it in h | **denied** (the nearer world decides) | denied |
| d-ok → o-ok (control) | listed | established | established |

The two rules also disagree inside a single answer:
- `occurrence('w','o-dis')`:
  - `descriptions` = [d-dis, d-dis2];
  - `accounts` gives d-dis `describes` = `disputed`, so d-dis is not compared.
- `occurrence('h','o-var')`: `descriptions` = [d-var], while the link is denied in h.
- `process_steps('w','P',T15)` lists:
  - o-dis **first**, with start T5. That start comes from d-dis, whose link the same entry reports as `disputed` in
    `description_links`;
  - o-end and o-late with dated starts, while their links are `not in effect`.
- `actions_of`: `occurrences` = [o-dis], while `occurrence_links` says `disputed`.

The script also emulates the listing order without changing the library. With `descriptions` restricted to
ESTABLISHED links:
- **at t (A1):** o-var, o-ok, o-dis (start T12, from d-dis2), then o-end and o-late undated;
- **timeless (A2):** o-end, o-late, o-var, o-ok, o-dis.

## 5. Proposed rule

**R-SQ1.** One predicate decides whether D describes O: the canonical record of `describes(D, O)` (`link_state`). It
is judged in the reader's context (world lineage, knowledge time, perspective, identity class of O) and in one of two
time modes (see SQ-2):
- at the reader's valid time t, when the reader has one;
- **timeless** when it has none (`occurrence`, `occurrences_of`, `descriptions`).

Every place that today asks "is there a usable positive attestation" asks `link_state(...) == "established"` instead.

What each reader is offered under R-SQ1:

| Reader / field | Today | Proposed |
|---|---|---|
| `occurrence().descriptions`, `descriptions()` | any usable positive link attestation | links ESTABLISHED (timeless) |
| `occurrences_of()`, `actions_of().occurrences`, `measurements ... activities[*].occurrences` | same | ESTABLISHED (timeless). Readers with a t (`measurements(t)`) may use t |
| `process_steps().[i].descriptions`, and through them `start`, `end`, order, `kinds`, `actors`, `usable_accounts` | same | ESTABLISHED **at t** (option A1): the reader already judges membership and `description_links` at t |
| `description_links`, `occurrence_links`, `link` (DI-39) | canonical | unchanged |

The membership fields stay **listings**, not conclusions. A disputed or not-in-effect link is still visible with its
state in the DI-39 link fields. The only thing that changes is that the bare membership lists stop counting it.

**Single implementation.** One function, `describes_links(world, subject, side, when, as_of, perspective)`, returns
canonical records. This is today's `_links`. The four per-attestation sites become thin projections of it, so the
`describes` load in `occurrence()` (`model.py:1813`) and in `occurrences_of` goes away.

**Native shape** (B4). One schema function `wm_link_state(d, o, w, p, k, t)` and its timeless twin. That is the same
shape as the audit's `judged`/`judged_l` (`labs-1079/audit/nat-experiments/exp1_holds.py:77`), specialised to
`describes`, with no Python rule left.

## 6. Expected behavioural changes

**Frozen corpus.** Script: [sq1_corpus_sweep.py](sq1_corpus_sweep.py). Output:
[sq1_corpus_sweep.out](sq1_corpus_sweep.out) and [sq1_corpus_sweep_e1.out](sq1_corpus_sweep_e1.out).
- **E2.** Every frozen question step that calls `process_steps` or `occurrence` (35 steps, in 4 scenarios) was
  re-evaluated under A1 (at t) and A2 (timeless). In addition, every (world, occurrence) named by a describes step in
  the 5 E2 fixtures with describes links was compared.
  - **0 differences.** No E2 or e2s question changes.
  - The only gold that reads `descriptions` is P-019 (`[occurrence=u3].descriptions = []`), and it is unchanged.
- **E1.**
  - The `event_role` template reads `roles` (compared accounts, already canonical), never `descriptions` or
    `participants`.
  - The fixture-wide check over the 10 E1 fixtures with describes links gives 0 differences.
  - E1 original 267/272 and revised 272/272 are unchanged.

**Tests that pin today's membership and would be updated by an approved change:**
- `tests/test_zz_di39_listings.py:155-163`: `occurrences_of("w","a-x") == ["o-x"]` for a disputed link, and
  `actions_of` `occurrences == ["o-x"]`;
- any test asserting `descriptions` over a disputed, ended, late or variant-denied link. This must be inventoried at
  implementation time with the four-configuration suite.

**Contracts.** These are the edits an implementation increment would make:
- `occurrence` §2 `descriptions` becomes "descriptions with an ESTABLISHED describes link (canonical, timeless)", and
  D-OC-2 is closed;
- `process_steps` §2 `[i].descriptions` becomes "… ESTABLISHED at t".

These are semantic corrections. The compatibility note would be a CC-entry "membership now canonical; disputed, ended,
late and variant-denied links are listed only in the link fields".

**Profile readers.** Unchanged: they already use `_occurrence_entries`.

## 7. Migration and compatibility

- **No data migration.** The rule is evaluated at read time. Retained databases are read the same way.
- **Consumers.** Callers that use `descriptions()` or `occurrences_of()` as "anything anyone accepted" lose the
  disputed, ended and variant-denied members. To keep that listing, they should read the DI-39 link fields, which
  already carry every visible link with its state.
- **Performance.** Neutral to positive. The canonical records are already loaded for the DI-39 fields in the same
  readers (`process_steps` and `actions_of` load both today), so one load serves both.

## 8. Recommendation and open points

**Recommendation:** adopt R-SQ1, with A1 for `process_steps` and timeless for readers with no t.

Rationale:
- It removes the last per-attestation link rule, so DI-39's defect pattern (a disputed link counted as membership)
  disappears.
- It makes `occurrence()` internally consistent (D-OC-2).
- It changes no frozen E1 or E2 answer.
- It is a prerequisite for a single native `wm_link_state` (B4).

Because it changes a membership the owner froze at DI-39, it needs an explicit owner decision and a CC entry.

**Owner decisions needed:**
1. Approve R-SQ1, or keep the membership rule and only rename it (`asserted_links`: "some accepted positive claim
   exists") as a second, explicitly named predicate computed from the same canonical record. The rename removes the
   duplicate loader but keeps two meanings.
2. Should readers with no t judge timelessly (A2), or should they take a time? `occurrence()` has none by contract (§1
   "There is no valid time").
3. `process_steps`: should a step whose only description link is not in effect at t keep its dated start?
   - Under A1 it becomes undated. Under D-PS-2 an undated step is then sorted by the latest dated start.
   - Should the order rule be revisited at the same time?
