"""Every layer of the library against the production rule it mirrors, over every stored record at once.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 [B1_BUILD=shared] \\
        uv run --offline python native/b1/harness/layers.py [--contexts N] [ID ...]

run_differential.py compares finished answers, one question at a time. This test compares the parts: for a context (world,
perspective, knowledge time, valid time) one query per rule asks about ALL attestations, names or contents of the world
together, whatever their type. That is the shape in which TL-P-10 drops rows silently, so each operation is compared as a
complete mapping: a missing row, an extra row and a different value are counted apart. Writes results/layers-<build>.json."""
import argparse
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
ROOT = B1.parents[1]
sys.path[:0] = [str(B1 / "harness"), str(B1), str(ROOT / "native/harness"), str(ROOT), str(ROOT / "src")]
import differential as DF  # noqa: E402
import native_holds as H  # noqa: E402
from databases import OUT as DATABASES, guard  # noqa: E402
from typedb_http import Client, ServerDown, rows  # noqa: E402

FAR = datetime(2999, 1, 1, tzinfo=timezone.utc)
ATT = '$w isa world, has wm-id "{w}"; $a isa attestation, has wm-id $id;'
SEEN = ATT + " let $d, $kl in wm_seen($a, $w, {k});"
CONTENT = '$w isa world, has wm-id "{w}"; $c isa proposition, has proposition-key $key;'
NAMES = '$w isa world, has wm-id "{w}"; $x isa particular, has wm-id $id;'
OPS = {          # operation: (layer, query, columns of the key, columns of the value)
    "world lineage": (1, 'match $w isa world, has wm-id "{w}"; let $x, $d, $vl, $kl in wm_chain($w, {k}); $x has wm-id $id;', ["id"], ["d", "vl", "kl"]),
    "visibility": (1, "match " + SEEN, ["id"], ["d"]),
    "acceptance and rejection": (2, "match " + SEEN + ' let $s in wm_acceptance($a, "{p}", $kl);', ["id"], ["s"]),
    "accepted": (2, "match " + SEEN + ' let $s = wm_accepted($a, "{p}", $kl);', ["id"], ["s"]),
    "supersession": (2, "match " + SEEN + ' let $s = wm_superseded($a, $w, "{p}", {k});', ["id"], ["s"]),
    "usability": (2, "match " + ATT + ' let $d in wm_usable($a, $w, "{p}", {k});', ["id"], ["d"]),
    "interval": (3, "match " + SEEN + " let $v in wm_inside($a, {t});", ["id"], ["v"]),
    "verdict and polarity": (3, "match " + SEEN + " let $v in wm_verdict($a, {t});", ["id"], ["v"]),
    "timeless verdict": (3, "match " + SEEN + " let $v in wm_verdict($a, 0001-01-01T00:00:00Z);", ["id"], ["v"]),
    "temporal uncertainty": (3, "match " + SEEN + " let $s in wm_applicability($a, {t});", ["id"], ["s"]),
    "identity groups": (4, "match " + NAMES + ' match let $m in wm_members($x, $w, "{p}", {k}); $m has wm-id $mid;', ["id", "mid"], []),
    "identity reach": (4, "match " + NAMES + ' match let $m in wm_reach($x, $w, "{p}", {k}); $m has wm-id $mid;', ["id", "mid"], []),
    "same statement": (5, "match " + CONTENT + ' match let $c2 in wm_class_of($c, $w, "{p}", {k}); $c2 has proposition-key $k2;', ["key", "k2"], []),
    "deciding level, restarts and basis": (5, "match " + CONTENT + ' match let $j, $d, $r in wm_decision($c, $w, "{p}", {k}, {t});', ["key"], ["j", "d", "r"]),
    "support": (5, "match " + CONTENT + ' match let $j, $d, $r in wm_decision($c, $w, "{p}", {k}, {t}); match let $a in wm_support($c, $d, $w, "{p}", {k}, {t});'
                " $a has wm-id $id;", ["key", "id"], []),
    "judgement under constraints": (7, "match " + CONTENT + ' match let $j, $d, $r in wm_judged($c, $w, "{p}", {k}, {t});', ["key"], ["j", "d", "r"]),
    "alternatives": (7, "match " + CONTENT + ' match let $a in wm_alternatives($c, $w, "{p}", {k}, {t}); $a has wm-id $id;', ["key", "id"], []),
}
RANK = {"STIPULATED": 2, "ASSERTED": 1, "INFERRED": 0}


def norm(v):
    """Times as seconds; everything else as it is."""
    return DF.utc([{"v": v}])[0]["v"] if isinstance(v, str) else v.timestamp() if isinstance(v, datetime) else v


def python_side(wm, w, p, k, t, people, stored):
    """The same mappings from the production code (semantics.py, model.py). `stored`: every attestation of any world. A content
    that only another world records can still state the same thing as a visible one, and then it has the same judgement."""
    from worldmodel import semantics as S
    from worldmodel.semantics import TIMELESS
    seen, ident = wm.visible(w, k, p), wm.identity(w, k, p)
    with wm._reading() as tx:
        chain = wm._world_chain(tx, w, k)
    some = lambda it: {i: (v,) for i, v in it if v is not None}                              # noqa: E731
    out = {"world lineage": {(x,): (d, norm(vl or FAR), norm(kl or FAR)) for d, (x, vl, kl) in enumerate(chain)},
           "visibility": {(i,): (a.depth,) for i, a in seen.items()},
           "acceptance and rejection": {(i,): (S.acceptance_state(a, p, k),) for i, a in seen.items()},
           "accepted": {(i,): (S.acceptance_state(a, p, k) == "accepted",) for i, a in seen.items()},
           "supersession": {(i,): (S.superseded(a, p, k),) for i, a in seen.items()},
           "usability": {(i,): (a.depth,) for i, a in seen.items() if S.usable(a, p, k)},
           "interval": some(((i,), S.in_interval(a, t)) for i, a in seen.items()),
           "verdict and polarity": some(((i,), S.verdict(a, t)) for i, a in seen.items()),
           "timeless verdict": some(((i,), S.verdict(a, TIMELESS)) for i, a in seen.items()),
           "temporal uncertainty": some(((i,), S.applicability(a, t)) for i, a in seen.items()),
           "identity groups": {(x, m): () for x in people for m in ident.members(x)},
           "identity reach": {(x, m): () for x in people for m in ident.reach(x)}}
    props = [a for a in seen.values() if wm.is_a(a.ctype, "proposition")]
    by, cls_of = {}, {}
    for a in props:
        cls_of[a.content] = wm._class(a, ident)
        by.setdefault(cls_of[a.content], []).append(a)
    visible_contents = set(cls_of)
    names = {}
    for a in stored.values():
        if wm.is_a(a.ctype, "proposition"):
            cls_of[a.content] = wm._class(a, ident)
    for c, v in cls_of.items():
        names.setdefault(v, set()).add(c)
    same = {(a, b): () for a in cls_of for b in cls_of if cls_of[a] == cls_of[b]}
    word = {True: "holds", False: "does-not-hold", "disputed": "disputed"}
    dec, sup = {}, {}
    for c, its in by.items():
        d = S.decide([(a, S.verdict(a, t)) for a in its if S.usable(a, p, k) and S.verdict(a, t) is not None], t)
        if d:
            for key in names[c]:
                dec[(key,)] = (word[d[0]], d[2], RANK[S.answer_status(d[1]).value])
                sup.update({(key, a.id): () for a in d[1]})
    recs, judged = wm._records(props, ident, t, p, k, world=w), {}
    for c, its in by.items():
        for key in names[c]:
            if (key,) in dec:
                j, d, r = dec[(key,)]
                rec = recs[c]
                if j == "holds" and rec.value is not True:
                    j = "overridden"                     # dropped by a nearer world's value of the slot
                elif j == "holds" and rec.conflicts:
                    j = "conflict"
                judged[(key,)] = (j, d, r)
    out.update({"same statement": same, "deciding level, restarts and basis": dec, "support": sup, "judgement under constraints": judged,
                "alternatives": {(a.content, a.id): () for a in props if S.acceptance_state(a, p, k) == "unreviewed"
                                 and not S.superseded(a, p, k) and S.verdict(a, t) is not None}})
    out["only elsewhere"] = len({c for (c,) in dec} - visible_contents)
    return out, set(cls_of)


def main():
    guard()
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--contexts", type=int, default=6)
    ap.add_argument("--out", default="layers-" + os.environ.get("B1_BUILD", "canonical"))
    a = ap.parse_args()
    from worldmodel import WorldModel, connect
    ids = a.ids or sorted(p.stem for d in ("benchmark/e1/fixtures", "benchmark/e2/fixtures", "benchmark/e2s/fixtures", "native/fixtures")
                          for p in (ROOT / d).glob("*.json"))
    total = {o: {"layer": x[0], "contexts": 0, "rows": 0, "missing": 0, "extra": 0, "different": 0, "values": {}} for o, x in OPS.items()}
    problems, worlds, skipped, elsewhere = [], {}, [], 0
    for i in ids:
        subprocess.run([sys.executable, str(B1 / "harness/databases.py"), i], cwd=ROOT, check=True, capture_output=True)
        x = json.loads(DATABASES.read_text())[i]
        c, wm = Client(DF.HTTP, timeout=300, tx_timeout_ms=120000), WorldModel.open(x["database"], driver=connect())
        DF.install(c, x)
        ask = lambda text: rows(_ok(c.query(x["database"], text)))                          # noqa: E731
        ws = sorted(r["id"] for r in ask("match $w isa world, has wm-id $id;"))
        people = sorted(r["id"] for r in ask("match $x isa particular, has wm-id $id;"))
        atts = {}
        for w in ws:
            atts.update(wm.visible(w))
        ends = sorted({t for b in atts.values() for win in (b.start, b.end) if win for t in (win.earliest, win.latest) if t})
        times = sorted({t + timedelta(seconds=s) for t in ends for s in (-1, 0, 1)}) or [datetime(2026, 11, 5, 9, tzinfo=timezone.utc)]
        known = [None, *sorted({datetime.fromisoformat(m) for m in x["marks"].values()} | {b.recorded_at for b in atts.values()})]
        who = sorted({"system", "nobody-special"} | {b.attester for b in atts.values()} | {h for b in atts.values() for h, _, _ in b.acceptances})
        rng = random.Random(f"layers:{i}")
        worlds[i] = {"attestations": len(atts), "worlds": len(ws), "perspectives": len(who), "contexts": 0, "seconds": 0}
        s = time.perf_counter()
        for n in range(a.contexts):
            w, p = ws[n % len(ws)], "system" if n % 3 == 0 else rng.choice(who)
            k, t = None if n % 2 == 0 else rng.choice(known), rng.choice(times)
            want, contents = python_side(wm, w, p, k, t, people, atts)
            elsewhere += want.pop("only elsewhere")
            worlds[i]["contexts"] += 1
            for op, (_, q, keys, vals) in OPS.items():
                try:
                    st, b, _ = c.query(x["database"], q.format(w=w, p=p, k=H.stamp(k), t=H.stamp(t)) + " select " + ", ".join("$" + v for v in keys + vals) + "; distinct;")
                except ServerDown as e:
                    st, b = None, f"server down: {e}"
                    time.sleep(15)                       # a restart policy or a person brings it back
                    c.signin()
                if st != 200:
                    skipped.append({"fixture": i, "operation": op, "context": [w, p, H.stamp(k), H.stamp(t)], "error": str(b)[:300]})
                    continue
                got = {}
                for r in rows(b):
                    key = tuple(r[v] for v in keys)
                    if op == "same statement" and not set(key) <= contents:
                        continue                          # contents that no world attests
                    if key in got:
                        problems.append({"fixture": i, "operation": op, "two rows for": key})
                    got[key] = tuple(norm(r[v]) for v in vals)
                py, r = want[op], total[op]
                miss, extra = sorted(set(py) - set(got)), sorted(set(got) - set(py))
                diff = [z for z in py if z in got and py[z] != got[z]]
                r["contexts"] += 1
                r["rows"] += len(py)
                r["missing"] += len(miss)
                r["extra"] += len(extra)
                r["different"] += len(diff)
                for v in py.values():
                    if v and op not in ("world lineage", "visibility", "usability"):
                        r["values"][str(v[0])] = r["values"].get(str(v[0]), 0) + 1
                if miss or extra or diff:
                    problems.append({"fixture": i, "operation": op, "context": [w, p, H.stamp(k), H.stamp(t)], "missing": miss[:3], "extra": extra[:3],
                                     "different": [[z, py[z], got[z]] for z in diff[:3]]})
        worlds[i]["seconds"] = round(time.perf_counter() - s, 1)
        subprocess.run([sys.executable, str(B1 / "harness/databases.py"), "--drop", i], cwd=ROOT, capture_output=True)
        print(i, worlds[i], "problems", len(problems), "errors", len(skipped), flush=True)
    for o, r in total.items():
        print(f"{o:38s}", {k: v for k, v in r.items()})
    (B1 / f"results/{a.out}.json").write_text(json.dumps({"judged_contents_recorded_only_in_other_worlds": elsewhere, "operations": total, "worlds": worlds, "problems": problems, "errors": skipped}, indent=1, default=str) + "\n")
    for z in (problems + skipped)[:8]:
        print(json.dumps(z, default=str)[:700])
    return bool(problems or skipped)


def _ok(r):
    assert r[0] == 200, r[1]
    return r[1]


if __name__ == "__main__":
    sys.exit(main())
