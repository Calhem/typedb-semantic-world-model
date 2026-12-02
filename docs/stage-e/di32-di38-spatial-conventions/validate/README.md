# DI-32/DI-38 validation record (LABS-1.071)

**What ran:** the DI-32/DI-38 code (`831df8f`) from a worktree. **Baseline:** the DI-25 validation outputs (the same
kept databases, the DI-25 code `fcb83ad`, whose `src` equals `354fade`) and a worktree at `354fade` for the identity
sweep. Scripts: [validate-di32.sh](validate-di32.sh) (first run) and [rerun-di32.sh](rerun-di32.sh) (repeat of the
sleep-affected steps). Attribution: `probes/di32_attribute.py`. Identity sweep: `probes/di32_identity_sweep.py`.

## Sleep, and what was repeated

**When:**
- The first run went from 23:35 UTC on 2026-12-01 to 01:58 UTC on 2026-12-02.
- **The Mac slept:** the lid was closed, giving clamshell sleep with maintenance dark wakes, from 00:04:53 to
  00:42:10 UTC (`pmset -g log`).

**What was repeated:** every step that overlapped that window was marked invalid and repeated from 02:00 to 02:40
UTC, with no sleep or wake events:
- suite configurations sel1-prof1, sel0-prof0 and sel0-prof1;
- the 16,680-answer sweep and the 106,752-answer snapshot of `wm-probe-pre-e-mp-u`.

**Results:**
- **The repeat gave the same results** as the sleep-affected run: 1,100 passed in each configuration, and 0
  unexpected changes.
- The sleep-affected attributions are kept in [sleep-affected-first-run/](sleep-affected-first-run/) for audit.
- **Which files are reported:** the files at the top level are the valid ones, from the repeat
  (`status-rerun.txt`, `suite-summary-rerun.txt`) where a step was repeated.
- **Timings:** none of this record's timings is used as a benchmark.

## Results

| Check | Result |
|---|---|
| full suite, 4 configurations (`WM_SELECTIVE` × `WM_PROFILES`) | **1,100 passed** in each. That is 1,071 at DI-25, plus the 5 comparison-script tests, plus the 24 new DI-32 tests. sel1-prof0 is from the first run, before the sleep; the other three are from the repeat |
| E1 and E2 harness suites | included in the full suite; all passed |
| 106,752 reference answers vs DI-25, kept `wm-probe-stage-e` | 150 changed, **all additive** (`chain_tolerance` and `basis: None` on the 150 `transform_between` answers); 0 unexpected |
| the same, kept `wm-probe-pre-e-mp-u` | 150 changed, all additive; 0 unexpected |
| the same, fresh build vs the DI-25 fresh build | 150 changed, all additive; 0 unexpected. Generated ids, recorded and first-recorded times, both builds' wall-clock times, list order and symmetric measurement reasons are masked |
| 16,680-answer spatial sweep vs DI-25, both kept databases | every answer changed, **all additive**: 16,680 `chain_tolerance` and 1,200 `basis: None`. 0 status, label, rule or visibility changes; 0 unexpected |
| identity sweep (`transform_between(f, f)`), 2,225 answers per database, `354fade` vs `831df8f` | all changed, all attributed. 880 identity INFERRED with the convention basis (K1, K6); 1,345 NOT_YET_KNOWN (K3: an absent id, a frame with no visible record in that world, or an earlier knowledge time); 2,225 with the premise-less rule removed (K2); 0 unexpected. Perspective answers equal the system answers |
| 398 occurrence views, both kept databases | 0 changes against the frozen baseline |
| E1 original / revised | item-for-item identical to DI-25 (267/272, 272/272) |
| contract diagnostics DX-1 to DX-14 | identical to DI-25: DX-1 not reproduced (fixed by DI-25); DX-2 to DX-14 reproduced, with the same observations |

## Why the reference set shows no K-correction, and what shows them

**The 106,752 answers and the 16,680-answer sweep never show a K-correction:**
- Neither asks for a frame mapped into itself: the snapshot asks distinct pairs, and the sweep asks f1 ≠ f2.
- The reference worlds have no distinct-frame pair without a visible `frame-transform`, so K4 cannot appear.
- They have no multi-candidate `where` with a position-less, unverified or incomparable candidate, so K7 cannot
  appear.

So "only additive" is the required result (no collateral change), and is no evidence that K1–K7 work.

**Where the corrections do show:**
- **the identity sweep:** K1, K2, K3 and K6;
- **the 24 focused tests:** all K, on both paths;
- **the frozen E2 corpus:** S-023 and G-S-05 (K1, K2, K6), S-014 (K4) and F-012 (K7). See review §8.
