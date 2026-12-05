# DI-33 decisions recorded at LABS-1.074 (items 1–18)

The owner approved LABS-1.073 ([stage-e2-labs-1073-review.md](../stage-e2-labs-1073-review.md) §12) at LABS-1.074.
This file records the decisions as given. It does not change any earlier record: the LABS-1.072 decisions
([decisions.md](../di33-compatibility-prerequisites/decisions.md)), the DI-33 classification
([classification/](../di33-instant/classification/)), the migration plans (review §11) and every evaluation result
stay exactly as they were.

## Integration

| Item | Record |
|---|---|
| DI-33 branch | `feature/di33-instantaneous-temporal-representation` at `1240972`; final executable revision `72b865f` (`1240972` adds only results and documents) |
| main before | `96e643a` |
| freezes | all five verified at their own revisions before the merge: `FREEZE.json` at `1da2020` and `FREEZE-clarified.json` at `510ea1b` (both superseded at later revisions, as designed); `FREEZE-final.json` (`f183dde`), `benchmark/e2s/FREEZE.json` (`f9aee19`) and `FREEZE-r1.json` (`e490835`) also at `1240972`. No freeze file has changed since the commit that added it |
| merge | **`a74f71f`** (`--no-ff`, the DI-33 history kept), pushed and confirmed with `git ls-remote`. Its tree is identical to `1240972` |
| DI-28 executable baseline | **`a74f71f`**. `feature/di28-causal-applicability` starts there |

## Decisions

| Item | Id | Decision | Consequence |
|---|---|---|---|
| 8 | **D-33-D deferred** | Deferral of D-33-D ("an explicitly empty interval cannot establish occurrence ordering") to DI-36 is **approved** | The LABS-1.073 §6 acceptance criterion "empty intervals establish no ordering" is **outstanding**, owned by DI-36 (registered in [deferred-issues.md](../../core-0.4/deferred-issues.md), DI-36) |
| 9 | **instant module by default** | `core-0.4-e-instant` in the default module sets is **approved** | Unchanged code: new databases get it; retained databases do not |
| 10–11 | **`record_event` no-end default** | **Temporarily accepted**: `record_event` without an end keeps end = start ([s, s)), with `instant=True` available | **Registered for explicit architectural resolution during DI-36** (deferred-issues.md, DI-36). Not changed silently in DI-28 or elsewhere |
| 12 | **no migration** | No retained database is migrated | `wm-probe-stage-e`, `wm-probe-pre-e-*` and `wm-reference-*` stay read-only and unmigrated |
| 13 | **44 records unchanged** | The 44 unresolved equal-ended records stay [s, s), including the 4 classified instants held by owner decision | No record is changed; intent is not inferred |
| 14 | **evidence kept** | The classification evidence and the proposed migration plans are kept | [classification/](../di33-instant/classification/), review §11 |
| 15 | **wording of migration records** | Migration records are described as **auditable and tamper-evident against independently retained digests**, not as unconditionally immutable | See "Wording" below |
| 16 | **frozen reader docs** | The frozen E2 reader documentation (`benchmark/e2/spec/reader-docs.md`) stays exactly as frozen | Checked by `tests/test_zz_e2r1.py` (the freeze test) |
| 17 | **current reader docs** | Current reader documentation is kept apart from historical evaluation documentation | [docs/readers/](../../readers/README.md) (new); the frozen E2 spec is not edited |
| 18 | **public documentation requirement** | The compatibility gate's managed-schema boundary, and its inability to detect arbitrary unrecorded external modifications, must be documented publicly | Registered as **PD-1** in [public-documentation-requirements.md](../../public-documentation-requirements.md) |

## Wording (item 15)

D-33-A (LABS-1.072) says "an immutable migration record". That record is kept as written. **Read it as:** a migration
record is **auditable and tamper-evident against independently retained digests**. Concretely:
- the library itself never alters or deletes a migration record (no library API does; tested);
- TypeDB 3.x has no per-record permissions, so anyone with direct administrative access can alter or delete one;
- such a change is **detected**, not prevented, when `migration.verify` compares the record and run digests with a run
  digest retained outside the database (the committed migration report);
- a database copied without its report has only its own digests, which a determined writer could recompute.

`src/worldmodel/migration.py` and the LABS-1.073 review §5 already describe it this way; no code changes.
