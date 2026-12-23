"""B2.3 findings for the register, measured: two planner findings on one world with a 40-name identity group, and four
language findings by the exact error TypeDB gives. Disposable server only; every query has a time limit.

    WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:native/b2/harness uv run --offline python \\
        native/b2/harness/planner_probe.py nx-identity-40 NAME          # NAME: one name of the group

The world must be loaded (native/b1/harness/databases.py). Writes native/b2/results/planner-probe.json."""
import json
import sys
import time

from common import RESULTS, databases, guard
from typedb.driver import TransactionOptions, TransactionType, TypeDBDriverException

from native.b2.readers import NativeReaders
from worldmodel import WorldModel, connect

LIMIT_S = 25
K = "2999-01-01T00:00:00Z"
CTX = f'$w, "system", {K}'
SUBJECT = """with fun %s($i: string, $w: world, $p: string, $k: datetime-tz) -> { string }:
  match
    %s
  select $mi; distinct;
  return { $mi };
"""
MEMBERS = "let $m in wm_members($x, $w, $p, $k); $m has wm-id $ma; let $mi = $ma; } or"


def queries(name):
    w = 'match $w isa world, has wm-id "w";'
    find = '$m has wm-id == $mi; $c isa located-at, links (located: $m);\nselect $c; distinct;'
    yield "R-14 one stage", f'{w} let $mi in wm_subject_ids("{name}", {CTX}); {find}'
    yield "R-14 names in a stage of their own", \
        f'{w} let $mi in wm_subject_ids("{name}", {CTX});\nselect $w, $mi; distinct;\nmatch {find}'
    ask = f'{w} let $mi in %s("{name}", {CTX});\nselect $mi; distinct;'
    yield "R-15 the name bound inside the branch", SUBJECT % (
        "probe_inside", f"{{ $x isa particular, has wm-id == $i; {MEMBERS}\n    {{ let $mi = $i; }};") + ask % "probe_inside"
    yield "R-15 the name bound before the disjunction", SUBJECT % (
        "probe_before", f"$x has wm-id == $i;\n    {{ $x isa particular; {MEMBERS}\n    {{ let $mi = $i; }};") + ask % "probe_before"


REFUSED = {
    "a concept variable cannot be given a second name": 'match $x isa world; let $y = $x; select $y;',
    "a name assigned in two stages": 'match let $a = 1; match let $a = 2; select $a;',
    "a role its variable's type cannot play, in a fetch subquery":
        'match $x isa world; fetch { "p": [ match $c isa located-at, links (located: $x); fetch { "c": 1 }; ] };',
    "rows and a total over them from one pipeline": 'match $x isa world; reduce $n = count($x); select $x, $n;'}


def main():
    guard()
    fx, name = sys.argv[1:3]
    drv = connect()
    db = databases()[fx]["database"]
    nat = NativeReaders(WorldModel(drv, db))
    nat.install()
    out = {"world": fx, "limit_s": LIMIT_S, "planner": [], "refused": {}}

    def ask(text):
        with drv.transaction(db, TransactionType.READ, TransactionOptions(transaction_timeout_millis=LIMIT_S * 1000)) as tx:
            r = tx.query(text).resolve()
            return len(list(r.as_concept_rows() if r.is_concept_rows() else r.as_concept_documents()))
    for label, text in queries(name):
        ms, rows, err = [], None, None
        for _ in range(4):                              # the first includes compilation
            t0 = time.perf_counter()
            try:
                rows = ask(text)
            except TypeDBDriverException as e:
                err = str(e).strip().splitlines()[0][:200]
            ms.append(round((time.perf_counter() - t0) * 1000, 1))
            if err:
                break
        out["planner"].append({"form": label, "ms": ms, "rows": rows, "error": err, "query": text})
        print(label, ms, rows, err, flush=True)
    for label, text in REFUSED.items():
        try:
            got = f"accepted, {ask(text)} rows"
        except TypeDBDriverException as e:
            got = " ".join(str(e).split())[:400]
        out["refused"][label] = {"query": text, "answer": got}
        print(label, "->", got[:160], flush=True)
    (RESULTS / "planner-probe.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
