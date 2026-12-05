# Causal applicability: what the causal readers do now (DI-28)

Inventory and reasons: [reader-inventory.md](../stage-e/di28-causal/reader-inventory.md).

## Describes links

A link "description D describes occurrence O" is judged like any other content: its canonical judgement for the world,
perspective and knowledge time, at the reader's valid time `t`. `describes_link(world, D, O, t, as_of, perspective)`
reports its state:

| State | Meaning | Lifts? |
|---|---|---|
| established | accepted, undisputed, in effect at t | **yes** |
| missing | nothing about the pair is visible in this context. A link recorded later, in another world or invisible to the perspective is missing here by design | no |
| denied | an accepted denial decides it | no |
| disputed | an accepted assertion against an accepted denial | no |
| unreviewed | only unreviewed attestations | no |
| not accepted | only rejected, retracted or superseded attestations | no |
| not in effect | accepted, but its valid time does not cover t | no |
| not established | anything else undecided at t | no |

Every state but "established" says nothing about whether one happening caused another.

## `causes_of(world, effect, t, …)`

- **Direct claims** about the queried id are listed as before (lifted False).
- **A lifted claim** (stated about another description of the happening) is listed only when:
  - the link between the queried id and the claim's effect is established, and
  - when the claim's cause is a description, that description has an established link.

  Otherwise the claim gives no entry for this question. It is not a negative answer, and it is still listed, unchanged,
  when the question is about its own effect description.
- `lifted_via` cites every link used, effect side first:
  `[{side, description, occurrence, state, judgement, status, support, attestations}]`. `support` is the
  attestations the link rests on, and they are never the claim's own.
- `cause_occurrences`, `occurrences` and `applies` count established links only.

## `effects_of` and `changes`

Each `effects_of` entry and each `changes` explanation also carries:
- `occurrence_status`: {occurrence: status} for the occurrences its event has an established link to (`effects_of` at
  `t`, `changes` at `t2`);
- `applies`: False if one is denied, None if one is disputed, True otherwise.

## DI-35 (LABS-1.075)

**35-A: claims are judged without a timestamp** (SD-CAU-7). A causal or effect claim is timeless content: `causes_of`,
`effects_of`, `explain` and the `changes` explanations judge it by its acceptance (support, perspective, knowledge time,
supersession, world), never by whether t falls inside its attestation interval. Its describes links are still judged at
t (D-OS-3). `changes` refuses t1 > t2 (`ValueError`) and answers t1 = t2 with no transitions (SD-CAU-8).

**35-B: `effects_of` `accepted_change` comes from `changes`** (SD-CAU-1, SD-CAU-6). The change is the canonical
world-state transition of the claimed outcome, as `changes` reports it, from just before the event's earliest start to
t. `accepted_change` is True only if such a transition is a **world-state** transition (accepted to accepted, including
A, then no information, then B different from A), its window is no earlier than the event's start, it is **timing
consistent** (the event certainly started by the transition's earliest time) and it is complete by t. Not counted: no
information to held (a judgement change), a move into or out of a dispute, an outcome already established before the
event, a transition whose window overlaps the event's start (unresolved). A delayed effect counts.

Each entry also carries `transitions` (additive): for each such transition of the outcome, its `category`, `window`,
`within`, `timing`, `attribution` (`unique`, `ambiguous`, or null when this event's claim is not an accepted
explanation of it) and `explained_by` (every event with an accepted claim that explains it). Three things stay
independent: the outcome changed (`accepted_change`), the claim is accepted (`claim`), and this event caused the change
(never concluded; with competing initiators each sees the same transition and `explained_by` lists both).

Each entry also carries `attribution` (additive; SD-CAU-1's reserved entry field): `unique` if this event's accepted
claim fits one activation of the outcome, `ambiguous` if it fits several, null if it explains no reported transition.

`state.before` and `state.after` (the judged states at the event's start and end) are unchanged.

**35-C: which events `explain` lists** (SD-CAU-2 (c)). `initiated_by` lists only **accepted** initiates claims. B-time
inclusion: an event is excluded only if its accepted occurrence certainly starts after t (its start's earliest time is
later than t); simultaneity is allowed, and an event still running at t is kept. (Until LABS-1.075 an event was listed
only if its representative account had certainly ended by t, and claims of every judgement were listed.) Each listed
event carries `timing` (additive): `consistent` if its accepted occurrence certainly started by t; `unresolved` if the
start is uncertain around t or the event has no account the perspective can use. An unreviewed or rejected account's
times are never used: such an event is kept as `unresolved`, not placed by the unaccepted time. An unreviewed claim is
not an explanation; an accepted claim whose event's account is unreviewed is one. B-time decides inclusion only; it is
not strict precedence (`before`, SD-CAU-5). Transitional until DI-36 36-B: the start is the representative account's.

**35-C: `alternatives`** (SD-CAU-2 (c), OD-4). `explain` also returns `alternatives` (additive): the initiates claims
that are not accepted (unreviewed, disputed, denied, rejected, retracted), each with its actual `claim` judgement,
`claim_status`, `claimed_by` and `timing`, under the same B-time rule, and only those the reader's context sees (world,
knowledge time, perspective). They are never explanations: an event is in `initiated_by` or in `alternatives`, never
both, and no causal claims are gathered for an alternative. In a hypothetical world a statement is a stipulation, so a
claim made there is accepted (STIPULATED) and is an explanation.

## Not in the frozen E2 documentation

`benchmark/e2/spec/reader-docs.md` is frozen and still shows the reader docstrings, which DI-28 did not change. This
page describes the current behaviour.
