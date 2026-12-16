"""Does the differential test notice a wrong rule? Each mutant breaks one rule of the library on purpose; the test must
report differences for every one. A mutant that survives means the question set does not exercise that rule.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 \\
        uv run --offline python native/b1/harness/mutants.py"""
import json
import sys
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B1 / "harness"), str(B1), str(B1.parents[1]), str(B1.parents[1] / "src")]
import databases  # noqa: E402
import differential as DF  # noqa: E402
import stability  # noqa: E402

MUTANTS = {                                     # rule: (text, replacement, every occurrence?)
    "branch point hides later base records": ("$a has valid-from-earliest $s1; $s1 < $vl;", "$a has valid-from-earliest $s1;"),
    "knowledge limit of the inherited world": ("let $k1 in wm_tmin($k, $katv);", "$katv <= $katv; let $k1 = $k;"),
    "a later rejection undoes an acceptance": ("$r2 <= $kl; $r2 > $r; };\n      not { $acc3", "$r2 <= $kl; $r2 < $r; };\n      not { $acc3"),
    "a supersession needs the perspective's acceptance": ("let $ok = wm_accepted($n, $p, $kl); $ok == true;", "let $ok = wm_accepted($n, $p, $kl);"),
    "doubts never support": ('{ $st == "believes"; }', '{ $st == "believes"; } or { $st == "doubts"; } or { $st == "hypothesises"; }'),
    "half-open end": ("$t < $te; let $v = true;", "$t <= $te; let $v = true;"),
    "existence begins at creation": ("$a has valid-from-earliest $se2; $t < $se2; let $v = false;", "$a has valid-from-earliest $se2; $t < $se2; let $v = true;"),
    "a restart cancels an ended attestation": ("$n == 0; };\n  return { $a, $v, $d };", "$n >= 0; };\n  return { $a, $v, $d };"),
    "the nearest world wins": ("sort $d asc; limit 1;\n  match\n    { $np > 0; $nn == 0; let $j = \"holds\"; } or { $np == 0; $nn > 0; let $j = \"does-not-hold\"; } or\n    { $np > 0; $nn > 0; let $j = \"disputed\"; };\n  return { $j, $d, $r };",
                               "sort $d desc; limit 1;\n  match\n    { $np > 0; $nn == 0; let $j = \"holds\"; } or { $np == 0; $nn > 0; let $j = \"does-not-hold\"; } or\n    { $np > 0; $nn > 0; let $j = \"disputed\"; };\n  return { $j, $d, $r };"),
    "a conflict in a group blocks merging (ID-5)": ("let $n = wm_identity_conflicts($x, $w, $p, $k); $n == 0;", "let $n = wm_identity_conflicts($x, $w, $p, $k); $n >= 0;"),
    "identity is transitive": ("not { $m is $x; }; let $y in wm_same_established($m, $w, $p, $k);", "$m is $x; let $y in wm_same_established($m, $w, $p, $k);"),
    "one value per slot": ("$sn == 0; $sr > 0; let $s = \"conflict\";", "$sn == 0; $sr > 0; let $s = \"holds\";"),
    "a nearer world overrides a slot": ("$sn > 0; let $s = \"overridden\";", "$sn > 0; let $s = \"holds\";"),
    "attested constraints need to be established": ('match let $j, $d, $r in wm_decision($s, $w, $p, $k, $t); $j == "holds";', 'match let $j, $d, $r in wm_decision($s, $w, $p, $k, $t);'),
    "stipulation outranks testimony": ('$b == "stipulation"; let $rank = 2;', '$b == "stipulation"; let $rank = 0;'),
    "alternatives leave out superseded claims": ("let $s = wm_superseded($a, $w, $p, $k); $s == false;\n    let $v in", "let $s = wm_superseded($a, $w, $p, $k);\n    let $v in"),
}


def main():
    databases.guard()
    ids = (sys.argv[1] if len(sys.argv) > 1 else stability.FIXTURES + ",id-2,world-agents,e2-f-variant,org-authority").split(",")
    ids = [i for i in ids if any((B1.parents[1] / d / f"{i}.json").exists() for d in
           ("benchmark/e1/fixtures", "benchmark/e2/fixtures", "benchmark/e2s/fixtures", "native/fixtures"))]
    dbs, qs = stability.prepare(ids)
    c, real, out = stability.client(), DF.text_for, {}
    for name, (old, new) in {"(no change)": ("", ""), **MUTANTS}.items():
        hits, different, errors = 0, 0, 0
        for i in ids:
            text = real(dbs[i])
            hits += text.count(old) if old else 1
            DF.text_for = lambda x, t=text: t.replace(old, new) if old else t
            DF.install(c, dbs[i])
            n = DF.native(c, dbs[i])
            for q in qs[i]:
                try:
                    different += stability.wrong(n, q)
                except DF.QueryError:
                    errors += 1
        assert hits, f"mutant text not found: {name}"
        out[name] = {"noticed": different + errors > 0, "different": different, "errors": errors}
        print(name, out[name], flush=True)
    (B1 / "results/mutants.json").write_text(json.dumps({"fixtures": ids, "questions": sum(map(len, qs.values())), "mutants": out}, indent=1) + "\n")


if __name__ == "__main__":
    main()
