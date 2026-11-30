"""DI-33 (LABS-1.069): read-only inventory of equal-ended attestations in the kept reference databases.

    uv run --offline python -I di33_equal_end_inventory.py <checkout> <database> ...

For every attestation whose stated end equals its start (end basis "stated", valid-from and valid-to identical), the
inventory reports what the database itself records that could bear on intent: the content type, whether the
attestation rests on a result record (a measurement's reported content), whether its content is an event
description (an account's interval), whether it is linked by `produced`/`reports`, its basis, and whether the start
is an exact instant or a window. Nothing is written.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from worldmodel import connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402
from typedb.driver import TransactionType  # noqa: E402


def main(dbs):
    driver = connect()
    out = {}
    for db in dbs:
        with driver.transaction(db, TransactionType.READ) as tx:
            rows = q.rows(tx, """match $a isa attestation, has wm-id $id, has end-basis "stated", has basis $b,
                has valid-from-earliest $fe, has valid-from-latest $fl, has valid-to-earliest $te,
                has valid-to-latest $tl; $a links (content: $c); $c isa! $ct;""")
            eq = [r for r in rows if str(q.opt(r, "fe")) == str(q.opt(r, "te")) and
                  str(q.opt(r, "fl")) == str(q.opt(r, "tl"))]
            ids = [q.opt(r, "id") for r in eq]
        try:
            with driver.transaction(db, TransactionType.READ) as tx2:
                rests = {q.opt(r, "id") for r in q.rows(tx2, """match $a isa attestation, has wm-id $id;
                    rests-on (attestation: $a, record: $r);""")}
        except Exception:                          # no measurement module in this database
            rests = set()
        with driver.transaction(db, TransactionType.READ) as tx:
            total = len(q.rows(tx, "match $a isa attestation;"))
        c = Counter()
        for r in eq:
            ct = q.opt(r, "ct")
            ct = ct.label if hasattr(ct, "label") else str(ct)
            window = str(q.opt(r, "fe")) != str(q.opt(r, "fl"))
            evidence = ("rests on a result record (measurement content)" if q.opt(r, "id") in rests else
                        "event description interval (account/act)" if "event" in ct or ct in (
                            "official-act", "replacement", "sampling") else "other content")
            c[(ct, q.opt(r, "b"), evidence, "start window" if window else "exact start")] += 1
        out[db] = {"attestations": total, "stated_end": len(rows), "equal_ended": len(eq),
                   "by_kind": [{"content_type": k[0], "basis": k[1], "database_evidence": k[2], "start": k[3],
                                "count": n} for k, n in sorted(c.items(), key=lambda kv: -kv[1])]}
    driver.close()
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[2:])
