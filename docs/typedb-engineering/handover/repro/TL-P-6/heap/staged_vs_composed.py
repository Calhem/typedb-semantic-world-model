"""staged_vs_composed.py HANDOVER: the same question, same data, same answer, in two formulations.
composed: one function call (wm_holds_answer), functions nested about 8 deep. staged: staged.tql, the same judgement as
pipeline stages that evaluate each attestation once. Memory is trimmed between steps, so anon_MB is what one run needs."""
import sys; from heaplib import *
H=sys.argv[1]; R=lambda p: open(p).read(); st=Study("staged-vs-composed.jsonl")
st.load("h",R(f"{H}/repro/TL-P-5/schema.tql"),R(f"{H}/repro/TL-P-5/data.tql")); d=st.q("h",R("staged-define.tql"),kind="schema"); assert "error" not in d,d
st.rec("loaded, trimmed",trim=True)
for name,f in(("staged","staged.tql"),("composed",f"{H}/repro/TL-P-6/BR-01-part0.tql")):
    for i in(1,2,3):
        s,b=st.s.query("h","read",R(f)); r=st.q("h",R(f)); st.rec(f"{name} run {i}",answer=str(rows(b))[:120],**r); st.rec("  trimmed",trim=True)
