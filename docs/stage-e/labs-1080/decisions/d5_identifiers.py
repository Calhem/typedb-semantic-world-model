"""D-5 (LABS-1.080): evidence on the two proposition identifiers, `proposition-key @key` and `wm-id @key`.

READ ONLY on the retained server (127.0.0.1:1735): one `match` per database in a read transaction. For every
proposition: is there exactly one key and one id, and is the id exactly `keys.proposition_id(key)` (so one is a pure
function of the other)? Also the key length distribution (the cost of keeping the key as a stored, indexed attribute).
Transient `wm-test-*` databases of other runs are skipped.

  uv run --offline python docs/stage-e/labs-1080/decisions/d5_identifiers.py
"""

import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TransactionType, TypeDB  # noqa: E402

from worldmodel.keys import proposition_id  # noqa: E402


def main():
    d = TypeDB.driver("127.0.0.1:1735", Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
    total = {"propositions": 0, "mismatch": 0, "missing": 0}
    lengths = []
    for db in sorted(x.name for x in d.databases.all()):
        if db.startswith("wm-test-"):
            continue
        with d.transaction(db, TransactionType.READ) as tx:
            rows = list(tx.query("""match $p isa proposition; $p has proposition-key $k;
                try { $p has wm-id $i; };""").resolve().as_concept_rows())
        pairs = {}
        for r in rows:
            k = r.get("k").get_value()
            i = r.get("i").get_value() if r.get("i") is not None else None
            pairs.setdefault(k, set()).add(i)
        n = len(pairs)
        missing = sum(1 for ids in pairs.values() if ids == {None})
        mismatch = sum(1 for k, ids in pairs.items() if ids != {None} and ids != {proposition_id(k)})
        several = sum(1 for ids in pairs.values() if len(ids) > 1)
        lengths += [len(k) for k in pairs]
        total["propositions"] += n
        total["mismatch"] += mismatch
        total["missing"] += missing
        print(f"{db}: propositions={n} without id={missing} id != proposition_id(key)={mismatch} several ids={several}")
    print(f"\ntotal: {total}")
    print(f"key length: median {statistics.median(lengths)}, max {max(lengths)}, mean {statistics.mean(lengths):.1f} "
          f"characters; id length: 26 characters")
    d.close()


if __name__ == "__main__":
    main()
