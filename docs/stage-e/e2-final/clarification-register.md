# E2 final clarification register (LABS-1.068)

**Applied on `feature/stage-e2-final-evaluation`** for the final evaluation. The original (`1da2020`, 84/192) and
clarified (`510ea1b`, 141/192) freezes and results are unchanged. Machine record:
[benchmark/e2/clarified/corpus-changes-final.jsonl](../../../benchmark/e2/clarified/corpus-changes-final.jsonl)
(`scripts/e2_clarify_final.py`, which edits only content identical to the clarified freeze).

| CL | Kind | What | Authority | Affected |
|---|---|---|---|---|
| CL-6 (option A) | gold (premise sets) | `admissible_premises` for the 9 gap probes calling `where` or `transform_between`; blind author and blind verifier agree on all 9 ([cl6/](cl6/)) | contracts §0.7, TB-20/21, WH-20 to WH-23, SD-SPA-2 | G-F-01, G-F-02, G-F-04, G-F-06, G-S-01, G-S-02, G-S-04, G-S-05, G-X-03 |
| CL-8 | contract text | the approved binding interpretation recorded in `where` §6 | LABS-1.068 approval | (no corpus change; harness behaviour since `267addd`) |
| CL-12 | harness (loader) | `supersedes` on a `measure` step resolves to the earlier measurement's reported content, by the writer's returned `content` recorded per step; unknown and ambiguous targets refused | pack fixture format (`measure` row) | e2-m-mass-1 (4 scored, 2 probes) |
| GE-2 | gold form | `records[*].activities[*].instrument` written as lists of ids | contracts measurements (activities row: ids) | X-001, X-002, X-003, X-004, X-030 |
| GE-3 | gold form | `facts_about` `roles.<role>` written as lists of players | contracts facts_about (content; roles canonical); ontology v0.2 (each role binds players) | X-005, X-006, X-007, X-008 |
| H-E | harness (plan feed) | intermediate selectors resolve fixture-level names; raw ids passed on; a selector must match one item (ambiguity is an explicit plan error) | contracts §0.5 (names) | X-027, X-028 |

## Corpus changes (original and revised)

| CL | Item | Original | Revised |
|---|---|---|---|
| GE-2 | X-001 s1 expected | `{"[attestation=m1].records[*].activities[*].instrument": [["gauge-q4"]]}` | `{"[attestation=m1].records[*].activities[*].instrument": [[["gauge-q4"]]]}` |
| GE-2 | X-002 s1 expected | `{"[attestation=m2].records[*].activities[*].instrument": [["gauge-q4"]]}` | `{"[attestation=m2].records[*].activities[*].instrument": [[["gauge-q4"]]]}` |
| GE-2 | X-003 s1 expected | `{"[attestation=m5].records[*].activities[*].instrument": [["gauge-q4"]]}` | `{"[attestation=m5].records[*].activities[*].instrument": [[["gauge-q4"]]]}` |
| GE-2 | X-004 s1 expected | `{"[attestation=m6].records[*].activities[*].instrument": [["gauge-r9"]]}` | `{"[attestation=m6].records[*].activities[*].instrument": [[["gauge-r9"]]]}` |
| GE-3 | X-005 s2 expected | `{"[type=depends-on].roles.dependee": "cal-house-ostra"}` | `{"[type=depends-on].roles.dependee": ["cal-house-ostra"]}` |
| GE-3 | X-006 s2 expected | `{"[type=depends-on].roles.dependee": "cal-house-varn"}` | `{"[type=depends-on].roles.dependee": ["cal-house-varn"]}` |
| GE-3 | X-006 s3 expected | `{"[type=depends-on].roles.dependee": "cal-house-ostra"}` | `{"[type=depends-on].roles.dependee": ["cal-house-ostra"]}` |
| GE-3 | X-007 s2 expected | `{"[type=depends-on].roles.dependee": "cal-house-ostra"}` | `{"[type=depends-on].roles.dependee": ["cal-house-ostra"]}` |
| GE-3 | X-008 s2 expected | `{"[type=depends-on].roles.dependee": "cal-house-ostra"}` | `{"[type=depends-on].roles.dependee": ["cal-house-ostra"]}` |
| GE-2 | X-030 s1 expected | `{"[attestation=m8].records[*].activities[*].instrument": [["gauge-c2"]]}` | `{"[attestation=m8].records[*].activities[*].instrument": [[["gauge-c2"]]]}` |
| CL-6 | G-F-01 admissible_premises | — | `[]` |
| CL-6 | G-F-02 admissible_premises | — | `[]` |
| CL-6 | G-F-04 admissible_premises | — | `[]` |
| CL-6 | G-F-06 admissible_premises | — | `["pos-drill-1", "rf-hall-bench"]` |
| CL-6 | G-S-01 admissible_premises | — | `["gc", "hg"]` |
| CL-6 | G-S-02 admissible_premises | — | `["gc", "hg"]` |
| CL-6 | G-S-04 admissible_premises | — | `["gc", "hg"]` |
| CL-6 | G-S-05 admissible_premises | — | `[]` |
| CL-6 | G-X-03 admissible_premises | — | `["fr-lb", "pos-g1"]` |

## Independent verification records

- **CL-6:** isolated author and verifier sessions given only the contracts (author edition), ontology, formats,
  the four fixtures and the nine probe specifications ([cl6/probe-specs-given.json](cl6/probe-specs-given.json)); no
  results, observed derivations or cited premises. Agreement on all nine sets; isolation audit clean
  ([cl6/isolation-audit.json](cl6/isolation-audit.json)); command log of both sessions
  ([cl6/command-log.json](cl6/command-log.json): every command ran inside the session's work directory).
- **Items 20 and 30:** an independent reviewer re-derived the nine GE-2/GE-3 forms and the nine premise sets from the
  contracts and fixtures (all match) and reviewed the diff ([independent-review.md](independent-review.md)): no
  blocking finding.

## Review notes accepted into the record

- **M1:** the probe specifications given to the CL-6 sessions included each probe's authored `justification` and
  question text (part of the question specification; written blind at LABS-1.065, before any execution); G-F-06 and
  G-X-03's question texts name the facts asked about. No premise set, evidence set or result was given.
- **L1:** the premise sets use the **strict** reading: only steps that can lie on a valid frame-transform route for the
  asked thing and frames at t. Off-route edges (`cp`, `mq`, `dc`, `hb-fix` in the gantry probes) and a position with
  no route (`pos-tip`, G-F-01) are excluded. A derivation resting on any of them would not be the rule's own; some
  scored gold (F-012) follows a looser reading, which admits more and changes no result.
- **L2:** `evidence.py` treats a chain step whose `disputed` flag is missing as disputed (as `ev_transform_between`
  always has); the contract row says "disputed is true". Conservative; recorded.
- **L3:** the contract's "not cited" row for a position-less candidate's position statement goes one step beyond the
  approved wording ("no supporting evidence"); it matches the harness since `267addd` and F-012's gold. **Recorded for
  confirmation.**
- **L4:** the change record's CL-6 justifications are now complete (no truncation); "§0.12" in the authors' text is
  the author edition's §0.12 (established rules restated).
- **L5:** tests added: the nine sets checked against their real fixtures (visible, applicable, holding at t, not
  corrected, not denied) and their names resolved on a loaded fixture; CL-12's single-attestation fallback and
  attester rules; H-E through the worker process. A test with real deny/correct/end steps rejecting a derivation is
  covered by the set-based check (usability is encoded in the authored set, contracts §0.7).

