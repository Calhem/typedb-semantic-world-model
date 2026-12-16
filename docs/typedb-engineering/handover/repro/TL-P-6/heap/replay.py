import sys; from heaplib import *
H=sys.argv[1]; st=Study("replay.jsonl"); R=lambda p: open(f"{H}/repro/{p}").read()
S,D,Q=R("TL-P-5/schema.tql"),R("TL-P-5/data.tql"),R("TL-P-6/BR-01-part0.tql")
st.rec("start")
for c in range(3):
    st.load("h",S,D); st.rec(f"cycle {c+1}: loaded")
    st.rec(f"cycle {c+1}: first run", **st.q("h",Q)); st.rec(f"cycle {c+1}: 20 more runs", **st.q("h",Q,20))
    st.s.delete_database("h"); st.rec(f"cycle {c+1}: database deleted")
    time.sleep(3); st.rec(f"cycle {c+1}: deleted, after malloc_trim", trim=True)
