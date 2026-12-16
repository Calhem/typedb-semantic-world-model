"""CA-01, CA-02, PI-08 in full: each part staged (claims first, then one judgement function per claim), compared with
the production answer recorded by the harness."""
from pathlib import Path; sys_path=__import__('sys').path; sys_path.insert(0,str(Path(__file__).resolve().parent))
from q import *
def two(q,fn):
    k=q.index(f'  let {fn}'); e=q.index('select $xid')
    return q[:k]+"select $c, $xid, $eid, $w;\ndistinct;\nmatch\n"+q[k:e]+q[e:]
for i in ('CA-01','CA-02','PI-08'):
    db,p=parts(i); tot=0; res=[]
    occ=re.search(r'let \$xid, \$coid in wm_cause_occurrences\(\$o, (.*)\);',p[3])[1]
    p3=p[3][:p[3].index('  let $xid, $coid')]+f'  let $c, $l in wm_cause_claims($o, {occ});\nselect $w, $c; distinct;\nmatch\n  $c links (cause: $x); $x has wm-id $xid;\n  let $coid in wm_claim_cause_occurrences($c, {occ});\nselect $xid, $coid; distinct;'
    for q in (p[0],two(p[1],'$lab in'),two(p[2],'$app ='),p3):
        st,b,ms=c.query(db,q); ts=sorted(c.query(db,q)[2] for _ in range(3)) if st==200 else [0]
        if st!=200: print(i,st,json.dumps(b)[:300]); res.append([]); continue
        res.append(rows(b)); tot+=ts[1]
    lab={(r['xid'],r['eid']):r['lab'] for r in res[1]}; app={(r['xid'],r['eid']):{'true':True,'false':False,'null':None}[r['app']] for r in res[2]}
    ent=sorted([r['xid'],r['eid'],r['l'],r['level'],lab.get((r['xid'],r['eid'])),app.get((r['xid'],r['eid']))] for r in res[0])
    co=sorted([r['xid'],r['coid']] for r in res[3]); py=R[i]['python_answer']
    print(i,'entries',ent==sorted(py['entries']),'cause_occurrences',co==sorted(py['cause_occurrences']),f'sum of medians {tot:.0f} ms; production {R[i]["python"]["median_ms"]} ms; composed {R[i].get("native",{}).get("median_ms")}')
    if ent!=sorted(py['entries']): print(ent,py['entries'])
    if co!=sorted(py['cause_occurrences']): print(co,py['cause_occurrences'])
