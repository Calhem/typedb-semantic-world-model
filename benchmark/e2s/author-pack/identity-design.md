# Identity design (approved text, for authors)

The approved semantics of contextually established identity: decisions ID-1 to ID-9 as worded at the decision gate,
the terms they use, and the approved elaboration of ID-3 and ID-5. Where this text and the reader contracts' §0.11
seem to differ, §0.11 governs.

## Terms
- **Stated names:** the two ids a same-as attestation names, as written.
- **Identity link:** the same-as content for one unordered pair of stated names.
- **Link judgement:** the canonical judgement of one identity link in a context, computed by its stated names.
- **Identity class:** the names the perspective takes as one thing in a context.
- **Context:** (world, knowledge time `as_of`, perspective). Identity does not depend on valid time.

## Decisions (exact wording)
- **ID-1.** An identity link is judged by its stated names with the canonical polarity layer, never through identity.
- **ID-2.** Two names are one thing only where a link between them is ESTABLISHED in the context; disputed, denied,
  pending, unknown and contextually inapplicable links join nothing.
- **ID-3.** Identity is timeless: valid time does not enter; stated intervals on same-as are ignored, and new same-as
  attestations with an interval are refused.
- **ID-4.** Identity classes are the connected components of established links.
- **ID-5.** A component containing two names whose own link is disputed or denied is not merged at all, and the
  conflict is reported.
- **ID-6.** The nearest world decides each link; a variant's denial or stipulated link applies in it and its
  descendants only.
- **ID-7.** Identity is per perspective and knowledge time.
- **ID-8.** Every reader uses this identity and selects contents by the subject's class, except frame chains and
  `parts_in_database`.
- **ID-9.** `occurrence()` gives one view for every name of an occurrence, with additive `aliases` and `identity`
  fields.
- ID-10 (`descriptions()` listing by the describes link's judgement) is optional and **not** approved: do not expect it.

## ID-3: identity is timeless
Identity is decided once per context, the same for every valid time `t`. Why not a time-indexed identity: every
content class is keyed by canonical names. If two names were one thing at noon and two things at one o'clock, the same
attestation would belong to different contents at different times, and contents could not be compared across time.
"These records named one thing during a period" is a different relation (a register mapping, a role holding), not
`same-as`.

## ID-4: transitivity
r1~r2 and r2~r3 established make r1, r2 and r3 one class, although no attestation names r1 with r3. A link that is not
established breaks the chain.

## ID-5: conflicting evidence inside a class
A component is **in conflict** when two of its members are the stated names of a link whose judgement is DISPUTED or
NOT_HOLDING by denial (the evidence explicitly says they are *not* one thing, or is split on it), while established
links connect them through other names. Example: s1~s2 and s2~s3 established, s1 ≠ s3 denied and accepted.

A component in conflict is **not merged at all**: each of its names is its own class, and `identity()` reports the
conflict (the names, the established links, and the denying or disputed links, each with its evidence). Answers about
those names are computed as if no link existed among them, and where two of those names are different players of a
single-valued role the role becomes DISPUTED, never silently one player (s1 and s2, whose own link is established, are
not merged either). This rule is conservative, deterministic and independent of the order links are read in.

## What answers report
`occurrence()` has the additive `aliases` and `identity` fields, and `identity()`'s result lists `conflicts` and
`links` (the established links with their support). Answers that compared players under identity cite their own
support; the identity links they relied on are listed by `identity()` and `occurrence()`, not added to every answer's
evidence.
