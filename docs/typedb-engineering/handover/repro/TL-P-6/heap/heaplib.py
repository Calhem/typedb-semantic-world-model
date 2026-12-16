import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, rows  # noqa
DOCKER = os.environ.get("DOCKER", "docker"); NAME = os.environ.get("HEAP_CONTAINER", "wm-e3-heap")
URL = os.environ.get("HEAP_URL", "http://127.0.0.1:8010")
MB = 2 ** 20
def heap(trim=False):
    cmd = ("unset LD_PRELOAD; rm -f /tmp/heap.out; touch /tmp/heap.%s; i=0; while [ ! -f /tmp/heap.out ] && [ $i -lt 100 ]; "
           "do sleep 0.1; i=$((i+1)); done; cat /tmp/heap.out; grep '^anon ' /sys/fs/cgroup/memory.stat") % ("trim" if trim else "stat")
    o = subprocess.run([DOCKER, "exec", NAME, "sh", "-c", cmd], capture_output=True, text=True).stdout
    r = {}
    for line in o.splitlines():
        p = line.split()
        if p[0] == "anon": r["anon_MB"] = round(int(p[1]) / MB, 1)
        else:
            d = dict(x.split("=") for x in p[1:]); r["live_MB"] = round(int(d["in_use"]) / MB, 1); r["free_kept_MB"] = round(int(d["free_kept"]) / MB, 1)
    return r
class Study:
    def __init__(self, out):
        self.s = Server(URL, timeout=600); assert self.s.wait_ready(60); self.out = open(out, "a")
    def rec(self, step, trim=False, **kw):
        r = {"step": step, **kw, **heap(trim)}; r["time"] = time.strftime("%H:%M:%S", time.gmtime())
        print(json.dumps(r), flush=True); self.out.write(json.dumps(r) + "\n"); self.out.flush(); return r
    def load(self, db, schema, data):
        if db in (self.s.databases() or []): self.s.delete_database(db)
        for _ in range(10):
            st, b = self.s.create_database(db)
            if st == 200: break
            time.sleep(1)
        for kind, text in (("schema", schema), ("write", data)):
            st, b = self.s.query(db, kind, text, commit=True); assert st == 200, (kind, st, b[:400])
    def q(self, db, text, n=1, kind="read"):
        t = []
        for _ in range(n):
            t0 = time.perf_counter(); st, b = self.s.query(db, kind, text, commit=True if kind != "read" else None)
            t.append(round((time.perf_counter() - t0) * 1000, 1))
            if st != 200: return {"error": f"{st} {b[:200]}", "ms_first": t[0]}
        return {"rows": len(rows(b)) if kind == "read" else None, "ms_first": t[0], "ms_last": t[-1], "n": n}
