"""The 60 questions of the B0 native harness, asked of the B1 library, with their 21 gold checks.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1737 NATIVE_HTTP=http://127.0.0.1:8008 [B1_BUILD=shared] \\
        uv run --offline python native/b1/harness/harness60.py

Two routes, reported per question:
- core:    answered by the B1 library itself. holds() and evidence() go through native_holds.py; a slot's value, a record
           lookup, an identity group and an attestation's applicability are short queries on B1 functions (below or in
           native/questions/).
- readers: order in time, parts, causes, frame transforms and measurements are B2-B5 readers, outside B1. Their B0
           functions are defined unchanged on top of the B1 core, in place of the B0 core, to show that the core carries
           them. The only edit is a name: they call wm_judgement below, the first result of B1's wm_judged.

The expected answers come from the unchanged production reader on the same databases; gold is the frozen E2 corpus."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
ROOT = B1.parents[1]
sys.path[:0] = [str(B1), str(B1 / "harness"), str(ROOT / "native/harness"), str(ROOT), str(ROOT / "src")]
import compare  # noqa: E402
import differential as DF  # noqa: E402
import library  # noqa: E402
import native_holds as H  # noqa: E402
from databases import guard  # noqa: E402
from typedb_http import Client, ServerDown, rows  # noqa: E402

B0 = ROOT / "native/discrepancies/shared-library/functions"
CORE = {"holds", "evidence", "value_at", "records", "members", "applicability"}
FIELDS = ("status", "holds", "support", "conflicts", "alternatives")
# B0 reader functions that several callers ask with the same arguments (make_library.py WRAP): the shared build wraps them
READERS_SHARED = "wm_judgement wm_located_judged wm_described wm_cause_claims wm_involved wm_involved_judged wm_accounts wm_tf_edge".split()

JUDGEMENT = """
fun wm_judgement($c: proposition, $w: world, $p: string, $k: datetime-tz, $t: datetime-tz) -> { string }:
  match let $j, $d, $r in wm_judged($c, $w, $p, $k, $t);
  return { $j };

"""


def readers_on_core(core, wanted):
    """The B0 reader functions the questions need and the core does not define, rewritten to call the core's wm_judged."""
    text = re.sub(r"#.*", "", "".join((B0 / f).read_text() for f in ("uswm-core.tql", "uswm-spatial.tql")))
    fns = {m[1]: m[0] for m in re.finditer(r"^fun (\w+)\(.*?(?=^fun |\Z)", text, re.M | re.S)}
    for n in [n for n in fns if n.endswith("_raw")]:             # undo the B0 workaround: the plain body under its own name
        fns[n[:-4]] = fns.pop(n).replace(f"fun {n}(", f"fun {n[:-4]}(")
    have = set(re.findall(r"^fun (\w+)\(", core + JUDGEMENT, re.M))
    out, todo, used = {}, sorted(wanted), set()
    while todo:
        n = todo.pop()
        if n in out:
            continue
        if n in have:
            used.add(n)
            continue
        out[n] = fns[n].replace("wm_judged(", "wm_judgement(")
        todo += re.findall(r"\b(wm_\w+)\(", out[n].split("\n", 1)[1])
    return JUDGEMENT + "\n".join(out[n] for n in sorted(out)), sorted(out), sorted(used)


def value_at(n, p, q):
    """The value of a slot for one subject, from the B1 slot functions."""
    per, k, t = H.quoted(p.get("perspective", "system")), H.stamp(p.get("as_of")), H.stamp(p["t"])
    ctx = f"$w, {per}, {k}, {t}"
    head = f"""$w isa world, has wm-id {H.quoted(p['world'])}; $x isa particular, has wm-id {H.quoted(p['subject'])};"""
    got = n._run(f"""match {head}
match let $c, $j, $d in wm_slot_located_at_asked($x, {ctx});
  {{ $j == "holds"; }} or {{ $j == "disputed"; }} or {{ $j == "conflict"; }};
match let $j2, $d2, $r in wm_judged($c, {ctx}); $c links (place: $v); $v has wm-id $vid;
match let $s, $h in wm_status($j2, $r);
match let $a in wm_support($c, $d2, {ctx}); $a has wm-id $id;
select $vid, $s, $id; distinct;""")
    alt = n._run(f"""match {head}
match let $m in wm_members($x, $w, {per}, {k}); $c isa located-at, links (located: $m);
select $c, $w; distinct;
match let $a in wm_alternatives($c, {ctx}); $a has wm-id $id;
select $id; distinct;""")
    return {"status": " ".join(sorted({r["s"] for r in got})), "values": sorted({r["vid"] for r in got}),
            "support": sorted({r["id"] for r in got}), "alternatives": sorted({r["id"] for r in alt})}


def main():
    guard()
    out, build_file = B1 / "results", B1 / "results/harness60-build.json"
    manifest = json.loads((ROOT / "native/questions/manifest.json").read_text())["questions"]
    subprocess.run([sys.executable, "native/harness/build.py", "--manifest", "native/questions/manifest.json", "--out", str(build_file),
                    "--reps", "0"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    build = json.loads(build_file.read_text())
    from worldmodel import WorldModel, connect
    drv, c, res, ready = connect(), Client(DF.HTTP, timeout=300, tx_timeout_ms=180000), [], {}
    core = library.one_text(library.build())
    wanted = {f for q in manifest if q["shape"] not in CORE or q["shape"] == "applicability" for f in q["functions"]}
    readers, defined, used = readers_on_core(core, wanted)
    text = core + "\n" + readers
    if DF.SHARED:
        library.SHARED = re.compile(library.SHARED.pattern + "|" + "|".join(READERS_SHARED))
        text = library.share(text)
    for q in manifest:
        sc = build["scenarios"][q["fixture"]]
        db, marks = sc["database"], sc["marks"]
        if db not in ready:
            st, b, _ = c.query(db, text, "schema", True)
            assert st == 200, b
            wm = WorldModel.open(db, driver=drv)
            ready[db] = DF.native(c, {"database": db, "slots": library.CORE_SLOTS, "modules": sorted(wm.modules())})
        n, p = ready[db], dict(q["params"])
        pat = lambda t: t if not isinstance(t, str) or not re.fullmatch(r"T\d+(h\d+)?", t) else \
            f"2026-11-{int(t[1:].split('h')[0]):02d}T{int((t.split('h') + ['9'])[1]):02d}:00:00Z"            # noqa: E731
        p = {k: pat(v) for k, v in p.items()}
        if p.get("as_of"):
            p["as_of"] = marks[p["as_of"][1:]].replace("+00:00", "Z")
        py = build["questions"][q["id"]]
        assert "answer" in py, py
        want, trips, s = compare.python_view(q["shape"], py["answer"], sc["names"]), n.round_trips, time.perf_counter()
        name = lambda ids: sorted(sc["names"].get(i, i) for i in ids)                                             # noqa: E731
        rec = {"id": q["id"], "area": q["area"], "fixture": q["fixture"], "shape": q["shape"],
               "route": "core" if q["shape"] in CORE else "readers"}
        try:
            if q["shape"] in ("holds", "evidence"):
                a = n.holds(p["world"], p["type"], p["roles"], p["t"], p.get("as_of"), p.get("perspective", "system"))
                got = {k: name(v) if isinstance(v, list) else v for k, v in a.items()}
                if q["shape"] == "holds":
                    want = {k: sorted(py["answer"][k]) if isinstance(py["answer"][k], list) else py["answer"][k] for k in FIELDS}
                    want = {k: name(v) if isinstance(v, list) else v for k, v in want.items()}
                else:
                    ev = n.evidence(p["world"], a["support"] + a["conflicts"], p.get("as_of"))
                    got = {"status": a["status"], "for": name(e["attestation"] for e in ev if e["polarity"]),
                           "against": name(e["attestation"] for e in ev if not e["polarity"])}
            elif q["shape"] == "value_at":
                got = value_at(n, p, q)
                got = {k: name(v) if isinstance(v, list) and k != "values" else v for k, v in got.items()}
            else:
                src, parts = (ROOT / "native" / q["file"]).read_text(), []
                for m, iso in marks.items():
                    src = src.replace("{{mark:%s}}" % m, iso.replace("+00:00", "Z"))
                for part in [x for x in src.split("\n# ---\n") if x.strip()]:
                    parts.append({"rows": n._run(part.replace("wm_judged(", "wm_judgement("))})
                got = compare.native_view(q["shape"], parts, sc["names"])
            rec.update(match={k: got[k] == want[k] for k in want}, round_trips=n.round_trips - trips,
                       first_ms=round((time.perf_counter() - s) * 1000, 1))
            if not all(rec["match"].values()):
                rec["native"], rec["python"] = got, want
            if q.get("gold"):                              # the native answer itself against the frozen gold
                view = {**got, "entries": got.get("entries", [])}
                rec["gold"] = {"ref": q["gold"], "checks": compare.gold_check(q["gold"], view, q["shape"])}
        except (DF.QueryError, ServerDown, H.Unsupported) as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:500]
            if isinstance(e, ServerDown):               # keep the rest of the answers: wait for the server to be started
                print(q["id"], "SERVER DOWN", flush=True)
                for _ in range(240):
                    time.sleep(1)
                    try:
                        c.signin()
                        break
                    except (ServerDown, RuntimeError):
                        pass
        res.append(rec)
        print(q["id"], rec["route"], rec.get("error") or ("match" if all(rec["match"].values()) else rec), rec.get("gold", {}).get("checks", ""),
              rec.get("first_ms"), flush=True)
    ok = [r for r in res if r.get("match") and all(r["match"].values())]
    gold = [r for r in res if "gold" in r]
    summary = {"build": os.environ.get("B1_BUILD", "canonical"), "questions": len(res), "match": len(ok),
               "core": sum(r["route"] == "core" for r in res), "core_match": sum(r["route"] == "core" for r in ok),
               "gold": len(gold), "gold_ok": sum(all(r["gold"]["checks"].values()) and bool(r["gold"]["checks"]) for r in gold),
               "reader_functions_defined": defined, "core_functions_they_use": used}
    (out / f"harness60-{summary['build']}.json").write_text(json.dumps({"summary": summary, "questions": res}, indent=1) + "\n")
    print(json.dumps(summary))
    build_file.unlink()
    subprocess.run([sys.executable, "native/harness/build.py", "--drop-only"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
