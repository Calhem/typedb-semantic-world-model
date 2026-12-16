import sys; from heaplib import *
H=sys.argv[1]; R=lambda p: open(p).read(); st=Study("shared.jsonl"); Q=R(f"{H}/repro/TL-P-6/BR-01-part0.tql")
for name,s in(("composed",f"{H}/repro/TL-P-5/schema.tql"),("composed, shared","shared-schema.tql")):
    st.load("h",R(s),R(f"{H}/repro/TL-P-5/data.tql")); st.rec("loaded, trimmed",trim=True)
    for i in(1,2,3):
        r=st.q("h",Q); x=st.s.query("h","read",Q)[1]; st.rec(f"{name} run {i}",answer=[[c["value"] for c in y.values()] for y in rows(x)] if "error" not in r else None,**r); st.rec("  trimmed",trim=True)
