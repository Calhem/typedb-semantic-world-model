# E1 reconciliation note, 2026-12-01 (LABS-1.070): ORG-011

**The historical E1 record is preserved as it is.** This note is not a change to it:
- `results/` (original evaluation, gold commit `d0f0aa2`, reported at `105ecdf` on 2026-11-20);
- `results-revised/`;
- the questions, fixtures and overlay.

It explains why the current executable baseline reports ORG-011 differently, at the same score.

| | Historical report (`results/report.md`) | Current executable baseline (`a391763`, DI-37 `4c1277b`, DI-25 branch) |
|---|---|---|
| E1 original | 267/272 | 267/272 |
| ORG-011 failure | `wrong-judgement`: `{"judgement": "unknown", "status": "NOT_YET_KNOWN"}` | `error`: `UnknownRoleError: 'office-holding' has no role 'holder', 'office': readers take its core role names ['class', 'classified', 'context']` |
| E1 revised | 272/272 | 272/272 |

**Cause.**
- **The question:** ORG-011 asks `holds` about `office-holding` with the role names `holder` and `office`. These
  were the organisation notes' names, but they are not the content type's roles.
- **At the historical run:** the reader matched no record and answered silently (NOT_YET_KNOWN). The answer was
  wrong but looked like a normal answer.
- **The change:** reconciliation R2 (LABS-1.052, commit `184aa80`, 2026-11-20, after the results commit) made
  `holds`, `judgement`, `value_at` and `value_of` refuse role names a content type does not have
  (`UnknownRoleError`).
- **Now:** the original question is refused instead of answered wrongly. It is still incorrect, so the score is
  unchanged.
- **The revised evaluation:** it re-asks ORG-011 with the core role names (`CLARIFICATIONS.md`) and answers it
  correctly.

**What has been checked.**
- **Present since R2:** the difference has been present on every revision since R2 (noted at LABS-1.060 and
  LABS-1.061). It is not caused by DI-37 or DI-25.
- **Item-for-item identity:** E1 at DI-37 was identical, item for item, to the pre-correction baseline `a391763`
  (LABS-1.069). DI-25 is compared the same way (LABS-1.070 review).

**Not done.** The historical report is not regenerated. A refreshed E1 publication, if wanted, would be a new,
separately dated record.
