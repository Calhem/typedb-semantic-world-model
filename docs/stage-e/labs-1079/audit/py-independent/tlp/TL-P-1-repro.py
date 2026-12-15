"""TL-P-1 reproduction: a TypeDB 3.14.1 server panic ("internal error: entered unreachable code" at
executor/instruction/checker.rs:485:83) from a read query. Standard library only; HTTP API.

    WM_E3A_HTTP=http://127.0.0.1:18006 python3 -I TL-P-1-repro.py [standalone|fixture]

RUN ONLY AGAINST A DISPOSABLE SERVER: the panic terminates the server process.
standalone: creates database wm-e3a-perf-tlp1 with a five-line schema, runs a control query then the trigger, and
            reports whether the server answered; deletes the database if the server survives.
fixture:    runs the minimised USWM form (bisect/e3-basis.tql) against the pilot's e2-x-core-1 database (manifest.json),
            which needs `functions.tql` defined there.
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("WM_E3A_HTTP", "http://127.0.0.1:18006")
DB = "wm-e3a-perf-tlp1"

SCHEMA = """define
attribute code, value string; attribute kind, value string; attribute flag, value boolean;
entity item, owns code, owns kind, owns flag;
fun ok($i: item) -> boolean:
  match $i has flag $f; $f == true;
  return check;
"""
DATA = """insert
$a isa item, has code "a", has kind "k1", has flag true;
$b isa item, has code "b", has kind "k2", has flag true;
$c isa item, has code "c", has kind "k1", has flag false;
"""
PRE = """with fun pick() -> { item, boolean }:
  match $i isa item; let $u = ok($i); $u == true;
    { $i has kind "k1"; let $v = true; } or { $i has kind "k2"; let $v = false; };
  return { $i, $v };
match let $i, $v in pick();
  { not { let $i2, $v2 in pick(); $v2 != $v; }; let $j = "agreed"; } or
  { let $i3, $v3 in pick(); $v3 != $v; let $j = "disputed"; };
"""
QUERIES = [
    ("control: one has-constraint after the disjunction", PRE + "  $i has code $c; select $c, $v, $j;"),
    ("trigger: two has-constraints after the disjunction", PRE + "  $i has code $c, has kind $k; select $c, $k, $v, $j;"),
]


def call(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 method=method, headers={"Content-Type": "application/json",
                                                         **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:                       # connection reset: the server died
        return None, f"{type(e).__name__}: {e}"


def q(token, db, kind, text, commit=False):
    return call("POST", "/v1/query", {"databaseName": db, "transactionType": kind, "query": text, "commit": commit},
                token)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "standalone"
    token = json.loads(call("POST", "/v1/signin", {"username": "admin", "password": "password"})[1])["token"]
    if mode == "fixture":
        here = os.path.dirname(os.path.abspath(__file__))
        db = json.load(open(os.path.join(here, "..", "manifest.json")))["e2-x-core-1"]["database"]
        assert db.startswith("wm-e3a-perf-")
        text = open(os.path.join(here, "bisect", "e3-basis.tql")).read()
        st, body = q(token, db, "read", text)
        print("fixture trigger:", st, body[:300])
        return
    st, body = call("POST", f"/v1/databases/{DB}", {}, token)
    print("create database:", st, body[:120])
    print("schema:", *q(token, DB, "schema", SCHEMA, True))
    print("data:", q(token, DB, "write", DATA, True)[0])
    for label, text in QUERIES:
        st, body = q(token, DB, "read", text)
        print(f"{label}: HTTP {st}: {body[:300]}")
        if st is None:
            print("SERVER DIED (see the server log for the panic line); database left for inspection")
            return
    print("delete database:", call("DELETE", f"/v1/databases/{DB}", None, token)[0])


if __name__ == "__main__":
    main()
