"""Shared harness for the E3-A native-semantics experiments (tag `nat`).

Only touches databases named wm-e3a-nat-<n>. Run every script under the repository lock (see RULES.md), with the
project's environment, e.g.:
    cd <repo-main> && uv run --offline python scripts/wm_exclusive.py --label e3a-nat -- \
        uv run --project <WT> --offline python -I <OUT>/nat-experiments/exp_<x>.py
"""
import os
import re
import sys
import time
from pathlib import Path

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1] / "wt"
FULL_SCHEMA = WT / "docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql"
PREFIX = "wm-e3a-nat-"
READ, WRITE, SCHEMA = TransactionType.READ, TransactionType.WRITE, TransactionType.SCHEMA


def driver():
    return TypeDB.driver("127.0.0.1:1735", Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))


def fresh(drv, n, schema=True, extra=()):
    name = f"{PREFIX}{n}"
    assert re.fullmatch(r"wm-e3a-nat-[0-9a-z]+", name)
    if drv.databases.contains(name):
        drv.databases.get(name).delete()
    drv.databases.create(name)
    if schema:
        with drv.transaction(name, SCHEMA) as tx:
            tx.query(FULL_SCHEMA.read_text()).resolve()
            for text in extra:
                tx.query(text).resolve()
            tx.commit()
    return name


def define(drv, db, text):
    with drv.transaction(db, SCHEMA) as tx:
        tx.query(text).resolve()
        tx.commit()


def write(drv, db, *queries):
    with drv.transaction(db, WRITE) as tx:
        for text in queries:
            tx.query(text).resolve()
        tx.commit()


def _val(c):
    if c is None:
        return None
    if c.is_type():
        return c.get_label()
    if c.is_attribute() or c.is_value():
        v = c.get_value() if c.is_attribute() else c.get()
        return str(v) if not isinstance(v, (str, int, float, bool)) else v
    return c.get_iid()


def rows(drv, db, text):
    """Concept rows of a read query as dicts of plain values, and the elapsed ms."""
    with drv.transaction(db, READ) as tx:
        t0 = time.perf_counter()
        ans = tx.query(text).resolve()
        out = [{k: _val(r.get(k)) for k in r.column_names()} for r in ans.as_concept_rows()]
        return out, (time.perf_counter() - t0) * 1000


def try_schema(drv, db, text):
    """Run a schema query; return 'ok' or the error text (whitespace normalised) without committing failures."""
    try:
        with drv.transaction(db, SCHEMA) as tx:
            tx.query(text).resolve()
            tx.commit()
        return "ok"
    except Exception as e:  # the observed TypeDB error is the result
        return " ".join(str(e).split())


def try_read(drv, db, text):
    try:
        return rows(drv, db, text)
    except Exception as e:
        return " ".join(str(e).split()), None


def cleanup(drv, names):
    for name in names:
        assert name.startswith(PREFIX)
        if drv.databases.contains(name):
            drv.databases.get(name).delete()


def log(*a):
    print(*a, flush=True)
    sys.stdout.flush()
