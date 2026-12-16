"""Staged form of holds(): status and truth value computed entirely in TypeQL, each attestation judged once.

    python3 staged.py [QUESTION-ID ...]

Stages: contents of the class (question head, identity through wm_members) -> visible, usable attestations with a
verdict -> restart rule -> counts per world depth -> nearest depth only -> status. Slot questions (located-at) add the
declared-slot conflict check. When no attestation decides, a second query (wm_recorded) separates UNKNOWN from
NOT_YET_KNOWN. The only client step is choosing whether to send that second query. Compared with the production
answer recorded by the harness: status and truth value. NOT compared here: support, alternatives, evidence."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from q import *
LIB = '''define
fun wm_s_restart($a: attestation, $v: boolean, $w: world, $p: string, $k: datetime-tz, $t: datetime-tz) -> integer:
  match
    $v == false; $a isa attestation (content: $c), has polarity true, has valid-to-latest $el;
    let $c2 in wm_class_of($c, $w, $p, $k);
    $b isa attestation (content: $c2), has polarity true, has valid-from-earliest $rse, has valid-from-latest $rsl;
    $rse >= $el; $rsl <= $t;
    let $d in wm_usable($b, $w, $p, $k); let $bv in wm_verdict($b, $t);
  return count($b);'''
STAGES = '''select $w, $c; distinct;
match
  let $cw, $d, $vl, $kl in wm_chain($w, {k});
  $a isa attestation (content: $c, context: $cw), has recorded-at $r, has stance $st, has basis $bs; $r <= $kl;
  {{ $st == "asserts"; }} or {{ $st == "believes"; }} or {{ $st == "stipulates"; }};
  {{ not {{ $a has valid-from-earliest $s0; }}; }} or {{ $a has valid-from-earliest $s1; $s1 < $vl; }};
  let $acc = wm_accepted($a, "{p}", $kl); $acc == true;
  let $sup = wm_superseded($a, $w, "{p}", {k}); $sup == false;
  let $v in wm_verdict($a, {t});
select $w, $a, $d, $v, $bs; distinct;
match
  let $nr = wm_s_restart($a, $v, $w, "{p}", {k}, {t}); $nr == 0;
  {{ $v == true; let $pos = 1; let $neg = 0; }} or {{ $v == false; let $pos = 0; let $neg = 1; }};
  {{ $bs == "stipulation"; let $isst = 1; let $isas = 0; }} or
  {{ $bs == "testimony"; let $isst = 0; let $isas = 1; }} or {{ $bs == "observation"; let $isst = 0; let $isas = 1; }} or
  {{ $bs != "stipulation"; $bs != "testimony"; $bs != "observation"; let $isst = 0; let $isas = 0; }};
select $a, $d, $pos, $neg, $isst, $isas; distinct;
reduce $np = sum($pos), $nn = sum($neg), $ns = sum($isst), $na = sum($isas) groupby $d;
sort $d asc; limit 1;
match
  {{ $np > 0; $nn > 0; let $s = "DISPUTED"; let $h = "null"; }} or
  {{ $np > 0; $nn == 0; let $h = "true"; {label} }} or
  {{ $np == 0; $nn > 0; let $h = "false"; {label2} }};
select $s, $h;'''
LAB = '{{ $ns > 0; let $s = "STIPULATED"; }} or {{ $ns == 0; $na > 0; let $s = "ASSERTED"; }} or {{ $ns == 0; $na == 0; let $s = "INFERRED"; }};'
SLOT = '''
match
  $sw isa world, has wm-id "w"; $sx isa particular, has wm-id "{x}";
  let $nc = wm_located_conflicts($sx, $sw, "{p}", {k}, {t});
  {{ $h == "true"; $nc > 0; let $s2 = "DISPUTED"; let $h2 = "null"; }} or
  {{ $h == "true"; $nc == 0; let $s2 = $s; let $h2 = "true"; }} or {{ $h != "true"; let $s2 = $s; let $h2 = $h; }};
select $s2, $h2;'''
def build(i):
    db, p = parts(i); src = p[0]
    per, k, t = re.search(r'wm_holds_answer\(\$c, \$w, "([^"]+)", (\S+), (\S+)\);', src).groups()
    head = src[re.search(r'^match$', src, re.M).start():src.index('  let $s, $h in')]
    f = dict(p=per, k=k, t=t); q = head + STAGES.replace('{label}', LAB).replace('{label2}', LAB).format(**f)
    if 'isa located-at' in head: q += SLOT.format(x=re.search(r'\$x1 isa \w+, has wm-id "([^"]+)"', head)[1], **f)
    return db, q, head + f'  let $rec = wm_recorded($c, $w, "{per}", {k}); $rec == true;\nselect $rec; distinct;'
def main():
    ids = [i for i in M if 'wm_holds_answer' in M[i]['functions'] and 'holds' in R[i].get('python_answer', {}) and (len(sys.argv) < 2 or i in sys.argv[1:])]
    done = set(); res = []
    for i in ids:
        db, q, rec = build(i)
        if db not in done: c.query(db, 'undefine fun wm_s_restart;', 'schema', True); st, b, _ = c.query(db, LIB, 'schema', True); assert st == 200, b; done.add(db)
        def ask():
            st, b, ms = c.query(db, q); assert st == 200, (i, json.dumps(b)[:600]); rw = rows(b); trips = 1
            if rw: s, h = list((rw[0].get('s2') or rw[0]['s'], rw[0].get('h2') or rw[0]['h']))
            else: st, b2, m2 = c.query(db, rec); assert st == 200; ms += m2; trips = 2; s, h = ('UNKNOWN' if rows(b2) else 'NOT_YET_KNOWN', 'null')
            return s, h, ms, trips
        s, h, first, trips = ask(); reps = [ask() for _ in range(10)]; ts = sorted(x[2] for x in reps); py = R[i]['python_answer']
        want = (py['status'], {True: 'true', False: 'false', None: 'null'}[py['holds']]); same = all(x[:2] == (s, h) for x in reps)
        res.append(dict(id=i, native=[s, h], production=list(want), equal=(s, h) == want, stable=same, round_trips=trips, first_ms=round(first, 1),
                        p50_ms=round(statistics.median(ts), 1), max_ms=round(ts[-1], 1), composed_part0_ms=None, production_p50_ms=R[i]['python']['median_ms']))
        print(json.dumps(res[-1]), flush=True)
    print(sum(x['equal'] for x in res), 'of', len(res), 'equal (status and truth value)')
    if len(sys.argv) < 2: (HERE / 'staged-results.json').write_text(json.dumps(res, indent=1) + '\n')
if __name__ == '__main__': main()
