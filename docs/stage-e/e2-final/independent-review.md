# Independent review: LABS-1.068 final E2 clarifications (`git diff d4ed0ce 0472e57`)

Branch feature/stage-e2-final-evaluation. Read-only review of the contracts, fixtures and diff only. benchmark/e2/results/ was not read.
No pytest, database or Docker use.

## Findings, by severity

No finding blocks the third freeze. Every changed gold value, premise set and harness change is within the approved
limits. None of them lets a wrong answer pass or hides a genuine failure. The findings below are record-quality issues,
interpretation notes and test gaps.

### Medium

**M1. The CL-6 isolation can't be verified from the record.**
docs/stage-e/e2-final/cl6/isolation-audit.json records only tool-call counts (Bash 7, SubagentHandback 1 for each role)
and `issues: []`. It has no command log or list of files read. A Bash-capable agent could have read
benchmark/e2/questions/*.jsonl, which holds the gold.

probe-specs-given.json withholds the evidence, premise and derivation fields, which is correct. It does include each
probe's gold `justification`. Some question texts also name the premises outright:
- G-F-06: "from its f-bench statement ... and the f-hall to f-bench transform".
- G-X-03: states the answer coordinates.

This isn't a leak of premise sets. Still, the owner's limit was "only contracts, fixture facts and question specs", and
the gold rationale arguably goes beyond the question spec. My own derivation from the fixtures (below) reaches the same
nine sets, so the content stands either way. Recommendation: record the commands each agent ran, or state the
restriction, before relying on "isolated: true" as evidence.

### Low

**L1. The CL-6 sets use a route-based reading of §0.7, stricter than the literal text and than existing gold.**
- §0.7 defines `admissible_premises` as the applicable steps that are visible and usable for (world, perspective,
  as_of, t).
- TB-21 says "`frame-transform` steps that hold for the question's world, perspective, `as_of` and t".

Read literally:
- G-S-01/02/04 would also include `cp`, `mq`, `dc` and `hb-fix`, and possibly `hb`. All are off-route edges holding at T5.
- G-F-01 would include `pos-tip`. The author flagged this.
- Existing scored gold follows the looser reading: F-012 lists `pos-lens-arm`, the position statement of the
  position-less candidate.

Both blind authors used "exactly the premises of the derivation the rule would form". The stricter reading never
weakens visibility, usability or applicability. It can only fail a derivation that is not the rule's own: in G-F-01 any
derivation is fabricated, because no chain exists. So it is safe. It is still an interpretation that the record should
state explicitly, alongside the corpus inconsistency with F-012.

**L2. CL-8: the code tests "not stated undisputed"; the contract says "disputed is true".**
- evaluation/e2/evidence.py:214 (`ev_where`) classifies a chain step as conflicting when `s.get("disputed") is not False`.
  That covers a missing or None flag.
- The new contract row (reader-contracts.md, where §6, CL-8 row, around line 1010) says "where `chain[*].disputed` is true".

The same convention is in `ev_transform` (evidence.py:180, commented "disputed, or not stated undisputed") and predates
this diff. It is conservative, because those ids still need admissible conflict-evidence membership. Align the wording
or the code.

**L3. CL-8: the contract text adds a decision the approval doesn't state verbatim.**
- The "not cited" row says the `position_support` of a verified position-less candidate in no verified pair is not cited.
- The approval says only that such a candidate "contributes no supporting evidence".
- "Not cited" (rather than conflicting) is a further choice. It matches the code (evidence.py:209-215) and is consistent
  with F-012's gold, where `pos-lens-arm` is in neither conflict set.
- Every other CL-8 bullet matches the approval and the code:
  - disputed chain conflicting;
  - unverified stays alternative (evidence.py:207 runs first);
  - alternatives and incomparable stay alternative;
  - no derivation without a position (readers.py:94 `c.get("x") is not None`);
  - verified pairs unchanged (evidence.py:209 excludes `paired`; :216 makes both conflicting).

**L4. The register text is truncated and has a dangling reference.**
- In benchmark/e2/clarified/corpus-changes-final.jsonl, lines 13-21 (the CL-6 rows) have justifications cut mid-sentence
  (for example "...gives no undisputed INFERRED ", "Disputed steps are the"). The same truncation is in
  adjudicated-premises.json `basis`.
- They cite "(0.12)", but no §0.12 exists in reader-contracts.md (sections end at 0.11). The intended reference is
  probably WH-22 / DI-25.
- The premise values themselves are complete and correct.

**L5. Test gaps (tests/test_zz_e2_final.py).**
- CL-6 (lines 461-496):
  - Denied, superseded and expired premises are rejected only because they are absent from the whitelist (reason "not an
    admissible premise"). The synthetic PFX fixture has no deny, correct or end steps, so the test does not exercise
    those semantics. That matches option A, where the authored set encodes usability, but it proves only the whitelist
    mechanism.
  - No test checks the nine authored sets against their real fixtures, for example that `hg`, `gc`, `fr-lb` and
    `pos-g1` resolve through `fixture_names` to the names a real derivation will carry.
- H-E:
  - The "restatement" case (line 433) is a duplicate raw id, not a library restatement (different raw id, same name).
    The real restatement case is covered only by the synthetic shared-name case (att:333/att:444).
  - No test goes through worker.child_main to show that `names` reaches `run_plan`. That path is one line, worker.py:57.
  - No test shows that gold-path comparison (`select` without names, after `by_name`) is unchanged.
- CL-12:
  - No test of the unchanged `_one` fallback, where `supersedes` names a single-attestation non-measure step.
  - No test of a supersession across attesters, where mo2 supersedes mo1 under lab-orsa.
  - The real fixture e2-m-mass-1 now loads (docs/stage-e/e2-final/fixture-load.json: 23/24, mm3 and mo2 run).

### Informational

**I1. H-E can only add matches.**
In evaluation/e2/values.py:99-101, raw and name matches are or-ed per item and each item is counted once. Against the
old raw-only behaviour there are two possible changes:
- 0 matches become 1: a name resolves, which is the intended effect.
- 1 match becomes 2 or more: another item's name equals the raw value, which is now an explicit plan error.

A raw-id match can never be silently swapped for a different item. In the corpus, only X-027 and X-028 use selectors in
`params` (`[attestation=m7]`, `[attestation=m8]`), and both select by name, so no existing plan regresses. The value
passed on is the raw one (plan.py:54).

**I2. CL-12 identifies the target by semantic role.**
In evaluation/loader.py:114-125 and 355, the target is `r["content"]` as recorded per step, not list position:
- `supersedes: "<measure step>"` supersedes only the content.
- An unknown step raises FixtureError.
- A non-measure step goes through `_one`, so a multi-attestation step is refused as ambiguous.

The activity account, kind, produced and reports are never passed to `supersedes`. The fixture-format.md `measure`
row ("`supersedes` (step)") is consistent with this.

**I3. Nothing changed outside the approval.**
- There is no change to src/, the schema, the ontology or the freeze files.
- The other changes are all consequences of, or tooling for, the approved items:
  - scripts/e2_fixture_load_check.py (HARNESS_BLOCKED emptied by CL-12);
  - docs/stage-e/e2-final/fixture-load.json;
  - scripts/e2_clarify_final.py, which checks hashes against the clarified freeze and refuses to run twice.
- A semantic diff of all question files shows exactly 19 changes:
  - 5 for GE-2;
  - 5 for GE-3;
  - 9 `admissible_premises` additions (CL-6).
- No other field changed. M, C and P are untouched.
- `matches` and the comparison rule are unchanged, so no scalar/list equivalence was introduced.

## Item 20: the nine GE-2 / GE-3 gold forms

Basis for the shapes:
- measurements contract §2, row `[*].records[*].activities[*].start, end, operator, instrument` | "Window / ids". On its
  own this cell is ambiguous. The reader code confirms the list shape: src/worldmodel/qualities.py:225
  `"instrument": roles.get("instrument", [])`, and laboratory.py:266 iterates `act["instrument"]`.
- facts_about contract §2: `roles` is the content, canonical. src/worldmodel/semantics.py:56 has `roles: dict # core role
  name -> sorted ids`, and physical.py:138 iterates `f["roles"]["part"]`.
- `measurement_calibration`'s `instrument` is a scalar per row (laboratory.py:271). So M-002, M-009, M-018..023 and the
  X-005..008 s1 scalars were correctly left alone.

| Q | Path | Old | New | Fixture check | Verdict |
|---|---|---|---|---|---|
| X-001 | `[attestation=m1].records[*].activities[*].instrument` | `[["gauge-q4"]]` | `[[["gauge-q4"]]]` | m1 instrument gauge-q4; 1 record × 1 activity × 1 instrument | Confirmed |
| X-002 | `[attestation=m2]...instrument` | `[["gauge-q4"]]` | `[[["gauge-q4"]]]` | m2 gauge-q4 | Confirmed |
| X-003 | `[attestation=m5]...instrument` | `[["gauge-q4"]]` | `[[["gauge-q4"]]]` | m5 gauge-q4 | Confirmed |
| X-004 | `[attestation=m6]...instrument` | `[["gauge-r9"]]` | `[[["gauge-r9"]]]` | m6 gauge-r9 | Confirmed |
| X-005 | s2 `[type=depends-on].roles.dependee` | `"cal-house-ostra"` | `["cal-house-ostra"]` | dep-1: cert-1 → cal-house-ostra (one dependee) | Confirmed |
| X-006 | s2 / s3 `...roles.dependee` | `"cal-house-varn"` / `"cal-house-ostra"` | one-element lists | dep-2 → varn (cert-2); dep-1 → ostra (cert-1) | Confirmed |
| X-007 | s2 `...roles.dependee` | `"cal-house-ostra"` | `["cal-house-ostra"]` | dep-3: cert-3 → ostra | Confirmed |
| X-008 | s2 `...roles.dependee` | `"cal-house-ostra"` | `["cal-house-ostra"]` | dep-3 → ostra | Confirmed |
| X-030 | `[attestation=m8]...instrument` | `[["gauge-c2"]]` | `[[["gauge-c2"]]]` | m8 gauge-c2 | Confirmed |

In every row the identities, cardinalities and values are preserved exactly. Only the innermost scalar became a
one-element list.

## CL-6: the nine premise sets, re-derived from the fixtures

| Probe | Query | My derivation | Authored | Verdict |
|---|---|---|---|---|
| G-F-01 | where tip-1 → f-floor @T6 | No relate_frames in e2-f-anchor-assembly. pos-tip is in f-tool, so it is incomparable and no valid derivation exists. | [] | Agree (stricter than literal §0.7; L1) |
| G-F-02 | where drill-7 in f-bench @T7 | pos-drill-1 [T3,T6) and pos-drill-2 [T8,…) don't hold at T7. Any candidate would be direct (WH-23). | [] | Agree |
| G-F-04 | where wheel-1 → f-floor @T4 | No position of wheel-1. part-of is not a rule input (GAP-FRAME-6). | [] | Agree |
| G-F-06 | where drill-7 → f-hall @T4 | pos-drill-1 holds; edge rf-hall-bench (T1, until superseded, never corrected); no same-as for drill-7. | [pos-drill-1, rf-hall-bench] | Agree |
| G-S-01 | transform_between fr-carriage → fr-hall @T5 | Route gc then hg. hg holds [T1,T10); hg2 starts at T10. Neither is disputed (hb-deny is on hb, off-route). | [gc, hg] | Agree |
| G-S-02 | same | same | [gc, hg] | Agree |
| G-S-04 | same | same | [gc, hg] | Agree |
| G-S-05 | fr-gantry → fr-gantry | SD-SPA-2 convention: no derivation, nothing cited. | [] | Agree |
| G-X-03 | s1 measurements, s2 where gauge-q4 → f-lab @T6 | pos-g1 [T3,T10) and fr-lb (rotation 180° about z gives (1.5, 0.75, 1.0)). pos-g2 starts at T10. s1 presents no derivation. | [fr-lb, pos-g1] | Agree |

The author and verifier files agree on all nine (checked: identical sets).

Disclosure: probe-specs-given.json contains the question, plan, probe and gold justification. It does not contain the
evidence, premise or derivation fields. See M1 on the justification text and the unverifiable isolation.

## Verdict table

| Item | Verdict |
|---|---|
| Item 20 / GE-2 (X-001..004, X-030) | Confirmed: established list form; identities, cardinalities and values preserved |
| Item 20 / GE-3 (X-005..008) | Confirmed: role → list of players; values preserved |
| CL-6 premise sets (9) | Correct against the fixtures; route-based reading (L1); isolation record weak (M1); register text truncated (L4) |
| CL-6 disclosure | No premise or evidence gold disclosed; gold justification text was disclosed (M1) |
| CL-8 contract text vs approval | Consistent; one added "not cited" decision (L3) |
| CL-8 text vs `ev_where` / `dv_where` | Consistent, except the `disputed is not False` vs "is true" wording (L2) |
| CL-12 (loader) | Correct: target is the semantic content; others untouched; invalid and ambiguous references refused |
| H-E (values/plan/worker) | Correct: raw ids passed on; uniqueness enforced; can't silently change a raw-id selection (I1) |
| Tests | Cover every listed case at the unit level; gaps in L5 |
| Changes outside approval | None (I3) |
| Blocks third freeze? | **No** |
