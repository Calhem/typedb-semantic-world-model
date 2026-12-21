# E3 architectural objective (owner, 2026-12-21)

**USWM must become a clean, robust, independently executable TypeDB world model, with no mandatory dependency on
Python for semantic reasoning.**

1. Every semantic operation is migrated into TypeDB wherever technically feasible. Any semantic computation that
   remains outside TypeDB needs a documented, demonstrated justification.
2. At E3 completion, representative world-modelling scenarios are demonstrated using only TypeDB, its schema and native
   TypeQL functions, through TypeDB Studio or Console.
3. Progress is measured by:
   - native semantic coverage;
   - independence from Python;
   - total architectural complexity;
   - correctness;
   - maintainability;
   - performance.
4. Python remains an optional integration layer: input checks, orchestration and formatting.
5. The current implementation sequence and review gates are preserved. This objective defines the destination. It
   does not authorise premature integration or fundamental ontology changes.

## Priorities for the rest of E3 (owner, 2026-12-21)
1. Maximise native TypeDB semantic expressiveness and independence from Python.
2. Correctness, robustness, schema elegance and maintainability come first.
3. Current performance limitations are engineering findings, not architectural blockers, provided execution stays
   bounded and stable.
4. Reasoning is not moved back into Python only to improve performance.
5. Build a coherent, reusable TypeDB-native world model that can be demonstrated independently of any application.
6. Comparative benchmarking and claims of uniqueness wait until the native architecture is established.

The shared build, which is faster only because of an unconfirmed engine workaround, is still measured separately and
never replaces the canonical build. Under point 4, no speed gap is closed by moving a judgement into Python.

## How the B2 records apply it
- **Coverage and Python independence:** each increment's review lists its "Python semantic dependencies", each with
  its justification or a plan to move it. B2.2 left one, the rule for when an attested constraint applies, listed
  for B2.5.
- **Complexity:** each review compares the native Python and TypeQL with the production path it replaces. The deletion
  register (`native/b2/harness/deletion_register.py`) records what native readers make removable.
- **Correctness:** answer and evidence equivalence with production on every recorded question.
- **Maintainability:** one canonical function library, with documented workarounds.
- **Performance:** the canonical and shared builds are measured separately.
- **Executable in TypeDB alone:** not yet demonstrated. The readers' TypeQL can already be run as it is, but a reader's
  final answer is still assembled in Python. The E3 completion demonstration needs entry-point functions that return
  answers directly in Studio or Console.
