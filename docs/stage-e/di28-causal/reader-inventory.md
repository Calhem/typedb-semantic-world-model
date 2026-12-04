# DI-28 reader inventory (LABS-1.074 item 31)

Every reader that reads `describes` links, taken before the change at the DI-28 baseline `a74f71f`. Each is marked by
whether it performs **causal lifting**: crossing between a description and an occurrence to answer a causal question.
Only those are changed (item 30). The rest are listed so the boundary is explicit.

## The shared mechanism

Before DI-28 there were three link loaders, and all of them admitted **any usable positive link attestation**. None
used the link's canonical judgement, so a link disputed by an accepted denial still counted (D-CO-3):
- `_Memo.occurrences` (dynamics.py): description → occurrences, for one question;
- `WorldModel.occurrences_of` (dynamics.py): the same, without a memo;
- `WorldModel.descriptions` (model.py): occurrence → descriptions, through the occurrence's identity class.

DI-28 adds **one** judgement path, used by every causal reader:
- `_links(subject, side, t)`: the canonical records (`_contents`) of every visible `describes` content naming the
  subject;
- `link_state` / `link_report`: the record's state and its evidence;
- `_established_occurrences`: the occurrences a description has an ESTABLISHED link to.

No new judgement rule is introduced: a link is judged exactly like any other content.

## Readers

| Reader | Reads links through | Causal lifting? | DI-28 change |
|---|---|---|---|
| `causes_of` | `descriptions` (effect is an occurrence), `occurrences_of` with memo (effect is a description; `cause_occurrences`; effect occurrences) | **yes**: claims about another description of the happening are lifted | lift only through ESTABLISHED links, for the bridge **and** for a description cause (D-CO-1, D-CO-3); `lifted_via` cites every link used with its attestations (D-CO-2); `cause_occurrences`, `occurrences` and `applies` use established links only |
| `explain` | `_events_claiming` (`occurrences`), then `causes_of` on each initiating description and its occurrences | **yes**, through `causes_of` and the initiator's occurrences | inherits `causes_of`; the initiator's `occurrences` are established links only (shared mechanism, item 32). No DI-35 change: inclusion, timing (`occupied_end`) and claim judgement are unchanged |
| `changes` (explanations) | `_events_claiming` (`occurrences`) | **yes** (reports the occurrences an explaining event is about) | `occurrences` established only; SD-CAU-9: `occurrence_status` and `applies` added (judged at `t2`). Inclusion, attribution and timing unchanged (DI-35) |
| `effects_of` | none before DI-28 | no lifting; it reports claims about one description | SD-CAU-9: `occurrence_status` and `applies` added, from the description's established links at `t`. Claims and states unchanged (DI-35) |
| `occurrence_status` | `_contents(occurrence, describes, t)` | no: it lists the descriptions linked to an occurrence, each with its link's judgement | unchanged (it already reports the canonical judgement) |
| `occurrence` (`_event_roles`) | canonical record at each account's start | no: role resolution; compared accounts already need an ESTABLISHED link (ER-3) | unchanged |
| `occurrences_of` (public) | its own loader | no | unchanged. Used by `actions_of`, `organisation`, `laboratory`, `mechanical`, `qualities`, `agency` to list the occurrences of a description. **Observation:** it still admits a disputed link (the D-CO-3 pattern), but outside causal lifting; recorded for a later decision, not changed here |
| `descriptions` (public) | its own loader | no | unchanged; used by `process_steps`. The same observation as `occurrences_of` |
| `process_steps`, `actions_of`, `account_attestations` | `descriptions`, `occurrences_of`, `history` | no | unchanged |
| `before`, `interval` | event attestations only | no | unchanged (ordering is DI-36) |

## Valid time of a link

The plan ([di28-plan.md](../di33-instant/di28-plan.md) §2) proposed judging a link at the start of the description's
account, as `occurrence()` does. **Implemented: at the reader's `t`.** The reasons:
- the approved `causes_of` contract fixes `t` as "the valid time at which claims and occurrence statuses are judged";
- `occurrence_status` already judges `describes` at `t`, and `causes_of` takes occurrence statuses from it;
- the account start is undefined when the perspective has no usable account of the description. Lifting would then
  depend on accepting the account, which is a different question from accepting the link.

The difference from `occurrence()` is the open contract item D-OS-3. It is listed for the owner in the review.

## What DI-28 does not change

- DI-35: what `effects_of` counts as a change; `explain`'s inclusion and B-time; claim-time semantics.
- DI-36: ordering; D-33-D.
- DI-29: other provenance (for example, attestations on `changes` explanations).
- Writers: how links are written.
