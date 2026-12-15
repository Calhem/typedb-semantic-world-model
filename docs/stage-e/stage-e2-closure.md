# Stage E2: closure record (LABS-1.079 A)

**Stage E2 is formally closed.** The owner approved the merge of evaluator revision e2-r2 and the closure of E2 in
LABS-1.079-A, after inspecting the complete [LABS-1.078 review](stage-e2-labs-1078-review.md).

## Integration

| What | Value |
|---|---|
| Merged branch | `feature/e2-r2-evaluator` at `2f9977d`, merged with `--no-ff` (history preserved) |
| Merge commit | `882ada1` on main (parent `ca50d6b`) |
| e2-r2 freeze | `3711f8d` (`benchmark/e2/FREEZE-r2.json`; evaluator `32c3116`) |
| Production code | `src/` at the merge is identical to the validated DI-29 implementation `7249684` (`git diff --quiet 7249684 882ada1 -- src`) |
| Freeze checks | all 10 pass (`scripts/e2_freeze_verify_all.sh`): final, e2s, r1 and r2 against the checkout; original and clarified each at the commit that added it (`1da2020`, `510ea1b`), with manifests unchanged since |

Historical benchmark results, the r1 results and every invalid execution record (including the retrospective's
`29a-c7813c4-slept`) are preserved unchanged.

## Basis for closure

Under e2-r2 on the integrated production (LABS-1.078 §5), every D6 criterion passes on both corpora with the frozen
thresholds: E2 191/192 correct and e2s 29/29, supporting recall 1.0 in every group, 0 inadmissible conflicting
evidence, path agreement 192/192 and 29/29, selective p95 437 ms and 138 ms, 0 fabricated derivations, 0 forbidden
evidence. This is development-tier evaluation (corpora and gold written within this programme), not independent
external validation, and it does not demonstrate universality.

## Owner decisions recorded at closure

| Item | Decision |
|---|---|
| M-027 | Preserved as a registered corpus defect (CR-1, CR-2 in [labs-1077/corpus-revision-register.md](labs-1077/corpus-revision-register.md)). It stays incorrect and stays in the denominator; resolution only in a separately approved corpus revision. |
| G-C-09, G-P-06 | Retained as probes, pending a later evaluation revision. |
| K-C-05 component rule | Deferred (optional). |
| Evaluator | No further evaluator refinement in LABS-1.079. |
| DI-39, DI-29 latency | Accepted for E2 (LABS-1.078 G); registered as E3 investigations. |

## E3 architectural baseline

The validated production implementation is frozen as the E3 baseline. E3 changes are measured against it.

| Item | Value |
|---|---|
| Production revision | `7249684` (code); integrated on main at `882ada1` |
| TypeDB | TypeDB CE 3.14.1 |
| Core modules | core 0.3.0; core-0.4-a0, -a (a1), -a2, -b, -c, -d, -event-roles (er), -event-multiplicity (mp), -e-instant |
| Profiles | mechanical 0.3, organisation 0.3, laboratory 0.2 |
| Schema exports | [labs-1078/schema-export/](labs-1078/schema-export/) (validated; preserved unchanged) |
| Code baseline | [labs-1078/e3-baseline.md](labs-1078/e3-baseline.md) (generator `e3_baseline.py`) |

Evaluation manifests (SHA-256 prefix, commit that added each):

| Manifest | SHA-256 (first 16) | Added |
|---|---|---|
| `benchmark/e2/FREEZE.json` (original) | `74ca2fac34ae67a9` | `1da2020` |
| `benchmark/e2/FREEZE-clarified.json` | `966a9114abe09c70` | `510ea1b` |
| `benchmark/e2/FREEZE-final.json` | `5f73ec6efd4bcadf` | `f183dde` |
| `benchmark/e2s/FREEZE.json` | `d026f9b59c3d3f76` | `f9aee19` |
| `benchmark/e2/FREEZE-r1.json` | `29be4b0c6e13e4a9` | `e490835` |
| `benchmark/e2/FREEZE-r2.json` | `c86abb62a6482137` | `3711f8d` |
