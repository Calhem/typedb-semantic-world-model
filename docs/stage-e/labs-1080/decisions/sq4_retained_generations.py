"""SQ-4 (LABS-1.080): which database generations exist on the retained server (127.0.0.1:1735), READ-ONLY.

For every database: its `schema-module` records (name, version), whether propositions own `wm-id` (A0), the end-basis
vocabulary (instant or not), migration-run records (DI-33) and counts of attestations and of the three historical
representations the upgrade layers exist for (equal-ended `stated` intervals, i.e. pre-DI-33 instants written as
[s, s)). Only `read` transactions and `match`/`fetch` queries; no function definitions or `with fun` queries.

  uv run --offline python docs/stage-e/labs-1080/decisions/sq4_retained_generations.py
"""

import json

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB

ADDRESS = "127.0.0.1:1735"   # the retained server: read only


def rows(tx, query):
    return list(tx.query(query).resolve().as_concept_rows())


def count(tx, query):
    try:
        r = rows(tx, query + " reduce $n = count;")
        return r[0].get("n").get_integer() if r else 0
    except Exception as e:      # noqa: BLE001 - a type missing in an older generation is data, not a failure
        return f"n/a ({str(e).split(chr(10))[1][:60] if chr(10) in str(e) else str(e)[:60]})"


def main():
    d = TypeDB.driver(ADDRESS, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
    out = []
    for db in sorted(x.name for x in d.databases.all()):
        rec = {"database": db}
        schema = d.databases.get(db).schema()
        rec["instant_basis"] = '"instant"' in schema
        rec["functions"] = sorted(set(l.split("(")[0].replace("fun ", "").strip()
                                      for l in schema.splitlines() if l.strip().startswith("fun ")))
        with d.transaction(db, TransactionType.READ) as tx:
            try:
                mods = rows(tx, "match $m isa schema-module, has module-name $n, has module-version $v;")
                rec["modules"] = sorted(f"{r.get('n').get_value()}={r.get('v').get_value()}" for r in mods)
            except Exception as e:      # noqa: BLE001
                rec["modules"] = f"no schema-module type ({str(e)[:50]})"
            rec["attestations"] = count(tx, "match $a isa attestation;")
            rec["equal_ended_stated"] = count(tx, """match $a isa attestation, has end-basis "stated",
                has valid-from-earliest $s, has valid-from-latest $sl, has valid-to-earliest $e, has valid-to-latest $el;
                $s == $sl; $e == $el; $s == $e;""")
            rec["instant_records"] = count(tx, 'match $a isa attestation, has end-basis "instant";')
            rec["migration_runs"] = count(tx, "match $r isa migration-run;")
            rec["functional_slots"] = count(tx, "match $s isa functional-slot;")
            rec["event_role_constraints"] = count(tx, "match $c isa event-role-constraint;")
        out.append(rec)
        print(json.dumps(rec))
    d.close()


if __name__ == "__main__":
    main()
