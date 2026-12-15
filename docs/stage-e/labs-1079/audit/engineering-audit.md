# Engineering audit: `src/worldmodel`, `schema/`, `tests/` (LABS-1.079, E3)

Static reading of the checkout at the validated revision. No database was used. Every path is relative to the
repository root (`<repo>/`). Supporting evidence produced for this audit is in `ea/` next to this report:
`ruff_src.txt`, `ruff_tests.txt` (ruff pyflakes/bugbear rules), `complexity10.txt` (McCabe > 10),
`dict_shapes.txt` and `dict_shapes.py` (census of dict-literal record shapes), `annot.py`, `funclen.py`.

## 1. Summary

1. The domain semantics (bitemporal attestations, perspectives, supersession, world inheritance, identity classes,
   declared and attested single-value constraints, frame-chain verification, multiplicity, B-time) are genuinely
   intricate and mostly well isolated in two pure modules (`semantics.py`, `spatial.py`). That part is essential.
2. Around it, most of the complexity is accidental or historical: one 189-method class assembled from six
   interdependent mixins; ~150 distinct untyped dict shapes and positional tuples crossing module boundaries; zero
   type annotations; no linter or type checker configured.
3. Two query paths are maintained side by side (`selective` plus four class-level switches), only to serve as a test
   oracle; production never takes the reference branches.
4. Database access is chatty: per-subject, per-id and per-description query loops, and several readers load every
   event of a world and filter in Python, although a filtered load already exists.
5. Two pieces of unreachable code reference undefined names, a method is silently shadowed, and about 25 definitions
   or imports are unused. A default linter would have reported all of them.
6. The DI-29-D `sides` failure is one instance of a systemic problem: record shapes are defined by whichever code
   builds the dict. A typed edge record with one constructor, plus a type checker, would have caught it.
7. The test suite is large (1,155 tests) and asserts mostly on answers. But it is organised by ticket, couples to
   private methods and to the evaluation harness, and doubles as the reason the reference paths exist.

## 2. Findings

Severity: H/M/L. Nature: **E** essential (the domain needs it), **A** accidental (implementation choice), **H** historical
(kept for older versions, data or process). "Removable" means the code can be deleted, not merely simplified.

| id | category | sev | nature | location | finding | recommendation | removable |
|---|---|---|---|---|---|---|---|
| EA-1 | dead code | M | H | `src/worldmodel/model.py:1358-1365`; `src/worldmodel/organisation.py:292-305` | Unreachable blocks after `return`. Both reference undefined names (`ids`; `report`: ruff F821). They are left over from refactorings and would crash if reached. | Delete. Enable ruff `F`. | yes |
| EA-2 | dead code | L | H | `model.py:773-778` vs `model.py:1988-1997` | `WorldModel.find` is defined twice. The first is silently overridden (ruff F811). | Delete the first. | yes |
| EA-3 | dead code | L | H | `dynamics.py:555` `_key_of`; `migration.py:358` `now_utc`; `spatial.py:87` `IDENTITY`, `:102` `boxes_equal`; `semantics.py:148` `occupied_end`, `:157` `TEMPORAL_KINDS`; `model.py:73` `ROLE_MULTIPLICITIES`; 19 unused imports (`model.py:10` `functools`; ten `from .model import READ/WRITE` inside functions, e.g. `qualities.py:40,69,79,87,172,182`) | No reference anywhere in `src`, `tests`, `scripts`, `evaluation` or `benchmark` (grep). Test files define their own `IDENTITY`. | Delete. | yes |
| EA-4 | historical shim | L | H | `semantics.py:310-314`; `model.py:1770-1774` | `semantics.certainly_before` is a retired stub that raises. `WorldModel.certainly_before` is live with a different meaning. One name, two behaviours. The stub's only reference is a fallback import in a test (`tests/test_zz_di36a_occurrence_order.py:45-48`) that is never taken. | Delete the stub. Remove the test fallback. | yes (stub) |
| EA-5 | historical compat layer | L | H | `model.py:723-734` (`_batch`; `_writing(batch)` ignores `batch`); `batch=` on `describe_event` `:851`, `attest` `:906`; `dynamics.py:137-145`; `qualities.py:156-165` | The `batch=` argument is a no-op since operations (DI-8), as its docstring says ("accepted for compatibility"). No caller outside the package passes it (0 hits in tests/scripts/evaluation). `measure` is already `@atomic`. | Remove the parameter and `_batch`. | yes |
| EA-6 | dual paths / flags | H | H/A | `selective` branches at `model.py:1314,1379,1511,1616,1649,1922,1952`, `dynamics.py:361,363`, `judgement.py:345`, `physical.py:213,419`; switches `SUPERSESSION_TWO_STEP` `model.py:1191,1198-1204`, `SKIP_ABSENT` `:1293,1300`, `SCOPE_OCCURRENCE` `:1787,1806-1821`, `ANCHOR_MAX` `:1229,1236-1239` | Every reader exists in a selective form and a "reference" form (full load, pre-O-1, pre-O-3, pre-F6). Production code never sets any switch to its reference value; only tests do (187 toggles; 30 files compare paths; `tests/conftest.py` `WM_SELECTIVE=0`). The oracle is not independent: both paths share the judgement code, so it checks only the loading filters. | Keep one path in the library. Move the full-load oracle into a test helper that loads everything and calls the same pure judgement. Delete the four switches and their old-form branches. | yes (reference branches), after the test helper exists |
| EA-7 | module boundary | H | A | `model.py:241` (`class WorldModel(JudgementMixin, PhysicalMixin, DynamicsMixin, QualitiesMixin, AgencyMixin, ProfileMixin)`) | One class with 189 callables (110 public, 79 private). The mixins are not separable: JudgementMixin needs `_judge`, `_class`, `_conflicts` and `_load` from model.py, and PhysicalMixin needs `facts_about`, `_view` and `_records`. 22 function-local `from .model import …` dodge the circular imports this creates. | See §4. Extract a loader (TypeQL to records), a pure judgement engine taking records, and readers as thin functions over both. | no |
| EA-8 | weak typing / data contracts | H | A | dict census: 174 dict literals with ≥3 string keys, 152 distinct key sets (`ea/dict_shapes.txt`); content class tuple indexed positionally 40 times (`cls[0]`, `cls[1]`, …; e.g. `model.py:1423-1425`, `judgement.py:378-380`); `changes()` timeline 4-tuples `dynamics.py:442`, read as `prev[1][0][0]`, `before[3]` at `:450-460,533-546`; supersession 7-/8-tuples `model.py:1199-1222,1183,1276`; `_frame_edges` returns a list or a 2-tuple depending on a flag (`physical.py:233`); 0 of 520 functions annotated (`ea/annot.py`) | Internal records have no declared shape. Private fields travel inside public dicts under `_`-prefixed keys (55 occurrences, e.g. `_record`, `_starts`, `_use`, `_roles`). They are stripped by four copies of a filter (`agency.py:78`, `organisation.py:80`, `laboratory.py:63`, `qualities.py:313`) or `pop`ped (`dynamics.py:1081-1086`). This is the class of failure in §3. | Frozen dataclasses for internal records (content key, timeline state, supersession row, frame edge, event-role account). `TypedDict` for public reader outputs, which keeps the dict API the contracts and harness use. Add a type checker. | no |
| EA-9 | duplicate semantic mechanism | M | A (contract-bound) | per-attestation rule ("polarity and usable"): `model.py:1782-1783` (`descriptions`), `:1814-1817` (`occurrence`), `dynamics.py:113-116` (`_Memo.occurrences`), `:699-700` (`occurrences_of`); canonical rule: `dynamics.py:29-60` (`link_state`), `:560-572` (`_links`) | "Does description D describe occurrence O" is decided two ways. Some readers use any one usable positive attestation. The DI-28 causal readers use the canonical judgement (a usable assertion against a usable denial is DISPUTED there, but listed by the first rule). Both are bound by contracts: `occurrence.descriptions` is "usable describes link" (reader-contracts Part A, `occurrence`), and docs/readers/causal.md uses established links. | **Needs owner semantic decision** to unify. Until then, name the two rules explicitly, in one place. | no |
| EA-10 | duplicate semantic mechanism | M | A | `qualities.py:27` (`FAR = 2200-01-01`, "judgement time for timeless link contents"), used at `:226,229`; versus `semantics.py:198-213` (`TIMELESS`) | Two mechanisms for "judge without a time". `FAR` is a real time, so stated intervals still apply: an ended `reports`/`produced` claim is NOT_HOLDING at `FAR`, while `TIMELESS` ignores intervals. Measurements are judged at `t or FAR`. | Use one mechanism. Switching `FAR` to `TIMELESS` can change the `report` label for ended claims: **needs owner semantic decision**. | no |
| EA-11 | duplication | M | A | slot insert ×3: `model.py:665-670`, `profiles.py:354-360`, `profiles.py:464-472`; core-role walk ×2: `profiles.py:162-168` vs `model.py:584-593`; module registry ×2: `model.py:38-56` (`MODULES`) vs `compatibility.py:93-111` (`_CORE`); `PROFILE_PREFIX` ×2 (`profiles.py:47`, `compatibility.py:61`); `SYSTEM` ×5 (`model.py:87`, `agency.py:19`, `dynamics.py:25`, `physical.py:25`, `qualities.py:26`); `_until`/`_public`/`_require` ×3 (`organisation.py:67-80`, `laboratory.py:51-63`, `mechanical.py:45`); module-record read ×2 (`migration.py:174`, `model.py:542`); type-lattice readers ×4 (`model.py:548`, `profiles.py:117`, `schema_export/crosscheck.py:21`, `compatibility.py:313-322`) | The same rule or format is written several times. The slot-id format `predicate|keys|value` and the module versions must be kept in sync by hand. | One `insert_slot(tx, …)`; one module registry with versions, files and requirements; one profile helper module. | partly |
| EA-12 | inconsistent data contract | M | A | `"end" not in attest`: `agency.py:33`, `model.py:2011`, `mechanical.py:56`, `organisation.py:73`, `laboratory.py:57`; `attest.get("end") is None`: `dynamics.py:150,164,718` | The "until superseded unless an end is given" default has two tests. `end=None` passed explicitly gives end basis `unknown` through `grant`/`depend`/`connect`/`appoint`/`employ`, but `until-superseded` through `describe_occurrence`/`claim_effect`/`claim_cause`. | One helper with one rule. Which rule is right is an owner decision if any caller passes `end=None`. | no |
| EA-13 | DB round trips (N+1, repeated loads) | H | A | `model.py:1261-1266` (one `_level` ≈5-8 queries per world level × type × **subject**); `model.py:786-790` (`_kinds_of`, one query per role player on every write); `dynamics.py:194-196` (`_admissible_accounts` without a memo loads **every** event of the world); its loop callers `dynamics.py:1115`, `laboratory.py:343-346` (per activity × instrument), `:92-97`, `agency.py:108-115` (`interval` + `events()` + `_admissible_accounts` = 3 full event loads), `mechanical.py:108-110`, `organisation.py:242-246`; `dynamics.py:786-793` (one query per description) and `:805-809` (one `_contents` per account start); `qualities.py:221-243` (per attestation: `evidence_of`, `_record` ×2 queries, two `_contents`, a full event load in `interval`, `content`, `occurrences_of`, a new `_Memo`); `physical.py:203-206`, `laboratory.py:214-216`, `agency.py:94-98` (a transaction per class); `organisation.py:178-181` (`office_holders` per appointment); `migration.py:237` (all records re-read per target); `physical.py:494` + `:499` (positions loaded twice, identity computed three times in `where`); `physical.py:444,448` (`_search` run twice) | The batching mechanism exists (`typeql.py:53-66` given rows; `model.py:1241-1243` anchors; `_load(contents=…)` `model.py:1251-1256`) but is not used for subjects, ids or descriptions. Query counts were not measured here (static audit). | Batch subjects and ids as given rows. Use `contents=` in `_admissible_accounts`. Pass one memo per question. Load once per reader. | no |
| EA-14 | Python doing DB work | M | A | `physical.py:92-95` (`_facts`: every content about a subject via `facts_about`, then a type filter); `model.py:1995-1996` (`find(world=)` loads every visible attestation); `model.py:2045` (`_closure` loads all part-of/depends-on of the world); `dynamics.py:214` (`account_attestations`); `agency.py:143` (`agency_report`) | Type and subject filters are applied in Python after broad loads, although `_load(types=, subjects=)` expresses them in TypeQL. Perspective judgement and identity closure in Python are essential (per-perspective semantics); the pre-filtering is not. | Push type/subject filters into the existing `_load` parameters. | no |
| EA-15 | historical compat layers | M | H | Core 0.3 path and `upgrade_to_a0` (`model.py:416-433`; non-A0 branches `:649,677-678,787,818-827,832`; `dynamics.py:161`); `upgrade_to_event_roles` / `_multiplicity` / `_instant` (`model.py:441-515`); profile version chains (`mechanical.py:28-42`, `organisation.py:50-63`, `laboratory.py:35-43`) with `upgrade_profile` + temporary-database replay (`profiles.py:371-493`); export down-conversion to formats 2/3 (`schema_export/export.py:242-283`) and four format schemas (`schema_export/validate.py:12-15`); the one-shot migration (`migration.py`) | Every database generation since Core 0.3 stays writable and readable. Readers therefore branch on which modules are installed (`event_role_constraints` `model.py:524-526`, `_level` `:1151-1152`). | Owner decision on which generations must stay supported. Then drop the Core 0.3 path, the 0.1/0.2 profile versions and the format 2/3 writers. | conditional |
| EA-16 | config inconsistency | L | A | `model.py:60` (`DEFAULT_MODULES` = 3 modules, used by `create`, `:349`) vs `:66-68` ("new databases get all of them"); `:72` (`PROFILE_BASE_MODULES = CORE_MODULES[:7]`) | The comment contradicts the default. A base set defined by slice index breaks silently if the list is reordered. | Name the sets explicitly. Fix the comment. | no |
| EA-17 | over-defensive / error hiding | M | A | `typeql.py:73-83` (`opt`: `except Exception` → None), used 99 times | A misspelt variable name, or any driver error on `row.get`, becomes a silent `None` value (an "absent" attribute), which readers treat as data. | Catch only the driver's "variable not in row" error, or check the row's column names. | no |
| EA-18 | complex functions | M | E+A | `dynamics.py:327` `changes` (CC 36, 227 lines); `dynamics.py:761` `_event_roles` (CC 35, 162 lines); `compatibility.py:325` `assess` (25); `profiles.py:396` `upgrade_profile` (22); `model.py:904` `attest` (20); `model.py:1111` `_level` (19); `physical.py:475` `where` (12, 96 lines); `model.py:1608` `_question` (11); `judgement.py:355` `_records` (14) | See §4 for the essential/accidental split per function. | Split along the seams named in §4. | no |
| EA-19 | maintainability | M | H | ~600 ticket/decision identifiers in `src/worldmodel/*.py`; 11 comments of the form "kept out of the docstring, which renders the frozen E2 reader docs" (e.g. `dynamics.py:183-185,983-993,1060-1074`; `qualities.py:204-206`); stale text: `profiles.py:34` ("No domain profile is registered yet"), `model.py:1` ("Core 0.3") | Docstrings are frozen for a benchmark (`evaluation/e2/reader_docs.py`), so current behaviour lives in comments that contradict or extend the docstring. Comments record history ("before DI-33 …") rather than the current rule. | Separate the frozen benchmark copy from live docstrings. Move history to the decision records. | no |
| EA-20 | static analysis | M | A | `pyproject.toml` (no ruff, flake8, mypy or pyright configuration); `ea/ruff_src.txt` | Nothing checks the code. Ruff's pyflakes rules alone report 29 problems in `src` (8 undefined names, 1 redefinition, 19 unused imports, 1 f-string). In `tests`, the 23 F811 hits are pytest-fixture false positives. | Add ruff (F, B) and a type checker to the check loop. | n/a |
| EA-21 | test-only production API | L | A | `semantics.py:175` `applicability`; `qualities.py:177` `_content_key`; `agency.py:140` `agency_report`; `profiles.py:495` `upgrades_available`; `model.py:2082` `parts_in_database`, `physical.py:572` `frames_linked_in_database` (inspection functions with a different semantics from `parts`) | Only tests (and some scripts) call these. `parts_in_database` is a second transitive part-of with other semantics (time and acceptance ignored). | Move them to test helpers or a diagnostics module. Keep the database functions as documented inspection only. | yes (after moving tests) |
| EA-22 | boundary | L | A | `profiles.py:273`, `compatibility.py:140` (import `schema_export.parse`); `schema_export/export.py:87-100` (shells out to `git`) | The "tooling" subpackage is a runtime dependency of the compatibility gate and of profile upgrades. Library code runs git. | Move the parser into the core package. Keep git in scripts. | no |
| EA-23 | small accidental | L | A | `semantics.py:437-445` (`members`/`reach` scan every name per call); `laboratory.py:299-321` (`_reference_check` → `_reference_result` split); `physical.py:23` (`AXES = _AXES` alias); `src/worldmodel/examples/` shipped inside the package | Minor costs and indirection. | Index class members once. Inline the helpers. Move the examples next to the tests. | partly |

Production code does not import `evaluation/`, `benchmark/` or `scripts/` (grep). It cites `benchmark/…/reader-docs.md`
only in comments.

## 3. The DI-29-D data-contract case (`sides` on frame edges)

**Where it is.** A frame edge is a plain dict. The only production producer is `_frame_edges`
(`src/worldmodel/physical.py:227-231`): `{"parent", "child", "transform", "support", "disputed", "sides"}`. Three
other places build edges by hand, without `sides`:

- `tests/test_g_a2_traversal.py:27-29` (`edge()`, used by 15 `R._resolve` calls on a bare `PhysicalMixin()` at `:22`);
- `tests/test_g_a2_verification.py:25-27`;
- `scripts/measure_traversal.py:36`.

DI-29 part D added `sides` to the producer and read it in the consumers. The fix made the consumers tolerant:
`physical.py:337-338` (`"sides": e.get("sides")`, with the comment "callers may pass edges without sides (the resolver's
pre-DI-29 input)"), `:378` and `:402`.

**What it shows.**

- The edge contract is whatever each builder writes. There is no declared shape, no single constructor and no check.
- The fix moved the inconsistency into the output: `transform_between`/`where` now report `chain[*].sides` and
  `search.disputed[*].sides` as a dict for real data, but `None` for edges built elsewhere. The output type depends on
  where the input came from.
- It also left the tests exercising a shape that production never produces. Tolerance was chosen over correcting the
  fixtures.

**How widespread the pattern is.**

- 174 dict literals with three or more string keys, in 152 distinct key sets, in the top-level modules alone
  (`ea/dict_shapes.txt`).
- Around 120 `.get("…")` reads on string keys.
- 55 `_`-prefixed private keys carried inside public dicts.
- Positional tuples for the central records:
  - the content class `(type, ((role, ids), …), params)`, indexed 40 times;
  - the `changes()` timeline 4-tuples;
  - the supersession 7- and 8-tuples;
  - constraint 3-tuples and 5-tuples (`for decl, ks, v in self._constraints(…)`, `for decl, role, kind, module, mult in
    self._event_constraints(…)`).
- At least ten dict shapes cross module boundaries as de facto APIs:

  | shape | produced by | consumed by |
  |---|---|---|
  | `facts_about` entries | `model.py:1932` | `physical.py:92-195`, `agency.py:91`, `dynamics.py:1110` |
  | `events()` entries | `model.py:1767` | `dynamics.py:1107,1142`, `agency.py:109` |
  | `effects_of` entries | `dynamics.py:267` | `mechanical.py:119`, `laboratory.py:105` |
  | `changes()` items | `dynamics.py:537` | `dynamics.py:303-324` |
  | measurements | `qualities.py:249` | `qualities.py:286`, `laboratory.py:332` |
  | `_judgement` | `agency.py:42` | `organisation.py`, `laboratory.py` |
  | `capable` / `is_agent` | `agency.py:76` | `organisation.py:285-290`, `agency.py:121` |
  | `link_report` | `dynamics.py:70` | used throughout `dynamics.py` |
  | `_resolve` result | `physical.py:354-412` | `physical.py:443-531` |
  | `content()` | `model.py:875` | several modules |

- The same defensive pattern appears elsewhere:
  - `qualities.py:347` (`m.get("_record")`: every caller passes it);
  - `dynamics.py:545` (`before[3].get(cls, {"for": [], "against": []})`);
  - `laboratory.py:334,350` (`r.get("activities") or …`, `r.get("calibration")`);
  - `model.py:531` (`d.get("u") or "one"`).

**What would prevent the class of failure.**

1. **A typed internal record with one constructor.** For example `@dataclass(frozen=True) class FrameEdge: parent,
   child, transform, support: tuple, disputed: bool, sides: Sides`, built only by `FrameEdge.from_record(cls, rec)` in
   production and by a `FrameEdge.synthetic(…)` test factory with explicit defaults. A missing field is then a
   construction error at the test site, not a `None` in an answer. The same applies to the content class key, the
   timeline state, the supersession row and the event-role account.
2. **`TypedDict` (total) for public reader outputs.** It declares the shape without changing the dict API that the
   contracts and the evaluation harness rely on.
3. **A static type checker (mypy or pyright) in the check loop.** With (1) or (2) it reports the missing key where the
   dict is built. Without annotations it catches nothing: today 0 of 520 functions are annotated.
4. **Contract-shape tests.** Validate each reader's output against a declared schema once, instead of each test
   asserting the fields it happens to know.

## 4. Module-boundary assessment

**`model.py` (2,087 lines) is at least six modules.**

| lines | responsibility |
|---|---|
| 36-114 | module registry and configuration |
| 176-238 | exception types |
| 287-345 | operations and transactions |
| 347-545 | schema installation and four upgrade paths |
| 547-708 | type and role lattice, slots |
| 710-1064 | writers |
| 1066-1388 | the query planner and loader (`_world_chain`, `_filters`, `_level`, `_supersessions`, `_anchored`, `_load`, `_absent`, identity loading) |
| 1391-1456 | the polarity layer of the judgement (`_class`, `_judge`, `_conflicts`) |
| 1463-1667 | readers (`holds`, `value_at`, `judgement`, `_question`) |
| 1684-1906 | event, move and existence readers |
| 1908-2088 | listings and closures |

The **canonical judgement**, which `judgement.py:1-6` says is the only place content is judged, is split across three
files:

- the polarity layer: `semantics.decide` (`semantics.py:328`) and `model._judge` (`model.py:1401`);
- the functional-slot conflicts: `model._conflicts` (`model.py:1435`);
- the constraint and reason layers: `judgement._records` (`judgement.py:355`).

**Mixins.** The mixins are files, not modules:

- each depends on private methods of the others through `self`;
- 22 function-local imports from `.model` avoid import cycles;
- helpers that `dynamics.py` keeps private (`_account_view`, `_Memo`) are imported by `agency.py:17`, `qualities.py:24`,
  `organisation.py:36`, `laboratory.py:30` and `mechanical.py:15`.

Domain profiles are free functions taking `wm`, while core stages are methods: there are two extension styles.

**Pure modules.** `semantics.py` and `spatial.py` are pure and well bounded; they are the model to follow. The frame
graph algorithms in `physical.py` (`_search`, `_blocks`, `_relevant_edges`, `_resolve`, `:235-412`) are also pure
(static methods; the tests instantiate a bare mixin to call them) and belong with `spatial.py`.

**Suggested seams** (no change in answers):

- `loader` (TypeQL to `AttestationRecord`, batching, anchors);
- `judgement` (all three layers, pure over records);
- `lattice` / `registry` (modules, versions, slots, event-role constraints);
- `writers`;
- reader modules per family (core, causal, spatial, measurement), each a thin function over loader + judgement;
- profiles as they are.

**The complex functions, essential versus accidental.**

- **`dynamics.changes`.** *Essential:* boundary sampling, the world-state vs judgement transition categories, the
  UNKNOWN-gap rule and attribution of claims across activations. *Accidental:*
  - five nested closures;
  - positional timeline tuples;
  - the DI-29 additive fields computed inline in `state_at`;
  - `_judge` and `_attested_conflicts` re-run at every sample over the full pool.
- **`dynamics._event_roles`.** *Essential:* compared accounts, kind-scoped declarations overriding unconditional ones,
  one/set multiplicity. *Accidental:*
  - one query per description;
  - one `_contents` per distinct start;
  - a second identity computation;
  - entry dicts carrying `_group` / `_labels` that are later filtered;
  - near-duplicate player grouping, repeated in `_resolved_role` (`dynamics.py:868-885` vs `:957-968`).
- **`physical.where`.** *Essential:* candidate mapping, verified vs unverified, premise disputes, the label rules.
  *Accidental:* the position and identity reloads (EA-13) and the parallel status rules spread across three branches.
- **`model._level` / `_load`.** *Essential:* world-chain visibility and the fetch of attestation attributes.
  *Accidental:* the ANCHOR_MAX and SUPERSESSION_TWO_STEP old forms, hand-maintained `stats` arithmetic
  (`model.py:1182`), per-subject iteration.
- **`model._question`.** Mostly essential (exact addressing, combining decided records, slot exclusion). *Accidental:*
  the selective/full branch, and `_combined` as a module-level function with local imports and nested helpers
  (`model.py:124-159`).
- **`judgement._records`.** Essential. Readable; its main cost is the untyped class tuple.
- **`compatibility.assess`.** Essential for the gate. *Accidental:* raw driver calls that duplicate the `typeql`
  helpers (`compatibility.py:313-322`) and overlapping `extensions` / `user_extensions` fields (`:248-250,404`).

## 5. Maintainability assessment

**For an experienced engineer new to the project.**

- *Positives:*
  - all values are parameterised and labels are validated (`typeql.py`);
  - operations are atomic, with a clear nesting rule (`model.py:288-335`);
  - refusals are explicit and typed;
  - proposition ids are deterministic;
  - docstrings are detailed;
  - the pure semantic core is testable without a database.
- *Obstacles:*
  - **No types and dict-shaped outputs.** Understanding a reader means reading its producer and every consumer.
  - **A single 189-method class.** Navigation is by grep, and every reader can reach every private helper.
  - **History in comments.** About 600 ticket and decision identifiers, and frozen docstrings that disagree with the
    live behaviour (EA-19). The current rule often has to be reconstructed from "DI-35 35-B … DI-36 36-B …" layers
    (e.g. `dynamics.py:249-262`).
  - **Dense code.** Multi-clause comprehensions, conditional expressions three deep, closures. Correct, but slow to
    review.
  - **Two paths and four switches** to keep consistent on every change (EA-6). Several database generations and
    profile versions to keep writable (EA-15).
- *Static analysis that exists:* none. There is no linter, type checker or formatter configuration in
  `pyproject.toml`, and there are no annotations.
- *What it would catch:*
  - Ruff `F` today finds EA-1 (8 undefined names in unreachable code), EA-2 (shadowed `find`) and 19 unused imports.
  - Ruff `B` finds unused loop variables (`dynamics.py:447,487`, `physical.py:332`) and non-strict `zip` over parallel
    tuples (`judgement.py:481`, `model.py:1584`, `physical.py:69,72`, `spatial.py:69,73,80`).
  - McCabe flags `changes` and `_event_roles`.
  - A type checker would catch the DI-29-D class only once records are typed (§3).

## 6. Test-suite assessment

**Size and character.** 96 files (89 `test_*`), about 20,100 lines, 1,155 test functions. Almost all are live-database
tests (39 files call `WorldModel.create` themselves, besides the shared fixture). Most assertions are on reader answers
(statuses, values, support ids, refusals). That is contract-level and valuable.

**Implementation coupling.**

- 28 files call private methods: `._load(` 43 times, `._resolve(` 15, `._reading(` 9, `._contents(` 6,
  `._event_constraints(` 5, `._content_key`, `._level`, `._constraints`, `._kinds_of`.
- 8 files build `AttestationRecord` directly.
- 2 files hand-build frame-edge dicts (§3).
- Tests flip class-level switches 187 times (EA-6).
- These tests pin the internal structure that a refactoring of the loader or the judgement would change. They are
  also why the reference paths survive in production.

**Duplication.**

- The selective-versus-full equivalence pattern recurs in 30 files.
- Local helpers are re-declared per file: `ref` 15 times, `world` 13, `wm` fixture overrides 24, `space` 9, `link` /
  `acc` / `make` / `build` 6 each.
- Tests are organised by ticket (`test_zz_di33_*`, `test_zz_di35c_*`, `test_h_b4_*`), not by reader or concept, so one
  behaviour (e.g. describes links) is spread over `test_h_b*`, `test_zz_di28_*`, `test_zz_di29_*` and `test_zz_di39_*`.
- 24 files describe defects at earlier revisions, and one carries a version-tolerant import fallback
  (`tests/test_zz_di36a_occurrence_order.py:45-48`).

**Coupling to the evaluation harness.** 29 test files import `evaluation.*` (`evaluation.loader`, `evaluation.e2.*`):
the unit suite depends on benchmark tooling that production does not use.

**Recommendations.**

- Consolidate shared builders into fixtures.
- Replace private-method tests with reader-level tests, or with tests of the pure judgement API once it exists.
- Move the full-load oracle into one test helper.
- Regroup files by reader family.
- Isolate the harness tests in their own directory.

## 7. Removable code, with evidence

| code | evidence |
|---|---|
| `model.py:1358-1365` (unreachable tail of `_selective_identity`) | follows `return` at `:1357`; ruff F821 `ids` undefined |
| `organisation.py:292-305` (unreachable tail of `_official_at`) | follows `return mine` at `:291`; ruff F821 `report` undefined |
| `model.py:773-778` (first `find`) | redefined at `:1988`; ruff F811 |
| `dynamics.py:555-557` `_key_of` | 0 references in src/tests/scripts/evaluation/benchmark |
| `migration.py:358-359` `now_utc` | 0 references |
| `spatial.py:87` `IDENTITY`, `spatial.py:102-103` `boxes_equal` | 0 references (tests define their own `IDENTITY`) |
| `semantics.py:148-158` `occupied_end`, `TEMPORAL_KINDS` | 0 references |
| `model.py:73` `ROLE_MULTIPLICITIES` | 0 references |
| `semantics.py:310-314` retired `certainly_before` | raises; only a dead fallback import in one test |
| `batch=` plumbing: `model.py:723-734`, `:851,858,906,920,962`; `dynamics.py:137-145`; `qualities.py:156` | no-op by its own docstring; 0 external callers |
| 19 unused imports | `ea/ruff_src.txt` (F401) |
| reference branches: `SUPERSESSION_TWO_STEP` `model.py:1191,1198-1204`; `SKIP_ABSENT` `:1293,1300`; `SCOPE_OCCURRENCE` `:1787,1819-1821`; `ANCHOR_MAX` `:1229,1236-1239` | production never sets them; tests only (after moving the oracle into tests) |
| `selective=False` full-load branches (EA-6 list) | used by `tests/conftest.py` (`WM_SELECTIVE=0`), 30 test files and 2 scripts only; removable once the oracle is a test helper |
| conditional on owner decision: Core 0.3 path and `upgrade_to_a0`; profile versions 0.1/0.2 and `upgrade_profile`; export formats 2/3 | EA-15 |

## 8. Limitations

- Static reading only. Query counts and timings were not measured; EA-13 is from the code paths, not from a profile.
  The `stats["queries"]` counter is approximate (`model.py:1182`) and was not used.
- `schema_export/` (~1,500 lines plus the HTML explorer) and `examples/` were read only for their boundaries and
  complexity, not audited line by line.
- Ruff (pyflakes, bugbear, McCabe) was the only analyser available offline; mypy and pyright were not. Dead-code
  detection is grep-based. Dynamic uses (e.g. `getattr`, the harness's reader table in `evaluation/e2/readers.py`) can
  hide callers, so items marked removable were checked by name across `src`, `tests`, `scripts`, `evaluation` and
  `benchmark`.
- Contract coverage was checked only where a recommendation could change an answer (EA-9, EA-10, EA-12). Those are
  marked "needs owner semantic decision". Other recommendations are not believed to change any contract answer, but
  that was not verified by running the suite.
- Of the 96 test files, not every one was read in full; the test-suite figures come from grep and AST counts.

---

## 9. Follow-up (LABS-1.079-A)

Same rules and isolation as above: static reading only, no database used, nothing in the repository changed.
The only history consulted was `git blame` / `git log -L` on the specific lines named below. All paths are relative
to `<repo>`. Supporting scripts and outputs are in `OUT/ea/`:
- `unreachable.py`: an AST scan for statements after `return`/`raise`, and for duplicate definitions.
- `methods.py` and `methods.txt`: the 189-method grouping.
- `dict_owner.py`, `dict_owner.txt`, `dict_split.py` and `dict_split.txt`: the dict census split.

### 9.1 Duplicate methods and unreachable code (EA-1, EA-2, EA-3)

**Completeness.** An AST scan of `src/` (`ea/unreachable.py`) finds exactly three such defects in production code:
- one duplicate definition (`WorldModel.find`);
- two unreachable blocks (below).

The scan finds none in `tests/`. No mixin method is overridden by another class in the MRO: for every
WorldModel attribute name, exactly one defining class was found.

| Item | What actually runs | Who relies on the other version | How it arose (blame / `log -L`, these lines only) | Behaviour change if removed |
|---|---|---|---|---|
| `find`, first copy `src/worldmodel/model.py:773-778` (name only) | Never runs. The second copy at `model.py:1988-1997` replaces it in the class namespace when the class body executes; `dir(WorldModel)` resolves `find` to line 1988. | Nobody can: Python keeps no reference to the first function. Every caller (`examples/lab.py:28,80`, `examples/gearbox.py:211`, 11 `.find(` calls in `tests/`) passes only `name`. The second copy, with `world=None`, runs the same query and returns the same sorted ids. | The first copy came from 7982542 (2026-11-09, core-0.3 Stage A). The second, with `world=`, came from 4b7f3c1 the same day (Stage C), and the first was never deleted. ca20222 (2026-11-13) later edited line 775 in the dead copy as well as line 1991 in the live one: maintenance effort spent on code that cannot run. | None. Delete 773-778. Ruff F811 already reports it. |
| Dead tail of `_selective_identity`, `model.py:1358-1365` | Never runs: it follows the unconditional `return` at 1357. It reads `ids`, which is not defined in this function (ruff F821). | No test can reach it. | These are the old body of `identity(..., ids=)` from a596929 (2026-11-09). 9d33e7a (2026-11-10, the selective-identity fix "F-5") inserted a new two-line body ending in `return` at the top of `identity`. It then added `_identity_links`, `_linked_ids` and `_selective_identity` directly after that, above the old loop. The old loop was never deleted, so Python now parses it as the end of `_selective_identity`. That is why it uses the old function's parameter name `ids`. | None. Delete 1358-1365. |
| Dead tail of `organisation._official_at`, `organisation.py:292-305` | Never runs: it follows `return mine` at 291. It writes to `report`, which is not defined in this function (F821). | No test can reach it. `official_act` (`organisation.py:224`) uses only the live part of `_official_at`. | These are the single-official body of `official_act` from 6a7bc56 (2026-11-11). ef230d4 (2026-11-19, several participants per role) rewrote `official_act` as a per-official loop that ends in `return report`, and left the old body below that return. That was already dead code. f42c87d (2026-12-08) extracted the loop body into the new `_official_at`, and the stranded block, still dead, ended up after `_official_at`'s `return mine`. It has been dead for about 4 weeks through two refactors. | None. Delete 292-305. |
| Other definitions nothing calls (EA-3): `dynamics.py:555` `_key_of`, `migration.py:358` `now_utc`, `spatial.py:87` `IDENTITY`, `spatial.py:102` `boxes_equal`, `semantics.py:148` `occupied_end`, `semantics.py:157` `TEMPORAL_KINDS`, `model.py:73` `ROLE_MULTIPLICITIES`; the retired stub `semantics.py:310` | Defined and never referenced. | A by-name grep over `src`, `tests`, `scripts`, `evaluation`, `benchmark` and `examples` finds no caller (section 7). | Not traced. Only the lines named by the coordinator were blamed. | None expected. Dynamic lookup (`getattr`) is the only way these could be used, and no such use was found. |

**The pattern.** Both unreachable blocks arose the same way:
1. An edit put a new body and its `return` above the old body.
2. The edit never deleted the old body.
3. A later insertion or extraction moved the boundary, so the leftover lines now sit inside a different function.

Three properties of this defect class matter:
- **Tests cannot catch it.** The code never executes, so no test can fail because of it.
- **Review is unlikely to catch it.** The diffs look like additions.
- **A linter catches it at once.** Both blocks use names that do not exist in their new function, so pyflakes F821
  flags them, and F811 flags the duplicate `find`.

So the fix is a process fix, not a semantic one:
- run `ruff check --select F` (pyflakes) in the checks and fail on F811, F821 and F841;
- optionally add a rule that flags code after an unconditional `return` (e.g. pylint W0101).

No owner semantic decision is needed: removing these blocks cannot change any answer.

### 9.2 The 189 WorldModel methods, grouped by responsibility

Method: `ea/methods.py` imports `worldmodel` without a database, walks `dir(WorldModel)` (MRO-resolved, so the shadowed
`find` is excluded) and takes each callable's source span with `inspect`. Lines include docstrings. The grouping is by
hand, from each body. The total is 189 methods and 3,975 lines.

| Group | Methods | Lines | Could native TypeDB execution remove or shrink it? |
|---|---:|---:|---|
| A. Connection, transactions, caches (`operation`, `_reading`, `_writing`, `_batch`, `create`, `open`, `_now`, `_mint`, `_reset_caches`) | 9 | 123 | No. This is essential plumbing. `_batch` is a historical layer (EA-5), not database work. |
| B. Writes (`attest` 90 lines, `end`, `accept`, `record_event`, `move`, `destroy`, `measure` 60, `declare_slot`, `_ensure_proposition`, `relate_frames`, `grant`, `claim_*`, `define_*`, ...) | 28 | 510 | Slightly. Schema cardinality annotations and `@key`/`@unique` could take over some write-side checks, e.g. proposition de-duplication in `_ensure_proposition` (`model.py:809`) and role-cardinality checks (`operations.py:19`). Attestation semantics (stance, basis, B-time) stay. |
| C. Schema vocabulary / type lattice (`_schema_lattice`, `ancestors`, `is_a`, `core_type`, `core_role`, `role_names`, `check_roles`, `mandatory_roles`, `slots`, `proposition_types`, ...) | 17 | 139 | No. `_schema_lattice` (`model.py:548`) reads `sub!` once per schema and caches it. That is already the cheap way to answer the many `is_a` calls, and per-call `sub` queries would add round trips. |
| D. Loading and queries: read, filter, join (`_level` 74, `_load` 41, `_supersessions` 30, `_filters` 28, `_scope_rivals` 39, `_slot_rivals` 22, `_contents`, `content`, `_attestation`, `_world_chain`, `_anchored`, `_absent`, `_view`, `find`, `_facts`, `account_attestations`, `_holdings`, ...) | 35 | 531 | **Yes, the biggest gain.** Several methods exist only to work around query cost or to filter and join in Python (list below). `_level`, `_load`, `_filters` and `_supersessions` would shrink but not vanish: assembling attestation records with acceptances and supersessions is real work. |
| E. Judgement: acceptance, conflict, constraints (`_judge`, `_records` 67, `_question` 60, `_value` 40, `_conflicts`, `holds`, `value_at`, `facts_about`, `_attested_conflicts`, `_judge_constraints`, ...) | 19 | 437 | Little. This is the essential, contract-bound semantics: stance, polarity, perspective acceptance, supersession, attested constraints. Only the rival *loading* it triggers (D: `_scope_rivals`, `_slot_rivals`) would shrink. Moving the judgement itself into functions is outside this audit and would need owner semantic review. |
| F. Identity (`identity`, `_identity_links`, `_linked_ids`, `_selective_identity`) | 4 | 51 | Mostly. The frontier loop in `_identity_links` (`model.py:1320`), the 50-id chunked existence probe in `_linked_ids` (`model.py:1337`) and `_selective_identity` all compute same-as reachability in Python, one round trip per hop. A recursive function could return that reachability in one query. Union-find with conflict handling (`semantics.Identity`, ID-4/ID-5) stays in Python unless re-expressed. Not attempted; see 9.6. |
| G. Temporal and dynamics: events, accounts, causes (`changes` 227, `_event_roles` 162, `causes_of` 83, `effects_of` 62, `occurrence` 49, `explain`, `_resolved_role`, `_outcome_transitions`, `exists`, ...) | 30 | 1,027 | Mostly no. Admissible accounts, B-time windows, multiplicity and causal applicability are essential semantics. The joins inside `_event_roles` (accounts × roles × records, `dynamics.py:801-834`) and the per-event loops in `_events_claiming` (`dynamics.py:676-690`) would shrink with batched queries, but the logic stays. `account_attestations` (`dynamics.py:211`) would disappear: it loads every event attestation in the world and filters by content in Python. |
| H. Structural and spatial traversal (`where` 96, `_resolve` 72, `transform_between` 47, `_closure` 42, `_blocks` 39, `frame_info`, `_search`, `_relevant_edges`, `_frame_edges`, `poses`, `materials`, ...) | 17 | 505 | Partly. Graph reachability (`_closure` `model.py:2039`; `_frame_edges`/`_search`/`_relevant_edges` `physical.py:210-327`) is database work: the schema already has `parts_in` and `frames_linked`. Those functions ignore time, acceptance and perspective (`model.py:2083`, `physical.py:573-574`), though, so they are not drop-in replacements. Composing transforms numerically, the verification status and biconnected blocks (`_blocks`, `_resolve`) are essential arithmetic and stay in Python. |
| I. Quantities and agency readers (`compare_measurements` 51, `_measurement_entries` 46, `check_action`, `capable`, `convert`, `_in_si`, ...) | 13 | 271 | No. Unit arithmetic and interval overlap are essential. `_holdings` (in D) filters with a Python lambda (`agency.py:49-50`) that a query could do. |
| J. Compatibility, migration, profiles (`upgrade_profile` 98, `install_profile` 73, `upgrade_to_*` ×4, `has_*` ×2, `compatibility`, `_schema_differences`, ...) | 15 | 366 | No. This is application lifecycle work. The `upgrade_to_*` / `has_*` part is historical (EA-15) and would go if old databases were no longer supported, not because of native execution. |
| K. Tooling: native comparison (`parts_in_database`, `frames_linked_in_database`) | 2 | 15 | These *are* the native versions. They would become the implementation of H's reachability (once made time- and acceptance-aware) or be removed. Only tests use them: `tests/test_m1_core.py:101`, `tests/test_g_a1_physical.py:91`, `tests/test_g_a2_spatial.py:114`, `tests/test_g_a2_traversal.py:223`. |

**Methods that would disappear entirely if the database did the work.** These are candidates; no TypeQL was
attempted, see 9.6.

| Method or switch | Location | Lines | Why it would go |
|---|---|---:|---|
| `_absent` and `SKIP_ABSENT` | `model.py:1293-1306` | 12 | A probe whose comment says it exists to dodge the planner cost of the subject-bound head (`model.py:1288-1293`). |
| `_anchored`, `ANCHOR_MAX` / `ANCHOR_CHUNK` | `model.py:1228-1244` | 14 | Chunks query inputs and falls back to the pre-O-1 form, a workaround for query cost. |
| `SUPERSESSION_TWO_STEP` branch | `model.py:1191-1222` | part of 30 | One of two forms of the same supersession query is kept. |
| `_identity_links`, `_linked_ids`, `_selective_identity` | `model.py:1320-1357` | 44 | Python-side reachability. |
| `_world_chain` | `model.py:1067` | 14 | A Python loop over `branching`, one query per ancestor world. |
| `_kind_of_id` | `dynamics.py:722` | 4 | A per-id wrapper. |
| `account_attestations` | `dynamics.py:211` | 9 | Load everything, then filter in Python. |
| `_facts` | `physical.py:92` | 4 | Calls `facts_about` for every type, then filters by type in Python. |
| `_closure`, `_frame_edges`, `_search`, `_relevant_edges` | `model.py:2039`; `physical.py:210-327` | 118 | Graph search over edges fetched into Python. |
| `parts_in_database`, `frames_linked_in_database` | `model.py:2082`; `physical.py:572` | 15 | Merged into the above. |

Together these are about 15 methods and about 235 lines (6% of the 3,975 lines). The `selective` branches (12 sites,
9.4) would also go, but that is a separate decision.

**Conclusion.** Native execution mainly improves round trips and removes workaround switches; it does not make the
class small. About 2,100 of the 3,975 lines are in E, G, H (numeric part) and I: essential semantics in Python.
The size problem of `WorldModel` is mostly a module-boundary problem (EA-7, section 4), not a symptom of re-doing
database work.

### 9.3 Dict census split: internal state vs public responses

The 174 dict literals with at least 3 string keys (EA-8) are classified here by the function that builds them.
Script: `ea/dict_owner.py`. Lists: `ea/dict_split.txt`. "Contract-bound" means the function is a reader in
`benchmark/e2/spec/reader-contracts.md`, or a helper whose output is placed into that reader's response.

| Class | Literals | Functions | Examples |
|---|---:|---:|---|
| (a1) internal semantic state passed between functions or modules | 30 | 18 | `_event_roles` accounts (`dynamics.py:801-802`, 833-834), `_events_claiming` (`dynamics.py:683-690`), `_frame_edges` (`physical.py:227-231`), `_attestation` (`model.py:1023-1026`), `content` (`model.py:875`), `_holdings` (`agency.py:52-53`), `qualities._record`, migration internals, module constants |
| (a2) internal write payloads (`**attest` keyword dicts) | 18 | 15 | `model.attest`, `qualities.measure`, `organisation.appoint` |
| (b1) public responses bound by reader contracts | 77 | 33 | `physical._resolve` (14), `changes` (7), `where`, `transform_between`, `frame_info`, `occurrence_status`, `causes_of`, `effects_of`, `explain`, `measurements` entries, `office_holders`, `facts_about`, `_value` |
| (b2) public responses not bound by a contract (profile readers, tooling reports) | 49 | 27 | `organisation._official_at` (7), `laboratory.provenance` (7), `migration.migrate`, `agency.check_action`, `profiles.upgrade_profile` |

This census counts dict *literals* only. Two kinds of internal dict structure are not literals with string keys:
- **dicts built incrementally:** e.g. `out = {}` then `out["roles"]...`;
- **dicts keyed by ids:** the `{id: AttestationRecord}` pool that `_load` returns (`model.py:1250`), the `records` maps
  keyed by `(description, start)` in `_event_roles`, and the `_Memo` caches (`dynamics.py:78`).

The core records are already typed dataclasses: `AttestationRecord`, `Window`, `Replacement`
(`semantics.py:29-52`), and `ContentJudgement`, `Constraint`, `AttestedConstraint` (`judgement.py:46-74`).
The untyped shapes sit one layer out: between readers, and in responses.

**Public and internal keys share one dict.** In two places one dict is both the internal record and the start of the
response, with internal fields marked by a leading underscore:
- `_event_roles` builds accounts with `_use`, `_start`, `_roles`, `_compared`, `_group`, `_labels`. It removes them
  by convention at `dynamics.py:913`: `{k: v for k, v in j.items() if not k.startswith("_")}`.
- `_events_claiming` mixes `_starts`, `_attestations`, `_claim_support`, `_links_considered` with public keys.
  `dynamics.py:484,514-516` reads them back.

Nothing checks that underscore keys never reach a contract response. That relies on every consumer remembering to strip
or copy. A typed internal record, with the response built from it, removes the convention.

**Internal shapes that exist only because Python re-does database work:**
- **Frame edge dict** (`physical.py:227-231`): an adjacency list for Python breadth-first search. This is the
  DI-29-D shape (section 3).
- **The `pool=` plumbing:** the full `{id: AttestationRecord}` pool is passed as `pool=None if self.selective else atts`
  at `model.py:1649,1922,1952`, `dynamics.py:361,363` and `judgement.py:345`. It exists for the full-load path (9.4),
  so rival loading can be skipped there.
- **`_world_chain`:** a list of `(world, vlim, klim)` tuples and the `levels` map (`model.py:1258-1259`). Inheritance
  is resolved in Python.
- **The supersession 8-tuples** (`model.py:1275`): a join of supersessions to the visible set, done in Python.
- **The `absent` cache dict** (`model.py:1260`) and the anchor chunk rows (`model.py:1238-1243`): planner workarounds.
- **The underscore-keyed accounts in `_event_roles` and `_events_claiming`:** Python joins of accounts, roles,
  records and describes links.
- **The `_Memo` caches** (`dynamics.py:78`): they exist to avoid repeating the same reads within one reader call. They
  are an accidental product of N+1 reading (EA-13).
- **`_holdings` entries carrying `_record`** (`agency.py:53`): a filter-then-join in Python.

`content()` (`model.py:868-890`) is a real contract-adjacent shape. Its construction is not: it runs one query per
parameter name (`model.py:882-885`), where a single `fetch` would return the document. This is the same N+1 class as
EA-13.

Roughly 20 of the 30 (a1) literals fall in this list. The rest are essential, or historical (migration internals).

### 9.4 The full-load path as a correctness oracle

`WorldModel(selective=True)` is the default (`model.py:242-244`). `selective=False` switches every reader to
`visible()`: an unfiltered `_load`. Production code never sets it: `src/`, `examples/` and `pyproject.toml` contain no
setter. It is set by:
- `tests/conftest.py:69` (`WM_SELECTIVE`), plus fixtures in about 30 test files;
- `evaluation/run.py:269`, `evaluation/e2/plan.py:77`;
- `scripts/bench_query_paths.py:68`, `scripts/measure_identity_cost.py:92`.

**What is shared.** Both paths run the same code for:
- **Loading:** the same `_load` (`model.py:1246`), hence the same `_world_chain` (world inheritance, branch and
  knowledge-time limits), the same `_level` query bodies (with `type`, `subject` and `at` as `None`), and the same
  merge of acceptances and supersessions (`model.py:1265-1284`).
- **Judgement and identity:** the same `AttestationRecord` construction, the same `_judge`/`_records`/`_class`
  judgement, `semantics.Identity`, and all reader-level code in dynamics, physical and qualities after the load.

**What is distinct.** The paths differ only in:
- the TypeQL filters (`_filters` `model.py:1082`, the subject, type and `at` parts of `_level`);
- the `_absent` skip and the `_anchored` chunking;
- identity loading (`_identity_links` / `_linked_ids` / `_selective_identity` vs all same-as in the pool, `model.py:1379-1383`);
- targeted rival loading (`_scope_rivals` `judgement.py:423`, `_slot_rivals` `model.py:1965`) vs taking rivals from `pool`;
- `_frame_edges` and `_with_visible_records` (`physical.py:213,419`).

**What a disagreement can detect.** Only defects in *what the selective path fails to load*:
- an over-restrictive filter, e.g. dropping attestations that ended before `t`;
- a missing identity link;
- a rival outside the subject set;
- an anchoring or absence probe that skips real data.

Two documented defects are of exactly this class, and both are guarded by both-paths tests:
- **D6:** the selective pre-filter dropped ended attestations, turning a dispute into an assertion "on the selective
  path only" (`tests/test_c_time_semantics.py:49-51`).
- **F-5:** identity of answer values on the selective path (`tests/test_f_a0_identity.py:1-5`; the code comment at
  `model.py:1352`).

**What it cannot detect.** Any defect in the shared code above:
- world inheritance or knowledge-time limits;
- supersession linking;
- acceptance and stance judgement;
- constraint conflicts;
- B-time and occurrence semantics;
- spatial composition, unit conversion;
- every reader's assembly of its response.

If the shared code is wrong, both paths agree on the wrong answer. Over-*inclusive* selective loading is also nearly
invisible, because the judgement usually ignores irrelevant attestations. Fixture *expectations* (the contracts, the
E2 gold answers) are the only independent oracle for the shared semantics.

**Evidence that it caught anything.**
- **Tests.** The only defects named in test docstrings as selective-only are D6 and F-5. The many `test_defect_*` tests
  (e.g. `tests/test_zz_di31_exact_addressing.py:143`) run "on both query paths", but their docstrings say they fail at
  the preceding revision on their expected values, not on path disagreement.
- **Evaluation.** The path-agreement scorer (`evaluation/e2/score.py:215-238`) records four outcomes: agree,
  consistent-failure, disagree and unverified. Across the stored JSON outputs in the repository, a grep finds
  4,497 `"agreement": "agree"`, 10 `consistent-failure`, 106 `unverified` and **0** `disagree`.
- **What a consistent failure means.** It is the same error on both paths: the shared-code blind spot showing up.

Whether D6 and F-5 were *first found* by the comparison, rather than by an expected value, cannot be established
without the stage documents, which were not read.

**Costs.**
- 12 `selective` branch sites in production (`model.py:1314,1379,1511,1616,1649,1922,1952`; `dynamics.py:361,363`;
  `judgement.py:345`; `physical.py:213,419`);
- the `pool=` parameter threaded through rival loading;
- 187 flag toggles in tests;
- roughly double the run time of every parametrised test module.

**Recommendation: replace.**
1. Keep a *load-level* differential oracle, test-only: for a sample of `(world, subject, type, at)` cases, assert that
   the selective `_view` contains every attestation from `visible()` that the judgement could use. This targets the
   defect class it actually detects (D6, F-5) directly.
2. Keep a small answer-level both-paths suite (`tests/test_m1_selective.py`, `tests/test_f_a0_identity.py`, the D6 test)
   while the loading code is still changing, in particular while filters move into TypeQL functions. That is where the
   comparison has real value.
3. Remove the global `WM_SELECTIVE` switch and the per-module both-paths parametrisation. Remove the `pool=` branches
   from readers. A test-only subclass or monkeypatched `_view` can provide the reference load.
4. Drop path agreement as an evaluation criterion. It has produced no disagreement in about 4,600 scored answers, and
   it cannot see shared-code defects.

This does not change any answer the contracts require. It changes only how loading is verified.

### 9.5 Static typing: what is worth typing

Annotations and a checker would not reduce the essential complexity: judgement, B-time, identity conflicts, transform
composition. They make it legible and catch shape errors at the boundaries. Much of the untyped surface is due to be
deleted by native execution or by removing historical layers, and typing that first would be wasted.

**Worth defining regardless of the native-execution outcome:**
- **`FrameEdge`.** A frozen dataclass, or a TypedDict with `sides` declared explicitly as required or `Optional`. It
  should have one constructor used by `_frame_edges` (`physical.py:210`) and a test factory used by
  `tests/test_g_a2_traversal.py:27-29` and `tests/test_g_a2_verification.py:25-27`. This prevents the DI-29-D class
  directly (section 3). Edges survive even if reachability moves to TypeDB: function rows still need a typed
  representation for numeric composition.
- **Response types for the contract-bound readers.** These are the 22 readers in `reader-contracts.md`, built by 77
  literals in 33 functions (9.3 b1). TypedDicts here document the contract in code, catch key misspellings, and
  (`total=True`, no extra keys) would flag underscore keys leaking into a response.
- **An internal account record for `_event_roles` / `_events_claiming`.** A dataclass replacing the underscore keys
  (9.3) removes the strip-by-convention at `dynamics.py:913`.
- **`content()` and `_attestation()` results.** Small, stable, consumed across modules.
- **Turn on pyflakes now.** It needs no annotations, and it would have caught EA-1 and EA-2 (9.1).

**Wasted effort:**
- **Shapes that native execution or removing the full path would delete:** the `pool=` plumbing, the `_world_chain`
  tuples, the supersession 8-tuples, the `absent` cache, the anchor rows, the identity frontier sets, and `_Memo`.
- **The Core 0.3 / `upgrade_to_*` migration internals,** if old databases are dropped (EA-15).
- **Full mypy coverage of the mixin class as it stands.** Each mixin uses `self` attributes defined elsewhere, so
  checking it needs Protocols for about 189 methods. Do it after the module split (EA-7), not before.

**Order.** Do these first, because they are cheap and independent of the TypeDB decisions:
1. pyflakes in the checks;
2. `FrameEdge`;
3. reader response TypedDicts.

Leave typing of the loading layer until it has moved into TypeQL.

### 9.6 Limitations of this follow-up

- **"Could be done in TypeDB" claims (9.2) are untested candidates.** No TypeQL was attempted, and no capability claim
  is made. In particular:
  - perspective-aware same-as reachability as a recursive function;
  - time- and acceptance-aware versions of `parts_in` / `frames_linked`.

  Each needs a reproduction against TypeDB 3.14.1 before anyone relies on it.
- **Some classifications are judgement calls.** The grouping of methods and the dict classification were done by hand
  from function bodies. A few boundaries are arguable (e.g. `facts_about` under judgement, `_resolve` under spatial).
- **The agreement counts may be incomplete.** They come from a grep of the JSON files present in the worktree. Runs
  whose outputs are not in the repository are not counted.
- **History reading was limited.** Only the lines named in 9.1 were blamed. The commit subjects seen in that output
  were used only to date and place the changes, not as justification.
