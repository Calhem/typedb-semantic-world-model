"""Ask every recorded question natively and compare with the production reader's recorded answer.

    python3 harness/differential.py [--source asked,judged,generated] [--limit N] [--skip-install] [--out NAME] [ID ...]

Compares status, holds, support, conflicts and alternatives exactly (the lists as sets: both sides sort them).
Standard library only; nothing from `worldmodel` is imported. Writes results/<NAME>.json."""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B1), str(B1.parent / "harness")]
import library  # noqa: E402
import native_holds  # noqa: E402
from typedb_http import Client, ServerDown, rows  # noqa: E402

HTTP = os.environ.get("NATIVE_HTTP", "http://127.0.0.1:8009")
FIELDS = ("status", "holds", "support", "conflicts", "alternatives")


class QueryError(Exception):
    pass


def text_for(x):
    return library.one_text(library.build([(a, tuple(b), v) for a, b, v in x["slots"]], x["modules"]))


def install(c, x):
    """Define the library; an earlier version is removed first, by the names the schema lists."""
    db, text = x["database"], text_for(x)
    st, schema = c.get(f"/v1/databases/{db}/schema")
    old = re.findall(r"^\s*fun (wm_\w+)\(", schema if isinstance(schema, str) else schema.decode(), re.M)
    if old:
        st, b, _ = c.query(db, "undefine " + " ".join(f"fun {n};" for n in old), "schema", True)
        assert st == 200, b
    st, b, ms = c.query(db, text, "schema", True)
    assert st == 200, (db, b)
    return ms


def native(c, x):
    def ask(text):
        st, b, _ = c.query(x["database"], text)
        if st != 200:
            raise QueryError((b.get("message") if isinstance(b, dict) else str(b))[:600])
        return rows(b)
    return native_holds.Native(ask, [tuple(s) for s in x["slots"]])


def params(q):
    at = lambda s: datetime.fromisoformat(s) if s else None      # noqa: E731
    return q["world"], q["type"], q["roles"], at(q["t"]), at(q["as_of"]), q["perspective"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--source", default="asked,judged,generated")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--skip-install", action="store_true")
    ap.add_argument("--out", default="differential")
    a = ap.parse_args()
    dbs = json.loads((B1 / "results/databases.json").read_text())
    c = Client(HTTP, timeout=120, tx_timeout_ms=60000)
    total, bad, errors, times, per = 0, [], [], [], {}
    for i, x in dbs.items():
        f = B1 / f"results/questions/{i}.json"
        if (a.ids and i not in a.ids) or not f.exists():
            continue
        if not a.skip_install:
            install(c, x)
        n = native(c, x)
        n0, b0, t0 = total, len(bad), time.perf_counter()
        for q in [q for q in json.loads(f.read_text()) if q["source"] in a.source.split(",") and "answer" in q][:a.limit]:
            total += 1
            s = time.perf_counter()
            try:
                got = n.holds(*params(q))
            except ServerDown as e:
                raise SystemExit(f"server down on {i}: {json.dumps(q)}\n{e}")
            except (QueryError, native_holds.Unsupported) as e:
                errors.append({"fixture": i, "question": q, "error": f"{type(e).__name__}: {e}"})
                continue
            times.append((time.perf_counter() - s) * 1000)
            diff = {k: [got[k], q["answer"][k]] for k in FIELDS if got[k] != q["answer"][k]}
            if diff:
                bad.append({"fixture": i, "question": {k: v for k, v in q.items() if k != "answer"}, "native_vs_python": diff})
        per[i] = {"questions": total - n0, "errors": sum(e["fixture"] == i for e in errors), "different": len(bad) - b0, "seconds": round(time.perf_counter() - t0, 1)}
        print(i, per[i], flush=True)
    times.sort()
    pct = lambda p: round(times[int(p * (len(times) - 1))], 1) if times else None      # noqa: E731
    summary = {"questions": total, "equal": total - len(bad) - len(errors), "different": len(bad), "errors": len(errors),
               "ms": {"p50": pct(.5), "p95": pct(.95), "max": pct(1)}}
    print(json.dumps(summary))
    (B1 / f"results/{a.out}.json").write_text(json.dumps({"summary": summary, "ms": [round(t, 1) for t in times], "fixtures": per, "different": bad, "errors": errors}, indent=1) + "\n")
    return bool(bad or errors)


if __name__ == "__main__":
    sys.exit(main())
