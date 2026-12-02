"""Recorded-module compatibility gate (LABS-1.072; DI-33 preparation, step 0).

A database records the modules installed in it as `schema-module` records (name and version). This module decides,
**before any domain reader interprets data**, whether this implementation can read a database: an explicit registry of
the core modules it supports, each with the core modules it needs and the implementation capabilities it requires,
checked against the records.

Module namespaces (the compatibility contract):
- **Core modules**, named `core` or `core-…`, define the semantics the readers implement. Each recorded core module must
  be in CORE_REGISTRY at exactly its recorded version (versions are identities, never compared lexically or ordered),
  every capability it requires must be in PROVIDED, and every core module it requires must be recorded. Anything else
  is refused: an unknown name, a known name at another version, a missing capability, an incomplete combination.
- **Profile modules**, named `profile:<name>`, are declarative by construction: install_profile admits only additive
  schema, vocabulary, slots and event-role constraints, all interpreted by core mechanisms, and refuses anything else.
  Their meaning therefore rests on the core modules they need, which are recorded and checked themselves. Any
  well-formed profile record is accepted, whatever its version; the schema export reports versions it cannot verify
  (attribution, established behaviour).
- **Extension modules**, any other name, are schema installed directly with `install_module(name, files=…)` (test and
  draft schema, LABS-1.002 onwards). Like profiles they add types the core interprets through the type lattice; they
  are accepted when well-formed. A new semantic capability must be a core module: that is what makes it refusable.

Database states (`Assessment.state`): `compatible`; `empty` (no type at all: nothing to interpret, so a new database can
be built); `unsupported`; `malformed` (a record without exactly one non-empty version, an empty or ill-formed name);
`no-metadata` (types exist but the database has no `schema-module` type: not created by this library, or not
interpretable, so compatibility is never assumed); `incomplete-metadata` (no `core` record: every database this library
creates records `core`). Only `compatible` and `empty` are readable.

Limits, stated:
- **Implementations released before this gate cannot be made to refuse** a newer database: they read whatever they
  find (LABS-1.071, compatibility probe). The gate protects only implementations that ship it, hence its deployment
  before DI-33 (docs/stage-e/di33-compatibility-prerequisites/deployment.md).
- The gate trusts the records. It does not verify that the schema matches them: a schema change made outside the
  library without a record is not detected here (the schema export's replay attribution is the verifier for that).
- It is checked when an instance first touches the database, and again after any schema change or rollback the
  instance makes. A module installed concurrently by another process into a database an instance has already checked is
  seen by new instances, not by that one.
"""

import re
from dataclasses import dataclass, field

IMPLEMENTATION = "worldmodel 0.1.0 (compatibility gate 1)"
PROFILE_PREFIX = "profile:"
_PROFILE_NAME = re.compile(r"^profile:[a-z][a-z0-9-]*$")


def is_core(name):
    return name == "core" or name.startswith("core-")


@dataclass(frozen=True)
class CoreModule:
    name: str
    version: str
    requires: tuple              # core modules that must be recorded with it
    capabilities: frozenset      # what an implementation must provide to interpret databases recording it
    about: str


# Capabilities this implementation provides. A capability names a semantic contract, not a release.
PROVIDED = frozenset({
    "attestation-core/0.3",            # Core 0.3: worlds, attestations, acceptance, supersession, end bases stated,
                                       # unknown and until-superseded
    "proposition-ids/0.4",             # A0: deterministic proposition ids, functional slots as data
    "physical-structure/0.4",          # A1
    "spatial-frames/0.4",              # A2 (with DI-25 and DI-32/DI-38 reader semantics)
    "dynamics-causality/0.4",          # B
    "qualities-agency/0.4",            # C
    "dependency-kinds/0.4",            # D
    "event-role-constraints/0.4",      # increment D (LABS-1.043)
    "event-role-multiplicity/0.4",     # LABS-1.049
})

_CORE = (
    CoreModule("core", "0.3.0", (), frozenset({"attestation-core/0.3"}), "Core 0.3"),
    CoreModule("core-0.4-a0", "0.4.0-a0", ("core",), frozenset({"proposition-ids/0.4"}), "Stage A0"),
    CoreModule("core-0.4-a", "0.4.0-a1", ("core-0.4-a0",), frozenset({"physical-structure/0.4"}), "Stage A1"),
    CoreModule("core-0.4-a2", "0.4.0-a2", ("core-0.4-a",), frozenset({"spatial-frames/0.4"}), "Stage A2"),
    CoreModule("core-0.4-b", "0.4.0-b", ("core-0.4-a2",), frozenset({"dynamics-causality/0.4"}), "Stage B"),
    CoreModule("core-0.4-c", "0.4.0-c", ("core-0.4-b",), frozenset({"qualities-agency/0.4"}), "Stage C"),
    CoreModule("core-0.4-d", "0.4.0-d", ("core-0.4-c",), frozenset({"dependency-kinds/0.4"}), "Stage D"),
    CoreModule("core-0.4-event-roles", "0.4.0-er", ("core-0.4-d",), frozenset({"event-role-constraints/0.4"}),
               "increment D (LABS-1.043)"),
    CoreModule("core-0.4-event-multiplicity", "0.4.0-mp", ("core-0.4-event-roles",),
               frozenset({"event-role-multiplicity/0.4"}), "LABS-1.049"),
    # Known, not supported (DI-33, approved, not implemented): the explicit instant end basis. Registered so that a
    # database recording it is refused with the capability it needs rather than as an unknown name.
    CoreModule("core-0.4-e-instant", "0.4.0-e-instant", ("core-0.4-event-multiplicity",),
               frozenset({"attestation-core/0.3", "instant-end-basis/0.4"}),
               "DI-33: the instant end basis (requires an implementation with DI-33)"),
)
CORE_REGISTRY = {(m.name, m.version): m for m in _CORE}
_CORE_VERSIONS = {}
for _m in _CORE:
    _CORE_VERSIONS.setdefault(_m.name, []).append(_m.version)


def supported_core_modules():
    """{name: version} of the core modules this implementation can read."""
    return {m.name: m.version for m in _CORE if m.capabilities <= PROVIDED}


@dataclass
class Assessment:
    database: str
    state: str
    modules: dict = field(default_factory=dict)        # well-formed records: name -> version
    core: list = field(default_factory=list)
    profiles: list = field(default_factory=list)
    extensions: list = field(default_factory=list)
    problems: list = field(default_factory=list)

    @property
    def readable(self):
        return self.state in ("compatible", "empty")

    def error(self):
        cls = {"unsupported": UnsupportedModuleError, "malformed": MalformedModuleRecordError,
               "no-metadata": MissingModuleMetadataError, "incomplete-metadata": MissingModuleMetadataError}[self.state]
        return cls(self)


_ACTIONS = {
    "unsupported": "Open it with an implementation that supports these modules (it was written by a newer or "
                   "different implementation), or use a database that does not record them. This implementation "
                   "supports the core modules {supported}.",
    "malformed": "Each schema-module record needs one non-empty module-name and exactly one non-empty module-version. "
                 "Repair the records (after checking which module each describes) or restore the database.",
    "no-metadata": "The database has types but no schema-module records, so what it contains cannot be determined: it "
                   "was not created by this library. Nothing is assumed; recreate it with WorldModel.create.",
    "incomplete-metadata": "Every database this library creates records the 'core' module; this one does not, so its "
                           "modules cannot be determined. Nothing is assumed; recreate it with WorldModel.create.",
}


class IncompatibleDatabase(Exception):
    """The database cannot be read by this implementation. Raised before any domain data is read; nothing is written.
    `assessment` has the state, the records and every problem found."""

    def __init__(self, assessment):
        self.assessment = assessment
        action = _ACTIONS[assessment.state].format(supported=supported_core_modules())
        super().__init__(f"database {assessment.database!r} cannot be read by {IMPLEMENTATION} "
                         f"({assessment.state}): {'; '.join(assessment.problems)}. Nothing was read or written. "
                         f"{action}")


class UnsupportedModuleError(IncompatibleDatabase):
    """A recorded core module is unknown, at an unsupported version, needs a capability this implementation lacks,
    or is recorded without a core module it needs."""


class MalformedModuleRecordError(IncompatibleDatabase):
    """A schema-module record is not well formed."""


class MissingModuleMetadataError(IncompatibleDatabase):
    """The database's modules cannot be determined (no schema-module type, or no `core` record)."""


def _labels(tx, kind):
    return {r.get("t").get_label() for r in tx.query(f"match {kind} $t;").resolve().as_concept_rows()}


def _strings(tx, query, var):
    out = []
    for r in tx.query(query).resolve().as_concept_rows():
        c = r.get(var)
        out.append(c.get_value() if c is not None and c.is_attribute() else None)
    return out


def assess(tx, database):
    """Read the module records in `tx` (a read transaction) and decide. Reads only the schema-module records and the
    type list, never domain data."""
    entities = _labels(tx, "entity")
    if not entities and not _labels(tx, "attribute") and not _labels(tx, "relation"):
        return Assessment(database, "empty")
    if "schema-module" not in entities:
        return Assessment(database, "no-metadata",
                          problems=["the database has types but no schema-module type (no module records)"])
    problems, malformed = [], False
    records = len(list(tx.query("match $m isa schema-module;").resolve().as_concept_rows()))
    names = _strings(tx, "match $m isa schema-module, has module-name $n;", "n")
    versions = {}
    for row in tx.query("match $m isa schema-module, has module-name $n, has module-version $v;").resolve() \
            .as_concept_rows():
        versions.setdefault(row.get("n").get_value(), []).append(row.get("v").get_value())
    if records != len(names):
        malformed = True
        problems.append(f"{records - len(names)} schema-module record(s) without exactly one module-name")
    modules = {}
    for n in sorted(names, key=str):
        vs = versions.get(n, [])
        if not isinstance(n, str) or not n.strip() or n != n.strip() or any(ch.isspace() for ch in n):
            malformed = True
            problems.append(f"module name {n!r} is empty or contains whitespace")
            continue
        if len(vs) != 1 or not isinstance(vs[0], str) or not vs[0].strip():
            malformed = True
            problems.append(f"module {n!r} has {len(vs)} version(s) {vs!r}; exactly one non-empty version is needed")
            continue
        if n.startswith(PROFILE_PREFIX) and not _PROFILE_NAME.match(n):
            malformed = True
            problems.append(f"profile module name {n!r} is not 'profile:' followed by a lower-case name")
            continue
        modules[n] = vs[0]
    a = Assessment(database, "compatible", modules,
                   core=sorted(n for n in modules if is_core(n)),
                   profiles=sorted(n for n in modules if n.startswith(PROFILE_PREFIX)),
                   extensions=sorted(n for n in modules if not is_core(n) and not n.startswith(PROFILE_PREFIX)))
    if malformed:
        a.state, a.problems = "malformed", problems
        return a
    if "core" not in modules:
        a.state, a.problems = "incomplete-metadata", ["no 'core' module record"]
        return a
    for n in a.core:
        v = modules[n]
        entry = CORE_REGISTRY.get((n, v))
        if entry is None:
            known = _CORE_VERSIONS.get(n)
            problems.append(f"core module {n!r} version {v!r} is not supported (supported versions: {known})" if known
                            else f"core module {n!r} (version {v!r}) is not known to this implementation")
            continue
        missing = sorted(entry.capabilities - PROVIDED)
        if missing:
            problems.append(f"core module {n!r} {v} ({entry.about}) needs capabilities {missing} that this "
                            f"implementation does not provide")
        absent = [r for r in entry.requires if r not in modules]
        if absent:
            problems.append(f"core module {n!r} needs core module(s) {absent}, which the database does not record")
    if problems:
        a.state, a.problems = "unsupported", problems
    return a


def check_installable(name, version):
    """Refuse to install a core module this implementation would refuse to read (an extension or a profile is never
    refused here)."""
    if not is_core(name):
        return
    entry = CORE_REGISTRY.get((name, version))
    if entry is None or not entry.capabilities <= PROVIDED:
        raise UnsupportedModuleError(Assessment(
            "(install)", "unsupported", problems=[f"installing core module {name!r} {version} would make a database "
                                                  f"this implementation cannot read"]))
