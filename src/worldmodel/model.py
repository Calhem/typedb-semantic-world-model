"""WorldModel (Core 0.3): World Ontology v0.2 on TypeDB 3.

Division of labour (v0.2 §8.1):
- TypeDB: kinds and the roles they may play; arity of attestations and acceptances; unique ids and proposition keys;
  allowed values; selective retrieval from a bound subject; transitive part-of (function `parts_in`).
- Python (semantics.py): canonical keys (keys.py), acceptance ordering, perspective views, world inheritance, truth at a
  time, identity closure, answer statuses.
"""

import os
import re
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB, TypeDBDriverException

from . import typeql as q
from . import keys
from .keys import as_ids, check_new_id, proposition_key
from .dynamics import DynamicsMixin
from .qualities import QualitiesMixin
from .agency import AgencyMixin
from .profiles import ProfileMixin
from .physical import PhysicalMixin
from .judgement import JudgementMixin
from .spatial import params_compatible
from . import compatibility
from .operations import (Operation, OperationError, RoleCardinalityError, atomic, atomic_schema,  # noqa: F401
                         cardinality_error)
from .semantics import (Answer, AttestationRecord, Identity, Replacement, Status, Window, acceptance_state, decide,
                        answer_status, occurrence_precedes, superseded, usable, verdict)

READ, WRITE, SCHEMA = TransactionType.READ, TransactionType.WRITE, TransactionType.SCHEMA
SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schema"
MODULES = {"core": ("0.3.0", ["core/core-0.3.tql"]),
           "core-0.4-a0": ("0.4.0-a0", ["core/core-0.4-a0.tql", "core/core-0.4-a0-slots.tql"]),  # Stage A0 (LABS-1.002)
           "core-0.4-a": ("0.4.0-a1", ["core/core-0.4-a.tql"]),     # Stage A1 physical structure (LABS-1.006)
           "core-0.4-a2": ("0.4.0-a2", ["core/core-0.4-a2.tql"]),   # Stage A2 spatial reasoning (LABS-1.007)
           "core-0.4-b": ("0.4.0-b", ["core/core-0.4-b.tql"]),      # Stage B dynamics and causality (LABS-1.010)
           "core-0.4-c": ("0.4.0-c", ["core/core-0.4-c1.tql", "core/core-0.4-c2.tql"]),     # Stage C qualities and agency (LABS-1.016)
           "core-0.4-d": ("0.4.0-d", ["core/core-0.4-d.tql"]),      # Stage D dependency kinds (LABS-1.023, D-D-2)
           # pre-Stage E increment D (LABS-1.043, DI-2): event-role constraints as data; added to existing databases
           # only by WorldModel.upgrade_to_event_roles()
           "core-0.4-event-roles": ("0.4.0-er", ["core/core-0.4-event-roles.tql"]),
           # pre-Stage E multiplicity increment (LABS-1.049, DI-13): actor and patient open to several players per
           # account, and a constraint's multiplicity; added to existing databases only by
           # WorldModel.upgrade_to_event_multiplicity()
           "core-0.4-event-multiplicity": ("0.4.0-mp", ["core/core-0.4-event-multiplicity.tql"]),
           # DI-33 (LABS-1.073): the explicit instant end basis and the X1 migration record; needs only the core.
           # New databases get it (DEFAULT_MODULES); an existing database gets it only by
           # WorldModel.upgrade_to_instant() (guarded: the redefine is not repeatable)
           "core-0.4-e-instant": ("0.4.0-e-instant", ["core/core-0.4-e-instant-basis.tql",
                                                      "core/core-0.4-e-instant.tql"])}
INSTANT_MODULE = "core-0.4-e-instant"
# DI-33: every new database gets the instant end basis (a correction of how the core stores an instant, not an
# opt-in capability), so a writer never has to choose between refusing and storing an instant as [s, s)
DEFAULT_MODULES = ("core", "core-0.4-a0", INSTANT_MODULE)
PHYSICAL_MODULES = ("core", "core-0.4-a0", "core-0.4-a", "core-0.4-a2", INSTANT_MODULE)   # opt-in (D-A1-3)
DYNAMICS_MODULES = PHYSICAL_MODULES + ("core-0.4-b",)                     # opt-in; accounts are instants (DI-33)
QUALITY_MODULES = DYNAMICS_MODULES + ("core-0.4-c",)                      # Stage C: qualities, measurement, agency
EVENT_ROLES_MODULE = "core-0.4-event-roles"
MULTIPLICITY_MODULE = "core-0.4-event-multiplicity"
CORE_MODULES = ("core", "core-0.4-a0", "core-0.4-a", "core-0.4-a2", "core-0.4-b", "core-0.4-c",
                "core-0.4-d", EVENT_ROLES_MODULE, MULTIPLICITY_MODULE,
                INSTANT_MODULE)                                           # the core types; new databases get all of them
# the core before increment D: what a profile needs that neither declares event-role constraints nor opens a role.
# A database created before increment D lacks the last two modules, one created before LABS-1.049 the last one; each
# is added by its explicit upgrade (upgrade_to_event_roles, then upgrade_to_event_multiplicity)
PROFILE_BASE_MODULES = CORE_MODULES[:7]                                   # (no instant module: it predates DI-33)


def _core_labels():
    """Labels of the types the core modules define, read from the schema files (the single source of truth)."""
    labels = set()
    for name in CORE_MODULES:
        for f in MODULES[name][1]:
            labels |= set(re.findall(r"^\s*(?:entity|relation|attribute)\s+([a-z][a-z0-9-]*)",
                                     (SCHEMA_DIR / f).read_text(), re.M))
    return frozenset(labels)


CORE_LABELS = _core_labels()
SYSTEM = "system"                     # the system's own agent: the default attester and perspective
KINDS = ("physical-object", "social-object", "place", "information-object", "occurrence",
         "category", "social-role", "quality-kind", "clock", "spatial-frame", "unit")
QUALITY_PARAMS = ("lower", "upper", "coverage-level")
POSE_PARAMS = ("x-min", "x-max", "y-min", "y-max", "z-min", "z-max", "qw", "qx", "qy", "qz")
TRANSFORM_PARAMS = ("tx", "ty", "tz", "qw", "qx", "qy", "qz")
SUBJECT_ROLE = " $subj has wm-id == $sid; $c links ($kr: $subj);"     # the head's subject binding (see _filters)
PARAMS = {"has-quality": QUALITY_PARAMS, "positioned-in": POSE_PARAMS, "frame-transform": TRANSFORM_PARAMS}
# Functional slots of the core: one value at a time per slot. With the A0 module they are declared as data in TypeDB
# (functional-slot entities, A0.3) at create or upgrade; without it (a Core 0.3 database) this constant is used.
CORE_SLOTS = {"located-at": (("located",), "place")}
# DI-31 (SD-CORE-1): the roles a content type documents as optional (docs/architecture/world-ontology-v0.1.md §4.4,
# the E2 fixture format's content types, the mechanical profile). Every other role of a proposition type is mandatory
# for content addressing (holds, judgement). A subtype inherits its ancestors' optional roles.
OPTIONAL_ROLES = {"classified-as": frozenset({"context"}), "depends-on": frozenset({"kind"}),
                  "has-quality": frozenset({"value", "unit"}), "connected-to": frozenset({"joint-kind"})}
PARAMS_VALUE = "@params"     # a constraint whose value is the content's parameters (ranges, translation, rotation)
# Concepts a core module seeds when installed (D-D-2): the core dependency kinds.
MODULE_CONCEPTS = {"core-0.4-d": (("category", "dependency:physical", "physical dependency"),
                                  ("category", "dependency:functional", "functional dependency"),
                                  ("category", "dependency:informational", "informational dependency"),
                                  ("category", "dependency:control", "control dependency"))}
DEPENDENCY_KINDS = tuple(i for _, i, _ in MODULE_CONCEPTS["core-0.4-d"])
UNSPECIFIED = "unspecified"   # the kind reported for a depends-on that names none (historical, untyped)
MODULE_SLOTS = {"core-0.4-a": {"anchored-to": (("frame",), "anchor")},     # a frame is attached to one thing at a time
                "core-0.4-a2": {"positioned-in": (("frame", "positioned"), PARAMS_VALUE),   # one position per frame
                                "frame-transform": (("child", "parent"), PARAMS_VALUE)}}   # one transform per pair
VARIANT_KINDS = ("hypothetical", "simulated")


def connect(address=None):
    return TypeDB.driver(address or os.environ.get("WM_TYPEDB_ADDRESS", "127.0.0.1:1735"),
                         Credentials(os.environ.get("WM_TYPEDB_USERNAME", "admin"),
                                     os.environ.get("WM_TYPEDB_PASSWORD", "password")),
                         DriverOptions(DriverTlsConfig.disabled()))


def _combined(recs, is_a):
    """DI-31 31-A: several decided records of contents that one exact question addresses (the asked type and a subtype
    with the same bindings, or parameterised content without its parameters: GAP-SPATIAL-8), as one record, so that no
    record is selected by load order.
    - A disputed record makes the answer DISPUTED.
    - Records that hold answer it, citing all of them. A negative record contradicts them only when it is a polarity
      verdict (denied or ended) on the same content a holding record entails: the same parameters and the same or a
      more general type. A record excluded or overridden through a functional slot, a negative record of other
      parameters, or a subtype's negative record, contradicts nothing (functional exclusivity and polymorphism are
      kept); a contradiction is DISPUTED, citing both sides (never silent, v0.2 §5.3).
    - Otherwise every record is negative: their shared judgement, citing all of them."""
    import dataclasses
    from .judgement import DENIED, ENDED, POLARITY, Judgement

    def union(rs, attr):
        return tuple(sorted({a.id: a for r in rs for a in getattr(r, attr)}.values(), key=lambda a: a.id))

    def merged(rs, base, **kw):
        return dataclasses.replace(base, support=union(rs, "support"), conflicts=union(rs, "conflicts"),
                                   attestations=union(rs, "attestations"),
                                   constraints=tuple(c for r in rs for c in r.constraints),
                                   reasons=tuple(sorted({x for r in rs for x in r.reasons})), **kw)
    disputed = [r for r in recs if r.judgement is Judgement.DISPUTED]
    holding = [r for r in recs if r.value is True]
    if disputed:
        return merged(disputed + holding, disputed[0])
    if holding:
        against = [n for n in recs if n.value is False and set(n.reasons) & {DENIED, ENDED}
                   and any(n.key[2] == h.key[2] and is_a(h.key[0], n.key[0]) for h in holding)]
        if against:
            both = holding + against
            return dataclasses.replace(merged(both, holding[0]), judgement=Judgement.DISPUTED, value="disputed",
                                       reasons=(POLARITY,), status=Status.DISPUTED, support_status=Status.DISPUTED)
        status = answer_status(union(holding, "support"))
        return merged(holding, holding[0], status=status, support_status=status)
    return merged(recs, recs[0])


def utcnow():
    return datetime.now(timezone.utc)


def _window(value):
    if value is None or isinstance(value, Window):
        return value
    if isinstance(value, datetime):
        return Window.at(value)
    if isinstance(value, tuple) and len(value) == 2:
        return Window(*value)
    raise TypeError(f"expected a datetime, a (earliest, latest) tuple or a Window, got {value!r}")


class MovementConflict(ValueError):
    """move() refused (LABS-1.049): the movement would have several origins or destinations, which no source said.
    Nothing is written. `thing`, `places` (the conflicting places, sorted), `records` (the attestations behind them,
    for origins) and `role` ("origin" or "destination") say why."""

    def __init__(self, thing, role, places, records=()):
        self.thing, self.role, self.places, self.records = thing, role, list(places), list(records)
        if role == "origin":
            why = (f"the mover's own records place {thing!r} at several places just before the move "
                   f"({', '.join(self.places)}; attestations {', '.join(self.records)}), so the movement has no single "
                   f"origin. Resolve the conflicting location records (end or supersede all but one) and move again")
        else:
            why = f"a movement has one destination; {len(self.places)} were given ({', '.join(map(str, self.places))})"
        super().__init__(f"move refused, nothing written: {why}")


class UnknownRoleError(ValueError):
    """A reader was asked about roles a content type does not have (LABS-1.052, R2 of
    docs/stage-e/e1-reconciliation-design.md). Nothing is answered. `type`, `unknown` (the names given that it does
    not have) and `valid` (its core role names) say why; a profile's stored role name points to its core name."""

    def __init__(self, type, unknown, valid, hints=()):
        self.type, self.unknown, self.valid = type, sorted(unknown), sorted(valid)
        hint = "".join(f"; {h}" for h in hints)
        super().__init__(f"{type!r} has no role {', '.join(map(repr, self.unknown))}: readers take its core role "
                         f"names {self.valid}{hint} (nothing answered)")


class IncompleteContentError(ValueError):
    """DI-31 31-B (SD-CORE-1): a question that addresses content without one of its type's mandatory roles is
    malformed: an established refusal, never an answer. `type`, `missing` (the mandatory core role names not given)
    and `mandatory` (all of them) say why. Optional roles (OPTIONAL_ROLES) may be omitted: the question then
    addresses the content without them."""

    def __init__(self, type, missing, mandatory):
        self.type, self.missing, self.mandatory = type, sorted(missing), sorted(mandatory)
        super().__init__(f"{type!r} content needs its mandatory role(s) {', '.join(map(repr, self.missing))} "
                         f"(mandatory: {self.mandatory}): the question is malformed (SD-CORE-1; nothing answered)")


class ReadInterrupted(RuntimeError):
    """The connection closed while an answer was being read (register R-10). typedb-driver 3.14.0 can end a result early
    WITHOUT an error when the driver is closed during the read, so a read whose driver has closed by its end may be
    incomplete: it is refused, never answered. A read that completed just before the close is refused too (a lost
    answer, never a wrong one). The transaction cannot show this: it still reports itself open."""

    def __init__(self):
        super().__init__("the connection to TypeDB closed while an answer was read; it may be incomplete, so it is "
                         "refused (R-10)")


class SlotQuestionError(ValueError):
    """DI-27 (SD-CORE-2; DI-19 report §1): a value question that names no declared functional slot is malformed: an
    established refusal, never an answer. `reason` is "half-specified" (only one of key_role and value_role given,
    27-C) or "no-declared-slot" (explicit roles on a type with no declared slot that an attested constraint governs,
    such as office-holding under exclusive-office: the value readers cannot apply it, 27-A)."""

    def __init__(self, type, reason, key_role, value_role, slots=()):
        self.type, self.reason, self.key_role, self.value_role = type, reason, key_role, value_role
        self.slots = sorted(slots)
        what = ("give both key_role and value_role, or neither" if reason == "half-specified"
                else f"declared slots: {self.slots or 'none'}")
        super().__init__(f"{type!r}: key_role={key_role!r}, value_role={value_role!r} name no declared functional "
                         f"slot ({reason}; {what}; nothing answered)")


class PropositionIdCollision(ValueError):
    """Two different canonical keys derived the same proposition id. Raised instead of merging their content."""

    def __init__(self, pid, key, existing):
        super().__init__(f"proposition id {pid} already belongs to {existing!r}; refusing {key!r}")
        self.pid, self.key, self.existing = pid, key, existing




class WorldModel(JudgementMixin, PhysicalMixin, DynamicsMixin, QualitiesMixin, AgencyMixin, ProfileMixin):
    def __init__(self, driver, database, clock=utcnow, selective=True):
        self.driver, self.database, self.clock = driver, database, clock
        self.selective = selective
        self.stats = {"queries": 0, "attestations": 0}
        self._last_recorded = None
        self._op = None
        self._types = None
        self._prop_ids = None
        self._instants = None
        self._lattice = None
        self._slots = None
        self._scopes = None
        self._event_role_cache = None
        self._relates = None
        self._compatible = False          # the recorded-module gate (LABS-1.072): checked on first access

    def _reset_caches(self):
        """Forget everything read from the schema or the module records (after a schema change or a rollback)."""
        self._types = None
        self._prop_ids = None
        self._instants = None
        self._lattice = None
        self._slots = None
        self._scopes = None
        self._event_role_cache = None
        self._relates = None
        self._compatible = False          # a schema change or a rollback: check the module records again

    def compatibility(self):
        """The recorded-module assessment of this database (compatibility.Assessment), without raising."""
        with self.driver.transaction(self.database, READ) as tx:
            assessment = compatibility.assess(tx, self.database, schema=lambda: self.driver.databases.get(self.database)
                                              .schema())
        self._read_complete()
        return assessment

    def _read_complete(self):
        """After a read transaction: refuse what it read if the driver closed meanwhile (ReadInterrupted, R-10). The
        caches are emptied first, so nothing a cut-short read filled them with can answer a later question. A driver
        object that cannot report whether it is open (a wrapper without is_open) is not checked."""
        is_open = getattr(self.driver, "is_open", None)
        if is_open is not None and not is_open():
            self._reset_caches()
            raise ReadInterrupted()

    def _check_compatibility(self):
        """The recorded-module gate (LABS-1.072, DI-33 step 0): before this instance's first transaction, and again
        after a schema change or a rollback, refuse a database whose recorded modules this implementation cannot read
        (compatibility.IncompatibleDatabase), before any reader interprets its data. Once per instance otherwise."""
        if self._compatible:
            return
        assessment = self.compatibility()
        if not assessment.readable:
            raise assessment.error()
        self._compatible = True

    # ---- operations (DI-8) ---------------------------------------------------------------------------------------------
    @contextmanager
    def operation(self, schema=False):
        """One logical operation: everything written inside the block is committed together at its end, or not at all.

            with wm.operation():
                wm.add_entity("sample", "s-14", id="s-14")
                laboratory.take_sample(wm, w, "ana", "core-1", "s-14", start=t)

        Writers called inside the block join it (their own operations nest into it), share one transaction and one
        recorded time, and their reads see the block's earlier writes. If anything inside raises, at any depth, or the
        commit fails, nothing is written and the model's recorded-time watermark is restored. schema True: a schema
        operation (schema changes and data writes together); a schema writer cannot join a data operation."""
        op = self._op
        if op is not None:
            if schema and not op.schema:
                op.failed = True
                raise OperationError("a schema change cannot join a data operation: start the outermost operation "
                                     "with operation(schema=True)")
            try:
                yield op
            except BaseException:
                op.failed = True
                raise
            return
        kind = SCHEMA if schema else WRITE
        self._check_compatibility()
        mark = self._last_recorded
        tx = self.driver.transaction(self.database, kind)
        op = self._op = Operation(tx, kind)
        try:
            yield op
            if op.failed:
                raise OperationError("a step of this operation failed and its error was caught: nothing was written")
            try:
                tx.commit()
            except TypeDBDriverException as e:        # a role cardinality violation, as a domain error (LABS-1.049)
                error = cardinality_error(e)
                if error is None:
                    raise
                raise error from e
        except BaseException:
            self._last_recorded = mark
            self._reset_caches()
            raise
        finally:
            self._op = None
            if tx.is_open():
                tx.close()

    @contextmanager
    def _reading(self):
        """A read transaction, or, inside an operation, the operation's own transaction (so reads see its writes)."""
        if self._op is not None:
            yield self._op.tx
            return
        self._check_compatibility()
        with self.driver.transaction(self.database, READ) as tx:
            yield tx
        self._read_complete()        # R-10: a read the driver's close may have cut short is refused

    # ---- setup -----------------------------------------------------------------------------------------------------
    @classmethod
    def create(cls, database, driver=None, modules=DEFAULT_MODULES, clock=utcnow, replace=False):
        """Create the database, load schema modules in order and register the system agent."""
        driver = driver or connect()
        if driver.databases.contains(database):
            if not replace:
                raise ValueError(f"database {database!r} exists (use replace=True)")
            driver.databases.get(database).delete()
        driver.databases.create(database)
        wm = cls(driver, database, clock)
        try:
            with wm.operation(schema=True):          # one unit: a failure leaves no half-built database (DI-8)
                for name in modules:
                    wm.install_module(name)
                wm.add_entity("social-object", "system reasoner", id=SYSTEM)
                if wm.has_proposition_ids():
                    wm._declare_core_slots()
        except BaseException:
            if driver.databases.contains(database):
                driver.databases.get(database).delete()
            raise
        return wm

    @classmethod
    def open(cls, database, driver=None, clock=utcnow):
        """Open an existing database. Its recorded modules are checked at once (compatibility gate, LABS-1.072):
        IncompatibleDatabase if this implementation cannot read it. A WorldModel built directly is checked at its first
        transaction instead."""
        wm = cls(driver or connect(), database, clock)
        wm._check_compatibility()
        return wm

    @atomic_schema
    def install_module(self, name, files=None, version=None):
        """Install a core module: its schema, its module record, and the slots and concepts it seeds, in one schema
        operation (DI-8)."""
        version, files = (version, files) if files else MODULES[name]
        compatibility.check_installable(name, version)    # never create a database this implementation would refuse
        tx = self._op.tx
        texts = [(Path(f) if Path(f).is_absolute() else SCHEMA_DIR / f).read_text() for f in files]
        extension = not compatibility.is_core(name)       # a user-defined extension (G-3, LABS-1.073)
        if extension:
            from .profiles import _declared_labels, _violations, schema_snapshot
            if name.startswith(compatibility.PROFILE_PREFIX):
                raise ValueError(f"{name!r}: profiles are installed with install_profile, not install_module")
            before = schema_snapshot(tx)
        for text in texts:
            tx.query(text).resolve()
        if extension:
            _, problems = _violations(None, _declared_labels("\n".join(texts)), before, schema_snapshot(tx))
            if problems:
                raise ValueError(f"extension {name!r} refused (nothing written): it must only add types of its own "
                                 f"and let existing types play its own roles: {'; '.join(problems)}")
        q.run(tx, "insert $m isa schema-module, has module-name == $n, has module-version == $v;",
              {"n": name, "v": version})
        self._reset_caches()
        if self.has_proposition_ids():
            for predicate, (key_roles, value_role) in MODULE_SLOTS.get(name, {}).items():
                self.declare_slot(predicate, key_roles, value_role)
        for kind, cid, label in MODULE_CONCEPTS.get(name, ()):
            self.add_entity(kind, label, id=cid)

    def has_proposition_ids(self):
        """True when the A0 module is installed (propositions own a `wm-id` key)."""
        if self._prop_ids is None:
            self._prop_ids = "core-0.4-a0" in self.modules()
        return self._prop_ids

    @atomic_schema
    def upgrade_to_a0(self):
        """Upgrade an existing Core 0.3 database in place: give every proposition its deterministic id, then make the
        id a key. Three steps (TypeDB rejects adding @key while instances lack the attribute, CNT5), in one schema
        operation (DI-8): a failure at any step leaves the Core 0.3 database as it was."""
        if self.has_proposition_ids():
            return 0
        tx = self._op.tx
        tx.query("define proposition owns wm-id;").resolve()
        pending = [q.opt(r, "k") for r in q.rows(tx, """match $p isa proposition, has proposition-key $k;
            not { $p has wm-id $i; };""")]
        for key in pending:
            q.run(tx, "match $p isa proposition, has proposition-key == $k; insert $p has wm-id == $id;",
                  {"k": key, "id": keys.proposition_id(key)})
        version, files = MODULES["core-0.4-a0"]
        self.install_module("core-0.4-a0", files=files, version=version)
        self._declare_core_slots()
        return len(pending)

    def has_instants(self):
        """True when the instant end basis is installed (module core-0.4-e-instant, DI-33)."""
        if self._instants is None:
            self._instants = INSTANT_MODULE in self.modules()
        return self._instants

    @atomic_schema
    def upgrade_to_instant(self):
        """Add the instant end basis and the migration record types (DI-33, module core-0.4-e-instant) to an existing
        database. Explicit only: nothing is upgraded when a database is opened, and no record is rewritten (every
        existing value keeps its meaning; equal-ended `stated` intervals stay explicitly empty intervals until a
        justified migration corrects one: worldmodel.migration). One schema operation: the redefine, the new types and
        the module record are committed together or not at all.

        **Guarded** (LABS-1.069: TypeDB 3.14.1 refuses a repeated redefine): returns False, writing nothing, when the
        module is recorded; True after adding it. Refused (nothing written) when the four-valued end basis or the
        migration types exist without the record (a manual change). **One-way once used:** TypeDB refuses to narrow
        the end basis back while an instant record exists."""
        if self.has_instants():
            return False
        with self._reading() as tx:
            present = {r.get("t").get_label() for r in q.rows(tx, "match entity $t;")} & {"migration-run"}
        text = self.driver.databases.get(self.database).schema()
        if present or '"until-superseded", "instant"' in text:
            raise ValueError(f"the instant end basis or the migration types exist without the {INSTANT_MODULE} module "
                             f"record (a manual change?): refused, nothing written")
        version, files = MODULES[INSTANT_MODULE]
        self.install_module(INSTANT_MODULE, files=files, version=version)
        return True

    @atomic_schema
    def upgrade_to_event_roles(self):
        """Add the event-role constraint module (LABS-1.043, ER-7) to an existing database. Explicit only: nothing is
        migrated when a database is opened. One schema operation: the module's schema and its record are committed
        together or not at all. Idempotent: returns False, writing nothing, if the module is recorded; True after
        adding it. Refused (nothing written) without the rest of the core, or if its types exist without a record
        (only possible by a manual define)."""
        installed = self.modules()
        if EVENT_ROLES_MODULE in installed:
            return False
        missing = [m for m in PROFILE_BASE_MODULES if m not in installed]
        if missing:
            raise ValueError(f"upgrade_to_event_roles needs the rest of the core; missing modules {missing}")
        with self._reading() as tx:
            present = "event-role-constraint" in {r.get("t").get_label() for r in q.rows(tx, "match entity $t;")}
        if present:
            raise ValueError("event-role-constraint exists without the core-0.4-event-roles module record (a manual "
                             "define?): refused, nothing written")
        version, files = MODULES[EVENT_ROLES_MODULE]
        self.install_module(EVENT_ROLES_MODULE, files=files, version=version)
        return True

    @atomic_schema
    def upgrade_to_event_multiplicity(self):
        """Add the event multiplicity module (LABS-1.049, DI-13, MP-1, MP-3, MP-5) to an existing database: event:actor
        and event:patient accept several players per account, and event-role constraints may declare a multiplicity.
        Explicit only: nothing is migrated when a database is opened, and no data is rewritten (every existing
        description has at most one player per role, which the wider cardinality accepts). One schema operation: the
        schema change and the module record are committed together or not at all. Idempotent: returns False, writing
        nothing, if the module is recorded; True after adding it. Refused (nothing written) without the event-role
        module (run upgrade_to_event_roles() first), or if its attribute exists without a record (a manual define).

        **One-way once used:** after a description names several players of an opened role, TypeDB refuses to narrow
        the role back, so the upgrade cannot be undone on that database (a database may stay without it)."""
        installed = self.modules()
        if MULTIPLICITY_MODULE in installed:
            return False
        if EVENT_ROLES_MODULE not in installed:
            missing = [m for m in PROFILE_BASE_MODULES if m not in installed]
            if missing:
                raise ValueError(f"upgrade_to_event_multiplicity needs the rest of the core; missing modules {missing}")
            raise ValueError(f"upgrade_to_event_multiplicity needs the {EVENT_ROLES_MODULE!r} module: run "
                             f"wm.upgrade_to_event_roles() first, then upgrade_to_event_multiplicity() (nothing written)")
        with self._reading() as tx:
            present = "role-multiplicity" in {r.get("t").get_label() for r in q.rows(tx, "match attribute $t;")}
        if present:
            raise ValueError(f"role-multiplicity exists without the {MULTIPLICITY_MODULE} module record (a manual "
                             f"define?): refused, nothing written")
        version, files = MODULES[MULTIPLICITY_MODULE]
        self.install_module(MULTIPLICITY_MODULE, files=files, version=version)
        return True

    def event_role_constraints(self):
        """{event type: [(core role, kind or None, declaring module, multiplicity), ...]}: the event-role constraints
        each event type declares itself (LABS-1.043, ER-1/ER-2), with their multiplicity, "one" or "set" (LABS-1.049,
        MP-3; "one" when none is declared, and always without the multiplicity module). Empty without the
        core-0.4-event-roles module. See `_event_constraints` for what applies to a type."""
        if self._event_role_cache is None:
            out = {}
            modules = self.modules()
            if EVENT_ROLES_MODULE in modules:
                mult = ', "u": $c.role-multiplicity' if MULTIPLICITY_MODULE in modules else ""
                with self._reading() as tx:
                    for d in q.documents(tx, f"""match $c isa event-role-constraint, has constrained-event-type $t,
                        has constrained-role $r, has declaring-module $m;
                        fetch {{ "t": $t, "r": $r, "m": $m, "k": $c.constraint-kind{mult} }};"""):
                        out.setdefault(d["t"], []).append((d["r"], d["k"], d["m"], d.get("u") or "one"))
            self._event_role_cache = {t: sorted(cs, key=str) for t, cs in out.items()}
        return self._event_role_cache

    def _event_constraints(self, label):
        """Every event-role constraint that applies to an event type: (declaring type, core role, kind, module,
        multiplicity), its ancestors' first (root first), then its own. Additive: a subtype never loses an inherited
        constraint."""
        declared = self.event_role_constraints()
        return [(t, *c) for t in reversed(self.ancestors(label)) for c in declared.get(t, ())]

    def modules(self):
        with self._reading() as tx:
            return {q.opt(r, "n"): q.opt(r, "v") for r in
                    q.rows(tx, "match $m isa schema-module, has module-name $n, has module-version $v;")}

    # ---- the type and role lattice (A0.2) ---------------------------------------------------------------------------
    def _schema_lattice(self):
        """(direct supertype of each type, direct parent of each specialised role), read from the schema by query
        (`sub!`) once per installed schema. Profiles add subtypes and specialised roles; nothing is hard-coded."""
        if self._lattice is None:
            parents, role_parents = {}, {}
            with self._reading() as tx:
                for kind in ("entity", "relation"):
                    for r in q.rows(tx, f"match {kind} $t; $t sub! $s;"):
                        parents[r.get("t").get_label()] = r.get("s").get_label()
                for r in q.rows(tx, "match relation $t; $t relates $r; $r sub! $p;"):
                    role_parents[r.get("r").get_label()] = r.get("p").get_label()
            self._lattice = (parents, role_parents, {}, {})      # + memo of ancestors and core roles
        return self._lattice

    def ancestors(self, label):
        """The type and its supertypes, nearest first (e.g. docked-at, located-at, proposition)."""
        parents, _, memo, _ = self._schema_lattice()
        if label not in memo:
            out = [label]
            while out[-1] in parents:
                out.append(parents[out[-1]])
            memo[label] = tuple(out)
        return list(memo[label])

    def is_a(self, label, ancestor):
        return ancestor in self.ancestors(label)

    def is_a_any(self, label, types):
        """Whether `label` is any of `types` or a subtype of one, at any depth (D-D-10: generic APIs recognise profile
        subtypes). The one test generic code uses for a content's type; never compare labels directly."""
        return any(self.is_a(label, t) for t in types)

    def core_type(self, label):
        """The nearest core (foundational) type of a label: itself for a core type, else its nearest core supertype."""
        return next((t for t in self.ancestors(label) if t in CORE_LABELS), label)

    def core_role(self, scoped):
        """The core role name for a scoped role label: `pickup:picker` (picker as actor) -> `actor`; a role of a core
        type -> its own name; a profile's own new role (no core parent) -> its own name."""
        _, role_parents, _, memo = self._schema_lattice()
        if scoped not in memo:
            r = scoped
            while r.split(":")[0] not in CORE_LABELS and r in role_parents:
                r = role_parents[r]
            memo[scoped] = (r if r.split(":")[0] in CORE_LABELS else scoped).split(":")[-1]
        return memo[scoped]

    def role_names(self, type):
        """{core role name: [stored role labels]} for every role `type` relates, inherited ones included (LABS-1.052,
        R2). Readers judge content by these core names: a profile role is stored under the core role it specialises
        (official-act:official as `actor`), a profile's own new role under its own name. Read from the schema once."""
        if self._relates is None:
            rel = {}
            with self._reading() as tx:
                for r in q.rows(tx, "match relation $t; $t relates $r;"):
                    rel.setdefault(r.get("t").get_label(), set()).add(r.get("r").get_label())
            self._relates = rel
        out = {}
        for label in sorted(self._relates.get(type, ())):
            out.setdefault(self.core_role(label), []).append(label)
        return out

    def check_roles(self, type, names):
        """Refuse role names `type` does not have (UnknownRoleError), naming the valid core names and, for a stored
        profile role name, the core name to use instead. Returns None when every name is valid."""
        valid = self.role_names(type)
        unknown = set(names) - set(valid)
        if unknown:
            hints = [f"{u!r} is stored as {core!r}" for u in sorted(unknown) for core, labels in sorted(valid.items())
                     if any(lab.split(":")[-1] == u for lab in labels)]
            raise UnknownRoleError(type, unknown, valid, hints)

    def mandatory_roles(self, type):
        """DI-31 31-B (SD-CORE-1): the core role names a question about `type` content must give: every role of a
        proposition type except those documented as optional (OPTIONAL_ROLES, inherited by subtypes). Event types
        have none (an event description is not addressed by holds)."""
        if self.is_a(type, "event"):
            return []
        optional = set().union(*(o for t, o in OPTIONAL_ROLES.items() if self.is_a(type, t)))
        return sorted(set(self.role_names(type)) - optional)

    def check_complete(self, type, roles):
        """Refuse a content question without a mandatory role (IncompleteContentError, DI-31 31-B). Role names are
        checked first (check_roles), so an unknown name is still UnknownRoleError."""
        mandatory = self.mandatory_roles(type)
        missing = [r for r in mandatory if roles.get(r) in (None, "", [], ())]
        if missing:
            raise IncompleteContentError(type, missing, mandatory)

    # ---- functional slots (A0.3) ---------------------------------------------------------------------------------
    def _declare_core_slots(self):
        for predicate, (key_roles, value_role) in CORE_SLOTS.items():
            self.declare_slot(predicate, key_roles, value_role)

    @atomic
    def declare_slot(self, predicate, key_roles, value_role):
        """Declare a functional constraint: content of `predicate` and of every subtype has at most one `value_role`
        value at a time for each combination of `key_roles` players. Stored as data in TypeDB; role names are core
        role names. A type may declare several. Subtypes inherit all their ancestors' constraints and their own add to
        them; no declaration replaces or weakens an inherited one (U-5, LABS-1.003). Declaring a constraint that
        already applies (own or inherited) is a no-op."""
        if not self.has_proposition_ids():
            raise ValueError("slot declarations need the core-0.4-a0 module (upgrade_to_a0)")
        key_roles = tuple(sorted(set(key_roles)))
        if predicate not in self.proposition_types():
            raise ValueError(f"{predicate!r} is not a proposition type")
        with self._reading() as tx:
            roles = {self.core_role(r.get("r").get_label())
                     for r in q.rows(tx, f"match $t label {q.label(predicate)}; $t relates $r;")}
        if value_role == PARAMS_VALUE and not self._param_names(predicate):
            raise ValueError(f"{predicate!r} has no parameters to serve as a constraint value")
        unknown = (set(key_roles) | ({value_role} - {PARAMS_VALUE})) - roles
        if unknown or not key_roles or value_role in key_roles:
            raise ValueError(f"invalid slot for {predicate!r}: key roles {key_roles}, value role {value_role!r} "
                             f"(roles: {sorted(roles)})")
        if any((k, v) == (key_roles, value_role) for _, k, v in self._constraints(predicate)):
            return
        attrs = "".join(f", has slot-role == $k{i}" for i in range(len(key_roles)))
        with self._writing() as tx:
            q.run(tx, f"""insert $s isa functional-slot, has slot-id == $id, has slot-predicate == $p,
                has value-role == $v{attrs};""",
                  {"id": f"{predicate}|{','.join(key_roles)}|{value_role}", "p": predicate, "v": value_role,
                   **{f"k{i}": r for i, r in enumerate(key_roles)}})
        self._slots = None

    def slots(self):
        """{predicate: [(key roles, value role), ...]}: the functional constraints each type declares itself (from
        TypeDB, or CORE_SLOTS without the A0 module). See `_constraints` for what applies to a type."""
        if self._slots is None:
            if not self.has_proposition_ids():
                self._slots = {p: [c] for p, c in CORE_SLOTS.items()}
            else:
                found = {}
                with self._reading() as tx:
                    for r in q.rows(tx, """match $s isa functional-slot, has slot-id $id, has slot-predicate $p,
                        has value-role $v, has slot-role $k;"""):
                        _, _, keys_ = found.setdefault(q.opt(r, "id"), (q.opt(r, "p"), q.opt(r, "v"), set()))
                        keys_.add(q.opt(r, "k"))
                out = {}
                for p, v, k in found.values():
                    out.setdefault(p, []).append((tuple(sorted(k)), v))
                self._slots = {p: sorted(cs) for p, cs in out.items()}
        return self._slots

    def _constraints(self, label):
        """Every functional constraint that applies to a content type: (declaring type, key roles, value role), its
        ancestors' first (root first), then its own. Additive: a subtype never loses an inherited constraint."""
        declared = self.slots()
        return [(t, *c) for t in reversed(self.ancestors(label)) for c in declared.get(t, ())]

    def _param_names(self, type):
        """The content parameters a proposition type owns (by its nearest parameterised ancestor)."""
        return next((PARAMS[t] for t in self.ancestors(type) if t in PARAMS), ())

    def proposition_types(self):
        """Concrete proposition types in the installed schema (core and profiles), by introspection."""
        if self._types is None:
            with self._reading() as tx:
                self._types = {r.get("t").get_label() for r in q.rows(tx, "match relation $t; $t sub proposition;")}
            self._types.discard("proposition")
        return self._types

    # ---- writing: things and worlds ---------------------------------------------------------------------------
    def _now(self):
        """The recorded (transaction) time of a write. Inside an operation, one time for all its writes."""
        if self._op is not None and self._op.recorded_at is not None:
            return self._op.recorded_at
        now = self.clock()
        if self._last_recorded is not None and now < self._last_recorded:
            raise ValueError("the clock went backwards: transaction time must not decrease")
        self._last_recorded = now
        if self._op is not None:
            self._op.recorded_at = now
        return now

    @contextmanager
    def _batch(self):
        """Kept for the writers' `batch=` argument (LABS-1.020): an operation (see `operation`)."""
        with self.operation() as op:
            yield op

    @contextmanager
    def _writing(self, batch=None):
        """The transaction to write in: the current operation's (joined), or a new operation's of its own. `batch` is
        accepted for compatibility; writers join the current operation whether or not it is passed."""
        with self.operation() as op:
            yield op.tx

    @staticmethod
    def _mint(prefix):
        return f"{prefix}:{uuid.uuid4().hex[:16]}"

    def add_entity(self, kind, name, alt_names=(), description=None, id=None):
        """A particular (physical-object, social-object, place, information-object, occurrence), a concept (category,
        social-role, quality-kind) or a reference system (clock, spatial-frame, unit). Profiles may add subtypes."""
        rid = check_new_id(id or self._mint(kind))
        attrs = ", has name == $n" + "".join(f", has alt-name == $a{i}" for i in range(len(alt_names)))
        params = {"id": rid, "n": name, **{f"a{i}": a for i, a in enumerate(alt_names)}}
        if description:
            attrs += ", has description == $d"
            params["d"] = description
        with self._writing() as tx:
            q.run(tx, f"insert $x isa {q.label(kind)}, has wm-id == $id{attrs};", params)
        return rid

    @atomic
    def create_world(self, name, kind="actual", base=None, branch_at=None, knowledge_at=None, id=None):
        """A world (actual, hypothetical or simulated). A variant names its base, the valid time it branches at, and
        the base knowledge it inherits (`knowledge_at`, a transaction time; default now; never in the future)."""
        wid = check_new_id(id or self._mint("world"))
        with self._writing() as tx:
            q.run(tx, "insert $w isa world, has wm-id == $id, has name == $n, has world-kind == $k;",
                  {"id": wid, "n": name, "k": kind})
            if base is not None:
                if branch_at is None:
                    raise ValueError("a variant world needs branch_at")
                rec = self._now()
                if knowledge_at is not None and knowledge_at > rec:
                    raise ValueError("knowledge_at cannot be later than now: a snapshot cannot include future knowledge")
                q.run(tx, """match $b isa world, has wm-id == $b_id; $v isa world, has wm-id == $v_id;
                    insert branching (base: $b, variant: $v), has branch-at == $at, has knowledge-at == $kat,
                    has recorded-at == $rec;""", {"b_id": base, "v_id": wid, "at": branch_at,
                                                  "kat": knowledge_at or rec, "rec": rec})
        return wid

    # ---- writing: content --------------------------------------------------------------------------------------
    def _kinds_of(self, tx, ids):
        """Exact type of each id among particulars, concepts, reference systems, event descriptions and (A0.1) propositions."""
        out = {}
        # Only ids of the reserved proposition form can name a proposition (A0.1), so other ids keep the Core 0.3
        # query; the proposition branch would be infeasible without the A0 module anyway (INF11).
        for i in sorted(set(ids)):
            kinds = ("{ $x isa proposition; }" if keys.PROPOSITION_ID.match(i) and self.has_proposition_ids() else
                     "{ $x isa particular; } or { $x isa concept; } or { $x isa reference-system; } or { $x isa event; }")
            for r in q.rows(tx, f"match $x has wm-id == $id; $x isa! $t; {kinds};", {"id": i}):
                out[i] = r.get("t").get_label()
        missing = set(ids) - set(out)
        if missing:
            raise ValueError(f"no particular, concept, reference system, event description or proposition with id "
                             f"{sorted(missing)}")
        return out

    def _players(self, tx, roles, prefix="p"):
        """(match patterns, role links, params) binding every role player by id, with its exact type."""
        kinds = self._kinds_of(tx, [x for v in roles.values() for x in as_ids(v)])
        patterns, links, params = [], [], {}
        for i, (role, ids) in enumerate(sorted(roles.items())):
            for j, rid in enumerate(as_ids(ids)):
                v = f"{prefix}{i}_{j}"
                patterns.append(f"${v} isa {q.label(kinds[rid])}, has wm-id == ${v}_id;")
                links.append(f"{q.label(role)}: ${v}")
                params[f"{v}_id"] = rid
        return " ".join(patterns), ", ".join(links), params

    def _ensure_proposition(self, tx, type, roles, params=None):
        """The proposition for this content, inserted if it does not exist yet. Returns its key."""
        if type not in self.proposition_types():
            raise ValueError(f"{type!r} is not a proposition type in the installed schema")
        params = {k: v for k, v in (params or {}).items() if v is not None}
        unknown = set(params) - set(self._param_names(type))
        if unknown:
            raise ValueError(f"unknown proposition parameters {sorted(unknown)}")
        key = proposition_key(type, roles, params)
        if self.has_proposition_ids():
            # One lookup by id answers both "already stored?" and "does another key own this id?" (A0.1).
            pid = keys.proposition_id(key)
            found = q.rows(tx, "match $p isa proposition, has wm-id == $id, has proposition-key $k;", {"id": pid})
            if found:
                if q.opt(found[0], "k") == key:
                    return key
                raise PropositionIdCollision(pid, key, q.opt(found[0], "k"))   # never merge silently
        elif q.rows(tx, "match $p isa proposition, has proposition-key == $k;", {"k": key}):
            return key
        patterns, links, values = self._players(tx, roles)
        attrs = "".join(f", has {q.label(name)} == $v_{name.replace('-', '_')}" for name in sorted(params))
        values.update({f"v_{name.replace('-', '_')}": float(v) for name, v in params.items()})
        values["key"] = key
        if self.has_proposition_ids():
            attrs += ", has wm-id == $pid"
            values["pid"] = pid
        q.run(tx, f"match {patterns} insert $p isa {q.label(type)} ({links}), has proposition-key == $key{attrs};",
              values)
        return key

    def proposition_id(self, key):
        """The stored proposition's immutable id (A0.1), read from the database; None if absent."""
        with self._reading() as tx:
            rows = q.rows(tx, "match $p isa proposition, has proposition-key == $k, has wm-id $id;", {"k": key})
        return q.opt(rows[0], "id") if rows else None

    def proposition(self, type, roles, params=None):
        """Store the content (once) and return its canonical key. Content alone asserts nothing."""
        with self._writing() as tx:
            key = self._ensure_proposition(tx, type, roles, params)
        return key

    def describe_event(self, roles, description=None, id=None, type="event", batch=None):
        """An event description: one account of an occurrence, with its participants. Identified by id, not by
        content: two descriptions with the same participants are two descriptions. Asserts nothing by itself.
        `type` may be a profile subtype of `event` (A0.2); roles are then that type's own role names."""
        if not self.is_a(type, "event"):
            raise ValueError(f"{type!r} is not an event type")
        eid = check_new_id(id or self._mint("event"))
        with self._writing(batch) as tx:
            patterns, links, values = self._players(tx, roles)
            values["id"] = eid
            extra = ""
            if description:
                extra, values["d"] = ", has description == $d", description
            q.run(tx, f"match {patterns} insert $e isa {q.label(type)} ({links}), has wm-id == $id{extra};", values)
        return eid

    # ---- reading: content ----------------------------------------------------------------------------------------
    def content(self, key_or_id):
        """{type, roles, params} of a stored proposition (by key) or event description (by id)."""
        with self._reading() as tx:
            rows = q.rows(tx, """match { $c isa proposition, has proposition-key == $k; } or
                { $c isa event, has wm-id == $k; }; $c isa! $t;""", {"k": key_or_id})
            if not rows:
                return None
            out = {"type": rows[0].get("t").get_label(), "roles": {}, "params": {}}
            scoped = {}
            for r in q.rows(tx, """match { $c isa proposition, has proposition-key == $k; } or
                { $c isa event, has wm-id == $k; }; $c links ($role: $x); $x has wm-id $xid;""", {"k": key_or_id}):
                out["roles"].setdefault(r.get("role").get_label().split(":")[-1], []).append(q.opt(r, "xid"))
                scoped.setdefault(r.get("role").get_label(), set()).add(q.opt(r, "xid"))
            core_roles = self._role_maps(scoped)[0]
            for name in (self._param_names(out["type"]) if out["type"] in self.proposition_types() else ()):
                for r in q.rows(tx, f"match $c isa proposition, has proposition-key == $k, has {name} $v;",
                                {"k": key_or_id}):
                    out["params"][name] = q.opt(r, "v")
        out["roles"] = {k: sorted(v) for k, v in out["roles"].items()}
        if out["type"] not in CORE_LABELS:          # a profile subtype: also say what it is in core terms (A0.2)
            out["core_type"], out["core_roles"] = self.core_type(out["type"]), core_roles
        return out

    def count(self, type):
        with self._reading() as tx:
            return len(q.rows(tx, f"match $x isa {q.label(type)};"))

    # ---- writing: stance and judgement -----------------------------------------------------------------------------
    def world_kind(self, world):
        with self._reading() as tx:
            rows = q.rows(tx, "match $w isa world, has wm-id == $id, has world-kind $k;", {"id": world})
        if not rows:
            raise ValueError(f"no world {world!r}")
        return q.opt(rows[0], "k")

    @atomic
    def attest(self, world, type=None, roles=None, *, event=None, params=None, start=None, end=None,
               until_superseded=False, instant=False, polarity=True, stance=None, basis=None, attester=SYSTEM,
               credence=None, clock=None, supersedes=None, id=None, evidence=None, batch=None):
        """Record that `attester` takes a stance on a content in `world` over a valid interval. Returns its id.

        Content: a proposition (`type`, `roles`, `params`; stored once) or an event description (`event` id).
        start/end: datetime, (earliest, latest) or Window; start None = from the start of the world. A missing end is
        UNKNOWN unless `until_superseded` (the attester commits that it holds until it records otherwise).
        instant (DI-33): the content is attested at exactly its start (`start`: an exact time, or an (earliest, latest)
        window for an uncertain instant), with no end and no extent; needs a start, no end and not until_superseded, and
        the core-0.4-e-instant module. `end` equal to `start` stays what it says: an explicitly empty interval.
        Defaults: stance `stipulates` in hypothetical and simulated worlds, `asserts` otherwise; basis follows stance.
        supersedes: the id of an earlier attestation by the same attester that this one replaces (a correction).
        evidence (Stage C, D-C-2): functions f(tx) -> record id that create the evidence records this attestation rests
        on, run in the attestation's own transaction; each record is linked by rests-on(attestation, record), so the
        attestation, its records and the links are written atomically.
        batch (LABS-1.020): write into a shared transaction (see _batch) with its transaction time; not committed here.
        """
        if type is not None and (start is not None or end is not None) and self.core_type(type) == "same-as":
            raise ValueError("identity is timeless (ID-3): a same-as attestation takes no start or end; record a "
                             "period of co-reference with a profile type instead")
        if supersedes is not None and self._attestation(supersedes)["attester"] != attester:
            raise ValueError("an attestation can only be superseded by its own attester (E3)")
        kind = self.world_kind(world)
        stance = stance or ("stipulates" if kind in VARIANT_KINDS else "asserts")
        if stance == "stipulates" and kind not in VARIANT_KINDS:
            raise ValueError("stipulation is allowed only in hypothetical and simulated worlds (E7)")
        basis = basis or ("stipulation" if stance == "stipulates" else "testimony")
        start, end = _window(start), _window(end)
        if start is not None and start.latest is None:
            raise ValueError("a start window needs both bounds (a missing start means: from the start of the world)")
        if end is not None and until_superseded:
            raise ValueError("give either an end or until_superseded, not both")
        if instant:
            if end is not None or until_superseded:
                raise ValueError("an instant has no end: give instant=True without an end or until_superseded")
            if start is None:
                raise ValueError("an instant needs a start (an exact time, or an (earliest, latest) window)")
            if not self.has_instants():
                raise ValueError(f"this database has no instant end basis (module {INSTANT_MODULE}): run "
                                 f"wm.upgrade_to_instant() first (nothing written)")
        end_basis = ("instant" if instant else "stated" if end is not None
                     else ("until-superseded" if until_superseded else "unknown"))
        aid = check_new_id(id or self._mint("att"))
        values = {"world": world, "attester": attester, "id": aid, "st": stance, "pol": polarity, "bs": basis,
                  "eb": end_basis, "rec": self._now()}
        attrs = ""
        for name, w in (("valid-from", start), ("valid-to", end)):
            if w is not None:
                v = name.replace("-", "_")
                attrs += f", has {name}-earliest == ${v}_e"
                values[f"{v}_e"] = w.earliest
                if w.latest is not None:
                    attrs += f", has {name}-latest == ${v}_l"
                    values[f"{v}_l"] = w.latest
        if credence is not None:
            attrs += ", has credence == $cr"
            values["cr"] = float(credence)
        with self._writing(batch) as tx:
            if event is not None:
                content = "$c isa event, has wm-id == $content;"
                values["content"] = event
            else:
                values["content"] = self._ensure_proposition(tx, type, roles, params)
                content = "$c isa proposition, has proposition-key == $content;"
            clock_match, clock_link = "", ""
            if clock is not None:
                clock_match, clock_link = "$k isa clock, has wm-id == $clock;", ", clock: $k"
                values["clock"] = clock
            old_match, old_link = "", ""
            if supersedes is not None:
                old_match = "$old isa attestation, has wm-id == $old_id;"
                old_link = " supersession (old: $old, new: $n), has recorded-at == $rec;"
                values["old_id"] = supersedes
            rows = list(q.run(tx, f"""match $w isa world, has wm-id == $world; {content} {clock_match} {old_match}
                $who has wm-id == $attester; {{ $who isa physical-object; }} or {{ $who isa social-object; }};
                insert $n isa attestation (attester: $who, content: $c, context: $w{clock_link}), has wm-id == $id,
                has stance == $st, has polarity == $pol, has basis == $bs, has end-basis == $eb,
                has recorded-at == $rec{attrs};{old_link}""", values).as_concept_rows())
            if not rows:
                raise ValueError(f"world {world!r}, attester {attester!r}, content or clock not found")
            for make in evidence or ():
                record = make(tx)
                linked = list(q.run(tx, """match $n isa attestation, has wm-id == $id;
                    $r isa information-object, has wm-id == $r_id;
                    insert rests-on (attestation: $n, record: $r);""", {"id": aid, "r_id": record}).as_concept_rows())
                if len(linked) != 1:             # never commit an attestation without the link it was meant to have
                    raise ValueError(f"evidence record {record!r} not found: nothing was written")
        return aid

    def deny(self, world, type=None, roles=None, **kw):
        """An explicit denial: the same content, polarity false."""
        return self.attest(world, type, roles, polarity=False, **kw)

    @atomic
    def accept(self, attestation, verdict="accepted", holder=SYSTEM, reason=None):
        """A perspective's decision about an attestation (accepted, rejected, retracted). World-independent."""
        values = {"a_id": attestation, "h_id": holder, "id": self._mint("acceptance"), "v": verdict, "rec": self._now()}
        extra = ""
        if reason:
            extra, values["why"] = ", has reason == $why", reason
        with self._writing() as tx:
            rows = list(q.run(tx, f"""match $a isa attestation, has wm-id == $a_id; $h has wm-id == $h_id;
                {{ $h isa physical-object; }} or {{ $h isa social-object; }};
                insert acceptance (holder: $h, accepted: $a), has wm-id == $id, has verdict == $v,
                has recorded-at == $rec{extra};""", values).as_concept_rows())
            if not rows:
                raise ValueError(f"attestation {attestation!r} or holder {holder!r} not found")

    def _attestation(self, aid):
        with self._reading() as tx:
            rows = q.rows(tx, """match $a isa attestation (content: $c, attester: $who), has wm-id == $id,
                has stance $st, has polarity $pol, has basis $bs; $who has wm-id $wid; $c isa! $t;
                { $c has proposition-key $ck; } or { $c isa event, has wm-id $ck; };
                try { $a has valid-from-earliest $se; }; try { $a has valid-from-latest $sl; };
                try { $a has credence $cr; }; try { $a has end-basis $eb; };""", {"id": aid})
        if not rows:
            raise ValueError(f"no attestation {aid!r}")
        r = rows[0]
        return {"content": q.opt(r, "ck"), "is_event": self.is_a(r.get("t").get_label(), "event"), "attester": q.opt(r, "wid"),
                "stance": q.opt(r, "st"), "polarity": q.opt(r, "pol"), "basis": q.opt(r, "bs"),
                "start": Window(q.opt(r, "se"), q.opt(r, "sl")) if q.opt(r, "se") else None, "credence": q.opt(r, "cr"),
                "end_basis": q.opt(r, "eb")}

    @atomic
    def end(self, world, attestation, at, reason=None):
        """The attester's claim now has an end: a new attestation of the same content by the same attester, with a
        stated end at `at`, in `world`, superseding the old one (E3). In a variant world this never affects the base,
        because the new attestation is visible only there."""
        old = self._attestation(attestation)
        if old["end_basis"] == "instant":
            raise ValueError(f"attestation {attestation!r} is an instant: it has no end to add (DI-33); record a new "
                             f"attestation instead (nothing written)")
        kind = self.world_kind(world)
        stance = "stipulates" if kind in VARIANT_KINDS else old["stance"]     # variants change content by stipulation
        values = {"world": world, "content": old["content"], "attester": old["attester"], "id": self._mint("att"),
                  "st": stance, "pol": old["polarity"], "bs": "stipulation" if stance == "stipulates" else old["basis"],
                  "rec": self._now(), "old_id": attestation}
        at = _window(at)
        attrs = ", has valid-to-earliest == $te"
        values["te"] = at.earliest
        if at.latest is not None:
            attrs += ", has valid-to-latest == $tl"
            values["tl"] = at.latest
        if old["start"] is not None:
            attrs += ", has valid-from-earliest == $se, has valid-from-latest == $sl"
            values.update({"se": old["start"].earliest, "sl": old["start"].latest})
        if reason:
            attrs += ", has description == $why"
            values["why"] = reason
        content = ("$c isa event, has wm-id == $content;" if old["is_event"]
                   else "$c isa proposition, has proposition-key == $content;")
        with self._writing() as tx:
            q.run(tx, f"""match $w isa world, has wm-id == $world; {content} $who has wm-id == $attester;
                {{ $who isa physical-object; }} or {{ $who isa social-object; }};
                $old isa attestation, has wm-id == $old_id;
                insert $n isa attestation (attester: $who, content: $c, context: $w), has wm-id == $id,
                has stance == $st, has polarity == $pol, has basis == $bs, has end-basis "stated",
                has recorded-at == $rec{attrs};
                supersession (old: $old, new: $n), has recorded-at == $rec;""", values)
        return values["id"]

    # ---- reading: visibility -----------------------------------------------------------------------------------
    def _world_chain(self, tx, world, as_of):
        """[(world, valid-time limit, knowledge limit)] from the world up through its bases (tightest limits apply)."""
        chain, vlim, klim, current = [(world, None, as_of)], None, as_of, world
        while True:
            rows = [r for r in q.rows(tx, """match $v isa world, has wm-id == $world;
                $br isa branching (base: $b, variant: $v), has branch-at $at, has knowledge-at $kat, has recorded-at $rec;
                $b has wm-id $bid;""", {"world": current}) if klim is None or q.opt(r, "rec") <= klim]
            if not rows:
                return chain
            at, kat = q.opt(rows[0], "at"), q.opt(rows[0], "kat")
            vlim = at if vlim is None else min(vlim, at)
            klim = kat if klim is None else min(klim, kat)
            current = q.opt(rows[0], "bid")
            chain.append((current, vlim, klim))

    @staticmethod
    def _filters(world, type, subject, klim, vlim, at, content=False):
        """TypeQL selecting attestations in `world` (and their content) by content type, a role player of the
        content, transaction-time limit, inherited branch-time limit and valid time `at`. With `content`, also by the
        content's own id `$cid` (an event description; one given row per id, O-3)."""
        parts = ["$w isa world, has wm-id == $world;",
                 "$a isa attestation (content: $c, context: $w, attester: $who), has wm-id $aid, has recorded-at $rec;"]
        params = {"world": world}
        if type is not None:
            parts.append(f"$c isa {q.label(type)};")
        if content:
            parts.append("$c has wm-id == $cid;")
        if subject is not None:
            # Bound positively, so the query starts from the subject (see best practices).
            parts.append(SUBJECT_ROLE.strip())
            params["sid"] = subject
        if klim is not None:
            parts.append("$rec <= $klim;")
            params["klim"] = klim
        if vlim is not None:
            parts.append("{ not { $a has valid-from-earliest $v0; }; } or { $a has valid-from-earliest $v1; $v1 < $vlim; };")
            params["vlim"] = vlim
        if at is not None:
            # Only attestations that start after t are skipped: they say nothing about t. Attestations that ended
            # before t are kept, because an end says the content does not hold, which can dispute other accounts.
            parts.append("{ not { $a has valid-from-latest $s0; }; } or { $a has valid-from-latest $s1; $s1 <= $at; };")
            params["at"] = at
        return "match " + " ".join(parts), params

    def _level(self, tx, world, depth, vlim, klim, type, subject, at, perspective, contents=None):
        head, params = self._filters(world, type, subject, klim, vlim, at, content=contents is not None)
        if contents is not None:        # O-3: the head runs once with one given row per content id
            params = [{**params, "cid": c} for c in contents]
        # Type inference rejects a disjunction branch that cannot apply to a fixed type, so pick the content id pattern.
        recs = {}
        if type is not None and self.is_a(type, "event"):
            content_id = "$c has wm-id $ck;"
        elif type is not None:
            content_id = "$c has proposition-key $ck;"
        else:
            content_id = "{ $c has proposition-key $ck; } or { $c isa event, has wm-id $ck; };"
        # Attributes are read with one `fetch` stage rather than one `try` block each: same values, about 3x faster
        # (docs/core-0.3, experiment-main-query.json). Absent attributes come back as null.
        for d in q.documents(tx, head + f""" $who has wm-id $wid; $c isa! $t; {content_id}
            fetch {{ "aid": $aid, "wid": $wid, "t": $t, "ck": $ck, "rec": $rec, "st": $a.stance, "pol": $a.polarity,
                     "bs": $a.basis, "eb": $a.end-basis, "sfe": $a.valid-from-earliest, "sfl": $a.valid-from-latest,
                     "tte": $a.valid-to-earliest, "ttl": $a.valid-to-latest, "cr": $a.credence }};""", params):
            sfe, sfl, tte, ttl = (q.parse_datetime(d[k]) for k in ("sfe", "sfl", "tte", "ttl"))
            ctype = d["t"]["label"]
            recs[d["aid"]] = AttestationRecord(
                id=d["aid"], content=d["ck"], ctype=ctype, base=None if ctype in CORE_LABELS else self.core_type(ctype),
                roles={}, params={}, attester=d["wid"],
                world=world, stance=d["st"], polarity=d["pol"], basis=d["bs"],
                start=Window(sfe, sfl) if sfe is not None else None,
                end=Window(tte, ttl) if tte is not None else None, end_basis=d["eb"],
                recorded_at=q.parse_datetime(d["rec"]), credence=d["cr"], depth=depth)
        if not recs:        # nothing in this world matches the head, so nothing can have roles, acceptances or successors
            self.stats["queries"] += 1
            return recs, []
        # O-1 (LABS-1.056, DI-9 F2): the follow-up queries start from the attestations the filtered head returned
        # (`_anchored`), rather than repeating the head and joining it to acceptance and supersession relations, which
        # TypeDB 3.14 can execute in proportion to those relations in the whole database. The head's world, type,
        # subject, valid-time and knowledge-time filters chose these ids, so the same attestations are read.
        def follow(body, extra=None):
            return self._anchored(tx, list(recs), head, params, body, extra or {})

        # Fetching `$c.lower` is rejected unless every possible type of $c can own it, so quality parameters are
        # fetched separately, only when the content can be has-quality.
        for ptype, names in PARAMS.items():        # has-quality (Core 0.3), positioned-in, frame-transform (A1)
            if ptype not in self.proposition_types() or not (
                    type is None or self.is_a(type, ptype) or self.is_a(ptype, type)):
                continue
            fields = ", ".join(f'"{n}": $c.{n}' for n in names)
            for d in follow(f""" $c isa {ptype}; fetch {{ "aid": $aid, {fields} }};"""):
                if d["aid"] in recs:
                    recs[d["aid"]].params = {k: d[k] for k in names if d[k] is not None}
            self.stats["queries"] += 1
        roles = {}
        if subject is None:
            role_q = " $c links ($role: $x); $x has wm-id $xid;"
        else:   # the subject's own role comes from $kr; a second `links` cannot match it again
            role_q = SUBJECT_ROLE + " try { $c links ($role: $x); $x has wm-id $xid; };"
        for r in follow(role_q, {"sid": subject} if subject is not None else None):           # scoped role label -> ids
            mine = roles.setdefault(q.opt(r, "aid"), {})
            if subject is not None:
                mine.setdefault(r.get("kr").get_label(), set()).add(subject)
            if r.get("role") is not None:
                mine.setdefault(r.get("role").get_label(), set()).add(q.opt(r, "xid"))
        for aid, rs in roles.items():
            if aid in recs:
                recs[aid].roles, recs[aid].concrete_roles = self._role_maps(rs)
        for r in follow(""" $acc isa acceptance (holder: $h, accepted: $a), has verdict $vd,
            has recorded-at $vrec; $h has wm-id == $persp;""", {"persp": perspective}):
            if klim is None or q.opt(r, "vrec") <= klim:
                recs[q.opt(r, "aid")].acceptances.append((perspective, q.opt(r, "vd"), q.opt(r, "vrec")))
        supers = self._supersessions(tx, follow)
        new_acc = [(q.opt(r, "nid"), q.opt(r, "vd"), q.opt(r, "vrec"))
                   for r in follow(""" $su isa supersession (old: $a, new: $n); $n has wm-id $nid;
                   $nacc isa acceptance (holder: $nh, accepted: $n), has verdict $vd, has recorded-at $vrec;
                   $nh has wm-id == $persp;""", {"persp": perspective})] if supers else []
        self.stats["queries"] += 4 + (1 if supers else 0) + (1 if supers and self.SUPERSESSION_TWO_STEP else 0)
        supers = [(*row, [(perspective, v, rec) for nid, v, rec in new_acc if nid == row[1]]) for row in supers]
        return recs, supers

    # F6 (LABS-1.058, DI9-D16): the supersessions of the anchored attestations in two queries, the pairs first and then
    # the new attestations' own attributes by id. In one query, TypeDB 3.14.1 plans the new attestation's attributes
    # and roles so that the lookup grows with the supersessions in the whole database (5.4 -> 53.5 ms per lookup from
    # 1x to 10x); the two queries stay flat (docs/stage-e/stage-e-di9-o3-f6-review.md, docs/stage-e/stage-e-di9-f6-
    # correction.md). False: the single query (the reference the tests compare with).
    SUPERSESSION_TWO_STEP = True

    def _supersessions(self, tx, follow):
        """(old id, new id, recorded-at, new world, new valid-from-earliest, new attester, new stance) for every
        supersession of the anchored attestations: one row per answer of the single-query form, so a pair with several
        matching answers for the new attestation keeps every combination, and a new attestation that does not match
        (no world, attester or stance) gives no row."""
        if not self.SUPERSESSION_TWO_STEP:
            return [(q.opt(r, "aid"), q.opt(r, "nid"), q.opt(r, "srec"), q.opt(r, "nw"), q.opt(r, "nse"),
                     q.opt(r, "nwid"), q.opt(r, "nst"))
                    for r in follow(""" $su isa supersession (old: $a, new: $n), has recorded-at $srec;
                    $n has wm-id $nid, has stance $nst; $n isa attestation (context: $nwo, attester: $nwho);
                    $nwo has wm-id $nw; $nwho has wm-id $nwid;
                    try { $n has valid-from-earliest $nse; };""")]
        # one row per (supersession, old, new, recorded-at): the same bindings the single query starts from
        pairs = [(q.opt(r, "aid"), q.opt(r, "nid"), q.opt(r, "srec"))
                 for r in follow(""" $su isa supersession (old: $a, new: $n), has recorded-at $srec;
                 $n has wm-id $nid;""")]
        if not pairs:
            return []
        # wm-id is a key, so each id names one attestation; one row per answer for its attributes and roles
        attrs = {}
        nids = sorted({nid for _, nid, _ in pairs})
        for i in range(0, len(nids), self.ANCHOR_CHUNK):
            for r in q.rows(tx, """match $n isa attestation (context: $nwo, attester: $nwho), has wm-id == $want;
                    $n has wm-id $nid, has stance $nst; $nwo has wm-id $nw; $nwho has wm-id $nwid;
                    try { $n has valid-from-earliest $nse; };""",
                            [{"want": x} for x in nids[i:i + self.ANCHOR_CHUNK]]):
                attrs.setdefault(q.opt(r, "nid"), []).append(
                    (q.opt(r, "nw"), q.opt(r, "nse"), q.opt(r, "nwid"), q.opt(r, "nst")))
        return [(aid, nid, srec, nw, nse, nwid, nst)
                for aid, nid, srec in pairs for nw, nse, nwid, nst in attrs.get(nid, [])]

    # O-1 bounds (LABS-1.056): attestation ids per anchored query (one given row each; a disjunction of ids measured
    # superlinear in its size, given rows did not), and the most ids for which anchoring is used at all: above it the
    # follow-up queries keep the head form, which measured about 8 % faster for a head of about 1,500 ids, while
    # anchoring was faster up to the largest smaller head measured (198 ids). docs/stage-e/stage-e-di9-optimisation.md.
    ANCHOR_CHUNK = 1000
    ANCHOR_MAX = 1000

    def _anchored(self, tx, aids, head, params, body, extra):
        """Rows (or documents, for a `fetch` body) of `body` for the attestations `aids` (`$a`, its content `$c`, its
        id `$aid`): one query per ANCHOR_CHUNK ids, each id a given row; for more than ANCHOR_MAX ids, `head` + `body`
        with the head's own parameters (the pre-O-1 form). `extra` holds the body's own parameters."""
        run = q.documents if "fetch" in body else q.rows
        if len(aids) > self.ANCHOR_MAX:
            # the head already binds the subject's role (pre-O-1 form); a head with given rows keeps them
            rows = [{**p, **extra} for p in params] if isinstance(params, list) else {**params, **extra}
            return run(tx, head + body.replace(SUBJECT_ROLE, "", 1), rows)
        out = []
        for i in range(0, len(aids), self.ANCHOR_CHUNK):
            out.extend(run(tx, "match $a isa attestation (content: $c), has wm-id == $anchor; $a has wm-id $aid;" + body,
                           [{"anchor": x, **extra} for x in aids[i:i + self.ANCHOR_CHUNK]]))
        return out

    def _load(self, world, as_of=None, types=None, subjects=None, at=None, perspective=SYSTEM, contents=None):
        """Attestations visible in `world` as known at `as_of`, with the perspective's acceptances and visible
        supersessions. Filters (types, subjects, at) run in TypeDB; with none, everything visible is loaded.
        `contents` (O-3, event types only): only attestations of these event descriptions; [] loads nothing."""
        visible, supers = {}, []
        if contents is not None:
            if not types or not all(self.is_a(t, "event") for t in types):
                raise ValueError("contents filters event descriptions: give event types")
            contents = sorted(set(contents))
            if not contents:
                return visible
        with self._reading() as tx:
            chain = self._world_chain(tx, world, as_of)
            levels = {w: (depth, vlim, klim) for depth, (w, vlim, klim) in enumerate(chain)}
            absent = {}                                    # O-2: per _load call, i.e. within this one transaction
            for depth, (w, vlim, klim) in enumerate(chain):
                for type in (types or [None]):
                    for subj in (subjects or [None]):
                        if self._absent(tx, type, subj, absent):
                            continue
                        recs, sup = self._level(tx, w, depth, vlim, klim, type, subj, at, perspective, contents)
                        for aid, rec in recs.items():
                            if aid not in visible:
                                visible[aid] = rec
                            else:
                                for acc in rec.acceptances:
                                    if acc not in visible[aid].acceptances:
                                        visible[aid].acceptances.append(acc)
                        supers.extend(sup)
        seen = set()
        for old, new, rec, new_world, new_start, new_attester, new_stance, accs in supers:
            if (old, new) in seen or old not in visible or new_world not in levels:
                continue
            seen.add((old, new))
            _, vlim, klim = levels[new_world]
            if (klim is None or rec <= klim) and (vlim is None or new_start is None or new_start < vlim):
                visible[old].superseded_by.append(Replacement(
                    new, rec, new_attester, new_stance,
                    [acc for acc in accs if klim is None or acc[2] <= klim]))
        self.stats["attestations"] += len(visible)
        return visible

    # O-2 (LABS-1.056, DI-9 F3): skip a subject-bound (type, subject) whose subject plays a role in no content of the
    # type. TypeDB 3.14 executes the subject-bound world head for a type with no content at all in proportion to the
    # data; this check alone is flat (about 1 ms). Compared with a database-wide check of the type, it measured the
    # same where the type is absent and better where it exists only for other subjects or in other worlds (see
    # docs/stage-e/stage-e-di9-optimisation.md). False: never skip (the reference path the tests compare with).
    SKIP_ABSENT = True

    def _absent(self, tx, type, subject, cache):
        """True when the subject plays a role in no stored content of `type` (in any world, at any time, for anyone),
        so `_level` cannot return anything for (type, subject). Asked in `tx`, the load's own transaction (an
        operation's included, so its uncommitted writes count); remembered only in `cache`, which lives for one
        `_load`, never across transactions."""
        if not self.SKIP_ABSENT or type is None or subject is None:
            return False
        key = (type, subject)
        if key not in cache:
            cache[key] = not q.rows(tx, f"match{SUBJECT_ROLE} $c isa {q.label(type)}; limit 1;", {"sid": subject})
            self.stats["queries"] += 1
        return cache[key]

    def visible(self, world, as_of=None, perspective=SYSTEM):
        """Every attestation visible in `world` at `as_of` (the full, unfiltered load)."""
        return self._load(world, as_of, perspective=perspective)

    def identity(self, world, as_of=None, perspective=SYSTEM, ids=None):
        """Identity closure for the perspective. With `ids`, only same-as links touching the growing group are loaded."""
        if ids is None or not self.selective:
            same = self._load(world, as_of, types=["same-as"], perspective=perspective)
            return Identity(same.values(), perspective, as_of)
        same, _ = self._identity_links(world, as_of, perspective, ids)
        return Identity(same.values(), perspective, as_of)

    def _identity_links(self, world, as_of, perspective, ids, same=None, known=None):
        """same-as attestations reachable from `ids` through links established for the perspective (transitively, also
        inside a component in conflict, so every denial among its names is loaded: ID-5, TI-4), added to `same`;
        `known` is every id whose links are loaded. World, knowledge time and perspective rules apply as in
        _load. Returns (same, known)."""
        same = dict(same or {})
        known = set(known or ())
        frontier = sorted(set(ids) - known)
        known |= set(frontier)
        while frontier:
            same.update(self._load(world, as_of, types=["same-as"], subjects=frontier, perspective=perspective))
            ident = Identity(same.values(), perspective, as_of)
            group = {m for i in known for m in ident.reach(i)}
            frontier = sorted(group - known)
            known |= group
        return same, known

    def _linked_ids(self, ids):
        """The ids among `ids` that take part in any stored same-as content, in any world (one targeted query per 50
        ids). A cheap pre-filter: an id without same-as content cannot be co-referring for anyone."""
        out, ids = set(), sorted(ids)
        with self._reading() as tx:
            for i in range(0, len(ids), 50):
                chunk = ids[i:i + 50]
                alts = " or ".join(f"{{ $x has wm-id == $i{j}; }}" for j in range(len(chunk)))
                out |= {q.opt(r, "xid") for r in q.rows(
                    tx, f"match $c isa same-as; $c links (same: $x); $x has wm-id $xid; {alts};",
                    {f"i{j}": x for j, x in enumerate(chunk)})}
        return out

    def _selective_identity(self, world, as_of, perspective, same, known, atts):
        """Identity for a selective answer: the subjects' links (`same`, `known`), plus links of every other player of
        the loaded attestations that has same-as content, so players compare as on the full load (F-5, LABS-1.004)."""
        players = {x for a in atts.values() for ids in a.roles.values() for x in ids} - known
        linked = self._linked_ids(players) if players else set()
        if linked:
            same, known = self._identity_links(world, as_of, perspective, linked, same, known)
        return Identity(same.values(), perspective, as_of)

    def _role_maps(self, scoped):
        """{scoped role label: ids} -> (roles by core role name, roles by stored name or None when they agree)."""
        core, concrete = {}, {}
        for label, ids in scoped.items():
            core.setdefault(self.core_role(label), set()).update(ids)
            concrete.setdefault(label.split(":")[-1], set()).update(ids)
        core = {r: sorted(v) for r, v in core.items()}
        concrete = {r: sorted(v) for r, v in concrete.items()}
        return core, (None if concrete == core else concrete)

    def _view(self, world, as_of, perspective, type, subject_ids, at=None):
        """(attestations, identity) for a question about `subject_ids`: selective by default, else the full load."""
        if not self.selective:
            atts = self.visible(world, as_of, perspective)
            ident = Identity([a for a in atts.values() if a.kind == "same-as"], perspective, as_of)
            return atts, ident
        same, known = self._identity_links(world, as_of, perspective, subject_ids)
        ident = Identity(same.values(), perspective, as_of)
        members = sorted({m for s in subject_ids for m in ident.members(s)})
        atts = self._load(world, as_of, types=[type] if type else None, subjects=members, at=at,
                          perspective=perspective)
        return atts, self._selective_identity(world, as_of, perspective, same, known, atts)

    # ---- reading: answers ----------------------------------------------------------------------------------------
    @staticmethod
    def _class(a, ident):
        """Content equivalence class under the perspective's identity (v0.2 §4.2: semantic, not structural). An
        identity link is keyed by its stated names, never through identity (ID-1, LABS-1.048)."""
        if a.kind == "same-as":
            return (a.ctype, tuple(sorted((r, tuple(sorted(set(ids)))) for r, ids in a.roles.items())),
                    tuple(sorted(a.params.items())))
        return (a.ctype, tuple(sorted((r, tuple(sorted({ident.canonical(x) for x in ids}))) for r, ids in a.roles.items())),
                tuple(sorted(a.params.items())))

    def _judge(self, atts, ident, t, perspective, as_of, dropped=None):
        """Per content class at t: {class: (True/False/'disputed', supporting attestations)} after precedence.

        Within a class, the nearest world's deciding attestations win (a variant overrides what it inherited);
        a usable assertion and a usable denial at the same depth make the class DISPUTED. For functional types, a
        class holding in a nearer world overrides inherited classes for the same subject (exclusivity)."""
        deciding = {}
        for a in atts:
            if not usable(a, perspective, as_of):
                continue
            v = verdict(a, t)
            if v is not None:
                deciding.setdefault(self._class(a, ident), []).append((a, v))
        out = {}
        for cls, items in deciding.items():
            d = decide(items, t)              # the polarity layer, shared with identity links (semantics.decide)
            if d is not None:
                out[cls] = d
        slot_depth, slots = {}, {}
        for cls, (val, support, depth) in out.items():
            if val is not True:
                continue
            players = dict(cls[1])
            for decl, ks, v in self._constraints(cls[0]):      # every applicable constraint, inherited and own
                slot = (decl, ks, v, tuple(players.get(r) for r in ks))
                slots.setdefault(cls, []).append(slot)
                slot_depth[slot] = min(slot_depth.get(slot, depth), depth)
        for cls, its in slots.items():
            if any(out[cls][2] > slot_depth[slot] for slot in its):
                del out[cls]
                if dropped is not None:              # overridden by a nearer world's value for the same slot
                    dropped.add(cls)
        return out

    def _conflicts(self, classes):
        """v0.2 §5.3 rule 2: {class: classes it conflicts with} among holding contents that give different values to
        one functional slot, i.e. the same players in a constraint's key roles and different players in its value
        role (one thing in two places). Several values for other questions are compatible (two things on one shelf).
        Players are canonical under the perspective's identity, so co-referring names are one value (LABS-1.003).
        The one functional-dispute check, used by value_at/value_of and holds (LABS-1.005)."""
        slots = {}
        for cls in classes:
            players = dict(cls[1])
            for decl, ks, v in self._constraints(cls[0]):
                value = cls[2] if v == PARAMS_VALUE else players.get(v)
                slots.setdefault((decl, ks, v, tuple(players.get(r) for r in ks)), []).append((value, cls))
        out = {}
        for (_, _, v, _), members in slots.items():
            # Role values conflict when different; parameter values (A2) when they cannot both be true: disjoint
            # ranges, different rotations or different exact numbers (v0.2 5.3 rule 2: "disjoint ranges").
            compatible = params_compatible if v == PARAMS_VALUE else (lambda a, b: a == b)
            for value, cls in members:
                rivals = {c for val, c in members if not compatible(val, value)}
                if rivals:
                    out.setdefault(cls, set()).update(rivals)
        return out

    @staticmethod
    def _alternatives(atts, t, perspective, as_of):
        return tuple(sorted(a.id for a in atts if acceptance_state(a, perspective, as_of) == "unreviewed"
                            and not superseded(a, perspective, as_of) and verdict(a, t) is not None))

    def value_at(self, world, type, subject, t, as_of=None, perspective=SYSTEM, key_role=None, value_role=None):
        """The value(s) of a relationship for `subject` at valid time t, for a perspective, as known at `as_of`.
        key_role and value_role, when given, are checked as in holds() (LABS-1.052)."""
        self.check_roles(type, [r for r in (key_role, value_role) if r])
        # DI-27 27-C (SD-CORE-2): a half-specified role pair is malformed. 27-A (D-VA-3, DX-6; DI-19 report §1: the
        # value readers apply declared slots only and "refuse a type with no declared slot, such as office-holding"):
        # explicit roles on a type with no declared slot that an attested constraint governs are refused, because
        # the value readers cannot apply that constraint (an exclusive office's two holders were listed as
        # undisputed). Explicit roles on a non-functional type no constraint governs (employment, has-quality) and
        # the other side of a declared slot (located-at by place) stay questions (A0, LABS-1.003; reader contracts
        # evidence-core §2.1)
        if bool(key_role) != bool(value_role):
            raise SlotQuestionError(type, "half-specified", key_role, value_role)
        if key_role and not self._constraints(type) and self._attested_scopes(type):
            raise SlotQuestionError(type, "no-declared-slot", key_role, value_role)
        if not key_role:
            simple = sorted({(ks, v) for _, ks, v in self._constraints(type) if len(ks) == 1})
            if len(simple) != 1:
                raise ValueError(f"{type!r} has {len(simple)} one-role functional constraints {simple}: name key_role "
                                 f"and value_role (composite constraints: use value_of)")
            (key_role,), value_role = simple[0]
        return self._value(world, type, {key_role: subject}, value_role, t, as_of, perspective)

    def value_of(self, world, type, key, t, as_of=None, perspective=SYSTEM):
        """The value(s) in a functional slot at t: `key` names a player for every key role of the type's slot, e.g.
        value_of(w, "seat-assignment", {"venue": "hall", "seat": "A1"}, t) -> the occupant (A0.3). The key's role
        names are checked as in holds() (LABS-1.052)."""
        self.check_roles(type, key)
        found = sorted({v for _, ks, v in self._constraints(type) if set(ks) == set(key)})
        if found == [PARAMS_VALUE]:
            raise ValueError(f"{type!r}: the constraint's value is the content's parameters; ask with where/poses")
        if len(found) != 1:
            raise ValueError(f"{type!r}: key must name exactly the key roles of one functional constraint "
                             f"{sorted({ks for _, ks, _ in self._constraints(type)})}")
        return self._value(world, type, key, found[0], t, as_of, perspective)

    def _value(self, world, type, key, value_role, t, as_of, perspective):
        # value_at/value_of judge the declared functional slot they ask about (`_conflicts`); no attested constraint
        # is applied here, so `constraint_support` (DI-19) is always empty in their answers: nothing to cite.
        subjects = [key[r] for r in sorted(key)]
        atts, ident = self._view(world, as_of, perspective, type, subjects, at=t)
        want = {r: set(ident.members(x)) for r, x in key.items()}

        def keyed(a):
            return self.is_a(a.ctype, type) and all(m & set(a.roles.get(r, [])) for r, m in want.items())

        about = [a for a in atts.values() if keyed(a)]
        if not about:
            if self.selective:
                anything, _ = self._view(world, as_of, perspective, type, subjects)
                if any(keyed(a) for a in anything.values()):
                    return Answer(Status.UNKNOWN)
            return Answer(Status.NOT_YET_KNOWN)
        judged = self._judge(about, ident, t, perspective, as_of)
        holding = {cls: sup for cls, (val, sup, _) in judged.items() if val is True}
        disputed = {cls: sup for cls, (val, sup, _) in judged.items() if val == "disputed"}
        alternatives = self._alternatives(about, t, perspective, as_of)
        values = sorted({v for cls in list(holding) + list(disputed) for v in dict(cls[1]).get(value_role, ())})
        support = [a for sup in list(holding.values()) + list(disputed.values()) for a in sup]
        evidence = tuple(a.evidence() for a in sorted(support, key=lambda a: a.id))
        ids = tuple(sorted(a.id for a in support))
        if not values:
            return Answer(Status.UNKNOWN, alternatives=alternatives)
        sides = []                                   # DI-27 27-B: each value's own sides, apart from `support`
        for v in values:
            classes = [(cls, sup, "disputed" if cls in disputed else "holds")
                       for cls, sup in list(holding.items()) + list(disputed.items()) if v in dict(cls[1]).get(value_role, ())]
            sides.append({"value": v, "judgement": "disputed" if any(j == "disputed" for _, _, j in classes) else "holds",
                          "for": tuple(sorted({a.id for _, sup, _ in classes for a in sup if verdict(a, t)})),
                          "against": tuple(sorted({a.id for _, sup, _ in classes for a in sup
                                                   if verdict(a, t) is False}))})
        if disputed or self._conflicts(holding):
            return Answer(Status.DISPUTED, values=tuple(values), support=ids, alternatives=alternatives, evidence=evidence,
                          value_sides=tuple(sides))
        return Answer(answer_status(support), values=tuple(values), support=ids, alternatives=alternatives,
                      evidence=evidence, value_sides=tuple(sides))

    def holds(self, world, type, roles, t, as_of=None, perspective=SYSTEM):
        """Does this content hold at t for the perspective? Evidence-backed status with polarity: the canonical
        judgement (`judgement`) as an Answer. Role names are the type's core role names (`role_names`); any other is
        refused with UnknownRoleError (LABS-1.052)."""
        self.check_roles(type, roles)
        self.check_complete(type, roles)          # DI-31 31-B
        rec, about, fallback, _ = self._question(world, type, roles, t, as_of, perspective)
        alternatives = self._alternatives(about, t, perspective, as_of)
        if rec is not None:
            return self._answer(rec, alternatives)
        if fallback is not None:
            return Answer(Status.INFERRED, False, support=fallback.support, alternatives=alternatives,
                          evidence=fallback.evidence)
        if not about:
            return Answer(Status.NOT_YET_KNOWN, alternatives=alternatives)
        return Answer(Status.UNKNOWN, alternatives=alternatives)

    def judgement(self, world, type, roles, t, as_of=None, perspective=SYSTEM, attested=True, _memo=None):
        """The canonical judgement (a ContentJudgement) of the content holds() asks about: `type` or a subtype, with
        the given players among its own. Nothing recorded at all: UNKNOWN with reason no_evidence. attested False:
        only declared constraints apply (how an attested constraint is itself judged: never recursively). Role names
        are checked as in holds()."""
        self.check_roles(type, roles)
        self.check_complete(type, roles)          # DI-31 31-B
        rec, _, _, first = self._question(world, type, roles, t, as_of, perspective, attested, _memo)
        if rec is None:
            rec = first
            if rec is None:
                from .judgement import NO_EVIDENCE, ContentJudgement, Judgement
                key = (type, tuple(sorted((r, tuple(sorted(as_ids(v)))) for r, v in roles.items())), ())
                rec = ContentJudgement(key, (world, t, as_of, perspective), Judgement.UNKNOWN, (NO_EVIDENCE,))
        return rec

    @staticmethod
    def _constraint_support(rec):
        """DI-19 (LABS-1.060): `Answer.constraint_support` for a record: one entry per attested constraint the record
        applied (its own judgement ESTABLISHED in the record's world, time, knowledge time and perspective), citing
        the attestations that decide that judgement. Declared constraints (functional slots) are schema data and
        add nothing; an evaluated attested constraint that does not apply adds nothing either."""
        out = []
        for c in rec.constraints:
            if c.kind != "attested" or not c.applies or c.judgement is None:
                continue
            sup = sorted(c.judgement.support, key=lambda a: a.id)
            out.append({"constraint": c.type, "key": dict(zip(c.key_roles, c.key)), "value_role": c.value_role,
                        "support": tuple(a.id for a in sup), "evidence": tuple(a.evidence() for a in sup)})
        return tuple(sorted(out, key=lambda e: (e["constraint"], repr(sorted(e["key"].items())))))

    @staticmethod
    def _answer(rec, alternatives):
        """A decided record as holds()'s Answer."""
        from .judgement import CONSTRAINT, Judgement
        sup = list(rec.support)
        ids_ = tuple(sorted(a.id for a in sup))
        cs = WorldModel._constraint_support(rec)
        if rec.judgement is Judgement.DISPUTED and CONSTRAINT in rec.reasons:
            rival = list(rec.conflicts)
            return Answer(Status.DISPUTED, None, support=ids_, alternatives=alternatives,
                          conflicts=tuple(a.id for a in rival),
                          evidence=tuple(a.evidence() for a in sorted(sup + rival, key=lambda a: a.id)),
                          constraint_support=cs)
        evidence = tuple(a.evidence() for a in sorted(sup, key=lambda a: a.id))
        if rec.judgement is Judgement.DISPUTED:
            return Answer(Status.DISPUTED, None, support=ids_, alternatives=alternatives, evidence=evidence,
                          constraint_support=cs)
        return Answer(answer_status(sup), rec.value, support=ids_, alternatives=alternatives, evidence=evidence,
                      constraint_support=cs)

    def _question(self, world, type, roles, t, as_of, perspective, attested=True, memo=None):
        """(record of the first matching content decided at t or None, the matching attestations, the excluding
        value_of answer or None, the first matching undecided record or None)."""
        ids = sorted({x for v in roles.values() for x in as_ids(v)})
        constraints = self._constraints(type)
        keyed = [c for c in constraints if set(c[1]) <= set(roles)]     # constraints whose whole key is given
        key = keyed[0][1][0] if keyed else sorted(roles)[0]
        anchor = as_ids(roles[key])
        if self.selective:
            same, known = self._identity_links(world, as_of, perspective, ids)
            ident = Identity(same.values(), perspective, as_of)
            members = sorted({m for x in anchor for m in ident.members(x)})
            # A constraint is shared with its declaring type's other subtypes, so load from the most general one.
            atts = self._load(world, as_of, types=[constraints[0][0] if constraints else type], subjects=members,
                              perspective=perspective)
            ident = self._selective_identity(world, as_of, perspective, same, known, atts)
        else:
            atts, ident = self._view(world, as_of, perspective, None, ids)
        if self.core_type(type) == "same-as":
            ident = Identity([], perspective, as_of)     # an identity link is judged by its stated names (ID-1)
        want = {r: {ident.canonical(x) for x in as_ids(v)} for r, v in roles.items()}

        def matches(a):
            # DI-31 31-A (SD-CORE-1): exact content identity. The content's type is `type` or a subtype
            # (polymorphism), and its role bindings are exactly those given, under the perspective's identity: no
            # role the question omits, and the same players in every role (a set-valued role as a set). Before
            # 31-A the given roles were a subset filter, so an omitted optional role matched contents that have it.
            if not self.is_a(a.ctype, type):
                return False
            have = {r: {ident.canonical(x) for x in ids} for r, ids in a.roles.items() if ids}
            return have == want

        about = [a for a in atts.values() if matches(a)]
        peers = about
        if keyed:
            peers = [a for a in atts.values() if any(
                self.is_a(a.ctype, decl) and all(want[k] <= {ident.canonical(x) for x in a.roles.get(k, [])} for k in ks)
                for decl, ks, _ in keyed)]
        memo = {} if memo is None else memo
        if attested and peers:
            peers = peers + self._scope_rivals(world, as_of, perspective, peers, ident,
                                               pool=None if self.selective else atts, t=t, memo=memo)
        recs = self._records(peers, ident, t, perspective, as_of, world=world, attested=attested, memo=memo)
        # DI-31 31-A: no load-order selection. Exact identity addresses one content per type; with several decided
        # records (the asked type and a subtype with the same bindings, or parameterised content, GAP-SPATIAL-8),
        # they are combined (`_combined`), never picked by the order they were loaded in
        decided_ = sorted((rec for rec in recs.values() if rec.value is not None
                           and any(matches(a) for a in rec.support)), key=lambda r: repr(r.key))
        undecided_ = sorted((rec for rec in recs.values() if rec.value is None
                             and any(matches(a) for a in rec.attestations)), key=lambda r: repr(r.key))
        first = undecided_[0] if undecided_ else None
        if decided_:
            return (decided_[0] if len(decided_) == 1 else _combined(decided_, self.is_a)), about, None, None
        for decl, ks, v in keyed:          # root first: the most general constraint that settles it is cited
            if v in roles:
                other = self._value(world, decl, {k: as_ids(roles[k])[0] for k in ks}, v, t, as_of, perspective)
                if other.status in (Status.ASSERTED, Status.STIPULATED, Status.INFERRED) \
                        and not set(other.values) & want[v]:
                    return None, about, other, first
        return None, about, None, first

    def history(self, world, subject, type=None, as_of=None, perspective=SYSTEM):
        """Every visible attestation involving the subject (identity-aware), oldest first, with its acceptance state
        for the perspective and whether it has been superseded."""
        atts, ident = self._view(world, as_of, perspective, type, [subject])
        me = set(ident.members(subject))
        rows = []
        for a in atts.values():
            if (type is None or self.is_a(a.ctype, type)) and any(me & set(ids) for ids in a.roles.values()):
                rows.append({**a.evidence(), "content": a.content, "type": a.ctype, "roles": a.roles,
                             "state": acceptance_state(a, perspective, as_of), "superseded": superseded(a, perspective, as_of),
                             "world_depth": a.depth})
        far = datetime.min.replace(tzinfo=timezone.utc)
        return sorted(rows, key=lambda r: (r["start"].earliest if r["start"] else far, r["recorded_at"], r["attestation"]))

    # ---- events, occurrences and moves -----------------------------------------------------------------------------
    @atomic
    def record_event(self, world, roles, start, end=None, kind=None, ends=(), effects=(), attester=SYSTEM, id=None,
                     type="event", instant=False):
        """An event description, its occurrence attested by `attester` over [start, end], and how it changed the world.

        kind: optional category classifying the description. ends: attestations it ended (each superseded by its
        attester with an end at the event's end). effects: dicts {type, roles} for new facts from the event's end,
        holding until superseded. type: `event` or a profile subtype (A0.2). instant (DI-33): the occurrence is an
        instant at `start` (no end; its end, for `ends` and `effects`, is its start). Without an end the occurrence
        is an instant too (DI-36 36-C, owner decision OD-3 option B; before it, a missing end was written as the
        explicitly empty interval [start, start), which establishes no ordering). An explicit end equal to the start
        is kept as given: an explicitly empty interval. Records written before 36-C are not changed.
        Returns (event id, [effect attestation ids])."""
        start = _window(start)
        if instant and end is not None:
            raise ValueError("an instant has no end: give instant=True without an end")
        instant = instant or end is None                    # DI-36 36-C (OD-3 B): no end is an instant, for new writes
        end = _window(end) or start
        eid = self.describe_event(roles, id=id, type=type)
        if instant:
            self.attest(world, event=eid, start=start, instant=True, attester=attester)
        else:
            self.attest(world, event=eid, start=start, end=end, attester=attester)
        if kind:
            self.attest(world, "classified-as", {"classified": eid, "class": kind}, start=start, until_superseded=True,
                        attester=attester)
        for aid in ends:
            self.end(world, aid, end, reason=f"ended by event {eid}")
        new = [self.attest(world, e["type"], e["roles"], start=end, until_superseded=True, attester=attester)
               for e in effects]
        return eid, new

    @atomic
    def move(self, world, thing, to, at, actor=None, kind=None, as_of=None, attester=SYSTEM):
        """The thing was moved to `to` at `at`: ends the attester's location attestations holding just before, and
        records the movement (origin, destination) with the new location as its effect. One operation.

        A movement has one thing, one destination and at most one origin (LABS-1.049; origin and destination stay
        single-valued under MP-1). The origin is the place the attester's own records hold the thing at just before.
        If they hold it at several places, the movement is refused with MovementConflict, naming the places and the
        attestations, and nothing is written: the conflicting records are not chosen between, ended or turned into
        several origins. `actor` may be one agent or several (a joint move, MP-1)."""
        if not isinstance(thing, str):
            raise ValueError(f"move refused, nothing written: a movement moves one thing; got {thing!r} (record "
                             f"several movements, or an event naming several patients)")
        if not isinstance(to, str):
            raise MovementConflict(thing, "destination", list(to))
        just_before = _window(at).earliest - timedelta(microseconds=1)
        atts, ident = self._view(world, as_of, attester, "located-at", [thing], at=just_before)
        me = set(ident.members(thing))
        before = [a for a in atts.values() if a.kind == "located-at" and me & set(a.roles.get("located", []))
                  and a.attester == attester and usable(a, attester, as_of) and verdict(a, just_before) is True]
        origin = sorted({p for a in before for p in a.roles.get("place", [])})
        if len(origin) > 1:
            raise MovementConflict(thing, "origin", origin, sorted(a.id for a in before))
        roles = {"patient": thing, "destination": to}
        if origin:
            roles["origin"] = origin
        if actor:
            roles["actor"] = actor
        # DI-36 36-C (OD-3 B): a movement has no end, so record_event writes it as an instant at `at` (before 36-C,
        # the explicitly empty interval [at, at)); the docstring is frozen in benchmark/e1/spec/reader-docs.md
        return self.record_event(world, roles, start=at, kind=kind, ends=[a.id for a in before], attester=attester,
                                 effects=[{"type": "located-at", "roles": {"located": thing, "place": to}}])

    def events(self, world, participant=None, as_of=None, perspective=SYSTEM):
        """Event descriptions whose occurrence is usable for the perspective, ordered by start window."""
        if participant is not None:
            atts, ident = self._view(world, as_of, perspective, "event", [participant])
            who = set(ident.members(participant))
        else:
            atts, who = self._load(world, as_of, types=["event"], perspective=perspective), None
        evs = [a for a in atts.values() if a.kind == "event" and a.polarity and usable(a, perspective, as_of)
               and (who is None or any(who & set(ids) for ids in a.roles.values()))]
        kinds = {}
        if evs:
            for a in self._load(world, as_of, types=["classified-as"], subjects=sorted({e.content for e in evs}),
                                perspective=perspective).values():
                if usable(a, perspective, as_of) and a.polarity:
                    for x in a.roles.get("classified", []):
                        kinds.setdefault(x, set()).update(a.roles.get("class", []))
        far = datetime.min.replace(tzinfo=timezone.utc)
        evs.sort(key=lambda a: (a.start.earliest if a.start else far, a.start.latest if a.start else far, a.id))
        return [{"event": a.content, "type": a.ctype, "attestation": a.id, "attester": a.attester, "roles": a.roles,
                 "kinds": sorted(kinds.get(a.content, [])), "start": a.start, "end": a.end, "record": a} for a in evs]

    @staticmethod
    def certainly_before(a, b):
        """Whether event a (an `events` entry) certainly ends before event b begins: strict occurrence precedence by
        temporal kind (DI-36 36-A, `semantics.occurrence_precedes`; an open account precedes nothing)."""
        return occurrence_precedes(a["record"], b["record"])

    def descriptions(self, world, occurrence, as_of=None, perspective=SYSTEM):
        """Event descriptions that the perspective accepts as describing `occurrence` (or anything accepted as the
        same occurrence). Without such links a description describes no known occurrence."""
        ident = self.identity(world, as_of, perspective, ids=[occurrence])
        occ = ident.members(occurrence)
        links = self._load(world, as_of, types=["describes"], subjects=occ, perspective=perspective)
        return sorted({d for a in links.values() if a.polarity and usable(a, perspective, as_of)
                       for d in a.roles.get("description", [])})

    # O-3 (LABS-1.057): occurrence() loads only the event descriptions linked to the occurrence and its aliases.
    # False: the pre-O-3 path (every event in the world), which the tests compare with.
    SCOPE_OCCURRENCE = True

    def occurrence(self, world, occurrence, as_of=None, perspective=SYSTEM):
        """A merged view of an occurrence. Conflicts stay visible and traceable; nothing is merged in storage.

        - `descriptions`: the descriptions the perspective accepts as describing it (as `descriptions()`);
        - `participants`: the core-role projection, unchanged since Core 0.3: for each core role name (a profile's own
          new role keeps its name) every participant with the descriptions and sources that name it;
        - `accounts` (LABS-1.043, ER-5): every description linked to it by a visible describes claim, accepted or not,
          with its event type, sources, link judgement (`describes`, the canonical record's claim label at the
          account's start), account state (occurrence_status's vocabulary), world depth and roles by stored label;
        - `roles` (ER-5): keyed by stored role label (`replacement:removed`), with its own name and core role, every
          player and the accounts naming it, and `constraints`: each applicable event-role constraint (ER-1, ER-2)
          with whether it applies and why, and the role's judgement by rule Q (ER-4): DISPUTED for two or more
          distinct players under the perspective's identity, established for one, with status and support. Several
          players of a role without an applicable, established constraint are a union, never a dispute.
          LABS-1.049 (DI-13): each constraint also gives its `multiplicity` ("one" or "set"), the `reason` for a
          dispute, and for "set" each compared account's set (`sets`); see `_event_roles`."""
        from .dynamics import _Memo
        if self.SCOPE_OCCURRENCE:
            # O-3 (LABS-1.057, DI-9 F4): one identity and one describes load serve both `descriptions` (as
            # descriptions(): visible, positive and usable links) and the accounts (`_event_roles`: every visible
            # link, accepted or not), and only the descriptions those links name are loaded, by id, instead of every
            # event in the world. Nothing else in this view reads an event attestation.
            ident = self.identity(world, as_of, perspective, ids=[occurrence])
            members = ident.members(occurrence)
            links = self._load(world, as_of, types=["describes"], subjects=sorted(members), perspective=perspective)
            descs = sorted({d for a in links.values() if a.polarity and usable(a, perspective, as_of)
                            for d in a.roles.get("description", [])})
            linked = {d for a in links.values() if set(members) & set(a.roles.get("occurrence", []))
                      for d in a.roles.get("description", [])}
            memo = _Memo(self, world, as_of, perspective, descriptions=linked | set(descs))
        else:
            descs = self.descriptions(world, occurrence, as_of, perspective)
            memo, ident, links = _Memo(self, world, as_of, perspective), None, None
        out = {"occurrence": occurrence, "descriptions": descs, "participants": {}}
        if descs:
            for d, recs in memo.events().items():
                if d in descs:
                    for a in recs:
                        for role, ids in a.roles.items():
                            for x in ids:
                                out["participants"].setdefault(role, {}).setdefault(x, set()).add((a.content,
                                                                                                    a.attester))
        out["participants"] = {r: {x: sorted(v) for x, v in m.items()} for r, m in out["participants"].items()}
        ident = ident or self.identity(world, as_of, perspective, ids=[occurrence])
        out["accounts"], out["roles"] = self._event_roles(world, occurrence, memo, as_of, perspective, ident=ident,
                                                          links=links)
        out["aliases"] = ident.members(occurrence)        # ID-9 (LABS-1.048): the same view from every alias
        out["identity"] = ident.report(occurrence)
        return out

    # ---- existence ---------------------------------------------------------------------------------------------
    def declare_existence(self, world, thing, start=None, end=None, attester=SYSTEM, **kw):
        """The thing exists in `world` from `start` (its creation; None: from the start of the world) until `end` or
        until superseded. By another attester, unreviewed, this is uncertain existence."""
        return self.attest(world, "existence", {"existent": thing}, start=start, end=end,
                           until_superseded=end is None, attester=attester, **kw)

    @atomic
    def create_thing(self, world, kind, name, at, alt_names=(), attester=SYSTEM, id=None):
        """Register a new particular and attest that it came into existence in `world` at `at`."""
        rid = self.add_entity(kind, name, alt_names=alt_names, id=id)
        self.declare_existence(world, rid, start=at, attester=attester)
        return rid

    @atomic
    def destroy(self, world, thing, at, reason=None):
        """The thing stops existing in `world` at `at`. The system's own attestations about it that hold just before
        are ended (superseded); others' accepted ones are denied by the system from `at` (so they are disputed, not
        silently overruled). Returns the attestations ended or denied."""
        t = _window(at).earliest - timedelta(microseconds=1)
        atts, ident = self._view(world, None, SYSTEM, None, [thing], at=t)
        me = set(ident.members(thing))
        touched = []
        for cls, (val, support, _) in self._judge(list(atts.values()), ident, t, SYSTEM, None).items():
            if val is not True or self.core_type(cls[0]) in ("event", "same-as"):
                continue
            for a in support:
                if not any(me & set(ids) for ids in a.roles.values()):
                    continue
                if a.attester == SYSTEM:
                    self.end(world, a.id, at, reason=reason or f"{thing} destroyed")
                else:
                    self.attest(world, a.ctype, a.concrete_roles or a.roles, params=a.params or None, start=at, until_superseded=True,
                                polarity=False)
                touched.append(a.id)
        return sorted(touched)

    def exists(self, world, thing, t, as_of=None, perspective=SYSTEM):
        """ASSERTED/STIPULATED from existence attestations (before creation and after destruction: false); INFERRED
        true if the thing takes part in content holding at t; otherwise UNKNOWN, or NOT_YET_KNOWN.

        An occurrence (LABS-1.012) is judged only from attestations of its own existence: taking part in holding
        content (an accepted describes link, a causal claim, part-of a process) never establishes that it happened,
        so without an existence judgement the answer is UNKNOWN (records about it are visible) or NOT_YET_KNOWN.
        Other things keep the Core 0.3 rule. occurrence_status() reads its status from this answer."""
        atts, ident = self._view(world, as_of, perspective, None, [thing])
        me = set(ident.members(thing))
        mine = [a for a in atts.values() if a.kind != "same-as" and any(me & set(ids) for ids in a.roles.values())]
        ex = [a for a in mine if a.kind == "existence"]
        alternatives = tuple(sorted(a.id for a in ex if acceptance_state(a, perspective, as_of) == "unreviewed"
                                    and not superseded(a, perspective, as_of)))
        judged = self._judge(ex, ident, t, perspective, as_of)
        for val, support, _ in judged.values():
            ev = tuple(a.evidence() for a in support)
            ids = tuple(sorted(a.id for a in support))
            if val == "disputed":
                return Answer(Status.DISPUTED, None, support=ids, alternatives=alternatives, evidence=ev)
            return Answer(answer_status(support), val, support=ids, alternatives=alternatives, evidence=ev)
        others = [a for cls, (val, sup, _) in self._judge([a for a in mine if a.kind != "existence"], ident, t,
                                                          perspective, as_of).items() if val is True for a in sup]
        if others and self.is_a(self._kind_of_id(thing), "occurrence"):
            others = []                           # participation never establishes an occurrence (LABS-1.012)
        if others:
            return Answer(Status.INFERRED, True, support=tuple(sorted(a.id for a in others)),
                          alternatives=alternatives, evidence=tuple(a.evidence() for a in others))
        if not mine:
            return Answer(Status.NOT_YET_KNOWN, alternatives=alternatives)
        return Answer(Status.UNKNOWN, alternatives=alternatives)

    # ---- listings -----------------------------------------------------------------------------------------------
    def facts_about(self, world, subject, t, as_of=None, perspective=SYSTEM):
        """Every content (other than events and identity links) involving the subject that holds or is disputed at t,
        from the canonical judgement (DI-1, LABS-1.038). Each entry: type, roles, params, `judgement` (established or
        disputed), `status` (DISPUTED for a dispute), `support` (the deciding attestations), `assertions` and
        `denials` (the deciding accepted ones on each side: both, for a polarity dispute), `conflicts` (attestations
        of the contents in conflict under a declared or attested single-value constraint, including rivals that do
        not mention the subject: seen from a place, the thing's other places) and `support_status` (the support's
        status before constraints; DISPUTED for a polarity dispute). Q-B2, LABS-1.015."""
        from .judgement import Judgement
        atts, ident = self._view(world, as_of, perspective, None, [subject], at=t)
        me = set(ident.members(subject))
        rel = [a for a in atts.values() if a.kind not in ("event", "same-as")
               and any(me & set(ids) for ids in a.roles.values())]
        pool = None if self.selective else atts
        rivals = self._slot_rivals(world, as_of, perspective, rel, me, ident, at=t, pool=pool)
        memo = {}
        rivals += self._scope_rivals(world, as_of, perspective, rel + rivals, ident, pool=pool, at=t, t=t, memo=memo,
                                     me=me)
        mine = {self._class(a, ident) for a in rel}
        out = []
        for cls, r in self._records(rel + rivals, ident, t, perspective, as_of, world=world, wanted=mine,
                                    undecided_too=False, memo=memo).items():
            if r.judgement in (Judgement.ESTABLISHED, Judgement.DISPUTED):
                out.append({"type": cls[0], "roles": r.roles, "params": r.params, "support": r.support_ids,
                            "status": r.status, "conflicts": r.conflict_ids, "support_status": r.support_status,
                            "judgement": r.judgement.value, "assertions": r.assertion_ids, "denials": r.denial_ids,
                            # DI-29 29-E (SD-CORE-3 (a), the reserved field; additive): per applied attested
                            # constraint of this record, the attestations deciding the constraint (DI-19's form)
                            "constraint_support": list(self._constraint_support(r))})
        return sorted(out, key=lambda f: (f["type"], str(f["roles"])))

    def _contents(self, world, subject, types, t, as_of=None, perspective=SYSTEM, attested=True, memo=None,
                  where=None):
        """The canonical records (ContentJudgement) of every content of `types` naming `subject` or any name in its
        identity class (ID-8, LABS-1.048; before, by its own id only), sorted by type and stated roles. Each record's
        `subject` holds the class, so a report asks `about(role)` rather than comparing its own id. Each keeps every claim about the content
        separately (`claims()`): unaccepted and rejected claims are listed, marked. Rivals under declared and attested
        single-value constraints are loaded and applied (DI-11). attested False: only declared constraints (the
        per-appointment entries of office_holders, choice A)."""
        atts, ident = self._view(world, as_of, perspective, None, [subject])
        me = set(ident.members(subject))
        mine = [a for a in atts.values() if any(self.is_a(a.ctype, ty) for ty in types)
                and any(me & set(ids) for ids in a.roles.values()) and (where is None or where(a.roles))]
        pool = None if self.selective else atts
        rivals = self._slot_rivals(world, as_of, perspective, mine, me, ident, pool=pool)
        memo = {} if memo is None else memo
        if attested:
            rivals += self._scope_rivals(world, as_of, perspective, mine + rivals, ident, pool=pool, t=t, memo=memo,
                                         me=me if where is None else None)   # mine: by the subject's class
        wanted = {self._class(a, ident) for a in mine}
        recs = self._records(mine + rivals, ident, t, perspective, as_of, world=world, attested=attested, memo=memo,
                             wanted=wanted)
        for r in recs.values():
            r.subject = frozenset(me)
        return sorted(recs.values(), key=lambda r: (r.type, str(r.stated_roles)))

    def _slot_rivals(self, world, as_of, perspective, recs, me, ident, at=None, pool=None):
        """Records that compete in a functional slot with `recs` but do not mention the subject (Q-B2, LABS-1.015): for
        each constraint whose key players do not include the subject (the subject is a value, e.g. a place), the other
        contents of that slot. Selective: one targeted load per constraint type by the key players, only in that case;
        full load: taken from `pool`. Returns a list of records not already in `recs`."""
        mine = {ident.canonical(x) for x in me}
        keys = {}
        for a in recs:
            for decl, ks, _ in self._constraints(a.ctype):
                players = {x for r in ks for x in a.roles.get(r, [])}
                if players and not mine & {ident.canonical(x) for x in players}:
                    keys.setdefault(decl, set()).update(players)
        have = {a.id for a in recs}
        extra = {}
        for decl, players in sorted(keys.items()):
            members = sorted({m for x in players for m in ident.members(x)})
            found = ({k: a for k, a in pool.items() if self.is_a(a.ctype, decl)} if pool is not None else
                     self._load(world, as_of, types=[decl], subjects=members, at=at, perspective=perspective))
            for k, a in found.items():
                if k not in have and any(set(members) & set(ids) for ids in a.roles.values()):
                    extra[k] = a
        return list(extra.values())

    def find(self, name, world=None, as_of=None, perspective=SYSTEM):
        """Ids whose name or alt-name equals `name` (every match). With `world`, only things that world's visible
        attestations mention, so hypothetical things never appear in other worlds' answers."""
        with self._reading() as tx:
            ids = {q.opt(r, "id") for r in q.rows(tx, """match $x has wm-id $id;
                { $x isa particular; } or { $x isa concept; };
                { $x has name == $n; } or { $x has alt-name == $n; };""", {"n": name})}
        if world is not None:
            ids &= {x for a in self.visible(world, as_of, perspective).values() for v in a.roles.values() for x in v}
        return sorted(ids)

    def parts(self, world, whole, t, as_of=None, perspective=SYSTEM, report=False):
        """Transitive parts at t (application closure over the part-of content established for the perspective).
        report True: {"reached": the same ids, "not_traversed": the part-of links from reached things that were not
        followed (disputed, pending or unknown at t), each with its judgement and evidence}."""
        return self._closure(world, "part-of", "whole", "part", whole, t, as_of, perspective, report=report)

    def depend(self, world, dependent, dependee, kind=None, **attest):
        """Attest that `dependent` depends on `dependee`, of a dependency kind (a category, e.g. dependency:functional)
        or of none (kind unspecified). Requires the core-0.4-d module for a kind. Returns the attestation id."""
        roles = {"dependent": dependent, "dependee": dependee}
        if kind is not None:
            roles["kind"] = kind
        if "end" not in attest:
            attest.setdefault("until_superseded", True)
        return self.attest(world, "depends-on", roles, **attest)

    def dependencies(self, world, dependent, t, as_of=None, perspective=SYSTEM, kind=None, report=False):
        """Transitive dependees at t. kind None: every dependency, whatever its kind (unchanged Core 0.3 behaviour).
        kind given: only dependencies of exactly that kind, followed through dependencies of that kind; a dependency
        with no kind is never counted as any kind (D-D-2) and is reported by direct_dependencies as unspecified.
        report True: as parts()."""
        return self._closure(world, "depends-on", "dependent", "dependee", dependent, t, as_of, perspective,
                             kind=kind, report=report)

    def direct_dependencies(self, world, dependent, t, as_of=None, perspective=SYSTEM):
        """What `dependent` directly depends on at t, one entry per dependency content that holds (or is disputed):
        dependee, kind (a category id, or "unspecified" when the content names none), status and support. Asserted
        dependencies only: nothing is inferred (no transitivity, no failure propagation)."""
        from .judgement import Judgement
        out = []
        for r in self._contents(world, dependent, ("depends-on",), t, as_of, perspective):
            roles = r.stated_roles
            # established, or disputed (by polarity or under a constraint): a disputed dependency is listed as
            # DISPUTED, never dropped
            if r.about("dependent") and r.judgement in (Judgement.ESTABLISHED, Judgement.DISPUTED):
                for dee in roles.get("dependee", []):
                    out.append({"dependee": dee, "kind": (roles.get("kind") or [UNSPECIFIED])[0], "status": r.status,
                                "support": [c["attestation"] for c in r.claims() if c["acceptance"] == "accepted"]})
        return sorted(out, key=lambda d: (d["dependee"], d["kind"]))

    def _closure(self, world, type, from_role, to_role, start, t, as_of, perspective, kind=None, report=False):
        """Traverse established links only (LABS-1.031, choice B), under the perspective's identity (DI-12, ID-8,
        LABS-1.048): links are judged with the context's identity (one same-as load), and from a reached thing every
        link naming any name of its class is followed. Reported ids are the ones the links state (an established
        link: its deciding attestations; a link not traversed: every attestation of it)."""
        from .judgement import Judgement
        atts = self._load(world, as_of, types=[type], perspective=perspective)
        ident = self.identity(world, as_of, perspective)
        edges, held_back = {}, {}

        def stated(its, role):
            return {x for a in its for x in a.roles.get(role, ())}

        for cls, r in self._records(list(atts.values()), ident, t, perspective, as_of, world=world).items():
            roles = dict(cls[1])
            if kind is not None and tuple(roles.get("kind", ())) != (kind,):
                continue                          # another kind, or no kind (unspecified): not this kind (D-D-2)
            if r.judgement is Judgement.ESTABLISHED:
                for a in roles.get(from_role, ()):
                    edges.setdefault(a, set()).update(stated(r.support, to_role))
            elif r.judgement is not Judgement.NOT_HOLDING:
                for a in roles.get(from_role, ()):
                    held_back.setdefault(a, []).append((r, sorted(stated(r.attestations, from_role)),
                                                        sorted(stated(r.attestations, to_role))))
        seen, todo, done = set(), [start], set()
        while todo:
            c = ident.canonical(todo.pop())
            if c in done:
                continue
            done.add(c)
            for n in edges.get(c, ()):
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        if not report:
            return sorted(seen)
        links = [{from_role: a, to_role: dst, "judgement": r.judgement.value,
                  "reasons": list(r.reasons), "status": r.status, "support": r.support_ids,
                  "pending": list(r.pending), "conflicts": r.conflict_ids}
                 for c in sorted({ident.canonical(x) for x in {start} | seen})
                 for r, src, dst in held_back.get(c, []) for a in src if ident.canonical(a) == c]
        return {"reached": sorted(seen), "not_traversed": sorted(links, key=lambda x: (x[from_role], x[to_role]))}

    def parts_in_database(self, world, whole):
        """Transitive parts computed by the TypeDB function `parts_in` (world-scoped; time and acceptance ignored)."""
        with self._reading() as tx:
            return sorted({q.opt(r, "pid") for r in q.rows(tx, """match $x isa particular, has wm-id == $whole;
                $w isa world, has wm-id == $world; let $p in parts_in($x, $w); $p has wm-id $pid;""",
                {"whole": whole, "world": world})})
