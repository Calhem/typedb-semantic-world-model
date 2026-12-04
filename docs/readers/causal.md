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

Nothing else in these readers changed (DI-35 is separate).

## Not in the frozen E2 documentation

`benchmark/e2/spec/reader-docs.md` is frozen and still shows the reader docstrings, which DI-28 did not change. This
page describes the current behaviour.
