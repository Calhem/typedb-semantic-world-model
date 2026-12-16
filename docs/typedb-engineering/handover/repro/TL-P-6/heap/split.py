"""split.py HANDOVER: is the transient memory used by compiling or by running the query? After each step free memory is
returned to the OS (malloc_trim), so `anon` right after a query shows what that run alone needed at its peak."""
import sys; from heaplib import *
H=sys.argv[1]; R=lambda p: open(f"{H}/repro/{p}").read(); st=Study("split.jsonl")
Q=R("TL-P-6/BR-01-part0.tql"); st.load("h",R("TL-P-5/schema.tql"),R("TL-P-5/data.tql")); st.rec("loaded, trimmed",trim=True)
for lab in ("first run (compiles and runs)","second run (plan cached)","third run (plan cached)"):
    r=st.q("h",Q); st.rec(lab,**r); st.rec("  trimmed",trim=True)
