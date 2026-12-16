"""control.py: the same nesting with one call per function (no fan-out). If memory follows the number of calls
(1 per level here, about 3 per level in generic.py), this stays flat."""
import sys; from heaplib import *
N=int(sys.argv[1]); st=Study("control.jsonl")
s="define\nattribute n, value integer;\nentity item, owns n, plays link:a, plays link:b;\nrelation link, relates a, relates b;\nfun f0($x: item) -> { item }:\n  match link (a: $x, b: $y);\n  return { $y };\n"
for k in range(1,N+1): s+=f"fun f{k}($x: item) -> {{ item }}:\n  match let $y in f{k-1}($x);\n  return {{ $y }};\n"
st.load("g",s,"insert $a isa item, has n 1; $b isa item, has n 2; $c isa item, has n 3; link (a: $a, b: $b); link (a: $b, b: $c);"); st.rec("loaded, trimmed",trim=True)
for k in (1,3,5,7,9,12,N):
    r=st.q("g",f"match $x isa item, has n 1; let $y in f{k}($x); $y has n $n; select $n; distinct;"); st.rec(f"depth {k}",**r); st.rec("  trimmed",trim=True)
