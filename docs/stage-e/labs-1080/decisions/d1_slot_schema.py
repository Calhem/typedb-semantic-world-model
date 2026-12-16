"""D-1 (LABS-1.080, design investigation): can functional-slot declarations become schema on an EXISTING database?

The native audit (exp7 Q6) showed one generic `slot_rivals` over NEW types specialising an abstract
`functional-proposition`. This probe asks the migration question on data written by the current library:
1. load E1 fixtures with located-at and frame-transform data (disposable `b0-sem-d1-*` on the LAB server);
2. record the library's answers (value_at for every located thing, core_role of the stored role labels);
3. in one schema transaction, add `functional-proposition` and re-parent the existing `located-at` under it,
   specialising its existing roles (several TypeQL forms tried, each in its own transaction);
4. re-read the library's answers and run the generic rival function;
5. composite keys: can two roles of one relation specialise the same abstract role (frame-transform child, parent)?
6. event-role declarations: can a role that already specialises a core role (official-act:official as actor) also
   specialise a second, marker role?
Every outcome is printed verbatim; databases are deleted.

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/d1_slot_schema.py
"""

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from typedb.driver import TransactionType  # noqa: E402

from evaluation import loader  # noqa: E402
from evaluation.loader import T  # noqa: E402

loader.PREFIX = "b0-sem-d1-"


def schema(wm, text):
    try:
        with wm.driver.transaction(wm.database, TransactionType.SCHEMA) as tx:
            tx.query(text).resolve()
            tx.commit()
        return "ok"
    except Exception as e:      # noqa: BLE001
        return " ".join(str(e).split())[:260]


def read(wm, text):
    with wm.driver.transaction(wm.database, TransactionType.READ) as tx:
        return list(tx.query(text).resolve().as_concept_rows())


def answers(wm):
    out = {}
    with wm._reading() as tx:
        things = sorted({r.get("x").get_value() for r in tx.query(
            "match $c isa located-at (located: $l); $l has wm-id $x;").resolve().as_concept_rows()})
    for x in things:
        for d in (2, 4, 6, 8):
            a = wm.value_at("w", "located-at", x, T(f"T{d}"))
            out[f"{x}@T{d}"] = (str(a.status), sorted(map(str, a.values)), sorted(a.support))
    out["core_role(located-at:located)"] = wm.core_role("located-at:located")
    out["ancestors(located-at)"] = wm.ancestors("located-at")
    return out


def main():
    report = {}
    L = loader.load("temp-1")
    wm = L.wm
    try:
        before = answers(wm)
        report["slots before"] = wm.slots().get("located-at")
        report["A define functional-proposition"] = schema(wm, """define
relation functional-proposition @abstract, sub proposition, relates slot-key @abstract, relates slot-value @abstract;""")
        report["B1 define located-at sub functional-proposition"] = schema(
            wm, "define relation located-at sub functional-proposition;")
        report["B2 redefine located-at sub functional-proposition"] = schema(
            wm, "redefine relation located-at sub functional-proposition;")
        report["C1 define located-at relates located as slot-key, place as slot-value"] = schema(
            wm, "define relation located-at relates located as slot-key, relates place as slot-value;")
        report["C2 redefine located-at relates located as slot-key"] = schema(
            wm, "redefine relation located-at relates located as slot-key;")
        report["C3 redefine located-at relates place as slot-value"] = schema(
            wm, "redefine relation located-at relates place as slot-value;")
        report["located-at supertype now"] = [r.get("s").get_label() for r in read(
            wm, "match relation $t label located-at; $t sub! $s;")]
        report["located-at:located parent now"] = [r.get("p").get_label() for r in read(
            wm, "match relation $t label located-at; $t relates $r; $r sub! $p;")]
        report["stored located-at instances"] = len(read(wm, "match $c isa located-at;"))
        report["D define generic slot_rivals"] = schema(wm, """define
fun slot_rivals($c: functional-proposition) -> { functional-proposition }:
  match $d isa! $t; $c isa! $t;
    $c links (slot-key: $k, slot-value: $v1); $d links (slot-key: $k, slot-value: $v2); not { $v1 is $v2; };
  return { $d };""")
        if report["D define generic slot_rivals"] == "ok":
            rows = read(wm, """match $c isa functional-proposition, has wm-id $a; let $d in slot_rivals($c);
                $d has wm-id $b;""")
            report["D rival pairs (record level, untimed)"] = sorted(
                (r.get("a").get_value(), r.get("b").get_value()) for r in rows)
        wm._reset_caches()
        after = answers(wm)
        report["library answers unchanged after re-parenting"] = before == after
        if before != after:
            report["changed answers"] = {k: (before.get(k), after.get(k)) for k in set(before) | set(after)
                                         if before.get(k) != after.get(k)}
        report["slots after (string data, still used by the library)"] = wm.slots().get("located-at")
    finally:
        loader.drop(L)
    # 5 + 6: composite keys and event roles, on a fresh database with the full core and the organisation profile
    L = loader.load({"id": "d1b", "profiles": ["organisation"], "steps": [{"op": "world", "id": "w", "kind": "actual"}]})
    wm = L.wm
    try:
        schema(wm, """define relation functional-proposition @abstract, sub proposition, relates slot-key @abstract,
            relates slot-value @abstract;""")
        report["E1 frame-transform: child and parent both as slot-key"] = schema(wm, """redefine relation frame-transform
            sub functional-proposition;""") + " / " + schema(
            wm, "define relation frame-transform relates child as slot-key, relates parent as slot-key;")
        report["E2 abstract slot-key with @card(1..) then both specialise"] = schema(wm, """define
relation keyed-proposition @abstract, sub proposition, relates key-part @abstract @card(1..);
relation pair-probe sub keyed-proposition, relates left as key-part, relates right as key-part;""")
        report["F1 a second specialisation of official-act:official"] = schema(wm, """define
relation event relates single-participant @abstract;""") + " / " + schema(
            wm, "define relation official-act relates official as single-participant;")
        report["F2 a role declared as a subtype marker instead (abstract event subtype)"] = schema(wm, """define
relation single-actor-event @abstract, sub event, relates sole-actor as actor;""")
    finally:
        loader.drop(L)
    for k, v in report.items():
        print(f"{k}: {json.dumps(v, default=str)}")


if __name__ == "__main__":
    main()
