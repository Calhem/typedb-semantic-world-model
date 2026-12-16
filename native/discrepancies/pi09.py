"""PI-09 as a staged query: one hop per pipeline stage, each edge judged once, its parameters taken only from content
that itself has a usable, holding attestation (wm_tf_own). Hops are tried 1, 2, 3: the first that answers is the shortest chain."""
from pathlib import Path; sys_path=__import__('sys').path; sys_path.insert(0,str(Path(__file__).resolve().parent))
from q import *
db,p=parts('PI-09'); st,b,ms=c.query(db,(HERE/'pi09-lib.tql').read_text(),'schema',True); print('define',st)  # 400 when already defined
A='$w, "system", 2999-01-01T00:00:00Z, 2026-11-05T09:00:00Z'
V=lambda n:', '.join(f'${x}{n}' for x in('qw','qx','qy','qz','tx','ty','tz'))
def hops(n,edge='wm_tf_edge2'):
    q='match\n  $w isa world, has wm-id "w"; $f0 isa spatial-frame, has wm-id "fr-carriage"; $goal isa spatial-frame, has wm-id "fr-hall";\n'
    q+=f'  let $f1, {V("a1")} in {edge}($f0, {A});\nselect $w, $goal, $f0, $f1, {V("a1")}; distinct;\n'
    for i in range(2,n+1):
        back=''.join(f' not {{ $f{i} is $f{j}; }};' for j in range(i-1))
        q+=f'match\n  let $f{i}, {V(f"e{i}")} in {edge}($f{i-1}, {A});{back}\n  let {V(f"a{i}")} = wm_tf_mul({V(f"e{i}")}, {V(f"a{i-1}")});\nselect $w, $goal, '+', '.join(f'$f{j}' for j in range(i+1))+f', {V(f"a{i}")}; distinct;\n'
    return q+f'match $f{n} is $goal;\nselect {V(f"a{n}")}; distinct;'
print('production:',R['PI-09']['python_answer'])
for n in (1,2,3): run(db,hops(n),f'{n} hop(s)',3)
for n in (1,2,3): run(db,hops(n,'wm_tf_edge'),f'{n} hop(s), old edge',1)
