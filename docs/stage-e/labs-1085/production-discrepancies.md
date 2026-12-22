# Production discrepancies found while building the native readers

Differences between production (Python, frozen at `5938b81` for E3) and what its own documentation or an independent
native reader says. **Nothing here changes production, a frozen evaluation or a comparison rule.** The harnesses compare
whole answers; a registered difference is still counted as different, and labelled with its id.

Classes: **defect** (production breaks its own documented contract), **representation** (the same facts, listed another
way), **quirk** (behaviour that follows from an implementation detail; native readers copy it).

| Id | Class | What production does | Native readers | Decision needed |
|---|---|---|---|---|
| **PD-1** | **representation**, probably a defect; the owner decides | `holds` lists the same attested constraint twice in `constraint_support` | `holds` lists it once: **differs** | yes, see below |
| PD-2 | quirk | A timeless question to `value_at`, `value_of` or `facts_about` fails with `TypeError: unsupported parameter type`, but only when a name of the subject plays a role in some stored content of the type; else it answers | copied | no |

## PD-1: one exclusive-office entry listed twice
**When.** All of these hold:
- one question matches several statements that decide (a type and its subtype with the same players);
- one of them holds but is in conflict under an attested constraint, here an exclusive office held by two people;
- the caller reads `Answer.constraint_support`.

**Smallest world found** (`denied-and-conflict` in `native/b2/harness/b23_edges.py`): one person is denied to be
classified as foreman at the mill, and is said to hold that office; a second person is said to hold it too; and the
office is said to be exclusive. Question: is the first person classified as foreman at the mill?

**What differs.** Production's `constraint_support` has two identical entries for the one constraint. Status, truth
value, support, conflicts, evidence and alternatives are the same. 2 of the 558 edge questions show it; none of the
8,974 recorded `holds` questions does.

**Cause (from the code).** `model.py` `_combined` collects the records that are disputed and the records whose value is
true, then joins the two lists. A record in conflict is both: its judgement is DISPUTED and its value is True. It enters
twice. Support, conflicts and attestations are joined by id, so the repetition disappears there; constraints are joined
as a plain list, so it stays.

**Why it is not simply called a defect.** `_constraint_support` documents "one entry per attested constraint the record
applies", which two entries break. But no evaluation covers the case, and nothing in the answer is false.

**Impact.** A caller that counts the entries, or shows them, reports one constraint as two. No decision changes.

**Native readers today.** `holds` lists the entry once. `judgement` copies production's repetition in its `constraints`,
because its comparison is with that record. The two native readers therefore differ from each other in this one case.

**Options for the owner.**
1. Correct production after E3 (join constraints by identity in `_combined`), then remove the copy in native
   `judgement`. Recommended.
2. Declare the repetition part of the contract, and copy it in native `holds`.
