# Corpus revision register (registered LABS-1.077)

Defects found in frozen E2 questions or gold. **Nothing here is applied.** The frozen corpus, its gold, the e2 and e2-r1
evaluators and every historical result stay unchanged (LABS-1.077 items 8-10). Each entry is for a future corpus
revision with its own review and freeze. Production semantics are never changed to satisfy an entry.

Classification (LABS-1.077 item 12): these are **corpus defects**, not production or evaluator defects.

| Id | Question | Frozen gold says | Its own justification says | Production (correct per the approved contract) | Effect on scoring |
|---|---|---|---|---|---|
| CR-1 | M-027 | `[attestation=d1].usable` is `true` | the denial d1 is "listed but not usable": `usable` requires polarity true (ME §2) | `usable` false for d1 | `incorrect` on that one field |
| CR-2 | M-027 | `required_conflict_evidence: ["d1"]` | d1 is "not required in any role" | d1 is listed in `measurements` with `polarity` False | `missing-conflict-evidence` under r1; under e2-r2's proposed "measurement denials" extraction the evidence part may be met, the field part (CR-1) is not |

**Found:** LABS-1.076 (review §3.2, §5), from the DI-26 gate. **Owner decision (LABS-1.077):** preserve the gold under r1
and r2; register both; resolve only in a separately reviewed corpus revision.

**What a revision would need:** an independent author and verifier re-deriving M-027's expected answer from the
contracts alone (as LABS-1.065), the revision's own freeze, and results reported beside the frozen ones, never instead
of them.
