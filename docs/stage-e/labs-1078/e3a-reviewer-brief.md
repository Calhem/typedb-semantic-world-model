# E3-A: independent architectural audit, reviewer brief (LABS-1.078 items 114-119)

**Not started.** E3-A begins only after E2 is closed or its outstanding criteria are adjudicated, and after the owner
approves this brief.

## Primary objective

**Maximise native TypeDB implementation of USWM semantics.** USWM should be an executable ontology: schema, schema
constraints and TypeQL functions, with a lightweight Python SDK for connection, transactions, argument checking and
presentation. For every piece of semantic logic now in Python, the audit asks whether it can be eliminated by:
1. **schema design**: types, roles, annotations, cardinalities or ownership that make the rule structural;
2. **TypeQL functions**: stored functions computing the judgement in the database;
3. **more effective queries**: fewer round trips, the database doing the filtering, joining or traversal that Python
   does now.

There is **no code-percentage target** (item 119). The measure is per piece of logic: is it native, and if not, is
there a recorded, evidenced reason?

## Who and how

- **Independent:** reviewers who did not write the code. Brief them from the code, schema, contracts and decision
  records, not from the authors' conclusions. They get no production results after the LABS-1.077 boundary beyond the
  frozen baselines.
- **Read-only:** no change to code, schema, data, tests or documents outside the audit's report. Experiments with
  TypeQL run only on disposable databases or disposable copies, never on retained databases.
- **Inputs:**
  - the code (`src/worldmodel`);
  - the schema export (`docs/stage-e/labs-1078/schema-export/`);
  - the reader contracts (`benchmark/e2/spec/reader-contracts.md`, `docs/readers/`);
  - the decision records (`docs/stage-e/stage-e2-decisions.md`, `stage-e2-semantic-decisions.md`, the LABS decision
    files);
  - the baseline ([e3-baseline.md](e3-baseline.md));
  - the registered investigations E3-INV-1 to E3-INV-3 ([e3-preparation.md](e3-preparation.md) §2);
  - the programme ([../labs-1077/stage-e3-programme.md](../labs-1077/stage-e3-programme.md)).

## What the audit delivers

1. **Inventory of semantic logic by location.** Each Python function, TypeQL function or schema rule that implements a
   semantic decision, with the decision it implements. Each is classified as essential semantic complexity or
   accidental implementation complexity (programme §3).
2. **Native-migration assessment, per piece of logic:**
   - `native now`: already computed by the database;
   - `native candidate`: a concrete TypeQL or schema form is proposed and evaluated on the programme §4 criteria
     (correctness, performance, readability, maintainability);
   - `Python, justified`: it cannot practically be native today.
   Start with the readers with the most Python logic (`dynamics.changes`, `physical.where`, `model._question` and the
   judgement layer) and with E3-INV-1.
3. **Evidence for every "cannot be native" claim (item 117).** A claim that TypeDB cannot express or efficiently
   execute something must include:
   - the TypeQL attempted;
   - the TypeDB version (3.14.1);
   - the observed result: an error, a wrong answer, or a measured cost under the established protocol;
   - where possible, a minimal reproduction on a disposable database.
   "Probably not possible" or "too complex" is not evidence. Verified limitations go to the TypeDB capability register
   (programme §5), separately from USWM findings.
4. **Simplification list** (duplication, dead or retired paths, compatibility layers), and a **test-quality
   assessment**.
5. **Data contracts and static analysis** (E3-INV-3): where internal dictionaries cross module boundaries without a
   declared shape, and which tools would enforce one.
6. **The Python-independent execution test**, designed and piloted (below).

## Proposed Python-independent execution test (item 118)

**Purpose.** Measure, with evidence rather than opinion, how much of USWM's semantics the database can execute on its
own, and keep that measurement repeatable as E3-B moves logic into TypeQL.

**Method:**
1. **Environment:** a disposable copy of a reference database (for example `wm-probe-stage-e`, copied by the
   existing copy procedure; retained databases are never touched). The schema is loaded from
   `schema-export/uswm-full-schema.tql`, plus any candidate TypeQL functions under test.
2. **Execution without Python:** questions are sent as TypeQL text through TypeDB's HTTP API (as in the schema export's
   load check) or the TypeDB console. No driver and no `worldmodel` import, and no post-processing beyond reading the
   answer rows. The query texts are files in the repository.
3. **Questions:** a fixed, versioned set drawn from the reader contracts, covering each semantic area:
   - record lookup (what is attested in a world);
   - judgement at a time (`holds`, with acceptance, polarity and half-open validity, under the system perspective);
   - knowledge time (`as_of`);
   - perspectives;
   - identity (same-as classes);
   - functional-slot conflicts;
   - temporal ordering (`before`);
   - causal lifting through describes links (DI-28);
   - spatial chains (`transform_between`);
   - measurement comparison.
   Each question has its expected answer from the frozen E1/E2 gold or the Python reader on the same copy, recorded
   before the TypeQL run.
4. **Classification per question:**
   - `native-complete`: the TypeQL answer equals the expected answer exactly;
   - `native-partial`: the database returns the right candidate records, but part of the judgement needs Python;
     name that part;
   - `not native`: with the evidence required above.
5. **Report:** per semantic area, the classification, the query text, the latency (protocol as in E2: INFRA-1
   isolation, sleep prevention) and the round-trip count, beside the Python reader's figures.
6. **Use in E3:** the same test, rerun after each approved E3-B change, shows each change moving a question towards
   `native-complete` without changing the answer (E3-C).

The test is a measurement, not a target: a question that stays `not native` with good evidence is an acceptable
outcome.

## Constraints

- Semantics are fixed by the approved decisions and contracts. A semantic question found during the audit is raised
  for the owner, not resolved in E3.
- No refactoring, optimisation, schema redesign or migration during E3-A (item 120). No Stage F work (item 121).
- Do not publish any private reproduction (for example F6) without the owner's approval.
