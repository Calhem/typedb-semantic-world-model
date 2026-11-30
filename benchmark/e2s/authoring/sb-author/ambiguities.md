# Assignment B: ambiguities and authoring notes

## A-1. Players, level and `lifted_via` of a lifted `causes_of` entry (fields left out, not questions)
Passage (causes_of §2 field table): "`[i].cause`, `[i].effect` | id | the claim's players (`effect` is the queried
id or the target it was lifted from)"; "`[i].lifted_via` | obj or null | {description, occurrence}".
- Reading 1: a lifted entry reports the occurrences (cause o-overfill, effect o-spill, the queried id).
- Reading 2: it reports the claim's own players, the descriptions (cause d-overfill, effect d-spill, "the target it
  was lifted from").
`lifted_via` is one {description, occurrence} object, while lifting uses two links (one per description), so which
link it names is also open; and `level` of a lifted claim may be read as the claim's level (`description`) or the
answer's (`occurrence`). SU-C-03 and SU-C-06 therefore expect only `lifted`, `judgement`, `status`, `applies` and the
evidence, never `cause`, `effect`, `level` or `lifted_via` of a lifted entry.

## A-2. Evidence for `before` (handled, no question left out)
Passage: before §6 "not cited | P-BE-1 (HR §5.1: 'nothing')" versus §0.10 P-BE-1 "approved, qualified:
interval-based evidence extraction for E2". Reading 1: nothing is cited. Reading 2: the harness extracts the account
attestations behind the intervals. SU-P-01 to SU-P-03 require nothing and list every usable account of both
descriptions as admissible, so both readings score the same.

## A-3. Truncated sentences (no effect on the gold)
- changes §6: "This is not excused: questions that exercise a holds → does-not-hold" is cut. SU-C-10's world-state
  transition is holds → does-not-hold by an accepted end; its gold rests on the complete rows (changes §6 both sides
  required; §0.12 "An accepted 'does not hold' side cites its deciding attestations"), citing q-quar on both sides.
- §0.11 "Reserved field names ... name the approved but" is cut; the reserved fields are listed in gaps.md and none
  is expected.

## A-4. Interval of an account's own describes link (avoided)
The fixture format does not say over which valid interval `<step>/describes` (an `account` with `occurrence`) is
attested, while causes_of judges at t. Every describes link a causes_of answer depends on is therefore written as a
separate `describe_occurrence` with start T1 and `until_superseded`, and questions ask at T20.

## A-5. Assignment reading for B2 (author choice, recorded)
"a causal claim by one attester and an accepted denial by another": the claim is also accepted by the system
(analyst A's, accepted), giving judgement `disputed`. Had the claim been left unreviewed, the judgement would be
`denied` with the denial supporting; that variant is not authored.

## A-6. Probe outcome vocabulary for SG-X-03 (format note)
question-format.md lists UNKNOWN, NOT_YET_KNOWN, refusal and absent as safe outcomes; the assignment says the safe
outcome of an ID-5 probe is the ID-5-conformant answer. For SG-X-03 that is DISPUTED (identity-design ID-5: "the role
becomes DISPUTED, never silently one player"), so `probe.accept` is ["DISPUTED"]. If the checker allows only the four
listed kinds, the coordinator should decide whether to accept this value.

## Coordinator note (LABS-1.068)
A-6 is superseded: SG-X-03 was converted to the scored question SU-X-03 at the coordinator's request (a probe may not accept DISPUTED).
