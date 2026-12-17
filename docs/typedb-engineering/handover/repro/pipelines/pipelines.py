"""Function bodies as pipelines: the same rule written twice, on generic data. Standard library only.

    python3 -I pipelines.py http://127.0.0.1:8008        # a THROWAWAY TypeDB 3.14.1 server

The rule: "what do the valid reports say about a thing?" A report is valid when an accepted review covers it and no later
report replaces it. The nearest valid reports (smallest distance) decide; if they differ, the result is "disputed".
- composed: small functions that each return one fact, called wherever the fact is needed;
- pipeline: one function whose body has several stages. Each report is judged once and handed on.
Both are checked against a direct evaluation in Python, then timed."""
import json, random, statistics, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "TL-P-6/heap"))
from tdbhttp import Server, rows  # noqa: E402

SCHEMA = """define
attribute id, value string; attribute says, value boolean; attribute distance, value integer; attribute verdict, value string;
entity thing, owns id @key, plays report:about;
relation report, relates about, owns id @key, owns says, owns distance, plays review:target, plays replacement:old, plays replacement:new;
relation review, relates target, owns verdict;
relation replacement, relates old, relates new;
"""
SHARED = """define
# Valid: an accepted review, and no replacement.
fun valid($r: report) -> boolean:
  match review (target: $r), has verdict "accepted"; not { replacement (old: $r); };
  return check;
"""
COMPOSED = """
# one fact per function; every caller asks again
fun nearest($t: thing) -> integer:
  match $r isa report (about: $t), has distance $d; let $v = valid($r); $v == true;
  return min($d);
fun n_saying($t: thing, $s: boolean) -> integer:
  match let $n = nearest($t); $r isa report (about: $t), has distance $d, has says $x; $d == $n; $x == $s;
    let $v = valid($r); $v == true;
  return count($r);
fun decided_composed($t: thing) -> { string }:
  match let $yes = n_saying($t, true); let $no = n_saying($t, false);
    { $yes > 0; $no == 0; let $a = "yes"; } or { $yes == 0; $no > 0; let $a = "no"; } or { $yes > 0; $no > 0; let $a = "disputed"; };
  return { $a };
"""
PIPELINE = """
# the whole rule as stages of one body
fun decided_pipeline($t: thing) -> { string }:
  match $r isa report (about: $t), has distance $d, has says $x;
  match let $v = valid($r); $v == true;                                   # 1. judge each report once
  match { $x == true; let $y = 1; let $n = 0; } or { $x == false; let $y = 0; let $n = 1; };
  reduce $yes = sum($y), $no = sum($n) groupby $d;                        # 2. count both sides per distance
  sort $d asc; limit 1;                                                   # 3. keep the nearest
  match { $yes > 0; $no == 0; let $a = "yes"; } or { $yes == 0; $no > 0; let $a = "no"; } or { $yes > 0; $no > 0; let $a = "disputed"; };
  return { $a };                                                          # 4. name the result
"""
Q = {"all things": 'match $t isa thing, has id $i; let $a in decided_%s($t); select $i, $a; distinct;',
     "one thing": 'match $t isa thing, has id "t7"; let $a in decided_%s($t); let $i = "t7"; select $i, $a; distinct;'}


def main():
    rng, s = random.Random(1), Server(sys.argv[1], timeout=300)
    assert s.wait_ready(60)
    db = "pipelines"
    if db in (s.databases() or []):
        s.delete_database(db)
    assert s.create_database(db)[0] == 200
    reports, ins = {}, [f'$t{i} isa thing, has id "t{i}";' for i in range(40)]
    for k in range(400):
        t, d, x, v = rng.randrange(40), rng.randrange(4), rng.random() < 0.6, rng.choice(["accepted", "accepted", "rejected"])
        reports[k] = {"t": t, "d": d, "says": x, "ok": v == "accepted"}
        ins.append(f'$r{k} isa report (about: $t{t}), has id "r{k}", has says {str(x).lower()}, has distance {d}; review (target: $r{k}), has verdict "{v}";')
        if k and rng.random() < 0.2:
            o = rng.randrange(k)
            reports[o]["ok"] = False
            ins.append(f"replacement (old: $r{o}, new: $r{k});")
    for kind, text in (("schema", SCHEMA), ("write", "insert " + " ".join(ins)), ("schema", SHARED + COMPOSED + PIPELINE)):
        st, b = s.query(db, kind, text, commit=True)
        assert st == 200, b
    want = {}
    for t in range(40):
        ok = [r for r in reports.values() if r["t"] == t and r["ok"]]
        near = {r["says"] for r in ok if r["d"] == min(x["d"] for x in ok)}
        if near:
            want[f"t{t}"] = "disputed" if len(near) == 2 else "yes" if True in near else "no"
    out = []
    for name, q in Q.items():
        for form in ("composed", "pipeline"):
            ms = []
            for _ in range(21):
                t0 = time.perf_counter()
                st, b = s.query(db, "read", q % form)
                ms.append((time.perf_counter() - t0) * 1000)
                assert st == 200, b
            got = {r["i"]["value"]: r["a"]["value"] for r in rows(b)}
            exp = want if name == "all things" else {k: v for k, v in want.items() if k == "t7"}
            out.append({"question": name, "form": form, "correct": got == exp, "answers": len(got), "first_ms": round(ms[0], 1),
                        "median_ms": round(statistics.median(ms[1:]), 1), "max_ms": round(max(ms[1:]), 1)})
            print(json.dumps(out[-1]), flush=True)
    (HERE / "result-3.14.1.json").write_text(json.dumps(out, indent=1) + "\n")
    s.delete_database(db)


main()
