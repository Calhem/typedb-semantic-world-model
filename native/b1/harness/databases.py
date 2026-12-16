"""Load every fixture of E1, E2, e2s and the lineage reference world into disposable `b1-*` databases on an
experimental server, with the unchanged evaluation loader. Writes results/databases.json.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 uv run --offline python native/b1/harness/databases.py [ID ...]

Refuses the retained server. The fixtures are read only; nothing here is on the native query path."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
OUT = ROOT / "native/b1/results/databases.json"
PREFIX = "b1-"


def guard():
    addr = os.environ.get("WM_TYPEDB_ADDRESS", "")
    if not addr or addr.endswith(":1735"):
        raise SystemExit("set WM_TYPEDB_ADDRESS to an experimental server (never 1735, the retained one)")


def main():
    guard()
    import evaluation.loader as loader
    loader.PREFIX = PREFIX
    drop = "--drop" in sys.argv                 # only delete: an open database costs the server about 9 MB
    want = set(sys.argv[1:]) - {"--drop"}
    drv = loader.connect()
    out = json.loads(OUT.read_text()) if OUT.exists() and want else {}
    fixtures = [(s, p) for s, d in (("e1", "benchmark/e1/fixtures"), ("e2", "benchmark/e2/fixtures"),
                                    ("e2s", "benchmark/e2s/fixtures"), ("nx", "native/fixtures"))
                for p in sorted((ROOT / d).glob("*.json"))]
    for db in list(drv.databases.all()):
        if db.name.startswith(PREFIX) and (not want or any(db.name.startswith(f"{PREFIX}{i}-") for i in want)):
            db.delete()
    if drop:
        return
    for suite, p in fixtures:
        fx = json.loads(p.read_text())
        if want and fx["id"] not in want:
            continue
        t0 = time.perf_counter()
        L = loader.load(fx, driver=drv)
        out[fx["id"]] = {"suite": suite, "database": L.wm.database, "modules": sorted(L.wm.modules()),
                         "slots": [[p_, list(k), v] for p_, cs in sorted(L.wm.slots().items()) for k, v in cs],
                         "marks": {k: v.isoformat() for k, v in L.marks.items()}, "written": L.written, "contents": L.contents,
                         "load_s": round(time.perf_counter() - t0, 1)}
        print(suite, fx["id"], L.wm.database, out[fx["id"]]["load_s"], flush=True)
        OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
