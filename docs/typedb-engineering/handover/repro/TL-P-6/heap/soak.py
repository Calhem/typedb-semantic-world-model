"""soak.py HANDOVER OUT MODE N: repeat one action N times on one database and record live and kept memory.
  recompile: commit one trivial function (clears the plan cache), then run the query -> a fresh compilation each time
  repeat:    run the cached query 50 times
  shapes:    run a structurally different query each time (k extra assignments), never the same plan twice
  parallel:  clear the plan cache, then 8 clients compile 8 different plans at the same time
  dbcycle:   create + load + query + delete a database"""
import sys; from heaplib import *
H, OUT, MODE, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
R = lambda p: open(f"{H}/repro/{p}").read()
S, D, Q = R("TL-P-5/schema.tql"), R("TL-P-5/data.tql"), R("TL-P-6/BR-01-part0.tql")
st = Study(OUT); st.rec("start", mode=MODE)
if MODE != "dbcycle": st.load("h", S, D); st.rec("loaded", **st.q("h", Q))
try:
    for i in range(1, N + 1):
        if MODE == "recompile":
            e = st.q("h", f"define fun zz_{i}($x: world) -> integer: match $x isa world; return count($x);", kind="schema"); r = st.q("h", Q); r["define"] = e.get("error")
        elif MODE == "repeat": r = st.q("h", Q, 50)
        elif MODE == "shapes":
            extra = "".join(f" let $k{j} = {j};" for j in range(i))      # i extra assignments: a new plan each time
            r = st.q("h", Q.replace("select $s, $h;", extra + "\nselect $s, $h;"))
        elif MODE == "parallel":      # 8 clients compile 8 different plans at once, after the plan cache is cleared
            import threading
            e = st.q("h", f"define fun zz_{i}($x: world) -> integer: match $x isa world; return count($x);", kind="schema")
            res = []
            def one(j):
                s2 = Study(OUT); extra = "".join(f" let $k{m} = {m};" for m in range(j))
                res.append(s2.q("h", Q.replace("select $s, $h;", extra + "\nselect $s, $h;")))
            th = [threading.Thread(target=one, args=(j,)) for j in range(8)]
            [t.start() for t in th]; [t.join() for t in th]
            r = {"ok": sum("error" not in x for x in res), "ms_first": max(x["ms_first"] for x in res)}
        else:
            st.load("c", S, D); r = st.q("c", Q); st.s.delete_database("c")
        st.rec(f"{MODE} {i}", **r)
except Exception as e:  # server died
    o = subprocess.run([DOCKER, "inspect", NAME, "--format", "{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}"], capture_output=True, text=True).stdout.strip()
    print(json.dumps({"step": "DIED", "at": i, "state": o, "error": str(e)[:100]})); sys.exit(2)
st.rec("end, after malloc_trim", trim=True)
