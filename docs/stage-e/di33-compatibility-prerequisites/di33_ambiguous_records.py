"""LABS-1.072: identify, record by record, the equal-ended attestations in the kept databases (the "8 ambiguous
records" of LABS-1.069/1.071). Read-only: one read transaction per database; nothing is written, nothing installed.

    uv run --offline python -I di33_ambiguous_records.py <checkout> <database> ...

For each attestation whose end basis is `stated` and whose start and end windows are identical, it prints the
attestation id, its world, attester, content type and content id, the bounds, the basis and stance, and whether a
supersession or acceptance involves it. It classifies nothing and infers no intent: the records stay unchanged (M1,
LABS-1.072 decision); the DI-33 migration report must list each of them as ambiguous.
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from worldmodel import connect  # noqa: E402
from worldmodel import typeql as q  # noqa: E402
from typedb.driver import TransactionType  # noqa: E402


def label(x):
    return x.label if hasattr(x, "label") else str(x)


def main(dbs):
    driver = connect()
    out = {}
    try:
        for db in dbs:
            with driver.transaction(db, TransactionType.READ) as tx:
                rows = q.rows(tx, """match $a isa attestation, has wm-id $id, has end-basis "stated",
                    has valid-from-earliest $fe, has valid-from-latest $fl, has valid-to-earliest $te,
                    has valid-to-latest $tl, has basis $b, has stance $st;
                    $a links (content: $c, attester: $by, context: $w); $c isa! $ct;
                    $by has wm-id $byid; $w has wm-id $wid;""")
                eq = [r for r in rows if str(q.opt(r, "fe")) == str(q.opt(r, "te")) and
                      str(q.opt(r, "fl")) == str(q.opt(r, "tl"))]
                recs = []
                for r in sorted(eq, key=lambda r: str(q.opt(r, "id"))):
                    aid = q.opt(r, "id")
                    sup = q.rows(tx, 'match $a isa attestation, has wm-id $id; $id == "' + aid + '"; '
                                 '$s isa supersession, links ($role: $a);')
                    acc = q.rows(tx, 'match $a isa attestation, has wm-id $id; $id == "' + aid + '"; '
                                 '$x isa acceptance, links (accepted: $a);')
                    cid = q.rows(tx, 'match $a isa attestation, has wm-id $id; $id == "' + aid + '"; '
                                 '$a links (content: $c); $c has wm-id $cid;')
                    recs.append({"attestation": aid, "world": q.opt(r, "wid"), "attester": q.opt(r, "byid"),
                                 "content_type": label(q.opt(r, "ct")),
                                 "content": q.opt(cid[0], "cid") if cid else None,
                                 "start": [str(q.opt(r, "fe")), str(q.opt(r, "fl"))],
                                 "end": [str(q.opt(r, "te")), str(q.opt(r, "tl"))],
                                 "basis": q.opt(r, "b"), "stance": q.opt(r, "st"),
                                 "supersession_links": len(sup), "acceptances": len(acc),
                                 "classification": "ambiguous (unchanged; intent not inferred)"})
            out[db] = {"equal_ended": len(recs), "records": recs}
    finally:
        driver.close()
    out["total"] = sum(v["equal_ended"] for v in out.values() if isinstance(v, dict))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[2:])
