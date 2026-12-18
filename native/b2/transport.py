"""The native readers' transport: one read transaction per query over the TypeDB driver (gRPC), the same connection
production uses. Mechanical only: it sends query text and turns each answer row into {variable: value}.

Values, as the native client expects them:
- an attribute or a computed value: its Python value (datetime-tz as an aware UTC datetime, as production reads it);
- a type: its label (a role type: its scoped label, e.g. "has-quality:value");
- an entity or relation: its iid (the client never compares instances by iid; it asks for their wm-id).
"""
import time
from datetime import timezone

from typedb.common.datetime import Datetime
from typedb.driver import TransactionType


def value(concept):
    if concept is None:
        return None
    if concept.is_type():
        return concept.get_label()
    if concept.is_attribute() or concept.is_value():
        v = concept.try_get_value()
        return v.datetime_without_nanos.astimezone(timezone.utc) if isinstance(v, Datetime) else v
    return concept.try_get_iid()


class DriverTransport:
    """ask(text) -> list of {variable: value}. `requests` counts queries sent; `ms` keeps each one's time."""

    def __init__(self, driver, database):
        self.driver, self.database = driver, database
        self.requests, self.ms = 0, []

    def ask(self, text):
        t0 = time.perf_counter()
        self.requests += 1
        with self.driver.transaction(self.database, TransactionType.READ) as tx:
            answer = tx.query(text).resolve()
            out = [{k: value(r.get(k)) for k in r.column_names()} for r in answer.as_concept_rows()] \
                if answer.is_concept_rows() else []
        self.ms.append((time.perf_counter() - t0) * 1000)
        return out
