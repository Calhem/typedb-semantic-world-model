"""The recorded-module compatibility gate (LABS-1.072, DI-33 step 0): src/worldmodel/compatibility.py.

Every database here is disposable (wm-test-*): the instant module and the other unsupported records are written into
them directly, as a newer or different implementation would, and never into a retained database.
"""

from pathlib import Path

import pytest
from typedb.driver import TransactionType

from conftest import T, FakeClock
from worldmodel import CORE_MODULES, WorldModel
from worldmodel import compatibility as C
from worldmodel.model import DYNAMICS_MODULES, MODULES, PROFILE_BASE_MODULES
from worldmodel.schema_export.export import build_export
from worldmodel.schema_export.introspect import snapshot
import wm_runs

# the gate is tested on databases whose modules each test chooses: the core-protection run (WM_PROFILES=1) would add
# the library profiles and three fixture profiles (user extensions) to every one
pytestmark = pytest.mark.own_profiles

WRITE, SCHEMA, READ = TransactionType.WRITE, TransactionType.SCHEMA, TransactionType.READ
# the DI-33 module as LABS-1.071 prepared it (docs/stage-e/di33-investigation, branch feature/di33-investigation)
INSTANT_SCHEMA = 'redefine attribute end-basis value string @values("stated", "unknown", "until-superseded", "instant");'
PREFIXES = [CORE_MODULES[:i] for i in range(1, len(CORE_MODULES) + 1)]   # every supported core combination
PREFIXES.append(("core", "core-0.4-e-instant"))                           # DI-33: the instant module needs only the core
PREFIXES.append(DYNAMICS_MODULES)
LEGACY = tuple(m for m in CORE_MODULES if m != "core-0.4-e-instant")      # the full core before DI-33


@pytest.fixture
def without_di33(monkeypatch):
    """This implementation as one without DI-33 (gate 2 without the instant capability), to show it refuses the module."""
    monkeypatch.setattr(C, "PROVIDED", C.PROVIDED - {"instant-end-basis/0.4"})


def name():
    return wm_runs.db_name()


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
            "build_export": lambda: build_export(driver, db, prefix=wm_runs.namespace() + "export-")}


def refused_everywhere(driver, db, error, *fragments):
    for path, call in readers(driver, db).items():
        with pytest.raises(error) as e:
            call()
        for f in fragments:
            assert f in str(e.value), (path, str(e.value))
        assert "Nothing was read or written" in str(e.value)
    assert not [d.name for d in driver.databases.all() if d.name.startswith(wm_runs.namespace() + "export-")]


# ---- supported --------------------------------------------------------------------------------------------------------

def test_the_registry_is_the_modules_this_code_installs():
    assert C.supported_core_modules() == {n: v for n, (v, _) in MODULES.items()}
    assert set(MODULES) <= {n for n, _ in C.CORE_REGISTRY}
    assert C.supported_core_modules()["core-0.4-e-instant"] == "0.4.0-e-instant"             # DI-33: supported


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


FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_user_defined_extensions_that_leave_the_library_schema_unchanged_are_opaque(made, driver):
    """G-3 (LABS-1.073): a user-defined extension is not refused for being unregistered: an unregistered profile and an
    additive install_module extension (its own types, subtypes of library types, a library type playing its own role)
    are readable on every path, and the library-managed schema was verified exactly."""
    wm = made()
    wm.install_profile("mechanical")
    wm.install_module("test-profile-a0", files=[str(FIXTURES / "profile-a0.tql")], version="0")
    raw(driver, wm.database, WRITE, 'insert $m isa schema-module, has module-name "profile:ghost", '
                                    'has module-version "7";')
    a = WorldModel.open(wm.database, driver=driver).compatibility()
    assert a.state == "compatible" and a.opaque_verified
    assert a.library_profiles == ["profile:mechanical"] and a.user_extensions == ["profile:ghost", "test-profile-a0"]
    for path, call in readers(driver, wm.database).items():
        if path != "build_export":
            call()


def test_without_user_extensions_the_schema_text_is_not_read(made, driver):
    wm = made()
    wm.install_profile("laboratory")
    read = []
    with driver.transaction(wm.database, READ) as tx:
        a = C.assess(tx, wm.database, schema=lambda: read.append(1) or driver.databases.get(wm.database).schema())
    assert a.state == "compatible" and not a.opaque_verified and read == []


@pytest.mark.parametrize("queries, fragment", [
    (["define attribute ext-note, value string; attestation owns ext-note;"],
     "adds to the library schema: attestation owns ext-note"),
    (["define relation ext-link, relates a; attestation plays located-at:place;"],
     "adds to the library schema: attestation plays located-at:place"),
    (['redefine attribute run-status value string @values("in-progress", "complete", "abandoned");'],
     "removes or changes the library schema: run-status value @values(\"in-progress\", \"complete\")"),
    (["define relation located-at relates extra-role;"], "adds to the library schema: located-at relates extra-role"),
], ids=["library type owns a new attribute", "library type plays a library role", "library annotation changed",
        "library relation gets a role"])
def test_a_user_extension_that_changes_the_library_schema_is_refused(made, driver, queries, fragment):
    wm = made()
    raw(driver, wm.database, SCHEMA, *queries)
    raw(driver, wm.database, WRITE, 'insert $m isa schema-module, has module-name "my-extension", '
                                    'has module-version "1";')
    refused_everywhere(driver, wm.database, C.UnsupportedModuleError, "['my-extension'] cannot be treated as opaque",
                       fragment)


def test_without_the_schema_text_a_user_extension_is_not_assumed_opaque(made, driver):
    wm = made()
    raw(driver, wm.database, WRITE, 'insert $m isa schema-module, has module-name "my-extension", '
                                    'has module-version "1";')
    with driver.transaction(wm.database, READ) as tx:
        a = C.assess(tx, wm.database)
    assert a.state == "unsupported" and "schema text was not supplied" in a.problems[0]


def test_documented_limit_a_change_outside_the_library_without_any_record_is_not_detected(made, driver):
    wm = made()
    raw(driver, wm.database, SCHEMA, "define attribute ext-note, value string; attestation owns ext-note;")
    assert WorldModel.open(wm.database, driver=driver).compatibility().state == "compatible"


def test_install_module_refuses_an_extension_that_changes_existing_types(made, driver, tmp_path):
    wm = made()
    f = tmp_path / "bad.tql"
    f.write_text("define attribute ext-note, value string; attestation owns ext-note;")
    before = wm.modules()
    with pytest.raises(ValueError, match="adds attribute ext-note to existing type attestation"):
        wm.install_module("bad-extension", files=[str(f)], version="1")
    with pytest.raises(ValueError, match="install_profile"):
        wm.install_module("profile:sneaky", files=[str(f)], version="1")
    assert WorldModel.open(wm.database, driver=driver).modules() == before


def test_a_library_profile_at_an_unknown_version_is_refused(made, driver):
    wm = made()
    wm.install_profile("laboratory")
    raw(driver, wm.database, WRITE,
        'match $m isa schema-module, has module-name "profile:laboratory", has module-version $v; delete has $v of $m;',
        'match $m isa schema-module, has module-name "profile:laboratory"; insert $m has module-version "0.9";')
    refused_everywhere(driver, wm.database, C.UnsupportedModuleError,
                       "library profile 'profile:laboratory' version '0.9' is not supported", "'0.1', '0.2'")


def test_a_library_profile_without_the_core_it_needs_is_refused(driver):
    db = name()
    WorldModel.create(db, driver=driver, modules=PROFILE_BASE_MODULES, clock=FakeClock())
    try:
        raw(driver, db, WRITE, 'insert $m isa schema-module, has module-name "profile:mechanical", '
                               'has module-version "0.3";')
        refused_everywhere(driver, db, C.UnsupportedModuleError, "needs core module(s) ['core-0.4-event-roles', "
                                                                 "'core-0.4-event-multiplicity']")
    finally:
        drop(driver, db)


def test_install_profile_refuses_a_library_profile_version_it_would_refuse(made):
    import dataclasses
    from worldmodel.laboratory import PROFILE
    wm = made()
    with pytest.raises(C.UnsupportedModuleError, match="profile:laboratory"):
        wm.install_profile(dataclasses.replace(PROFILE, version="0.9"))
    assert "profile:laboratory" not in wm.modules()


def test_every_library_profile_version_is_supported_and_recorded():
    assert C.supported_library_profiles() == {"profile:laboratory": ["0.1", "0.2"],
                                              "profile:mechanical": ["0.1", "0.2", "0.3"],
                                              "profile:organisation": ["0.1", "0.2", "0.3"]}
    facts = C._library_facts()
    for m, versions in C.supported_library_profiles().items():
        assert all(f"{m}@{v}" in facts for v in versions)
    assert all(f"{n}@{v}" in facts for n, v in C.supported_core_modules().items())


def test_the_recorded_library_schema_is_what_the_modules_define(driver):
    """compatibility_schema.json is regenerated by replay and must be identical (scripts/compat_library_facts.py)."""
    assert C.generate_library_facts(driver, prefix=wm_runs.namespace() + "compat-") == C._library_facts()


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


def test_the_instant_module_is_refused_on_every_entry_point_without_di33(made, driver, without_di33):
    wm = made(LEGACY)
    record_instant(driver, wm.database)
    refused_everywhere(driver, wm.database, C.UnsupportedModuleError, "core-0.4-e-instant", "instant-end-basis/0.4")
    a = WorldModel(driver, wm.database).compatibility()                         # the assessment itself never raises
    assert a.state == "unsupported" and "core-0.4-e-instant" in a.core


def test_the_refusal_comes_before_any_domain_read(made, driver, without_di33):
    wm = made(LEGACY)
    record_instant(driver, wm.database)
    seen = []

    class Recording:
        def __init__(self, d):
            self.d, self.databases = d, d.databases

        def is_open(self):              # the read guard (R-10) asks every driver
            return self.d.is_open()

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


def test_an_instance_cannot_install_a_module_it_would_refuse(made, driver, tmp_path, without_di33):
    wm = made(LEGACY)
    f = tmp_path / "instant.tql"
    f.write_text(INSTANT_SCHEMA)
    before = wm.modules()
    with pytest.raises(C.UnsupportedModuleError):
        wm.install_module("core-0.4-e-instant", files=[str(f)], version="0.4.0-e-instant")
    with pytest.raises(C.UnsupportedModuleError):
        wm.install_module("core", files=[str(f)], version="0.3.1")
    assert wm.modules() == before


def test_an_instance_that_already_read_the_database_refuses_after_its_own_schema_change(made, driver, without_di33):
    wm = made(LEGACY)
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
    """G-1, and G-2's condition: a database with unrecognised data is never `empty` because it has no module metadata."""
    db = name()
    driver.databases.create(db)
    try:
        raw(driver, db, SCHEMA, "define entity widget; attribute label-text, value string; widget owns label-text;")
        raw(driver, db, WRITE, 'insert $w isa widget, has label-text "unrecognised";')
        refused_everywhere(driver, db, C.MissingModuleMetadataError, "no schema-module type")
        with pytest.raises(C.MissingModuleMetadataError):
            WorldModel(driver, db).install_module("core")                     # nothing is built on top of it either
    finally:
        drop(driver, db)


def test_a_database_with_an_attribute_type_only_is_not_empty(driver):
    db = name()
    driver.databases.create(db)
    try:
        raw(driver, db, SCHEMA, "define attribute stray, value string;")
        raw(driver, db, WRITE, 'insert $s isa stray "data";')
        refused_everywhere(driver, db, C.MissingModuleMetadataError, "no schema-module type")
    finally:
        drop(driver, db)


def test_module_metadata_without_records_is_not_empty_either(driver):
    db = name()
    driver.databases.create(db)
    try:
        raw(driver, db, SCHEMA, "define entity schema-module, owns module-name, owns module-version; "
                                "attribute module-name, value string; attribute module-version, value string; "
                                "entity widget;")
        raw(driver, db, WRITE, "insert $w isa widget;")
        refused_everywhere(driver, db, C.MissingModuleMetadataError, "no 'core' module record")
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
    monkeypatch.setattr(C, "assess", lambda tx, db, **k: calls.append(db) or original(tx, db, **k))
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
