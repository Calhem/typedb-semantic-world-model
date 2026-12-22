"""The native readers' transport: one read transaction per query over the TypeDB driver (gRPC), the same connection
production uses. Mechanical only: it sends query text and turns each answer row into {variable: value}.

Values, as the native client expects them:
- an attribute or a computed value: its Python value (datetime-tz as an aware UTC datetime, as production reads it);
- a type: its label (a role type: its scoped label, e.g. "has-quality:value");
- an entity or relation: its iid (the client never compares instances by iid; it asks for their wm-id).
"""
import re
import time
from datetime import datetime, timezone

from typedb.common.datetime import Datetime
from typedb.driver import TransactionType

from native.b2 import lint


def value(concept):
    if concept is None:
        return None
    if concept.is_type():
        return concept.get_label()
    if concept.is_attribute() or concept.is_value():
        v = concept.try_get_value()
        return v.datetime_without_nanos.astimezone(timezone.utc) if isinstance(v, Datetime) else v
    return concept.try_get_iid()


class Interrupted(RuntimeError):
    """The connection was closed while an answer was being read: the answer may be incomplete, so it is refused."""


class DriverTransport:
    """Every query of every native reader goes through here, B1's included, so each is checked first against the engine
    defects that text can show (lint.check_query): a refused query never reaches the server. ask(text) -> list of {variable: value}. `requests` counts queries sent; `ms` keeps each one's time."""

    def __init__(self, driver, database):
        self.driver, self.database = driver, database
        self.requests, self.ms = 0, []

    def ask(self, text):
        lint.check_query(text)
        t0 = time.perf_counter()
        self.requests += 1
        with self.driver.transaction(self.database, TransactionType.READ) as tx:
            answer = tx.query(text).resolve()
            out = [{k: value(r.get(k)) for k in r.column_names()} for r in answer.as_concept_rows()] \
                if answer.is_concept_rows() else []
        self._complete()
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out

    def _complete(self):
        """typedb-driver 3.14.0 (Python): closing the driver while a result stream is read ends the stream early
        WITHOUT an error (register R-10). A stream that ended because the connection closed is therefore refused.
        Closing after a complete read is refused too: a lost answer, never a wrong one. A server that stops mid-stream
        raises in the driver itself."""
        if not self.driver.is_open():
            raise Interrupted("the connection closed while the answer was read; it may be incomplete")

    def documents(self, text):
        """The answers of a `fetch` query, as Python dicts and lists (times as ISO text: see parse_datetime)."""
        lint.check_query(text)
        t0 = time.perf_counter()
        self.requests += 1
        with self.driver.transaction(self.database, TransactionType.READ) as tx:
            out = list(tx.query(text).resolve().as_concept_documents())
        self._complete()
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out


def parse_datetime(text):
    """A datetime-tz as `fetch` gives it, to microseconds in UTC (the same as production's typeql.parse_datetime)."""
    if text is None:
        return None
    m = re.match(r"^(.*T\d\d:\d\d:\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)$", text)
    if not m:
        raise ValueError(f"unexpected datetime format: {text!r}")
    base, fraction, zone = m.groups()
    micro = (fraction or "0")[:6].ljust(6, "0")
    return datetime.fromisoformat(f"{base}.{micro}{'+00:00' if zone == 'Z' else zone}").astimezone(timezone.utc)
