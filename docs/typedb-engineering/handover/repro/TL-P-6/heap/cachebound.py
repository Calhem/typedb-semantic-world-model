"""cachebound.py HANDOVER N: N structurally different plans of the same size (9 extra expressions, each + or *), past
the cache sizes in the engine source (parse 200, translation 200, executable plans 100). Live heap shows whether the
caches stop growing. Then: the schema is changed (clears the caches) and, last, the database is deleted."""
import sys; from heaplib import *
H, N = sys.argv[1], int(sys.argv[2]); R=lambda p: open(f"{H}/repro/{p}").read(); st=Study("cachebound.jsonl")
Q=R("TL-P-6/BR-01-part0.tql"); st.load("h",R("TL-P-5/schema.tql"),R("TL-P-5/data.tql")); st.rec("loaded",trim=True)
for i in range(N):
    x="".join(f" let $k{j} = 3 {'*' if i>>j&1 else '+'} 2;" for j in range(9))
    r=st.q("h",Q.replace("select $s, $h;",x+"\nselect $s, $h;"))
    if "error" in r: st.rec(f"plan {i+1}",**r); break
    if (i+1)%20==0 or i==0: st.rec(f"plan {i+1}",**r)
st.rec("schema change",**st.q("h","define fun zz($x: world) -> integer: match $x isa world; return count($x);",kind="schema"))
st.s.delete_database("h"); time.sleep(3); st.rec("database deleted",trim=True)
