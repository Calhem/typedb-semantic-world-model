# Stage E3: engineering quality and TypeDB-native architecture (registered LABS-1.077)

**Status: registered only.** Nothing in this document has been started. LABS-1.077 (items 85-96) registers Stage E3
between Stage E2 and Stage F. No E3 audit, simplification, refactoring or migration is undertaken in LABS-1.077.

## 1. Place in the programme

| Stage | Purpose | State at LABS-1.077 |
|---|---|---|
| E1 | the development benchmark (272 questions) | complete; frozen |
| E2 | semantic evaluation (192 scored questions, supplemental corpus of 29) and the production corrections it found | corrections DI-24..DI-39 and DI-29 at review; e2-r2 specified, not implemented; **E2 is not closed** while D6 criteria are outstanding (LABS-1.077 item 13) |
| **E3** | **engineering quality and TypeDB-native architecture** | **registered** |
| F | (unchanged) | not started |

E3 starts only after E2 is closed or its outstanding criteria are explicitly adjudicated, and after the owner approves
the E3-A brief. E3 does not change semantics: every E3 change is measured against the frozen semantic and performance
baselines (E3-C).

## 2. Architectural objective (item 89)

USWM should predominantly be an **executable ontology implemented through TypeDB schemas and TypeQL functions**,
supported by a **lightweight Python SDK**. Python-side semantic logic must ultimately carry an explicit technical
justification wherever a practical native TypeDB implementation is unavailable (item 90).

No percentage target is set for Python versus TypeQL (item 94). The objective is judged per piece of semantic logic,
by the criteria in §4.

**Baseline facts (for orientation only, measured at `main` 7ade247; not targets):**

| Measure | Value |
|---|---|
| Python library (`src/worldmodel`, lines incl. comments) | about 10,300 |
| TypeQL schema (`schema/**/*.tql`, lines) | 458 |
| TypeQL functions defined in the schema | 2 |
| Tests (`tests/`, lines) | about 18,800 |
| Evaluation harnesses (`evaluation/`, lines) | about 3,800 |

These numbers show where the semantics live today (almost entirely in Python: judgement, identity, temporal
reasoning, constraint application, causal lifting, spatial chains, measurement comparison). They are not a measure of
quality and are not to be optimised as such.

## 3. Parts

### E3-A: independent, read-only audit (item 86)
- **Independent:** performed by reviewers who did not write the code under review, with no access to production results
  after the LABS-1.077 boundary beyond the frozen baselines, and briefed from the code, schema, contracts and decision
  records, not from the authors' conclusions.
- **Read-only:** no code, schema, data, test or document outside the audit's own report changes during E3-A.
- **Scope (item 91):** unnecessary abstractions; duplication (parallel mechanisms for one concept, e.g. several
  judgement or evidence-side representations); dead code and retired paths kept for compatibility; historical
  complexity (flags, migrations, compatibility presentations); test quality (what is pinned by behaviour, by
  implementation, by snapshot); schema complexity; database utilisation (what is computed in Python that the database
  could answer, query counts, round trips, transaction scopes).
- **Essential vs accidental (item 92):** every finding is classified as **essential semantic complexity** (required
  by an approved decision or contract: e.g. per-perspective acceptance, knowledge time, half-open validity, identity
  classes) or **accidental implementation complexity** (an artefact of how it was built: e.g. a representative
  account kept for compatibility, duplicated loaders, flags kept after a correction).
- **Deliverables:** an inventory of semantic logic by location (Python function, TypeQL function, schema rule), each
  classified; a list of native migration candidates (§4); a simplification list; a TypeDB capability register (§5);
  a test-quality assessment. No recommendation is implemented in E3-A.

### E3-B: approved simplifications and native migration (item 87)
- Only items the owner approves from E3-A.
- One attributable change at a time, as in E2's correction programme: defect or equivalence tests at the preceding and
  new revision on both query paths; full suite in four configurations; reference regressions.
- A migration moves semantic logic from Python into TypeQL functions or schema constraints. Python remains for the
  SDK surface (connection, transactions, argument checking, presentation) and for logic with a recorded justification.

### E3-C: revalidation (item 88)
- Against the **frozen semantic baselines**: E1 (original and revised), E2-r1 (and e2-r2 once frozen and adopted), the
  supplemental corpus, the 106,752-answer reference regression on the four reference database configurations and the
  398-view regression. Expected result: no answer changes, or only changes attributed to an approved E3-B decision.
- Against the **frozen performance baselines**: the established latency thresholds (selective and full paths), query
  counts per reader, ingest. A material regression blocks adoption of the change that caused it.

## 4. Criteria for native migration candidates (item 93)

Each candidate is evaluated on four criteria, recorded per candidate:

| Criterion | Question |
|---|---|
| Correctness | Can the TypeQL form express the approved semantics exactly (open-world reading, perspectives, knowledge time, half-open validity, identity classes), and can equivalence with the Python form be demonstrated on the frozen baselines? |
| Performance | Does it reduce or increase queries, round trips and latency on both query paths, measured under the established protocol (INFRA-1 isolation, sleep prevention)? |
| Readability | Can an ontology reader find and understand the rule in the schema without reading Python? |
| Maintainability | Is it testable in isolation, versionable with the schema, and migratable for existing databases? |

A candidate that fails correctness is not migrated, whatever its other merits. A candidate whose TypeQL form is not
practical (a capability limitation, §5) keeps its Python form with that justification recorded (item 90).

## 5. TypeDB capability limitations (item 95)

Limitations met while evaluating native forms are recorded **separately**, as potential database product feedback, in
a TypeDB capability register created by E3-A (in this public repository: no private reproduction is published without
the owner's approval) and summarised in the
E3-A report: what was attempted, the TypeDB version, a minimal reproduction where possible, and the workaround. Known
entries before E3: the F6 supersession-lookup planner behaviour (private reproduction, not published without the
owner's approval), CNT5 role-name nondeterminism, and the first-query-after-bulk-load delay. A limitation is never
recorded as a USWM defect, and a USWM defect is never attributed to TypeDB without a reproduction.

## 6. Constraints

- No E3 work during LABS-1.077 (item 96).
- No arbitrary Python-to-TypeQL ratio (item 94).
- Semantics are fixed by the approved decisions and contracts: E3 changes how the semantics are implemented, never what
  they are. A semantic question found during E3 is raised as a decision for the owner, not resolved inside E3.
- Retained reference databases are never modified; migrations are validated on disposable copies.

## 7. Registered at LABS-1.078

- Latency costs of DI-39 and DI-29 accepted for E2; investigations **E3-INV-1** (DI-39 performance and native
  execution, high priority), **E3-INV-2** (DI-29 performance, lower priority) and **E3-INV-3** (data contracts and type
  safety, from the 29-D incident): [../labs-1078/e3-preparation.md](../labs-1078/e3-preparation.md).
- Preliminary baseline at the integrated DI-29 revision: [../labs-1078/e3-baseline.md](../labs-1078/e3-baseline.md).
- The E3-A reviewer brief, with the Python-independent execution test:
  [../labs-1078/e3a-reviewer-brief.md](../labs-1078/e3a-reviewer-brief.md). E3-A has not started.
