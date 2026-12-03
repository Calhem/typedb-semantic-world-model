"""Read-only attestation signatures of one or more databases (DI-33 instant classification, provenance step 3).

    uv run --offline python -I wm_signatures.py <out.json> <database> [<database> ...]

Connects to the TypeDB server (WM_TYPEDB_ADDRESS, default 127.0.0.1:1735), opens ONE READ transaction per database
and writes, per database: every attestation's signature (with its id kept alongside, never inside, the signature),
the recorded-at range, and instance counts per type. Nothing is written to any database.

Signature (excludes random ids and recorded-at): world id, attester id, content type, content key (an event's wm-id,
or a proposition's proposition-key with minted player ids replaced by the player's name), and every attribute the
attestation owns except wm-id and recorded-at (start/end windows, end-basis, stance, polarity, basis, credence, ...),
plus the multiset of (relation type, role) of every relation the attestation plays in (acceptance, supersession,
clock, rests-on, ...).
"""
import json
import os
import re
import sys
from collections import Counter

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB

MINTED = re.compile(r"\b[a-z][a-z0-9-]*:[0-9a-f]{16}\b")


def connect():
    return TypeDB.driver(os.environ.get("WM_TYPEDB_ADDRESS", "127.0.0.1:1735"),
                         Credentials(os.environ.get("WM_TYPEDB_USERNAME", "admin"),
                                     os.environ.get("WM_TYPEDB_PASSWORD", "password")),
                         DriverOptions(DriverTlsConfig.disabled()))


def val(concept):
    v = concept.get_value()
    return str(v)


def rows(tx, query):
    return list(tx.query(query).resolve().as_concept_rows())


def label(concept):
    return concept.get_label()


def signatures(tx):
    # minted id -> name (for players whose ids were minted at random)
    names = {}
    for r in rows(tx, "match $x has wm-id $i, has name $n;"):
        i = val(r.get("i"))
        if MINTED.fullmatch(i):
            names.setdefault(i, val(r.get("n")))

    def canon(text):
        return MINTED.sub(lambda m: "<minted:" + names.get(m.group(0), "?") + ">", text) if text else text

    base = {}
    for r in rows(tx, """match $a isa attestation, has wm-id $id; $a links (content: $c, attester: $by, context: $w);
                         $c isa! $ct; $by has wm-id $byid; $w has wm-id $wid;"""):
        aid = val(r.get("id"))
        base[aid] = {"world": val(r.get("wid")), "attester": val(r.get("byid")), "content_type": label(r.get("ct")),
                     "content": None, "attrs": [], "links": []}
    for r in rows(tx, "match $a isa attestation, has wm-id $id; $a links (content: $c); $c has wm-id $cid;"):
        base[val(r.get("id"))]["content_id"] = val(r.get("cid"))
    for r in rows(tx, "match $a isa attestation, has wm-id $id; $a links (content: $c); $c has proposition-key $k;"):
        base[val(r.get("id"))]["content"] = canon(val(r.get("k")))
    for b in base.values():
        if b["content"] is None:
            b["content"] = canon(b.get("content_id"))
    recorded = []
    for r in rows(tx, "match $a isa attestation, has wm-id $id, has $x; $x isa! $t;"):
        aid, t = val(r.get("id")), label(r.get("t"))
        if t == "wm-id":
            continue
        if t == "recorded-at":
            recorded.append(val(r.get("x")))
            base[aid]["recorded_at"] = val(r.get("x"))
            continue
        base[aid]["attrs"].append([t, val(r.get("x"))])
    for r in rows(tx, "match $a isa attestation, has wm-id $id; $r links ($role: $a); $r isa! $rt;"):
        base[val(r.get("id"))]["links"].append([label(r.get("rt")), label(r.get("role"))])
    out = {}
    for aid, b in base.items():
        b["attrs"].sort()
        b["links"].sort()
        sig = json.dumps([b["world"], b["attester"], b["content_type"], b["content"], b["attrs"], b["links"]],
                         separators=(",", ":"))
        out[aid] = {"signature": sig, "recorded_at": b.get("recorded_at"), "content_id": b.get("content_id")}
    types = Counter()
    for r in rows(tx, "match $x isa! $t; reduce $n = count groupby $t;"):
        types[label(r.get("t"))] = int(r.get("n").get())
    return out, sorted(recorded), dict(types)


def main(out_path, dbs):
    driver = connect()
    result = {}
    try:
        for db in dbs:
            with driver.transaction(db, TransactionType.READ) as tx:
                sigs, rec, types = signatures(tx)
            result[db] = {"attestations": len(sigs), "recorded_at_min": rec[0] if rec else None,
                          "recorded_at_max": rec[-1] if rec else None, "type_counts": types, "records": sigs}
            print(f"{db}: {len(sigs)} attestations, recorded {result[db]['recorded_at_min']} .. "
                  f"{result[db]['recorded_at_max']}", file=sys.stderr)
    finally:
        driver.close()
    with open(out_path, "w") as f:
        json.dump(result, f, indent=0, sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
