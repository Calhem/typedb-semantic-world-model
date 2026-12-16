"""make_library.py OUTDIR: the experimental "shared" library, generated from native/functions/ in two steps.
1. Two semantic gaps of the harness library are closed (ST-13, PI-09).
2. wrap.py makes the listed stream functions recursive by a redundant branch, so that TypeDB 3.14.1 shares their calls
   (TL-P-9). This second step changes no answer and is a workaround, not an intended design."""
import subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; SRC = HERE.parents[1] / "functions"; OUT = Path(sys.argv[1])
WRAP = "wm_usable wm_class_of wm_items wm_kept wm_deciding wm_members wm_link_judged wm_same_established wm_judged wm_located_judged wm_located_values wm_described wm_cause_claims wm_involved wm_involved_judged wm_accounts".split()
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a); return s.replace(a, b)
core = (SRC / "uswm-core.tql").read_text()
core = once(core, '{ $nt > 0; $nf == 0; let $s2 = wm_basis_label($c, $w, $p, $k, $t); let $s = $s2; let $h = "true"; } or',
  '{ $nt > 0; $nf == 0; let $q1 = wm_content_conflicts($c, $w, $p, $k, $t); $q1 == 0;\n'
  '      let $s2 = wm_basis_label($c, $w, $p, $k, $t); let $s = $s2; let $h = "true"; } or\n'
  '    { $nt > 0; $nf == 0; let $q2 = wm_content_conflicts($c, $w, $p, $k, $t); $q2 > 0; let $s = "DISPUTED"; let $h = "null"; } or')
core += '''
# wm_content_conflicts($c, ...) -> integer: more than 0 when $c is a value of a declared slot whose values conflict at
# $t (model.py _conflicts). Only the slot the fixtures declare (located-at) is written out here. The second branch is
# required: without it TypeDB 3.14.1 narrows $c to located-at and drops every other content in the caller (TL-P-10).
fun wm_content_conflicts($c: proposition, $w: world, $p: string, $k: datetime-tz, $t: datetime-tz) -> integer:
  match
    { $c isa located-at (located: $x); let $n1 = wm_located_conflicts($x, $w, $p, $k, $t); let $n = $n1; } or
    { not { $c isa located-at; }; let $n = 0; };
  return max($n);
'''
sp = (SRC / "uswm-spatial.tql").read_text()
sp = once(sp, 'let $j in wm_judged($c, $w, $p, $k, $t); $j == "holds";',
  'let $j in wm_judged($c, $w, $p, $k, $t); $j == "holds";\n    let $own = wm_tf_own($c, $w, $p, $k, $t); $own > 0;')
sp += '''
# wm_tf_own($c, ...) -> integer: usable attestations of exactly this content (these parameters) that hold at $t.
# 0 for the old parameters of a corrected edge (PI-09).
fun wm_tf_own($c: frame-transform, $w: world, $p: string, $k: datetime-tz, $t: datetime-tz) -> integer:
  match $a isa attestation (content: $c); let $d, $v in wm_tf_own_rows($a, $w, $p, $k, $t); $v == true;
  return count($a);
fun wm_tf_own_rows($a: attestation, $w: world, $p: string, $k: datetime-tz, $t: datetime-tz) -> { integer, boolean }:
  match let $d in wm_usable($a, $w, $p, $k); let $v in wm_verdict($a, $t);
  return { $d, $v };
'''
OUT.mkdir(parents=True, exist_ok=True)
for name, text, fns in (("uswm-core.tql", core, WRAP), ("uswm-spatial.tql", sp, ["wm_tf_edge"])):
    with tempfile.NamedTemporaryFile("w", suffix=".tql") as f:
        f.write(text); f.flush(); subprocess.run([sys.executable, "-I", str(HERE / "wrap.py"), f.name, str(OUT / name), *fns], check=True)
