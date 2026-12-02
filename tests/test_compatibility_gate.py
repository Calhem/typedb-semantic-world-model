"""The recorded-module compatibility gate (LABS-1.072, DI-33 step 0): src/worldmodel/compatibility.py.

Every database here is disposable (wm-test-*): the instant module and the other unsupported records are written into
them directly, as a newer or different implementation would, and never into a retained database.
"""

import uuid

import pytest
from typedb.driver import TransactionType

from conftest import T, FakeClock
from worldmodel import CORE_MODULES, WorldModel
from worldmodel import compatibility as C
from worldmodel.model import MODULES, PROFILE_BASE_MODULES
from worldmodel.schema_export.export import build_export
from worldmodel.schema_export.introspect import snapshot

WRITE, SCHEMA, READ = TransactionType.WRITE, TransactionType.SCHEMA, TransactionType.READ
# the DI-33 module as LABS-1.071 prepared it (docs/stage-e/di33-investigation, branch feature/di33-investigation)
INSTANT_SCHEMA = 'redefine attribute end-basis value string @values("stated", "unknown", "until-superseded", "instant");'
PREFIXES = [CORE_MODULES[:i] for i in range(1, len(CORE_MODULES) + 1)]   # every supported core combination


def name():
    return f"wm-test-{uuid.uuid4().hex[:10]}"


def raw(driver, db, kind, *queries):
    with driver.transaction(db, kind) as tx:
        for query in queries:
            tx.query(query).resolve()
        tx.commit()


def drop(driver, db):
    if driver.databases.contains(db):
        driver.databases.get(db).delete()


@pytest.fixture
def made(driver):
    """A database built by this implementation with the full core and one fact."""
    made = []

    def make(modules=CORE_MODULES):
        wm = WorldModel.create(name(), driver=driver, modules=modules, clock=FakeClock())
        w = wm.create_world("actual", id="w")
        wm.add_entity("physical-object", "box", id="box")
        wm.add_entity("place", "shelf", id="shelf")
        wm.attest(w, "located-at", {"located": "box", "place": "shelf"}, start=T("10:00"), until_superseded=True)
        made.append(wm.database)
        return wm
    yield make
    for db in made:
        drop(driver, db)


def readers(driver, db):
    """Every way of reaching the database: open(), the constructor on both query paths, and the export."""
    def selective():
        return WorldModel(driver, db).visible("w")

    def full():
        return WorldModel(driver, db, selective=False).visible("w")

    def holds():
        return WorldModel(driver, db).holds("w", "located-at", {"located": "box", "place": "shelf"}, T("11:00"))

    def write():
        return WorldModel(driver, db).add_entity("place", "yard", id="yard")

    def operation():
        with WorldModel(driver, db).operation():
            pass

    return {"open": lambda: WorldModel.open(db, driver=driver), "selective": selective, "full": full,
            "holds": holds, "write": write, "operation": operation, "modules": lambda: WorldModel(driver, db).modules(),
            "export snapshot": lambda: snapshot(driver, db),
            "build_export": lambda: build_export(driver, db, prefix="wm-test-export-")}


def refused_everywhere(driver, db, error, *fragments):
    for path, call in readers(driver, db).items():
        with pytest.raises(error) as e:
            call()
        for f in fragments:
            assert f in str(e.value), (path, str(e.value))
        assert "Nothing was read or written" in str(e.value)
    assert not [d.name for d in driver.databases.all() if d.name.startswith("wm-test-export-")]


# ---- supported --------------------------------------------------------------------------------------------------------

def test_the_registry_is_the_modules_this_code_installs():
    assert C.supported_core_modules() == {n: v for n, (v, _) in MODULES.items()}
    assert set(MODULES) <= {n for n, _ in C.CORE_REGISTRY}
    assert ("core-0.4-e-instant", "0.4.0-e-instant") in C.CORE_REGISTRY                    # known
    assert "core-0.4-e-instant" not in C.supported_core_modules()                            # not supported


@pytest.mark.parametrize("modules", PREFIXES, ids=[m[-1] for m in PREFIXES])
def test_every_supported_core_combination_opens_on_every_path(driver, modules):
    db = name()
    wm = WorldModel.create(db, driver=driver, modules=modules, clock=FakeClock())
    try:
        w = wm.create_world("actual", id="w")
        wm.add_entity("physical-object", "box", id="box")
        wm.add_entity("place", "shelf", id="shelf")
        assert wm.compatibility().state == "compatible"
        for path, call in readers(driver, db).items():
            if path in ("build_export",):
                continue
            call()                                                             # none raises
        assert WorldModel(driver, db).visible(w) == WorldModel(driver, db, selective=False).visible(w)
    finally:
        drop(driver, db)


def test_profiles_extensions_and_profile_versions_stay_readable(made, driver):
    wm = made()
    for p in ("mechanical", "laboratory"):
        if p not in wm.profiles():
            wm.install_profile(p)
    raw(driver, wm.database, WRITE,
        'insert $m isa schema-module, has module-name "profile:ghost", has module-version "7";',
        'insert $m isa schema-module, has module-name "test-extension", has module-version "0";',
        'match $m isa schema-module, has module-name "profile:laboratory", has module-version $v; delete has $v of $m;',
        'match $m isa schema-module, has module-name "profile:laboratory"; insert $m has module-version "0.0-old";')
    a = WorldModel.open(wm.database, driver=driver).compatibility()
    assert a.state == "compatible" and "profile:ghost" in a.profiles and a.extensions == ["test-extension"]
    assert a.modules["profile:laboratory"] == "0.0-old"
    snapshot(driver, wm.database)                                              # the export still describes it


def test_a_core_03_database_and_an_empty_database_are_readable(driver):
    db = name()
    try:
        WorldModel.create(db, driver=driver, modules=("core",), clock=FakeClock())
        assert WorldModel.open(db, driver=driver).compatibility().state == "compatible"
    finally:
        drop(driver, db)
    db = name()
    driver.databases.create(db)
    try:
        wm = WorldModel(driver, db)
        assert wm.compatibility().state == "empty"
        wm.install_module("core")                                              # and a database can be built in it
        assert WorldModel.open(db, driver=driver).modules() == {"core": "0.3.0"}
    finally:
        drop(driver, db)


# ---- unsupported ------------------------------------------------------------------------------------------------------

def record_instant(driver, db):
    """What a DI-33 implementation would do: the module's schema and its record (here, directly)."""
    raw(driver, db, SCHEMA, INSTANT_SCHEMA)
    raw(driver, db, WRITE, 'insert $m isa schema-module, has module-name "core-0.4-e-instant", '
                           'has module-version "0.4.0-e-instant";')


def test_the_instant_module_is_refused_on_every_entry_point(made, driver):
    wm = made()
    record_instant(driver, wm.database)
    refused_everywhere(driver, wm.database, C.UnsupportedModuleError, "core-0.4-e-instant", "instant-end-basis/0.4")
    a = WorldModel(driver, wm.database).compatibility()                         # the assessment itself never raises
    assert a.state == "unsupported" and "core-0.4-e-instant" in a.core


def test_the_refusal_comes_before_any_domain_read(made, driver):
    wm = made()
    record_instant(driver, wm.database)
    seen = []

    class Recording:
        def __init__(self, d):
            self.d, self.databases = d, d.databases

        def transaction(self, db, kind, *a, **k):
            tx = self.d.transaction(db, kind, *a, **k)
            original = tx.query

            def query(text, *qa, **qk):
                seen.append(" ".join(text.split()))
                return original(text, *qa, **qk)
            tx.query = query
            return tx
    rec = WorldModel(Recording(driver), wm.database)
    for call in (lambda: rec.visible("w"), lambda: rec.holds("w", "located-at", {"located": "box", "place": "shelf"},
                                                              T("11:00")), lambda: rec.where("w", "box", "f", T("11:00"))):
        with pytest.raises(C.UnsupportedModuleError):
            call()
    assert seen and all(s.startswith(("match entity $t", "match attribute $t", "match relation $t"))
                        or "schema-module" in s for s in seen), seen


def test_an_instance_cannot_install_a_module_it_would_refuse(made, driver, tmp_path):
    wm = made()
    f = tmp_path / "instant.tql"
    f.write_text(INSTANT_SCHEMA)
    before = wm.modules()
    with pytest.raises(C.UnsupportedModuleError):
        wm.install_module("core-0.4-e-instant", files=[str(f)], version="0.4.0-e-instant")
    with pytest.raises(C.UnsupportedModuleError):
        wm.install_module("core", files=[str(f)], version="0.3.1")
    assert wm.modules() == before


def test_an_instance_that_already_read_the_database_refuses_after_its_own_schema_change(made, driver):
    wm = made()
    wm.visible("w")                                       # checked once
    record_instant(driver, wm.database)                   # another implementation upgrades the database
    wm.visible("w")                                       # documented limit: an already-checked instance does not re-read
    wm._reset_caches()                                    # what any schema change or rollback of its own does
    with pytest.raises(C.UnsupportedModuleError):
        wm.visible("w")


@pytest.mark.parametrize("query, fragment", [
    ('insert $m isa schema-module, has module-name "core-0.5-geometry", has module-version "0.5.0";',
     "is not known to this implementation"),
    ('match $m isa schema-module, has module-name "core-0.4-c", has module-version $v; delete has $v of $m; '
     'insert $m has module-version "0.4.1-c";', "version '0.4.1-c' is not supported"),
    ('match $m isa schema-module, has module-name "core-0.4-a"; delete $m;', "needs core module(s) ['core-0.4-a']"),
], ids=["unknown core module", "unsupported version (no lexical ordering)", "missing required module"])
def test_other_unsupported_records_are_refused(made, driver, query, fragment):
    wm = made()
    raw(driver, wm.database, WRITE, query)
    refused_everywhere(driver, wm.database, C.UnsupportedModuleError, fragment)


def test_a_version_is_an_identity_not_an_order(made, driver):
    wm = made()
    raw(driver, wm.database, WRITE, 'match $m isa schema-module, has module-name "core", has module-version $v; '
                                    'delete has $v of $m; insert $m has module-version "0.2.9";')   # "older"
    with pytest.raises(C.UnsupportedModuleError, match="'0.2.9' is not supported"):
        WorldModel.open(wm.database, driver=driver)


# ---- malformed and missing metadata -----------------------------------------------------------------------------------

@pytest.mark.parametrize("query, fragment", [
    ('match $m isa schema-module, has module-name "core-0.4-b", has module-version $v; delete has $v of $m;',
     "has 0 version(s)"),
    ('match $m isa schema-module, has module-name "core-0.4-b", has module-version $v; delete has $v of $m; '
     'insert $m has module-version "";', "exactly one non-empty version"),
    ('insert $m isa schema-module, has module-name "core x", has module-version "1";', "contains whitespace"),
    ('insert $m isa schema-module, has module-name "profile:Bad_Name", has module-version "1";',
     "is not 'profile:' followed by a lower-case name"),
], ids=["no version", "empty version", "whitespace name", "ill-formed profile name"])
def test_malformed_records_are_refused(made, driver, query, fragment):
    wm = made()
    raw(driver, wm.database, WRITE, query)
    refused_everywhere(driver, wm.database, C.MalformedModuleRecordError, fragment)


def test_a_database_without_module_records_is_never_assumed_compatible(driver):
    db = name()
    driver.databases.create(db)
    try:
        raw(driver, db, SCHEMA, "define entity widget; attribute label-text, value string; widget owns label-text;")
        refused_everywhere(driver, db, C.MissingModuleMetadataError, "no schema-module type")
        with pytest.raises(C.MissingModuleMetadataError):
            WorldModel(driver, db).install_module("core")                     # nothing is built on top of it either
    finally:
        drop(driver, db)


def test_a_database_without_its_core_record_is_refused(made, driver):
    wm = made()
    raw(driver, wm.database, WRITE, 'match $m isa schema-module, has module-name "core"; delete $m;')
    refused_everywhere(driver, wm.database, C.MissingModuleMetadataError, "no 'core' module record")


# ---- cost ---------------------------------------------------------------------------------------------------------------

def test_the_records_are_read_once_per_instance_not_per_reader_call(made, driver, monkeypatch):
    wm = made()
    calls = []
    original = C.assess
    monkeypatch.setattr(C, "assess", lambda tx, db: calls.append(db) or original(tx, db))
    fresh = WorldModel(driver, wm.database)
    for _ in range(5):
        fresh.visible("w")
        fresh.holds("w", "located-at", {"located": "box", "place": "shelf"}, T("11:00"))
    fresh.add_entity("place", "yard", id="yard")
    assert len(calls) == 1
    with pytest.raises(Exception):
        with fresh.operation():
            raise RuntimeError("rolled back")
    fresh.visible("w")
    assert len(calls) == 2                                # checked again after its own rollback


def test_profile_requirements_still_come_from_the_profile_mechanism():
    assert set(PROFILE_BASE_MODULES) <= set(C.supported_core_modules())
