"""same_answers.py: generic.py's functions and tabled.py's give the same answers for every start item and depth 1-8,
and the same as a direct evaluation of the definition in Python."""
from heaplib import *
st=Study("same-answers.jsonl"); D=open("generic-data.tql").read()
D=D[:-1].rstrip()+"; $d isa item, has n 4; link (a: $c, b: $d); link (a: $d, b: $b); link (a: $a, b: $c);"
E={(1,2),(2,3),(3,4),(4,2),(1,3)}
f=[{x:{b for a,b in E if a==x} for x in range(1,5)}]
for k in range(1,9): p=f[-1]; f.append({x:p[x]|{m for m in p[x] if x not in p[m]} for x in range(1,5)})
ok=n=0
for db,s in(("plain","generic-schema.tql"),("tabled","tabled-schema.tql")):
    st.load(db,open(s).read(),D)
    for k in range(1,9):
        for x in range(1,5):
            t,b=st.s.query(db,"read",f"match $x isa item, has n {x}; let $y in f{k}($x); $y has n $n; select $n; distinct;")
            got={r["n"]["value"] for r in rows(b)}; n+=1; ok+=got==f[k][x]
print(json.dumps({"comparisons":n,"equal":ok})); st.out.write(json.dumps({"comparisons":n,"equal":ok})+"\n")
