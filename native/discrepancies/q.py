"""Shared helper: the harness HTTP client, question texts and database names. Server: the disposable dev server."""
import json,sys,re,time,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent; N=str(HERE.parent); sys.path.insert(0,N+'/harness')
from typedb_http import Client, rows
B=json.load(open(N+'/results/build.json'))['scenarios']; M={q['id']:q for q in json.load(open(N+'/questions/manifest.json'))['questions']}
c=Client('http://127.0.0.1:8009',tx_timeout_ms=120000)
def parts(i):
    t=open(f"{N}/{M[i]['file']}").read()
    for n,iso in B[M[i]['fixture']]['marks'].items(): t=t.replace('{{mark:%s}}'%n,iso.replace('+00:00','Z'))
    return B[M[i]['fixture']]['database'],[p.strip() for p in t.split('\n# ---\n')]
def run(db,q,label,reps=3):
    try:
        st,b,ms=c.query(db,q); t=[]
        if st==200:
            for _ in range(reps): t.append(c.query(db,q)[2])
        print(label,st,f'first {ms:.0f} ms',[round(x) for x in t],json.dumps(rows(b) if st==200 else b,default=str)[:900],flush=True); return st
    except Exception as e: print(label,'DOWN',e,flush=True); raise SystemExit(3)

R={r["id"]:r for r in json.load(open(N+"/results/results.json"))["results"]}
