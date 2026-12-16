"""tabled.py N: the functions of generic.py plus one redundant self-recursive branch (`or { let $y in f<k>($x); }`),
which adds no answers but makes each function recursive. If the engine shares results of recursive (tabled) calls and
not of ordinary ones, the growth seen in generic.py disappears while the answers stay the same."""
import sys; from heaplib import *
N=int(sys.argv[1]); st=Study("tabled.jsonl")
s="define\nattribute n, value integer;\nentity item, owns n, plays link:a, plays link:b;\nrelation link, relates a, relates b;\nfun f0($x: item) -> { item }:\n  match link (a: $x, b: $y);\n  return { $y };\n"
for k in range(1,N+1):
    s+=f"fun f{k}($x: item) -> {{ item }}:\n  match {{ let $y in f{k-1}($x); }} or {{ let $m in f{k-1}($x); not {{ let $z in f{k-1}($m); $z is $x; }}; $y is $m; }} or {{ let $y in f{k}($x); }};\n  return {{ $y }};\n"
open("tabled-schema.tql","w").write(s)
st.load("g",s,open("generic-data.tql").read()); st.rec("loaded, trimmed",trim=True)
for k in range(1,N+1):
    q=f"match $x isa item, has n 1; let $y in f{k}($x); $y has n $n; select $n; distinct;"
    for lab in("first","cached"):
        r=st.q("g",q); st.rec(f"depth {k} {lab}",**r); st.rec("  trimmed",trim=True)
        if "error" in r: sys.exit()
