"""Read a database's schema (LABS-1.024): the canonical text, and the independent answers TypeDB gives by query.

Nothing here writes to the target database. The text and the query answers are two views of one schema:
- the text (`schema()`) is declared-only and carries annotations and functions;
- the queries include inherited capabilities and carry no annotations (TypeDB 3.14.1 refuses to query annotations,
  REP254, and has no query for functions).
"""

from dataclasses import dataclass

from typedb.driver import TransactionType

from .. import compatibility
from .. import typeql as q
from .parse import SchemaExportError

READ = TransactionType.READ
VALUE_TYPES = ("boolean", "integer", "double", "decimal", "string", "date", "datetime", "datetime-tz", "duration")


@dataclass
class Snapshot:
    database: str
    server_version: str
    text: str                  # schema(), exactly
    modules: dict              # module-name -> module-version, from the schema-module records (data)
    answers: dict              # the query reader's answers (see read_answers)
    data: frozenset = frozenset()   # module-data candidates: concept and functional-slot records (read_module_data)
    assessment: object = None       # the compatibility gate's assessment (format 4: `requires`)
    migrations: tuple = ()          # DI-33: migration runs with their records' ids and digests (read_migrations)


def _label(row, var):
    return row.get(var).get_label()


def _rows(tx, query):
    return list(tx.query(query).resolve().as_concept_rows())


def read_answers(tx):
    """The schema as TypeDB answers it by query, as sets of labels (inherited capabilities included)."""
    kinds = {k: {_label(r, "t") for r in _rows(tx, f"match {k} $t;")} for k in ("entity", "relation", "attribute")}
    labels = set().union(*kinds.values())
    value_types = {}
    for vt in VALUE_TYPES:
        for r in _rows(tx, f"match attribute $a value {vt};"):
            value_types.setdefault(_label(r, "a"), set()).add(vt)
    return {
        "kinds": {label: k for k, ls in kinds.items() for label in ls},
        "sub": {(_label(r, "t"), _label(r, "s")) for r in _rows(tx, "match $t sub! $s;") if _label(r, "t") in labels},
        "owns": {(_label(r, "t"), _label(r, "a")) for r in _rows(tx, "match $t owns $a;")},
        "plays": {(_label(r, "t"), _label(r, "r")) for r in _rows(tx, "match $t plays $r;")},
        "relates": {(_label(r, "t"), _label(r, "r")) for r in _rows(tx, "match relation $t; $t relates $r;")},
        "role_parents": {(_label(r, "r"), _label(r, "p"))
                         for r in _rows(tx, "match relation $t; $t relates $r; $r sub! $p;")},
        "value_types": {a: sorted(v) for a, v in value_types.items()},
    }


def read_modules(tx, kinds):
    """The schema-module records, if the database has the type."""
    if kinds.get("schema-module") != "entity":
        return {}
    out = {}
    for r in _rows(tx, "match $m isa schema-module, has module-name $n, has module-version $v;"):
        name, version = q.opt(r, "n"), q.opt(r, "v")
        if name in out and out[name] != version:
            raise SchemaExportError("a module is recorded twice with different versions", [name])
        out[name] = version
    return out


def read_module_data(tx, kinds):
    """Every concept record (kind, id, name), functional-slot record (id, predicate, key roles, value role) and
    event-role-constraint record (id, event type, core role, kind or None, declaring module, multiplicity or None:
    LABS-1.049), as hashable tuples. Which of them a module wrote is decided by replay (attribution.py), never from ids or names."""
    out = set()
    if kinds.get("concept") == "entity":
        for r in _rows(tx, "match $c isa concept, has wm-id $id, has name $n; $c isa! $t;"):
            out.add(("concept", _label(r, "t"), q.opt(r, "id"), q.opt(r, "n")))
    if kinds.get("functional-slot") == "entity":
        slots = {}
        for r in _rows(tx, """match $s isa functional-slot, has slot-id $id, has slot-predicate $p,
                has value-role $v;"""):
            slots[q.opt(r, "id")] = [q.opt(r, "p"), q.opt(r, "v"), set()]
        for r in _rows(tx, "match $s isa functional-slot, has slot-id $id, has slot-role $k;"):
            slots[q.opt(r, "id")][2].add(q.opt(r, "k"))
        out |= {("slot", i, p, tuple(sorted(k)), v) for i, (p, v, k) in slots.items()}
    if kinds.get("event-role-constraint") == "entity":            # format 2 (LABS-1.043, increment D)
        # the multiplicity (LABS-1.049, MP-3) only where the module defines it; None when a record has none ("one")
        mult = ', "u": $c.role-multiplicity' if kinds.get("role-multiplicity") == "attribute" else ""
        for d in q.documents(tx, f"""match $c isa event-role-constraint, has event-role-constraint-id $id,
                has constrained-event-type $t, has constrained-role $r, has declaring-module $m;
                fetch {{ "id": $id, "t": $t, "r": $r, "m": $m, "k": $c.constraint-kind{mult} }};"""):
            out.add(("event-role", d["id"], d["t"], d["r"], d["k"], d["m"], d.get("u")))
    return frozenset(out)


def snapshot(driver, database):
    """Read the schema text, the query answers and the module records of one database, consistently: the text is
    read before and after the read transaction, and must not change."""
    if not driver.databases.contains(database):
        raise SchemaExportError(f"database {database!r} does not exist")
    db = driver.databases.get(database)
    before = db.schema()
    with driver.transaction(database, READ) as tx:
        # the recorded-module gate (LABS-1.072): an export never describes a database this implementation cannot read
        assessment = compatibility.assess(tx, database, schema=before)
        if not assessment.readable:
            raise assessment.error()
        answers = read_answers(tx)
        modules = read_modules(tx, answers["kinds"])
        data = read_module_data(tx, answers["kinds"])
        migrations = read_migrations(tx, answers["kinds"])
    q.read_complete(driver)                         # R-10: a cut-short read is refused
    if db.schema() != before:
        raise SchemaExportError("the schema changed while it was being read; export again")
    return Snapshot(database, str(driver.server_version()), before, modules, answers, data, assessment, migrations)


def read_migrations(tx, kinds):
    """DI-33: each representation-migration run (format 4 `migration`): its version, status, plan and run digests, and
    the migrated attestation ids with their record ids and digests. The records' content stays in the database; the
    export lets a consumer verify it. () when the module's types are absent."""
    if kinds.get("migration-run") != "entity":
        return ()
    from .. import migration
    out = []
    versions = sorted({_label_value(r) for r in _rows(tx, "match $r isa migration-run, has migration-version $v;")})
    for v in versions:
        run = migration._run(tx, v)
        recs = migration._records(tx, v)
        out.append({"version": v, "run": run["id"], "status": run["status"], "plan_digest": run["plan_digest"],
                    "planned": run["planned"], "run_digest": run["run_digest"], "started_at": run["started_at"],
                    "migrated": [{"attestation": a, "record": r["id"], "record_digest": r["record_digest"],
                                  "migrated_at": r["migrated_at"]} for a, r in sorted(recs.items())]})
    return tuple(out)


def _label_value(row):
    return row.get("v").get_value()
