# LABS-1.084: B1 acceptance and B2 architectural planning

Branch `feature/e3-b2-plan`, from the accepted B1 revision. **Planning only: B2 has not started**, production semantics are
unchanged, and nothing is merged into `main`.

## B1 acceptance (recorded)
- **B1 is accepted as an experimental semantic-correctness milestone. This is not approval for production.**
- The validated revision is `1faf463` on `feature/e3-b1-core`, kept as tag **`e3-b1-accepted`**. Its review
  (`docs/stage-e/stage-e3-b1-review.md`) and every evaluation record (`native/b1/results/`, incidents included) stay there,
  unchanged. This branch starts from the same commit, so they are here too.
- The experimental library is not merged into `main`, and no production reader is replaced.

## Documents

| Document | What it answers |
|---|---|
| [B2 architectural proposal](../stage-e3-b2-proposal.md) | what migrates into TypeQL, what stays in Python and why, dependencies, consolidation of the 77 functions, expected reductions, reversible increments, **acceptance gates** (§8) |
| [Complexity assessment](complexity.md) | the measured baseline (Python, TypeQL, where decisions are made, requests and rows per reader, duplicated rules, dependencies) and the projection after B2 |
| [TypeDB findings register](typedb-findings-register.md) | every engine finding, classed as confirmed defect, suspected defect, observed limitation, language limitation or optimisation opportunity, with established and suspected explanations kept apart |
| [Schema and function export](export/uswm-b1-export/README.md), ZIP: [`uswm-b1-export.zip`](uswm-b1-export.zip) | the core and complete schemas, the canonical and generated optimised libraries, the inventory, the dependency map, the version manifest, installation and representative queries; validated on fresh databases |
| **Validated TypeDB version: 3.14.1** (the development baseline; no other version is claimed). TypeDB 3.0 to 3.8 refuse the export's role name `value` (SYR16, reproduced on 3.8.3). A separately labelled compatibility variant and the findings are in [docs/compatibility/reserved-value-role](../../compatibility/reserved-value-role/README.md) | |
| [Stage F register: UFO alignment](../../stage-f/ufo-alignment-register.md) | the future foundational review, registered only |

## Measurement and export tools (committed)
- `native/b2/complexity.py`: the static baseline → `native/b2/results/complexity.json`
- `native/b2/roundtrips.py`: requests and rows per reader on a throwaway server → `native/b2/results/roundtrips.json`
- `native/b2/export.py`: builds and validates the export on a throwaway server

## Deviations
1. The request and row counts cover the 11 readers that the 60 B0 questions call. The other 17 readers are covered by the
   static call map only.
2. Bytes per answer were measured for the native path over HTTP only; production's driver traffic was not measured.
3. The projection after B2 (complexity assessment §7) is an estimate.

**Decision requested:** approve the B2 plan (proposal §8, increments B2.0 to B2.6), or ask for changes first.
