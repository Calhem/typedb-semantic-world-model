"""R-10: a read cut short by closing the driver must never be taken for a complete answer.

typedb-driver 3.14.0 (Python) can end a result stream early WITHOUT an error when the driver is closed during the read,
and the transaction still reports itself open. WorldModel therefore checks the driver after every read transaction
(`_reading`, `compatibility`) and refuses the read with ReadInterrupted. These tests check:
- the refusal itself, and that it empties the caches (no server needed);
- under real interruptions, that every read either returns the complete answer or raises (live);
- that uninterrupted reads are unchanged (live).
"""
import random
import threading

import pytest

import wm_runs
from worldmodel import ReadInterrupted, WorldModel, connect, typeql

N = 200                                           # a 40,000-row cross product
QUERY = "match $a isa r10-item, has r10-code $i; $b isa r10-item, has r10-code $j; select $i, $j;"


class _Tx:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _Driver:
    def __init__(self):
        self.open = True

    def transaction(self, database, kind):
        return _Tx()

    def is_open(self):
        return self.open


def test_a_read_whose_driver_closed_is_refused_and_caches_are_emptied():
    d = _Driver()
    m = WorldModel(d, "unused")
    m._compatible = True
    with m._reading():
        pass                                      # the driver is open: the read stands
    m._slots = {"cached": True}
    d.open = False
    with pytest.raises(ReadInterrupted):
        with m._reading():
            pass
    assert m._slots is None and m._compatible is False


def test_a_driver_wrapper_without_is_open_is_refused_not_trusted():
    class Wrapper:
        def transaction(self, database, kind):
            return _Tx()
    m = WorldModel(Wrapper(), "unused")
    m._compatible = True
    m._slots = {"cached": True}
    with pytest.raises(TypeError, match="is_open"):
        with m._reading():
            pass
    assert m._slots is None


@pytest.fixture
def items(driver):
    """A database with N items (outside the world-model schema: only the read path is under test)."""
    from typedb.driver import TransactionType
    name = wm_runs.db_name("r10")
    driver.databases.create(name)
    with driver.transaction(name, TransactionType.SCHEMA) as tx:
        tx.query("define entity r10-item, owns r10-code; attribute r10-code, value integer;").resolve()
        tx.commit()
    with driver.transaction(name, TransactionType.WRITE) as tx:
        tx.query("insert " + " ".join(f"$x{i} isa r10-item, has r10-code {i};" for i in range(N))).resolve()
        tx.commit()
    try:
        yield name
    finally:
        driver.databases.get(name).delete()


def _read(name, close_after=None):
    """Rows read through WorldModel._reading with its own driver, closed by a timer after `close_after` seconds."""
    d = connect()
    m = WorldModel(d, name)
    m._compatible = True                          # a bare database: the module-record gate is not under test
    timer = threading.Timer(close_after, d.close) if close_after is not None else None
    try:
        with m._reading() as tx:
            if timer:
                timer.start()
            return len(typeql.rows(tx, QUERY)), None
    except Exception as e:                        # noqa: BLE001 - the point of the test
        return None, e
    finally:
        if timer:
            timer.join()
        if d.is_open():
            d.close()


def test_uninterrupted_reads_are_unchanged(items):
    for _ in range(3):
        assert _read(items) == (N * N, None)


def test_an_interrupted_read_is_complete_or_raises(items):
    import time
    t0 = time.perf_counter()
    _read(items)
    full_s = time.perf_counter() - t0
    rng, kinds = random.Random(1085), {"complete": 0, "raised": 0, "refused": 0}
    for _ in range(20):
        rows, err = _read(items, rng.uniform(0.1, 0.9) * full_s)
        assert err is not None or rows == N * N, f"{rows} of {N * N} rows returned without an error (R-10)"
        kinds["refused" if isinstance(err, ReadInterrupted) else "raised" if err else "complete"] += 1
    print(f"\nR-10 interrupted reads: {kinds}")


def test_every_read_transaction_in_the_package_is_guarded():
    """Static: every function in src/worldmodel that opens a READ transaction also calls the guard (read_complete or
    WorldModel._read_complete), so no read path can bypass it."""
    import ast
    from pathlib import Path
    src = Path(__file__).resolve().parents[1] / "src/worldmodel"
    unguarded = []
    for f in sorted(src.rglob("*.py")):
        text = f.read_text()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = ast.get_source_segment(text, node) or ""
                opens = [n for n in ast.walk(node) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "transaction"
                         and any("READ" in ast.unparse(a) for a in n.args)]
                if opens and "read_complete" not in body:
                    unguarded.append(f"{f.relative_to(src)}:{node.lineno} {node.name}")
    assert not unguarded, unguarded


def test_read_complete_refuses_a_closed_or_unknowable_driver():
    from worldmodel.typeql import read_complete
    d = _Driver()
    read_complete(d)
    d.open = False
    with pytest.raises(ReadInterrupted):
        read_complete(d)
    with pytest.raises(TypeError):
        read_complete(object())
