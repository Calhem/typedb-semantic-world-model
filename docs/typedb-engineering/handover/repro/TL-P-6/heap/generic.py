"""generic.py: a generic schema with no application content. Function f<k> calls f<k-1> in three places (one of them
negated); the database holds three items and two links. Memory and time are measured per nesting depth, trimming
between steps, for the first run and for the cached run."""
import sys; from heaplib import *
def schema(n):
    s="define\nattribute n, value integer;\nentity item, owns n, plays link:a, plays link:b;\nrelation link, relates a, relates b;\nfun f0($x: item) -> { item }:\n  match link (a: $x, b: $y);\n  return { $y };\n"
    for k in range(1,n+1):
        s+=f"fun f{k}($x: item) -> {{ item }}:\n  match {{ let $y in f{k-1}($x); }} or {{ let $m in f{k-1}($x); not {{ let $z in f{k-1}($m); $z is $x; }}; $y is $m; }};\n  return {{ $y }};\n"
    return s
DATA="insert $a isa item, has n 1; $b isa item, has n 2; $c isa item, has n 3; link (a: $a, b: $b); link (a: $b, b: $c);"
N=int(sys.argv[1]); st=Study("generic.jsonl")
open("generic-schema.tql","w").write(schema(N)); open("generic-data.tql","w").write(DATA)
st.load("g",schema(N),DATA); st.rec("loaded, trimmed",trim=True)
for k in range(1,N+1):
    q=f"match $x isa item, has n 1; let $y in f{k}($x); $y has n $n; select $n; distinct;"
    for lab in("first","cached"):
        r=st.q("g",q); st.rec(f"depth {k} {lab}",**r); st.rec("  trimmed",trim=True)
        if "error" in r: sys.exit()
