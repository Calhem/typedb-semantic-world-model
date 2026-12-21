"""Safe TypeQL construction (adapted from GUPI's gupi/typeql.py, same author).

Values never go into query text: they are passed as parameters with a `given` header. Only type, role and attribute
labels are written into query text, and they must match LABEL.
"""

from contextlib import contextmanager
import re
from datetime import datetime, timezone

from typedb.driver import Datetime

LABEL = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
VARIABLE = re.compile(r"^[a-z][a-z0-9_]*$")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def label(name):
    if not isinstance(name, str) or not LABEL.match(name):
        raise ValueError(f"not a valid TypeQL label: {name!r}")
    return name


def _value_type(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "double"
    if isinstance(value, str):
        return "string"
    if isinstance(value, datetime):
        return "datetime-tz"
    raise TypeError(f"unsupported parameter type: {type(value).__name__}")


def to_driver(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise ValueError("datetimes must be timezone-aware")
        delta = value.astimezone(timezone.utc) - EPOCH
        return Datetime.fromtimestamp(delta.days * 86400 + delta.seconds, delta.microseconds * 1000, offset_seconds=0)
    return value


def from_driver(value):
    """Driver values to Python: datetime-tz arrives as typedb Datetime (microsecond precision kept)."""
    if isinstance(value, Datetime):
        return value.datetime_without_nanos.astimezone(timezone.utc)
    return value


class ReadInterrupted(RuntimeError):
    """The connection closed while an answer was being read (register R-10). typedb-driver 3.14.0 can end a result early
    WITHOUT an error when the driver is closed during the read, so a read whose driver has closed by its end may be
    incomplete: it is refused, never answered. A read that completed just before the close is refused too (a lost
    answer, never a wrong one). The transaction cannot show this: it still reports itself open."""

    def __init__(self):
        super().__init__("the connection to TypeDB closed while an answer was read; it may be incomplete, so it is "
                         "refused (R-10)")


def read_complete(driver):
    """Call after every read transaction ends: refuse what it read (ReadInterrupted) if the driver closed meanwhile
    (R-10). Mandatory: a driver object that cannot say whether it is open (no is_open) is refused with TypeError."""
    is_open = getattr(driver, "is_open", None)
    if not callable(is_open):
        raise TypeError(f"{type(driver).__name__} has no is_open(): a driver must say whether it is still open, so "
                        f"that reads cut short by a close are refused (R-10)")
    if not is_open():
        raise ReadInterrupted()


@contextmanager
def reading(driver, database):
    """A read transaction whose end is guarded (read_complete): a read the driver's close cut short is refused, also
    when the block returns early."""
    from typedb.driver import TransactionType
    with driver.transaction(database, TransactionType.READ) as tx:
        yield tx
    read_complete(driver)


def run(tx, body, params=None):
    """Run `body` with `params` as its given row. `params` may also be a list of dicts with the same names and value
    types: the query then runs once for each given row, in one call, and its answers are those of every row together
    (LABS-1.056, O-1: a bounded batch without a disjunction of ids)."""
    batch = [dict(p) for p in params] if isinstance(params, list) else [dict(params or {})]
    first = batch[0] if batch else {}
    for name in first:
        if not VARIABLE.match(name):
            raise ValueError(f"not a valid parameter name: {name!r}")
    if any(p.keys() != first.keys() for p in batch):
        raise ValueError("every given row must bind the same parameters")
    header = ("given " + ", ".join(f"${k}: {_value_type(v)}" for k, v in first.items()) + ";\n") if first else ""
    rows = [{k: to_driver(v) for k, v in p.items()} for p in batch] if first else None
    return tx.query(header + body, given_rows=rows).resolve()


def rows(tx, body, params=None):
    return list(run(tx, body, params).as_concept_rows())


def opt(row, var):
    """Value of an optional variable in a concept row (None if its `try` block did not match or is not in the query)."""
    try:
        concept = row.get(var)
    except Exception:          # the variable is not part of this query (e.g. an omitted optional block)
        return None
    if concept is None:
        return None
    if concept.is_attribute():
        return from_driver(concept.get_value())
    return concept


def documents(tx, body, params=None):
    return list(run(tx, body, params).as_concept_documents())


def parse_datetime(text):
    """A datetime-tz as `fetch` returns it ('2026-11-09T10:00:00.123456000+00:00'), to microseconds in UTC: the same
    value `from_driver` gives for the same attribute through concept rows."""
    if text is None:
        return None
    match = re.match(r"^(.*T\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)$", text)
    if not match:
        raise ValueError(f"unexpected datetime format: {text!r}")
    base, fraction, zone = match.groups()
    micro = (fraction or "0")[:6].ljust(6, "0")
    return datetime.fromisoformat(f"{base}.{micro}{'+00:00' if zone == 'Z' else zone}").astimezone(timezone.utc)
