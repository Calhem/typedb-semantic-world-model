# LABS-1.072 review: DI-33 prerequisites (compatibility gate and evaluator revision e2-r1)

**Status: for review. The compatibility branch is not merged, and DI-33 is not implemented.** Branch
`feature/di33-compatibility-prerequisites`, from the DI-32/DI-38 merge `05f1002`. This increment introduces no
instantaneous temporal semantics and migrates no domain record; the instant module was installed into no retained
database.

**What it does:**
- **A compatibility boundary.** Every implementation from this one on refuses, before reading any domain data, a
  database that records a module it cannot interpret (commit `a816f7d`).
- **Reproducible evaluation again.** A separately versioned evaluator revision, e2-r1, compares probe values totally
  and turns the two gap probes whose capabilities DI-32 implemented into conformance checks. All four freezes are
  unchanged (commit `e490835`).
- **The DI-33 design** (migration record, procedure, format 4, temporal matrix, plan), for review.

**One finding needs an owner decision (§9):** the retained databases hold **60** equal-ended records, not 8. The
approved decision names the 8 found by the LABS-1.069 inventory, which covered 4 of the 12 retained databases.

**Results in brief:**
- **E2 without the wrapper:** e2-r1 reproduces **168/192** at DI-32/DI-38. Every scored result is identical to the
  wrapper run, and K-S-04 and K-S-05 pass. At DI-25 it gives 165/192, identical to the historical run, and both
  conformance checks fail, as they should (§6).
- **The gate changes no answer:**
  - E2 and E2S under r1: identical, every record (§6);
  - 106,752 reference answers on each of three databases, and 398 views on two: 0 changes;
  - identity and spatial sweeps: 0 changes;
  - E1 original and revised (267/272 and 272/272), and DX-1 to DX-14: identical item for item (§7).
- **The suite** passes in all four configurations: 1,128 tests each.
- **The gate's cost:** one assessment of about 3.5 ms per instance, and none per reader operation (§7).
- **Freezes:** all five verify, before and after every run.
- **No sleep** during any run.

## 1. DI-32/DI-38 integration (items 1–7)

| Check | Result |
|---|---|
| verified before merging | `fa642f5` (branch head), `831df8f` (production revision), `main` at `354fade` (an ancestor) |
| the four freezes | original (`1da2020`) and clarified (`510ea1b`) verify at their own commits; final (`c441ea4d…`) and supplemental (`117932e1…`) verify on this branch; no manifest changed (tested in `tests/test_zz_e2r1.py`) |
| historical results | all kept, including the aborted frozen run and the EF-2 wrapper results (`docs/stage-e/di32-di38-spatial-conventions/ef2/`, `benchmark/e2/results/di32-831df8f/`) |
| merge | **`05f1002`**, a merge commit with full history; tree identical to `fa642f5`; pushed and confirmed with `git ls-remote` |

**`05f1002` is the compatibility-infrastructure baseline.** `feature/di33-compatibility-prerequisites` was created
from it.

## 2. Decision records (items 8–19)

Full record: [di33-compatibility-prerequisites/decisions.md](di33-compatibility-prerequisites/decisions.md).

| Decision | Recorded as approved | Applied here |
|---|---|---|
| D-32-3 | visibility is not acceptance: a visible frame permits the identity convention, without any claim about the frame's physical existence | merged code unchanged |
| D-32-4 | an incomparable statement blocks an overall compatibility judgement | merged code unchanged |
| EF-2-A | option (a): a separately versioned evaluator revision | e2-r1 (§5) |
| M1 | binding | the DI-33 design (§8) |
| D-33-A | X1 in principle; ordinary supersession never carries a representation migration | the design (§8) |
| D-33-B | justified corrections retroactive for domain knowledge time; migration time kept apart; every earlier physical representation reconstructable | the migration record (§8) |
| D-33-C | format 4; format 3 only where the whole export is format-3-compatible | the design (§8) |
| D-33-D | an explicitly empty interval cannot establish occurrence ordering; endpoints compared only where a contract asks about boundaries | the temporal matrix (§8) |
| the 8 ambiguous records | unchanged; intent not inferred | identified individually; **52 further records found** (§9) |

**Three policy choices the gate made, for review** (decisions.md, G-1 to G-3):
- **G-1:** a database without module metadata is refused, never assumed compatible.
- **G-2:** an empty database is readable, so that databases can still be created.
- **G-3:** profiles and extensions are accepted when well-formed, at any version. Only core modules carry semantics
  that need refusing.

**No retained database needed a new policy.** All 12 record their modules completely and assess as `compatible`.

## 3. The compatibility gate: implementation and coverage (items 20–36)

Code: [src/worldmodel/compatibility.py](../../src/worldmodel/compatibility.py), with hooks in `model.py` (`operation`,
`_reading`, `open`, `install_module`) and `schema_export/introspect.py` (`snapshot`). Limits and the deployment
sequence: [deployment.md](di33-compatibility-prerequisites/deployment.md).

**What it decides, and how:**
- **Registry, not version order.** It keeps an explicit registry of the core modules it supports. Each entry has its
  exact version, the core modules it needs and the capabilities it requires (`PROVIDED`: nine named capabilities).
- **States.** Six: `compatible`, `empty`, `unsupported`, `malformed`, `no-metadata`, `incomplete-metadata`.
- **What it reads.** Only the type lists and the `schema-module` records, in a read transaction of its own.

**Errors** are actionable. Each names:
- the database and the implementation;
- every problem found;
- that nothing was read or written;
- what to do.

**Coverage.** `tests/test_compatibility_gate.py` (28 tests) drives every entry point on disposable databases:
- **readers:** `open`, the plain constructor with selective and full-load reads, `holds`, a write, `operation`,
  `modules`;
- **export:** the export snapshot and `build_export`, which also leaves no temporary database behind;
- **installation:** `install_module`.

| Case | Result |
|---|---|
| every supported core combination (each prefix of the core) | readable on every path |
| profiles on (and odd profile versions), extensions | readable and exportable |
| Core 0.3 only; an empty database | readable (empty: `create` and `install_module("core")` work) |
| `core-0.4-e-instant` recorded | refused on every path, naming the capability `instant-end-basis/0.4` |
| the refusal comes before interpretation | a recording driver shows only type-list and module-record queries before the error |
| unknown core module; supported name at another version (`0.2.9` and `0.3.1` both refused); a missing required module | refused (`unsupported`) |
| a record with no version, an empty version, a whitespace name, an ill-formed profile name | refused (`malformed`) |
| types without a module type; module records without `core` | refused (`no-metadata`, `incomplete-metadata`); install refused too |
| installing a core module this code would refuse | refused before anything is written |
| an instance that already read the database, after its own schema change or a rollback | checks again |
| how often it reads the records | once per instance |

The suite also runs in four configurations (§7).

**Two limits are stated, not solved:**
- implementations released before the gate cannot refuse a newer database (deployment.md);
- the gate trusts the records.

## 4. Supported and unsupported module behaviour

What a database records decides whether this implementation reads it. Only `compatible` and `empty` are readable;
every other state is refused on **every** path (`open`, the constructor's first access, selective and full-load reads,
writes, `operation`, the export snapshot and `build_export`, `install_module`) before any domain query.

| Recorded modules | State | Behaviour | Why |
|---|---|---|---|
| `core` 0.3.0 and any prefix of the registered chain up to `core-0.4-event-multiplicity` 0.4.0-mp, each at its registered version, each with the modules it requires | `compatible` | read, written and exported as before (answers unchanged, §7) | every required capability is in `PROVIDED` |
| the above plus `profile:<name>` (any version) or an extension module (any non-core name, any version) | `compatible` | as above | G-3: declarative, interpreted by core mechanisms |
| no types at all | `empty` | readable; `WorldModel.create` and `install_module("core")` work | G-2 |
| `core-0.4-e-instant` 0.4.0-e-instant | `unsupported` | refused, naming capability `instant-end-basis/0.4` and "an implementation with DI-33" | registered, but its capability is not provided until DI-33 |
| an unregistered core name, or a registered one at another version (`core` 0.2.9 or 0.3.1) | `unsupported` | refused, naming the module and the supported versions | registry, not version order |
| a core module without a module it requires | `unsupported` | refused, naming the missing module | incomplete combination |
| a record with no version, two versions, an empty or whitespace name, an ill-formed profile name | `malformed` | refused, naming the record | |
| types but no `schema-module` type | `no-metadata` | refused; nothing assumed | G-1 |
| module records but no `core` | `incomplete-metadata` | refused | G-1 |

**Installing.** `install_module` checks the database first, then whether the module it is about to record would
leave the database in a state this code refuses. If so, it refuses before writing anything (tested with
`core-0.4-e-instant`).

**Every refusal says** which database, which implementation, every problem (for an unsupported module, the
capability it needs or the module it lacks), for `unsupported` the core modules this implementation supports, that nothing was read or written, and what to do, by state: open it with an implementation
that supports the modules; repair or restore malformed records; or recreate a database without metadata with
`WorldModel.create`.

**The 12 retained databases** were assessed read-only. All are `compatible`, with these core chains:
- **Core 0.3 to Stage B, C or D:** `wm-reference-*`;
- **to event roles** (`wm-probe-pre-e-d*`) **or event multiplicity** (`wm-probe-pre-e-mp-*`, `wm-probe-stage-e`).

None records `core-0.4-e-instant`. The instant module was recorded only into disposable `wm-test-*` databases, which
the tests drop.

## 5. EF-2: evaluator revision e2-r1 and its freeze (items 37–57)

**Code and overlay:**
- the package [evaluation/e2r1](../../evaluation/e2r1/);
- the overlay [benchmark/e2/revisions/r1](../../benchmark/e2/revisions/r1/).

**The freeze:** [benchmark/e2/FREEZE-r1.json](../../benchmark/e2/FREEZE-r1.json), checked by
`python3 -I scripts/e2r1_freeze.py verify .`.

**What r1 changes, and nothing else:**
1. **Probe comparison is total and type-sensitive** (`probe_value_equal`).
   - It covers None, bool, numbers, strings, lists and dicts, nested to any depth.
   - There is no string coercion, no scalar/list equivalence and no bool/number equivalence.
   - A malformed probe specification becomes a `probe-spec-error` result and a check problem, never an exception.
   - Empty specifications and extra keys behave as in the frozen code.
2. **G-S-04 and G-S-05 become conformance checks K-S-04 and K-S-05.**
   - The probes are retired from r1's schedule. Their frozen definitions stay in the corpus, unchanged, and are
     registered by line hash in `transitions.json`.
   - **K-S-04** requires `chain_tolerance` to be exactly 1e-9, beside S-001's correct inference and its evidence.
   - **K-S-05** requires the frame-identity convention: status INFERRED, the identity transform, `basis` exactly
     `{"convention": "frame-identity"}`, no rule, no chain, no derivation, no cited evidence, and hg and gc forbidden.
     The exact basis shape is the implementation's documented one (D-32-1); the contract says only "basis reported in
     basis".
   - A conformance check passes only when the answer is correct, has no failure of any kind, and both query paths
     agree.
   - **Reported apart:** conformance checks are never probe passes, are not in the 192 scored questions, and are not
     equivalent to the original probe passes (registered).
3. **The unimplemented list.** SD-SPA-1 and SD-SPA-2 leave it; the 10 other entries stay.

**Unchanged:**
- **Questions and data:** every scored question, every other probe, the fixtures, the gold, the evidence requirements
  and the thresholds.
- **Scoring:** classes A and H are scored by the frozen code. r1 adds one acceptance-criterion row, which counts
  fabricated derivations including the conformance checks, so that a fabrication there is never outside the criteria.

**Verification:**
- **Rescoring.** Every recorded DI-25 and DI-32/DI-38 answer was rescored with r1. All are identical to the frozen
  scoring, except G-S-05 on DI-32, where the frozen probe raised (tested).
- **103 tests** (`tests/test_zz_e2r1.py`). Among them:
  - the original premise-less identity derivation is still detected, in DI-25's real answer and put back into
    DI-32's;
  - a wrong tolerance (1e-6, 1e-9·(1+1e-12), 0, null, a string, a list, a boolean) fails;
  - a missing tolerance fails;
  - a malformed basis (9 shapes) fails;
  - a wrong status, rule or chain fails;
  - unjustified evidence fails (forbidden, inadmissible, unattributed, missing);
  - a disagreeing or unverified full-load path fails;
  - malformed probe specifications are handled;
  - the freezes are unchanged.

**Independent review.** A separate reviewer checked the evaluator diff against the reader contracts. It was given
the code and the contracts, not my conclusions. Findings and what was done:

| Finding | Severity | Done |
|---|---|---|
| a K check passed whatever the full-load path said | medium | fixed: a pass needs `agreement == "agree"`; tested |
| extra probe keys, and an empty non-dict probe, were refused where the frozen code accepted them | low | fixed: as frozen; tested |
| a fabrication in a K check was outside the frozen acceptance criteria | low | fixed: an r1 criterion row; tested |
| K-S-04's text claimed a derivation check it did not make | low | `rule` now expected (as in S-001); text corrected |
| K-S-05 is stricter than the contract text (exact basis shape) | note | stated in its justification and above |
| K fields not cross-checked against the registered transition; duplicate id after a bad spec | nit | fixed; tested |
| `names.json` not written on a failure; scenarios whose fixture failed left out | nit | fixed |
| evidence outside the extractor's fields, and `alternative` / `undetermined` citations, are not checked against `forbidden_evidence` | note | a frozen-harness limitation, unchanged; `chain: []` excludes alternatives for this reader |

**The freeze (FREEZE-r1.json) fixes:**
- r1's own files (5 modules and the 2 overlay files);
- the hash of the final freeze's manifest;
- every final-freeze file r1 executes or reads (the evaluator configuration, the questions and the fixtures), with
  the hashes the final freeze records.

Verifying r1 also verifies the final freeze. **EF-1 is unchanged**, and stays unresolved until DI-29.

## 6. Historical versus revised evaluation

**Runs.** Evaluator revision e2-r1 (`e490835`) ran directly, with no wrapper:
- against **three production revisions:** DI-25 `fcb83ad`, DI-32/DI-38 `831df8f`, and the gate `a816f7d`;
- on **both corpora;**
- each in a clean detached checkout of the production revision, with only r1's new files added.

The final, supplemental and r1 freezes verified before and after every run. No sleep occurred (the last wake was at
10:24 UTC; the runs were 11:48–11:52 UTC, with the lid open).

**Where the results are**, each separately identified, with a README, an environment record and a comparison:
- `benchmark/e2/results/r1-di25-fcb83ad`, `r1-di32-831df8f`, `r1-gate-a816f7d`;
- the same three under `benchmark/e2s/results/`.

**The frozen-evaluator results stay where they were**, unchanged.

| Corpus | Production | Historical (frozen evaluator) | e2-r1 |
|---|---|---|---|
| E2 final | DI-25 `fcb83ad` | 165/192; 37 probes: 27 pass, 9 not-callable, 1 fabricated-derivation (G-S-05) | **165/192**; 35 probes: 26 pass, 9 not-callable; K-S-04 and K-S-05 **fail** |
| E2 final | DI-32 `831df8f` | aborted (EF-2); EF-2 wrapper: 168/192; 37 probes: 26 pass, 9 not-callable, G-S-04 and G-S-05 `fabricated-answer` | **168/192 without the wrapper**; 35 probes: 26 pass, 9 not-callable; K-S-04 and K-S-05 **pass** |
| E2 final | gate `a816f7d` | — | **168/192**, identical to r1 at `831df8f` |
| E2 supplemental | DI-25, DI-32, gate | 17/29, 2 probes | **17/29**, 2 probes; no overlay (no retired probes in this corpus) |

**Every difference, attributed.** The records were compared with
[r1_compare.py](di33-compatibility-prerequisites/r1_compare.py), then
[r1_raw_attribution.py](di33-compatibility-prerequisites/r1_raw_attribution.py). Both compare scoring and every
raw answer, with evidence and derivations, on both paths. Attestation ids are matched through the fixture name maps.

1. **Scored questions (A and H):** identical in every run. That covers `correct`, the failures, wrong fields,
   evidence, fabricated derivations and path agreement. **168/192 at DI-32 is reproduced without the wrapper.**
2. **Probes:** the 35 that remain give the same result as before in every run. **G-S-04 and G-S-05 are retired,
   not re-scored.** Their historical results are registered in `transitions.json` and are not counted as equivalent
   to any r1 result:
   - DI-25: G-S-04 `pass`, as `absent`; G-S-05 `fabricated-derivation`;
   - DI-32: both `fabricated-answer` under the wrapper.
3. **Conformance:** at DI-25, K-S-04 fails (no frame-identity convention) and K-S-05 fails with the same fabricated
   identity derivation G-S-05 caught. At DI-32 and with the gate, both pass.
4. **Criteria:**
   - The frozen row "fabricated derivations (scored questions and probes)" goes from 2 to 1 at DI-25, because
     G-S-05 is no longer scheduled.
   - The r1 row "conformance checks included" reports 2 at DI-25 and 0 at DI-32, so the fabrication is still counted.
   - Every other criterion is unchanged except selective p95 latency (timing).
5. **Raw outputs:** 31 records (DI-25), 29 (DI-32) and 26 (gate against DI-32) differ in raw form. **Every one is
   the same items in another order:**
   - measurement and citation lists ordered by generated attestation ids;
   - unordered pairs reported as (b, a) with the reason mirrored.

   Order is not part of these contracts, and every score is identical, so the scoring is not affected by it. The supplemental
   corpus: 1 record at DI-25 (order), 0 at DI-32, 0 for the gate.
6. **Metadata:** r1 adds `evaluator_revision`, `derived_from`, a conformance section and the retired list.
   `derived_from` names the final freeze for both corpora: it identifies the evaluator, and the evaluator files are
   byte-identical in the final and supplemental freezes. The corpus run is in each run's `meta.questions`.

**What r1 does not settle:** EF-1 is unchanged and stays unresolved until DI-29. Results under r1 and under the
frozen evaluator are different measurements; a comparison across them needs this attribution.

## 7. Regression (items 58–68)

Everything ran on the gate commit `a816f7d`, against the DI-32/DI-38 validation outputs (LABS-1.071), in a clean
detached worktree. Status logs: [di33-compatibility-prerequisites/regression/regression-status.txt](di33-compatibility-prerequisites/regression/regression-status.txt) and
[di33-compatibility-prerequisites/regression/r1-runs-status.txt](di33-compatibility-prerequisites/regression/r1-runs-status.txt). Scripts:
[regress-gate.sh](di33-compatibility-prerequisites/regression/regress-gate.sh) and [r1-runs.sh](di33-compatibility-prerequisites/regression/r1-runs.sh). No sleep: the last wake entry is 10:24 UTC,
and the suite and runs were 10:57–13:37 UTC.

| Check | Result | Record |
|---|---|---|
| test suite, 4 configurations (selective on/off × profiles on/off) | **1,128 passed** in each (11–14 min each) | [suite-4-configurations.txt](di33-compatibility-prerequisites/regression/suite-4-configurations.txt) |
| gate refuses before interpretation; every supported combination works | 28 gate tests, in all 4 configurations (§3) | `tests/test_compatibility_gate.py` |
| reference answers, `wm-probe-stage-e` | **106,752 answers, 0 changed** | [attr-snap-wm-probe-stage-e.json](di33-compatibility-prerequisites/regression/attr-snap-wm-probe-stage-e.json) |
| reference answers, `wm-probe-pre-e-mp-u` | **106,752, 0 changed** | [attr-snap-wm-probe-pre-e-mp-u.json](di33-compatibility-prerequisites/regression/attr-snap-wm-probe-pre-e-mp-u.json) |
| reference answers, freshly built database (dropped after) | **106,752, 0 changed** | [attr-fresh.json](di33-compatibility-prerequisites/regression/attr-fresh.json) |
| occurrence views, both databases | **398 views each, 0 differences** (fields, judgements, role presentation) | [views-up.out.txt](di33-compatibility-prerequisites/regression/views-up.out.txt), [views-stage-e.out.txt](di33-compatibility-prerequisites/regression/views-stage-e.out.txt) |
| identity sweeps, both databases | **2,225 answers each, 0 changed** | `attr-ident-*.json` |
| spatial sweeps, both databases | **16,680 answers each, 0 changed** | `attr-sweep-*.json` |
| E1 original / revised | **267/272 and 272/272**, identical to DI-32 item for item (correctness, failure, actual answer, path agreement) | [e1-original-report.md](di33-compatibility-prerequisites/regression/e1-original-report.md), [e1-revised-report.md](di33-compatibility-prerequisites/regression/e1-revised-report.md) |
| contract diagnostics DX-1 to DX-14 | **identical to DI-32** (13 reproduced; DX-1 not reproduced since DI-25 corrected it) | [dx.json](di33-compatibility-prerequisites/regression/dx.json) |
| E2 and E2S under r1 | identical to r1 at `831df8f` (§6) | `benchmark/e2*/results/r1-gate-a816f7d/` |
| freeze manifests | original and clarified at their commits; final, supplemental and r1 on the branch and in every execution checkout, before and after: **all ok** | `r1-runs-status.txt` |

**0 unauthorised changes:** no answer, view, judgement or evaluation result changed. Every difference in §6 is an
evaluator-revision difference (retired probes, conformance checks, added metadata) or the order of an unordered list.

**Latency, separately** ([gate-latency.json](di33-compatibility-prerequisites/regression/gate-latency.json); script
[gate_latency.py](di33-compatibility-prerequisites/gate_latency.py), read-only on `wm-probe-stage-e`):
- **one assessment** (its own read transaction: type lists and module records): median **3.5 ms**, p95 4.2 ms
  (50 repetitions);
- **200 reader operations on one instance:** **1 assessment**, made on the first; a second sequence on the same
  instance made **0**. The gate does not inspect modules on reader operations;
- the two sequences took 1,094 ms and 976 ms. The difference is mostly warm caches: the assessment itself is 3.5 ms;
- E2 selective p95: 288.1 ms without the gate and 285.4 ms with it, under the same evaluator (timing noise).

## 8. DI-33: migration and format-4 design (items 69–85; not implemented)

Full design: [di33-compatibility-prerequisites/di33-design.md](di33-compatibility-prerequisites/di33-design.md).

**Three compatibilities are kept apart:**
- **database** (the gate);
- **schema export** (the document's `format`);
- **replay** (module replay for attribution; builder replay for classification).

**The X1 record** (`representation-migration`, in the module `core-0.4-e-instant`) holds:
- **identity:** a deterministic id;
- **original values:** the prior end basis and end;
- **replacement values:** `instant`, with no end;
- **version;**
- **execution time:** `migrated-at`, never a knowledge time;
- **justification and source provenance:** the builder-replay digest;
- **record digest.**

**What it guarantees:**
- **No authority.** It carries no evidential authority: it is not an attestation, and no reader cites it.
- **Preservation.** Ids, attesters, acceptances, denials, supersession, world inheritance and evidence references
  are untouched, because the attestation is corrected in place.
- **Atomic per record.**
- **Reconstruction.** The original representation can be reconstructed from the record.

**Protection, and its limit.** The library never writes these records except through the migration, and digests are
anchored in a committed report. It is detection, not prevention: raw database access can still alter a record.

**Procedure: resumable, with an explicit `in-progress` run.**
- The module record and the in-progress marker are written in one schema transaction.
- Each record is migrated in its own transaction.
- Completion is verified.
- Gate 2 refuses a database whose migration is incomplete. Re-running resumes; on a complete database it does nothing.

**Format 4:**
- required modules, capabilities and implementation;
- instant semantics;
- a migration section with digests;
- validation for formats 1–4;
- module replay;
- **downgrade refusal:** format 3 is refused for any database recording `core-0.4-e-instant`.

**Also in the design:**
- the final temporal matrix, with D-33-D applied;
- every affected writer, reader, exporter and replay path;
- a 9-step plan with test and migration gates (step 0, the gate, is this increment).

## 9. Remaining decisions

**For the owner:**

1. **The 52 further equal-ended records** (§2; [decisions.md](di33-compatibility-prerequisites/decisions.md);
   listed in `equal-ended-all-retained.out.json`). The approved decision names the 8 that the LABS-1.069 inventory
   found in 4 databases. The other 8 retained databases hold 52 more:
   - 20 are the same four events as `wm-probe-stage-e`, in five databases;
   - 30 are in `wm-probe-pre-e-d-x` (16 replacements, 10 official acts, 4 events);
   - 2 are `ev-sign-off` in two gearbox databases.

   **Nothing classifies them today; they stay unchanged.** The options:
   - **(a)** treat them like the 8: unchanged, intent not inferred, listed in every migration report;
   - **(b)** classify each by verified builder replay under M1 before DI-33's migration step, and migrate only those
     replay shows to be unambiguous instants, after you approve the report;
   - **(c)** retire or rebuild the databases that hold them, if they are no longer needed as references.

   (b) is what M1 already allows. (a) is the conservative default if no classification is wanted.
2. **G-1 to G-3, the gate's policy choices:**
   - **G-1:** refuse a database without module metadata;
   - **G-2:** an empty database is readable;
   - **G-3:** profiles and extensions are accepted when well-formed, at any version.

   No retained database depends on them. Each changes only what happens to databases this library did not create.
3. **K-S-05's exact basis shape.** The check requires `{"convention": "frame-identity"}`, the implementation's
   documented shape (D-32-1). The contract says only "basis reported in basis". Approve, or loosen the check to
   "basis names the frame-identity convention" in a later revision (r2; r1 is frozen).
4. **Merging `feature/di33-compatibility-prerequisites` into `main`.** It contains the gate (`a816f7d`), e2-r1
   (`e490835`) and these documents. They are separate commits, each reviewable on its own. Merging it is step 1 of
   the deployment sequence ([deployment.md](di33-compatibility-prerequisites/deployment.md)). Step 2 means only
   gated checkouts open databases from then on.
5. **Starting DI-33** on its own branch, per the design's plan
   ([di33-design.md](di33-compatibility-prerequisites/di33-design.md) §9), against disposable databases only. No
   retained database is migrated before you approve a migration report.

**Unchanged and not for decision now:**
- **EF-1:** unresolved until DI-29.
- **The pre-gate limit:** implementations released before the gate cannot refuse a newer database. It is stated in
  deployment.md and handled by the deployment sequence.
