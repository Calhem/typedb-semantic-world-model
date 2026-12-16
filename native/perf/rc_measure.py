"""LABS-1.080 D, slow cases 3 and 4: PI-10 measurement comparison (audit: 1,148 ms native vs 140 ms Python) and the
nested-negation / identity-members observation TL-P-4 (PI-02d, PI-04b: 52-71 ms native vs 8 ms Python).

Runs on the CRASH server (B0_PERF_SERVER=crash, 127.0.0.1:1737/8008): the audit's PI queries use query-local
`with fun` over schema functions, the form that panicked TypeDB 3.14.1 (TL-P-1).

    B0_PERF_SERVER=crash uv run --offline python -I native/perf/rc_measure.py [--reps 15]

1. Loads e2-m-length-1 and e2-c-plant with the unchanged E2 loader (prefix b0-perf-).
2. Production readers (compare_measurements, holds) timed with query/transaction counts (as python_reference.py).
3. The audit's PI-10 / PI-02d / PI-04b query files unchanged (functions.tql), over HTTP, per part.
4. Decomposition of PI-10 (schema-defined copy of the query-local `used`): wm_members alone; used alone; pairs of
   used; pairs + attributes; pairs + condition negations; full. Each piece's rows counted.
5. Alternatives (answers compared with the audit query's rows on the same database):
   N1  condition-set equality by counts (|X| = |Y| = |X and Y|) instead of doubly nested negation;
   N2  N1 with `used` built on the tally library (same_class1 identity, one deciding evaluation);
   N3  one row query (used attestations with range, unit, coverage, conditions), pairs compared in the client;
   for PI-02d/04b: the deciding part with wm_members replaced by same_class1 (tally library).
Writes data/rc_measure.json. Databases are deleted at the end.
"""
import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
AUD = REPO / "docs/stage-e/labs-1079/audit/py-independent"
sys.path[:0] = [str(HERE), str(REPO), str(REPO / "src")]
import lib  # noqa: E402

K = "2999-01-01T00:00:00Z"


def parts_of(path, marks):
    text = path.read_text()
    for name, iso in marks.items():
        text = text.replace("{{mark:%s}}" % name, iso)
    return [p.strip() for p in text.split("\n# ---") if p.strip()]


def http_rows(body):
    out = []
    for ans in body.get("answers", []):
        row = {}
        for k, v in ans["data"].items():
            row[k] = None if v is None else v.get("value", v.get("label", v.get("iid")))
        out.append(row)
    return out


def timed_http(http, db, text, reps):
    try:
        with lib.MemWatch(0.5) as mem:
            st, body, ms, nbytes = http.query(db, text)
            if st != 200:
                return {"http": st, "error": str(body)[:500]}, None
            xs = [http.query(db, text)[2] for _ in range(reps)]
    except Exception as e:                         # the server died (panic or OOM): record, restart, continue
        time.sleep(2)
        state = lib.server_state()
        lib.log("  SERVER FAILURE:", state, " ".join(str(e).split())[:200])
        lib.restart_crash_server()
        lib.log(f"  restarted; settling {lib.SETTLE_S} s before further timing")
        time.sleep(lib.SETTLE_S)                   # no timed measurement within a minute of a restart
        http.__init__()
        return {"failed": state, "error": " ".join(str(e).split())[:300]}, None
    rows = http_rows(body)
    return {"first_ms": round(ms, 1), "ms": lib.stats(xs), "rows": len(rows), "bytes": nbytes,
            "mem_start_mib": mem.start, "mem_peak_mib": mem.peak}, rows


def norm(rows, keys):
    return sorted(tuple(str(r.get(k)) for k in keys) for r in rows)


USED_SCHEMA = """define
fun used_m5($t: datetime-tz) -> { attestation }:
  match
    $w isa world, has wm-id "w"; $b isa particular, has wm-id "mast-m5"; $qk isa quality-kind, has wm-id "length";
    let $m in wm_members($b, "w", "system", 2999-01-01T00:00:00Z);
    $c isa has-quality (bearer: $m, quality: $qk);
    $a isa attestation (content: $c, context: $w), has polarity true;
    rests-on (attestation: $a, record: $r);
    let $u = wm_usable($a, "system", 2999-01-01T00:00:00Z); $u == true;
    let $v in wm_verdict($a, $t);
    $v == true;
  return { $a };

fun n_conditions($a: attestation) -> integer:
  match rests-on (attestation: $a, record: $r); $r has condition $cn; select $cn; distinct;
  return count($cn);

fun n_shared_conditions($a: attestation, $b: attestation) -> integer:
  match rests-on (attestation: $a, record: $r); $r has condition $cn;
    rests-on (attestation: $b, record: $r2); $r2 has condition $cn2; $cn2 == $cn; select $cn; distinct;
  return count($cn);
"""

# N2: `used` on the tally library (entity parameters; one deciding evaluation; same_class1 identity). Visibility
# (recorded-at <= k) is part of wm_usable in functions.tql and of `deciding` in the epistemic library, so it is
# written out here.
USED1 = """define
fun used1_m5($t: datetime-tz) -> { attestation }:
  match
    $w isa world, has wm-id "w"; $p isa social-object, has wm-id "system";
    $b isa particular, has wm-id "mast-m5"; $qk isa quality-kind, has wm-id "length";
    let $m in same_class1($b, $w, $p, 2999-01-01T00:00:00Z);
    $c isa has-quality (bearer: $m, quality: $qk);
    $a isa attestation (content: $c, context: $w), has polarity true, has recorded-at $ra; $ra <= 2999-01-01T00:00:00Z;
    rests-on (attestation: $a, record: $r);
    let $u = is_usable($a, $p, 2999-01-01T00:00:00Z); $u == true;
    let $v in verdict_at($a, $t);
    $v == true;
  return { $a };
"""

PAIR_HEAD = """match
  let $x in {used}({t}); let $y in {used}({t});
  $x has wm-id $xid; $y has wm-id $yid; $xid < $yid;"""
PAIR_ATTRS = """
  $x isa attestation (content: $cx); $y isa attestation (content: $cy);
  $cx has lower $lx, has upper $ux, has coverage-level $kx;
  $cy has lower $ly, has upper $uy, has coverage-level $ky;
  $cx links (unit: $unx); $cy links (unit: $uny); $unx has wm-id $unxid; $uny has wm-id $unyid;"""
# the audit's relation logic with condition-set equality by counts instead of nested negation
PAIR_COUNTS = """
  let $nx = n_conditions($x); let $ny = n_conditions($y); let $ns = n_shared_conditions($x, $y);
  { $unxid == $unyid; let $dk = $kx - $ky; $dk <= 0.000001; $dk >= -0.000001; $nx == $ns; $ny == $ns;
    { $lx <= $uy; $ly <= $ux; let $rel = "possibly compatible"; } or
    { $ux < $ly; let $rel = "incompatible"; } or { $uy < $lx; let $rel = "incompatible"; }; } or
  { $unxid == $unyid; let $dk3 = $kx - $ky; $dk3 <= 0.000001; $dk3 >= -0.000001;
    { $nx != $ns; } or { $ny != $ns; };
    let $rel = "incomparable: conditions"; } or
  { $unxid != $unyid; let $rel = "incomparable: units"; } or
  { $unxid == $unyid; let $dk2 = $kx - $ky; { $dk2 > 0.000001; } or { $dk2 < -0.000001; };
    let $rel = "incomparable: coverage levels"; };
select $xid, $yid, $rel, $lx, $ux, $ly, $uy;
distinct;"""


def client_pairs(rows):
    """N3: pairs and relations from one row per (used attestation, condition), the audit's relation rules."""
    att = {}
    for r in rows:
        d = att.setdefault(r["xid"], {"lo": r["lo"], "up": r["up"], "k": r["k"], "unit": r["unit"], "cond": set()})
        if r.get("cn") is not None:
            d["cond"].add(r["cn"])
    out = []
    for x in sorted(att):
        for y in sorted(att):
            if not x < y:
                continue
            a, b = att[x], att[y]
            if a["unit"] != b["unit"]:
                rel = "incomparable: units"
            elif abs(a["k"] - b["k"]) > 0.000001:
                rel = "incomparable: coverage levels"
            elif a["cond"] != b["cond"]:
                rel = "incomparable: conditions"
            elif a["lo"] <= b["up"] and b["lo"] <= a["up"]:
                rel = "possibly compatible"
            else:
                rel = "incompatible"
            out.append({"xid": x, "yid": y, "rel": rel, "lx": a["lo"], "ux": a["up"], "ly": b["lo"], "uy": b["up"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=15)
    a = ap.parse_args()
    assert lib.SERVER == "crash", "run with B0_PERF_SERVER=crash (TL-P-1 forms)"
    import evaluation.loader as loader
    loader.PREFIX = "b0-perf-"
    from evaluation.e2.check import read_fixtures
    from evaluation.e2.plan import coerce
    from evaluation.e2.readers import reader
    from evaluation.e2.values import normalise
    drv = lib.driver()
    http = lib.Http()
    fixtures = read_fixtures(REPO / "benchmark/e2/fixtures")
    out = {"production": {}, "audit": {}, "decomposition": {}, "alternatives": {}}
    loaded = {}
    for sid in ("e2-m-length-1", "e2-c-plant"):
        L = loader.load(fixtures[sid], driver=drv)
        lib.check_name(L.wm.database)
        counter = lib.Counting(L.wm.driver)
        L.wm.driver = counter
        loaded[sid] = (L, counter)
    QS = [("PI-10", "e2-m-length-1", "compare_measurements",
           {"world": "w", "bearer": "mast-m5", "quality": "length", "t": "T12"}, "PI-10-measurement-comparison.tql"),
          ("PI-02d", "e2-c-plant", "holds", {"world": "w", "type": "existence", "roles": {"existent": "o-trip"},
                                              "t": "T30"}, "PI-02d-judgement-half-open.tql"),
          ("PI-04b", "e2-c-plant", "holds", {"world": "w", "type": "describes",
                                              "roles": {"description": "a-spike", "occurrence": "o-spike"}, "t": "T15",
                                              "perspective": "matcher"}, "PI-04b-perspective.tql")]
    # 2. production
    for qid, sid, rname, params, _ in QS:
        L, counter = loaded[sid]
        r = reader(rname)
        p = coerce(L, params)
        r.call(L.wm, p)
        xs, nq, ntx = [], [], []
        for _ in range(a.reps):
            s0 = counter.snapshot()
            t0 = time.perf_counter()
            normalise(r.call(L.wm, p))
            xs.append((time.perf_counter() - t0) * 1000)
            s1 = counter.snapshot()
            nq.append(s1[1] - s0[1])
            ntx.append(s1[0] - s0[0])
        out["production"][qid] = {"ms": lib.stats(xs), "queries": max(nq), "transactions": max(ntx)}
        lib.log(qid, "production", out["production"][qid])
    # 3. the audit's query files, unchanged
    defined = set()
    audit_rows = {}
    for qid, sid, rname, params, fname in QS:
        L, _ = loaded[sid]
        db = L.wm.database
        if db not in defined:
            lib.define(drv, db, (AUD / "queries/functions.tql").read_text())
            defined.add(db)
        marks = {k: v.isoformat() for k, v in L.marks.items()}
        per = []
        for i, text in enumerate(parts_of(AUD / "queries" / fname, marks)):
            res, rows = timed_http(http, db, text, a.reps)
            per.append(res)
            audit_rows[(qid, i)] = rows
            lib.log(qid, f"audit part {i}", res)
        out["audit"][qid] = per
    # 4. decomposition of PI-10
    db = loaded["e2-m-length-1"][0].wm.database
    lib.define(drv, db, USED_SCHEMA)
    T = "2026-11-12T09:00:00Z"
    used = "used_m5"
    pieces = {
        "wm_members(mast-m5)": f'match $b isa particular, has wm-id "mast-m5"; let $m in wm_members($b, "w", "system", {K});',
        "used (schema copy)": f"match let $x in used_m5({T}); $x has wm-id $xid;",
        "pairs of used": PAIR_HEAD.format(used=used, t=T) + " select $xid, $yid;",
        "pairs + attributes and units": PAIR_HEAD.format(used=used, t=T) + PAIR_ATTRS + " select $xid, $yid;",
        "pairs + one condition negation": PAIR_HEAD.format(used=used, t=T) + PAIR_ATTRS + """
  not { rests-on (attestation: $x, record: $rx); $rx has condition $cn1;
        not { rests-on (attestation: $y, record: $ry); $ry has condition $cn2; $cn2 == $cn1; }; };
  select $xid, $yid;""",
        "attestations of has-quality (no functions)": 'match $c isa has-quality; $a isa attestation (content: $c); reduce $n = count;',
        "conditions rows": "match rests-on (attestation: $a, record: $r); $r has condition $cn; reduce $n = count;",
        "full PI-10 part 1 (schema used, audit logic)": audit_text_with_schema_used(AUD, T),
    }
    for name, text in pieces.items():
        res, rows = timed_http(http, db, text, a.reps)
        out["decomposition"][name] = res
        lib.log("PI-10 piece", name, res)
    exp = norm(audit_rows[("PI-10", 0)] or [], ["xid", "yid", "rel"])
    # 5. alternatives (tally library defined only now: the audit's query-local `deciding` must not meet a schema one)
    for d in {loaded[s][0].wm.database for s in loaded}:
        lib.define(drv, d, (HERE / "variants" / "audit.tql").read_text())
        lib.define(drv, d, (HERE / "variants" / "tally.tql").read_text())
    lib.define(drv, db, USED1)
    alts = {
        "N1 counts instead of nested negation": PAIR_HEAD.format(used="used_m5", t=T) + PAIR_ATTRS + PAIR_COUNTS,
        "N2 N1 + used on tally library": PAIR_HEAD.format(used="used1_m5", t=T) + PAIR_ATTRS + PAIR_COUNTS,
    }
    for name, text in alts.items():
        res, rows = timed_http(http, db, text, a.reps)
        res["correct_vs_audit"] = rows is not None and norm(rows, ["xid", "yid", "rel"]) == exp
        out["alternatives"][name] = res
        lib.log("PI-10", name, res)
    for name, u in (("N3 one row query + client pairs (used)", "used_m5"), ("N3b same on tally used1", "used1_m5")):
        text = f"""match let $x in {u}({T}); $x has wm-id $xid; $x isa attestation (content: $c);
            $c has lower $lo, has upper $up, has coverage-level $k; $c links (unit: $un); $un has wm-id $unit;
            try {{ rests-on (attestation: $x, record: $r); $r has condition $cn; }};
            select $xid, $lo, $up, $k, $unit, $cn;"""
        res, rows = timed_http(http, db, text, a.reps)
        res["correct_vs_audit"] = rows is not None and norm(client_pairs(rows), ["xid", "yid", "rel"]) == exp
        out["alternatives"][name] = res
        lib.log("PI-10", name, res)
    # PI-02d / PI-04b: the deciding part with identity members by the tally library
    cdb = loaded["e2-c-plant"][0].wm.database
    for qid, x_part, persp, T2 in (("PI-02d", ("existence", "existent", "o-trip"), "system", "2026-11-30T09:00:00Z"),
                                   ("PI-04b", None, "matcher", "2026-11-15T09:00:00Z")):
        if x_part:
            ctype, role, oid = x_part
            pat = f'$o isa particular, has wm-id "{oid}"; let $m in same_class1($o, $w, $p, {K}); $c isa {ctype} ({role}: $m);'
            pat0 = f'$o isa particular, has wm-id "{oid}"; let $m in wm_members($o, "w", "{persp}", {K}); $c isa {ctype} ({role}: $m);'
        else:
            pat = (f'$d isa event, has wm-id "a-spike"; $o isa particular, has wm-id "o-spike";'
                   f' let $m in same_class1($o, $w, $p, {K}); $c isa describes (description: $d, occurrence: $m);')
            pat0 = (f'$d isa event, has wm-id "a-spike"; $o isa particular, has wm-id "o-spike";'
                    f' let $m in wm_members($o, "w", "{persp}", {K}); $c isa describes (description: $d, occurrence: $m);')
        H = f'$w isa world, has wm-id "w"; $p isa social-object, has wm-id "{persp}";'
        variants = {
            "members only: wm_members": f"match {H} " + pat0.split("$c isa")[0] + " $m has wm-id $mid; select $mid;",
            "members only: same_class1": f"match {H} " + pat.split("$c isa")[0] + " $m has wm-id $mid; select $mid;",
            "deciding rows with same_class1 (tally library)":
                f"match {H} {pat} let $a, $v in deciding($c, $w, $p, {K}, {T2}); $a has wm-id $aid; select $aid, $v;",
        }
        members = {}
        for name, text in variants.items():
            res, rows = timed_http(http, cdb, text, a.reps)
            if rows is not None and "members only" in name:
                members[name] = norm(rows, ["mid"])
                if len(members) == 2:      # identity members: tally library vs the production-derived wm_members
                    res["same_members_as_wm_members"] = len(set(map(str, members.values()))) == 1
            if rows is not None and "deciding" in name:
                if audit_rows.get((qid, 0)) is None:
                    res["correct_vs_audit"] = "unchecked: the audit's part 0 did not answer (TL-P-1 panic)"
                else:
                    exp2 = norm(audit_rows[(qid, 0)], ["aid", "v"])
                    res["correct_vs_audit"] = norm(rows, ["aid", "v"]) == exp2
            out["alternatives"][f"{qid}: {name}"] = res
            lib.log(qid, name, res)
    (HERE / "data" / "rc_measure.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    for d in {loaded[s][0].wm.database for s in loaded}:
        lib.drop(drv, d)


def audit_text_with_schema_used(aud, t):
    """PI-10 part 1 with the query-local `used` removed (schema copy used_m5 instead); the rest verbatim."""
    text = (aud / "queries/PI-10-measurement-comparison.tql").read_text().split("\n# ---")[0]
    body = text[text.index("\nmatch\n") + 1:]
    return body.replace(f"used({t})", f"used_m5({t})")


def _main_watched():
    load0 = lib.load_average()
    with lib.MemWatch(every=2.0) as mem:
        main()
    lib.log(f"RUN-ENV load_start {load0} load_end {lib.load_average()} server_mem_start_mib {mem.start} "
            f"server_mem_peak_mib {mem.peak}")


if __name__ == "__main__":
    _main_watched()
