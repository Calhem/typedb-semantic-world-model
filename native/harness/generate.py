"""Render the question files (native/questions/<id>.tql) and manifest.json from questions-source.json.

    python3 -I native/harness/generate.py        (from <repo>; standard library only)

This is templating of parameters into TypeQL text (world, perspective, knowledge time, valid time, content type,
role players): no semantics is computed here. Valid times `T<d>` become datetimes; knowledge times `@mark` stay as
`{{mark:<name>}}` placeholders that run_native.py substitutes from the build's recorded marks (constants). The
semantics is in native/functions/*.tql.

A question file holds one or more TypeQL queries separated by a line `# ---`; each is one HTTP round trip. The header
comments name the scenario, the function files to define and each part's meaning.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / "native"
NOW = "2999-01-01T00:00:00Z"
# Core roles per content type (benchmark/e2/author-pack/fixture-format.md "Content types and their roles"): used to
# state the omitted optional roles of an exact-content question (SD-CORE-1).
ROLES = {"existence": ["existent"], "located-at": ["located", "place"], "part-of": ["part", "whole"],
         "member-of": ["member", "group"], "classified-as": ["classified", "class", "context"],
         "has-quality": ["bearer", "quality", "value", "unit"], "same-as": ["same"],
         "describes": ["description", "occurrence"], "depends-on": ["dependent", "dependee", "kind"]}
PARTICULAR_KINDS = {"physical-object", "place", "occurrence", "information-object", "social-object", "person",
                    "organisation", "sample"}


def T(spec):
    day, _, hour = spec[1:].partition("h")
    return datetime(2026, 11, int(day), int(hour or 9), tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def K(p):
    a = p.get("as_of")
    return "{{mark:%s}}" % a[1:] if a else NOW


def kinds(fixture_id):
    for d in (ROOT / "benchmark/e2/fixtures", NATIVE / "fixtures"):
        f = d / f"{fixture_id}.json"
        if f.exists():
            fx = json.loads(f.read_text())
            break
    out = {}
    for s in fx["steps"]:
        if s.get("op") == "entity":
            out[s["id"]] = "particular" if s["kind"] in PARTICULAR_KINDS else "concept"
        elif s.get("op") in ("account", "record_event"):
            out[s["id"]] = "event"
        elif s.get("op") == "define_quality_kind":
            out[s.get("id") or s["name"]] = "concept"
        elif s.get("op") == "define_unit":
            out[s.get("id") or s["name"]] = "unit"
    return out


def head(q, parts):
    lines = [f"# {q['id']} ({q['area']}): {q['reader']}({json.dumps(q['params'])})",
             f"# scenario: {q['fixture']}", "# define: uswm-core.tql" + (" uswm-spatial.tql" if q["shape"] == "transform" else ""),
             f"# contract: {q['contract']}"]
    lines += [f"# part {i}: {d}" for i, d in enumerate(parts)]
    return "\n".join(lines) + "\n"


def content(q, kd, identity=True, c="$c"):
    """Pattern binding `$c` to the contents the question names exactly: each role player (any name of its identity
    class for particulars, unless the type is same-as: ID-1), no other core role (SD-CORE-1)."""
    p = q["params"]
    lines, binds, n = [], [], 0
    for role, val in p["roles"].items():
        for x in (val if isinstance(val, list) else [val]):
            n += 1
            kind = kd.get(x, "particular")
            if kind == "particular" and identity and p["type"] != "same-as":
                lines.append(f'$x{n} isa particular, has wm-id "{x}"; let $m{n} in wm_members($x{n}, $w, "{P(p)}", {K(p)});')
            elif kind == "particular":
                lines.append(f'$m{n} isa particular, has wm-id "{x}";')
            elif kind == "unit":
                lines.append(f'$m{n} isa unit, has wm-id "{x}";')
            elif kind == "event":
                lines.append(f'$m{n} isa event, has wm-id "{x}";')
            else:
                lines.append(f'$m{n} isa concept, has wm-id "{x}";')
            binds.append(f"{role}: $m{n}")
    lines.append(f"{c} isa {p['type']} ({', '.join(binds)});")
    for r in ROLES.get(p["type"], []):
        if r not in p["roles"]:
            lines.append(f"not {{ {c} links ({r}: $o_{r.replace('-', '_')}); }};")
    return "\n  ".join(lines)


def P(p):
    return p.get("perspective", "system")


def world(p):
    return f'$w isa world, has wm-id "{p["world"]}";'


def ctx(p, t=True):
    return f'$w, "{P(p)}", {K(p)}' + (f", {T(p['t'])}" if t else "")


def holds(q, kd):
    p = q["params"]
    pat = content(q, kd)
    parts = [
        f"""match
  {world(p)}
  {pat}
  let $s, $h in wm_holds_answer($c, {ctx(p)});
select $s, $h;
distinct;""",
        # NOT_YET_KNOWN: no content of that form at all. Counted in a pipeline stage rather than negated: a function
        # negated in the query that consumes it is the minimal TL-P-1 trigger (TypeDB handover).
        f"""match
  {world(p)}
  {pat}
reduce $n = count($c);
match $n == 0; let $s = "NOT_YET_KNOWN"; let $h = "null";
select $s, $h;""",
        f"""match
  {world(p)}
  {pat}
  let $aid, $v, $pol in wm_support($c, {ctx(p)});
select $aid, $v, $pol;
distinct;""",
        f"""match
  {world(p)}
  {pat}
  let $c2 in wm_class_of($c, {ctx(p, False)});
  $a isa attestation (content: $c2);
  let $alt = wm_alternative($a, {ctx(p)}); $alt == true;
  $a has wm-id $aid;
select $aid;
distinct;"""]
    return head(q, ["answer (status, holds) for an existing content: wm_holds_answer",
                    "NOT_YET_KNOWN when no content of that exact form exists at all (reduce count == 0)",
                    "support: the deciding attestations (polarity layer at the nearest depth), with polarity",
                    "alternatives: unreviewed, not superseded, with a verdict at t"]) + "\n# ---\n".join(parts) + "\n"


def value_at(q, kd):
    p = q["params"]
    assert (p["type"], p["key_role"], p["value_role"]) == ("located-at", "located", "place"), "one slot written"
    key = f'$x isa particular, has wm-id "{p["subject"]}";'
    parts = [
        f"""match
  {world(p)}
  {key}
  let $c, $v, $j in wm_located_values($x, {ctx(p)});
  $v has wm-id $vid;
  let $lab = wm_basis_label($c, {ctx(p)});
  let $aid, $pv, $pp in wm_support($c, {ctx(p)});
select $vid, $j, $lab, $aid;
distinct;""",
        f"""match
  {world(p)}
  {key}
  let $n = wm_located_conflicts($x, {ctx(p)}); $n > 0;
  let $flag = "DISPUTED";
select $flag;""",
        f"""match
  {world(p)}
  {key}
  let $m in wm_members($x, $w, "{P(p)}", {K(p)});
  $c isa located-at (located: $m);
  $a isa attestation (content: $c);
  let $alt = wm_alternative($a, {ctx(p)}); $alt == true;
  $a has wm-id $aid;
select $aid;
distinct;"""]
    return head(q, ["each value of the slot held or disputed at t after nearer-world override (wm_located_values), "
                    "with its class judgement, basis label and deciding attestations",
                    "a slot conflict (wm_located_conflicts > 0): DISPUTED", "alternatives"]) + "\n# ---\n".join(parts) + "\n"


def before(q, kd):
    p = q["params"]
    return head(q, ["before(a, b): wm_before_answer"]) + f"""match
  {world(p)}
  $da isa event, has wm-id "{p['a']}"; $db isa event, has wm-id "{p['b']}";
  let $s = wm_before_answer($da, $db, {ctx(p, False)});
select $s;
"""


def records(q, kd):
    p = q["params"]
    return head(q, ["every attestation visible from the world through its lineage (wm_seen)"]) + f"""match
  {world(p)}
  $a isa attestation, has wm-id $aid;
  let $d, $kl in wm_seen($a, $w, {K(p)});
select $aid;
distinct;
"""


def members(q, kd):
    p = q["params"]
    return head(q, ["the identity class of x (ID-2 to ID-9): wm_members"]) + f"""match
  {world(p)}
  $x isa particular, has wm-id "{p['x']}";
  let $m in wm_members($x, {ctx(p, False)});
  $m has wm-id $mid;
select $mid;
distinct;
"""


def parts(q, kd):
    p = q["params"]
    return head(q, ["transitive parts through established part-of links: wm_parts"]) + f"""match
  {world(p)}
  $x isa particular, has wm-id "{p['whole']}";
  let $y in wm_parts($x, {ctx(p)});
  $y has wm-id $yid;
select $yid;
distinct;
"""


def applicability(q, kd):
    p = q["params"]
    pat = content(q, kd, identity=False)
    return head(q, ["each visible attestation of the exact content with its applicability at t",
                    "every visible attestation of the content (those without a row in part 0 say nothing: None)"]) + f"""match
  {world(p)}
  {pat}
  $a isa attestation (content: $c), has wm-id $aid;
  let $d, $kl in wm_seen($a, $w, {K(p)});
  let $s in wm_applicability($a, {T(p['t'])});
select $aid, $s;
distinct;
# ---
match
  {world(p)}
  {pat}
  $a isa attestation (content: $c), has wm-id $aid;
  let $d, $kl in wm_seen($a, $w, {K(p)});
select $aid;
distinct;
"""


def evidence(q, kd):
    return holds(q, kd)


def causes(q, kd):
    p = q["params"]
    o = f'$o isa occurrence, has wm-id "{p["effect"]}";'
    claim = f"""  {world(p)}
  {o}
  let $c, $l in wm_cause_claims($o, {ctx(p)});
  $c links (cause: $x, effect: $e); $x has wm-id $xid; $e has wm-id $eid;"""
    parts = [f"""match
{claim}
  {{ $x isa occurrence; $e isa occurrence; let $level = "occurrence"; }} or
  {{ $x isa event; $e isa event; let $level = "description"; }} or
  {{ $x isa occurrence; $e isa event; let $level = "mixed"; }} or
  {{ $x isa event; $e isa occurrence; let $level = "mixed"; }};
select $xid, $eid, $l, $level;
distinct;""", f"""match
{claim}
  let $lab in wm_claim_label($c, {ctx(p, False)});
select $xid, $eid, $lab;
distinct;""", f"""match
{claim}
  let $app = wm_claim_applies($c, {ctx(p)});
select $xid, $eid, $app;
distinct;""", f"""match
  {world(p)}
  {o}
  let $xid, $coid in wm_cause_occurrences($o, {ctx(p)});
select $xid, $coid;
distinct;"""]
    return head(q, ["each causal claim about the occurrence (direct or lifted through established describes links): "
                    "cause, claim effect, lifted, level",
                    "each claim's judgement (timeless): wm_claim_label", "each claim's applies: wm_claim_applies",
                    "the cause occurrences of each claim"]) + "\n# ---\n".join(parts) + "\n"


def transform(q, kd):
    p = q["params"]
    return head(q, ["the composed transforms of the shortest judged chains (at most 3 edges): wm_tf_hops, wm_tf_path"]) + f"""match
  {world(p)}
  $s isa spatial-frame, has wm-id "{p['source']}"; $g isa spatial-frame, has wm-id "{p['target']}";
  let $h = wm_tf_hops($s, $g, {ctx(p)});
  let $qw, $qx, $qy, $qz, $tx, $ty, $tz, $n in wm_tf_path($s, $g, {ctx(p)}); $n == $h;
select $qw, $qx, $qy, $qz, $tx, $ty, $tz;
"""


def compare(q, kd):
    p = q["params"]
    used = f"""with fun used($t: datetime-tz) -> {{ attestation }}:
  match
    {world(p)} $b isa particular, has wm-id "{p['bearer']}"; $qk isa quality-kind, has wm-id "{p['quality']}";
    let $m in wm_members($b, $w, "{P(p)}", {K(p)});
    $c isa has-quality (bearer: $m, quality: $qk);
    $a isa attestation (content: $c), has polarity true;
    rests-on (attestation: $a, record: $r);
    let $d in wm_usable($a, $w, "{P(p)}", {K(p)});
    let $v in wm_verdict($a, $t); $v == true;
  return {{ $a }};"""
    tt = T(p["t"])
    return head(q, ["every compared pair (a < b by id) with its relation (closed-bound overlap, units, coverage, "
                    "conditions)", "the compared measurements with their SI ranges"]) + f"""{used}
match
  let $x in used({tt}); let $y in used({tt});
  $x has wm-id $xid; $y has wm-id $yid; $xid < $yid;
  $x isa attestation (content: $cx); $y isa attestation (content: $cy);
  $cx has lower $lx, has upper $ux, has coverage-level $kx;
  $cy has lower $ly, has upper $uy, has coverage-level $ky;
  $cx links (unit: $unx); $cy links (unit: $uny); $unx has wm-id $unxid; $uny has wm-id $unyid;
  {{ $unxid == $unyid; let $dk = $kx - $ky; $dk <= 0.000001; $dk >= -0.000001;
    not {{ rests-on (attestation: $x, record: $rx); $rx has condition $cn1;
          not {{ rests-on (attestation: $y, record: $ry); $ry has condition $cn2; $cn2 == $cn1; }}; }};
    not {{ rests-on (attestation: $y, record: $ry2); $ry2 has condition $cn3;
          not {{ rests-on (attestation: $x, record: $rx2); $rx2 has condition $cn4; $cn4 == $cn3; }}; }};
    {{ $lx <= $uy; $ly <= $ux; let $rel = "possibly compatible"; }} or
    {{ $ux < $ly; let $rel = "incompatible"; }} or {{ $uy < $lx; let $rel = "incompatible"; }}; }} or
  {{ $unxid == $unyid; let $dk3 = $kx - $ky; $dk3 <= 0.000001; $dk3 >= -0.000001;
    {{ rests-on (attestation: $x, record: $rx3); $rx3 has condition $cn5;
      not {{ rests-on (attestation: $y, record: $ry3); $ry3 has condition $cn6; $cn6 == $cn5; }}; }} or
    {{ rests-on (attestation: $y, record: $ry4); $ry4 has condition $cn7;
      not {{ rests-on (attestation: $x, record: $rx4); $rx4 has condition $cn8; $cn8 == $cn7; }}; }};
    let $rel = "incomparable: conditions"; }} or
  {{ $unxid != $unyid; let $rel = "incomparable: units"; }} or
  {{ $unxid == $unyid; let $dk2 = $kx - $ky; {{ $dk2 > 0.000001; }} or {{ $dk2 < -0.000001; }};
    let $rel = "incomparable: coverage levels"; }};
select $xid, $yid, $rel, $lx, $ux, $ly, $uy;
distinct;
# ---
{used}
match
  let $x in used({tt});
  $x has wm-id $xid; $x isa attestation (content: $c); $c has lower $lo, has upper $up;
select $xid, $lo, $up;
"""


SHAPES = {"holds": holds, "value_at": value_at, "before": before, "records": records, "members": members,
          "parts": parts, "applicability": applicability, "evidence": evidence, "causes": causes,
          "transform": transform, "compare": compare}


def group(q):
    """The server-lifetime group (native/README.md, F-2): compiled-plan memory is never returned, so each group runs on
    a fresh server process. One group per fixture and answer shape; each causes and parts question alone."""
    fam = {"evidence": "holds", "members": "identity", "records": "identity"}.get(q["shape"], q["shape"])
    return f"{q['fixture']}/{q['id'] if fam in ('causes', 'parts') else fam}"


def main():
    src = json.loads((NATIVE / "questions/questions-source.json").read_text())
    lib = "".join((NATIVE / "functions" / f).read_text() for f in ("uswm-core.tql", "uswm-spatial.tql"))
    defined = set(re.findall(r"^fun (\w+)\(", lib, re.M))
    calls = {f: set(re.findall(r"\b(wm_\w+)\(", body)) for f, body in
             re.findall(r"^fun (\w+)\(.*?\n(.*?)(?=^fun |\Z)", lib, re.M | re.S)}
    old = {}
    mpath = NATIVE / "questions/manifest.json"
    if mpath.exists():
        old = {q["id"]: q for q in json.loads(mpath.read_text())["questions"]}
    out = []
    for q in src["questions"]:
        kd = kinds(q["fixture"])
        text = SHAPES[q["shape"]](q, kd)
        f = NATIVE / "questions" / f"{q['id']}.tql"
        f.write_text(text)
        direct = sorted(set(re.findall(r"\b(wm_\w+)\(", text)) & defined)
        closure, todo = set(), list(direct)
        while todo:
            n = todo.pop()
            if n not in closure:
                closure.add(n)
                todo += sorted(calls.get(n, set()) & defined)
        rec = {**q, "file": f"questions/{q['id']}.tql", "functions": direct, "functions_closure": sorted(closure),
               "round_trips": text.count("\n# ---\n") + 1, "group": group(q)}
        for k in ("expected", "expected_source", "classification", "missing", "evidence"):    # hand-maintained fields survive
            if k in old.get(q["id"], {}):
                rec[k] = old[q["id"]][k]
        out.append(rec)
    mpath.write_text(json.dumps({"note": "Generated by native/harness/generate.py from questions-source.json; "
                                 "`expected`, `classification`, `missing` and `evidence` are maintained by hand "
                                 "(see README).", "questions": out}, indent=1) + "\n")
    print(len(out), "questions written")


if __name__ == "__main__":
    main()
