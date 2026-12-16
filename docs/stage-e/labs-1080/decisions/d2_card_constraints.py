"""D-2 (LABS-1.080, design investigation): mandatory attributes and content roles as @card(1..1).

Part 1 (LAB server, disposable `b0-sem-d2-*` databases): load E2 fixtures through the current public writers, derive
the candidate constraints from the library itself (attestation/acceptance/supersession attributes the writers always
write; for every proposition type, the mandatory roles of `WorldModel.mandatory_roles` declared on that type), apply
them in one schema transaction, and check: the commit succeeds on writer-produced data; the library still writes and
reads; a bare attestation and a part-of without its whole are now refused by TypeDB. Databases are deleted.
Part 2 (retained server 127.0.0.1:1735, READ ONLY: match/reduce queries in read transactions): count, per retained
database, the instances that would violate each constraint (a migration need).

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/d2_card_constraints.py
"""

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB  # noqa: E402

from evaluation import loader  # noqa: E402
from evaluation.loader import T  # noqa: E402

loader.PREFIX = "b0-sem-d2-"
FIXTURES = ["e2-x-proc-1", "e2-m-calib-1", "e2-f-workshop", "e2-c-plant", "e2-x-plant-1"]
ATTRS = {"attestation": ("stance", "polarity", "basis", "end-basis", "recorded-at"),
         "acceptance": ("verdict", "recorded-at"),
         "supersession": ("recorded-at",),
         "world": ("world-kind",)}


def role_constraints(wm):
    """[(type, role label)]: mandatory roles (library rule, DI-31 31-B) declared on the type itself, not yet carded."""
    out = []
    with wm._reading() as tx:
        rows = list(tx.query("match relation $t; $t relates $r;").resolve().as_concept_rows())
    declared = {(r.get("t").get_label(), r.get("r").get_label()) for r in rows}
    for t in sorted(wm.proposition_types()):
        for core in wm.mandatory_roles(t):
            for label in wm.role_names(t).get(core, []):
                if (t, label) in declared and label.startswith(t + ":"):
                    out.append((t, label.split(":", 1)[1]))
    return [(t, r) for t, r in out if (t, r) not in {("same-as", "same"), ("connected-to", "endpoint")}]


def define_text(roles):
    parts = [f"{'entity' if t == 'world' else 'relation'} {t} " +
             ", ".join(f"owns {a} @card(1..1)" for a in attrs) + ";" for t, attrs in ATTRS.items()]
    parts += [f"relation {t} relates {r} @card(1..1);" for t, r in roles]
    return "define\n" + "\n".join(parts)


def part1():
    results, text, union = [], None, set()
    for scn in FIXTURES:
        L = loader.load(json.loads((REPO / f"benchmark/e2/fixtures/{scn}.json").read_text()))
        wm = L.wm
        try:
            roles = role_constraints(wm)
            union |= set(roles)
            text = define_text(roles)
            rec = {"fixture": scn, "attestations": len(wm.visible("w")), "role_constraints": len(roles)}
            try:
                with wm.driver.transaction(wm.database, TransactionType.SCHEMA) as tx:
                    tx.query(text).resolve()
                    tx.commit()
                rec["schema_commit"] = "ok"
            except Exception as e:      # noqa: BLE001
                rec["schema_commit"] = " ".join(str(e).split())[:300]
            wm._reset_caches()
            # the library still writes and reads
            try:
                wm.add_entity("place", "probe place", id="d2-place")
                aid = wm.attest("w", "existence", {"existent": "d2-place"}, start=T("T1"), until_superseded=True)
                rec["library_write_after"] = "ok" if aid in wm.visible("w") else "not visible"
                rec["library_read_after"] = str(wm.holds("w", "existence", {"existent": "d2-place"}, T("T5")).status)
            except Exception as e:      # noqa: BLE001
                rec["library_write_after"] = " ".join(str(e).split())[:200]
            for label, q in (
                    ("bare attestation", 'match $w isa world, has wm-id "w"; $x isa social-object, has wm-id "system"; '
                     '$c isa proposition; limit 1; insert $n isa attestation (attester: $x, content: $c, context: $w), '
                     'has wm-id "d2-bare";'),
                    ("part-of without whole", 'match $x isa place, has wm-id "d2-place"; '
                     'insert $c isa part-of (part: $x), has wm-id "p:d2", has proposition-key "d2";')):
                try:
                    with wm.driver.transaction(wm.database, TransactionType.WRITE) as tx:
                        list(tx.query(q).resolve().as_concept_rows())
                        tx.commit()
                    rec[label] = "accepted (committed)"
                except Exception as e:  # noqa: BLE001
                    rec[label] = "refused: " + " ".join(str(e).split())[:160]
            results.append(rec)
            print(json.dumps(rec))
        finally:
            loader.drop(L)
    text = define_text(sorted(union))
    print("\nconstraint text (union over the fixtures; each fixture got the subset its installed types have):")
    print(text)
    return text


def part2(text):
    """Read-only violation counts on the retained server."""
    d = TypeDB.driver("127.0.0.1:1735", Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
    checks = [(t, f"attr {a}", f"match $x isa {t}; not {{ $x has {a} $v; }};") for t, attrs in ATTRS.items()
              for a in attrs]
    for line in text.splitlines():
        if " relates " in line:
            t, r = line.split()[1], line.split()[3]
            checks.append((t, f"role {r}", f"match $x isa {t}; not {{ $x links ({r}: $p); }};"))
    print("\nretained server (read only): instances that would violate each constraint")
    for db in sorted(x.name for x in d.databases.all()):
        if db.startswith("wm-test-"):       # transient test databases of other runs: not retained, skipped
            continue
        bad = {}
        with d.transaction(db, TransactionType.READ) as tx:
            for t, what, q in checks:
                try:
                    r = list(tx.query(q + " reduce $n = count;").resolve().as_concept_rows())
                    n = r[0].get("n").get_integer()
                except Exception:   # noqa: BLE001 - the type is absent in this generation
                    continue
                if n:
                    bad[f"{t} {what}"] = n
        print(f"  {db}: {bad or 'none'}")
    d.close()


if __name__ == "__main__":
    part2(part1())
