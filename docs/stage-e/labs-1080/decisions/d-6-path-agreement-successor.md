# D-6: a successor to path agreement (design investigation)

**Status: proposal (LABS-1.080 G). Path agreement stays a frozen E2 criterion. The evaluator is not modified.**
Source: E3 review §6 D-6. Engineering audit §9.4 (EA-6).

## 1. Question

E2 criterion 3, "path agreement", requires 100 % identical answers on the selective and full-load paths
(`docs/stage-e/stage-e2-evaluation-design.md:242`, decision E2-D6). The scorer is `evaluation/e2/score.py:215-238`.

The audit (§9.4) found:
- 4,497 `agree`, 10 `consistent-failure`, 106 `unverified` and **0** `disagree` across the stored results;
- the comparison can only detect what the selective loader fails to load (defects D6 and F-5). It is blind to the
  shared judgement code.

The criterion stays frozen. What mechanism should validate loading, and the semantics, going forward, without
touching the evaluator?

## 2. Affected contracts, criteria and code

**Criteria and contracts:**
- E2 criterion 3 (frozen).
- `reader-contracts.md` Part D shared rules: "Selective and full-load paths give identical answers" (PLAN §4).

**The evaluator, frozen and read-only:**
- `evaluation/e2/plan.py:74-77` sets `L.wm.selective = selective` per run;
- `evaluation/run.py:265-267` (E1) does the same;
- `evaluation/e2/run.py` / `worker.py` run the selective path, then the full-load path.

**Production:**
- `WorldModel(selective=True)` (`model.py:242-244`);
- `visible()` (`model.py:1308`);
- `_view` (`model.py:1377-1388`);
- 12 `selective` branch sites (audit §9.4).

**Constraint that follows from "do not modify the evaluator".** As long as the frozen E1/E2 harnesses must run, any
production refactor has to keep `WorldModel.selective` as a settable attribute, with `False` meaning "answer from the
full load". The branch sites can collapse into `_view` (one place), but the attribute must stay.

## 3. Prototype: record-level differential oracle

Script: [d6_record_oracle.py](d6_record_oracle.py). Output: [d6_record_oracle.out](d6_record_oracle.out). It is
test-side only: no evaluator, test or production change, with disposable LAB databases (deleted).

For every (world × subject × knowledge time × valid time) drawn from a fixture, it compares the **canonical records**
(`_contents` over every proposition type: class, judgement, reasons, status, support, conflicts) built by the selective
loader and by the full load.

| Fixture | Comparisons | Mismatches |
|---|---|---|
| e2-x-proc-1 (3 worlds, variants) | 1,440 | 0 |
| e2-f-disputes | 96 | 0 |
| e2-x-slot-1 | 72 | 0 |
| E1 id-4 (identity) | 435 | 0 |
| E1 temp-3 | 40 | 0 |
| **total** | **2,083** | **0** |

Two further observations from the prototype:
- **Normalisation matters.** The first run, [d6_record_oracle_run1.out](d6_record_oracle_run1.out), compared
  `str(stated_roles)` and reported false mismatches. The **same** record came back with its roles in a different dict
  order on the two paths (`{'part': …, 'whole': …}` versus `{'whole': …, 'part': …}`). That is not a semantic
  difference, but a successor oracle must compare canonical forms, as the E2 scorer's `canonical()` does.
- **Infrastructure.** The first run was cut short when the LAB server container stopped (exit 137). It was restarted
  outside this work, and the rerun completed. No timing is reported.

The prototype covers 2,083 record sets on five fixtures in about 90 s (the elapsed times in the output; not a timing
run). It covers every entity subject of the fixture, every knowledge-time mark and up to six valid times next to the
fixture's boundaries, not only the contexts the frozen questions happen to ask, and it needs no gold. It checks
canonical records, not reader-level assembly (which both paths share).

## 4. Proposed successor mechanisms (complementary, all test-side)

**V-1: a load-level containment oracle.** This is the audit's recommendation 1, and it targets D6 and F-5 directly.
- For sampled (world, subject, type, at, as_of, perspective):
  - assert that the selective `_view` attestations ⊇ every attestation from `visible()` that names a member of the
    subject's identity class, plus the rivals the judgement could use;
  - assert that the selective identity equals the full identity restricted to those members.
- It needs no answers. It fails with the missing attestation's id, so the failure explains itself.

**V-2: a record-level differential oracle** (the prototype in §3). It is generic across readers, because every reader
builds on `_contents` / `_records`. It catches over-inclusive and over-restrictive loading wherever it changes a
record. It runs per fixture over the full grid, or a sampled grid for large fixtures.

**V-3: a native-versus-Python dual run.** This is the long-term successor, and the only one that can see
shared-code defects.
- As B1 functions arrive (`wm_judged_at`, `parts_at`, slot and constraint functions), run each native function and the
  Python reader on the same fixture grid, and compare canonical answers. This is the `py-independent` pilot's design
  (`labs-1079/audit/py-independent-matrix.md`) and the audit's E3 regression (240/240 `parts`, 640/640 `holds`).
- Unlike selective versus full, the two implementations share **no** judgement code. A disagreement is a real defect
  in one of them.
- It must respect TL-P-1: composed native functions run on the crash server only, until shown safe.

**Reporting.** A separate script, for example `scripts/differential_oracle.py --fixtures … --out …`, writes its own
report beside the frozen E2 results. The E2 report and criterion 3 are untouched. Future evaluation designs (E3 and
later) can adopt V-1/V-2/V-3 as criteria by decision. E2's criterion is not reinterpreted.

## 5. Expected behavioural changes

- **Answers:** none. This is verification only.
- **E1/E2:** unchanged. The frozen harnesses still compute path agreement through `selective`.
- **Tests:** none required. Optionally, once V-1/V-2 are adopted, the global `WM_SELECTIVE` parametrisation (audit
  §9.4 recommendation 3) can be reduced to the small answer-level both-paths suite the audit names (D6, F-5,
  `test_m1_selective.py`). That is a separate decision.

## 6. Migration and compatibility

- No data or schema impact.
- Keep `WorldModel.selective` (and `visible()`) as long as frozen harnesses must run. If the readers stop branching,
  the full load becomes a `_view` implementation that the attribute selects.
- V-3 depends on B1 and on the TL-P-1 investigation.

## 7. Recommendation and open points

**Recommendation:**
- Keep criterion 3 frozen for E2 re-runs.
- Adopt **V-1 + V-2 now**, as a test-side script and an optional CI job. V-2 is already prototyped: 2,083 comparisons,
  0 mismatches.
- Adopt **V-3** as the validation criterion for every native function as B1/B4 land, replacing path agreement as the
  "second implementation" check in future evaluation designs.

Owner points:
1. Should V-2 run in CI on every commit (about 90 s for these five fixtures), or only at milestones?
2. For the next evaluation design (E3+), should "path agreement" be replaced by "differential agreement (V-2) plus
   native/Python agreement (V-3)", reported per family?
3. The sampled grid. Is it all subjects × all marks × boundary-adjacent valid times, as the prototype does, or a
   random sample with a fixed seed for large fixtures?
