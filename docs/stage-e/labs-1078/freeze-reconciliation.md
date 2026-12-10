# Freeze reconciliation (LABS-1.078 items 1-6)

**Finding: a verification-procedure issue arising from historical revisions. There is no frozen-content discrepancy,
and no frozen file or manifest was changed to reconcile it.**

## The report

Verifying the five E2 evaluation freezes against the checkout of main (`c772d43`) gives:

| Freeze | Manifest | Against the checkout |
|---|---|---|
| original (LABS-1.065) | `benchmark/e2/FREEZE.json` | **fails**: 18 files differ (7 fixtures, 3 question files, the reader contracts, 7 evaluator files) |
| clarified (LABS-1.067) | `benchmark/e2/FREEZE-clarified.json` | **fails**: 8 files differ (3 question files, the reader contracts, 4 evaluator files) |
| final (LABS-1.068) | `benchmark/e2/FREEZE-final.json` | passes |
| supplemental e2s (LABS-1.068) | `benchmark/e2s/FREEZE.json` | passes |
| r1 (LABS-1.072) | `benchmark/e2/FREEZE-r1.json` | passes |

Every gate in this programme verified final, e2s and r1 only (`gate.sh`), which is why the gates passed while a
five-freeze check reports three.

## Why the original and clarified freezes fail

They are historical freezes. Each fixes the corpus as it stood at its own revision. The approved clarification
programmes then changed some of those files, and recorded the changes:
- **LABS-1.067** (`267addd`, `91fc128`): the approved clarifications (`benchmark/e2/clarified/corpus-changes.jsonl`),
  which the clarified freeze then fixed.
- **LABS-1.068** (`0472e57`, `2809874`): the final clarifications CL-6A, CL-8, CL-12, GE-2, GE-3 and H-E
  (`corpus-changes-final.jsonl`), which the final freeze then fixed.

A historical freeze cannot verify against a later checkout by construction. Verifying it against today's tree is the
procedure error.

## Evidence

1. **Each historical freeze verifies exactly at its own revision.** `FREEZE.json` was added in `1da2020`
   ("freeze the E2 corpus and gold (LABS-1.065)"). Exported at that commit, it verifies with 0 differences and corpus
   hash `b98c43da…`, the hash it records. `FREEZE-clarified.json` was added in `510ea1b`. At that commit it verifies
   with 0 differences and corpus hash `a364f715…`.
2. **Neither manifest has changed since it was made.** Each is byte-identical at its freeze commit and on main.
3. **Every differing file was changed only by the approved clarification commits.** For each of the 18 (original)
   and 8 (clarified) files, `git log <freeze commit>..HEAD` lists only `267addd`, `91fc128`, `0472e57` or `2809874`
   ([freeze-reconciliation-trace.txt](freeze-reconciliation-trace.txt)).
4. **Every differing file's current content is exactly what the final freeze records**, and the final freeze verifies
   on main. No file changed after the final freeze.

So the question is settled: not a frozen-content discrepancy, and no unauthorised modification remains.

## Procedure from now on

[`scripts/e2_freeze_verify_all.sh`](../../../scripts/e2_freeze_verify_all.sh) verifies all five, each by its proper
procedure:
- the current freezes (final, e2s, r1, and r2 once frozen) against the checkout;
- each historical freeze against an export of the commit that added it, after confirming that commit and that its
  manifest is unchanged.

LABS-1.078 uses it wherever "verify all freezes" is required. The older checks (`e2_freeze_verify.py`,
`e2r1_freeze.py`) are unchanged.
