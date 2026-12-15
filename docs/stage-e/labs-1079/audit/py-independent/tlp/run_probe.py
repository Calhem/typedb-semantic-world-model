"""Run a TL-P probe file through TypeDB's HTTP API and print the verbatim response (standard library only).

    python3 -I run_probe.py <manifest.json> <probe.tql> [schema|read] [--commit]

The probe's `# scenario:` header names the disposable database (from the manifest). Schema probes run WITHOUT commit
by default (the transaction is discarded), so they change nothing even in the disposable database.
"""
import json
import sys
import urllib.error
import urllib.request

BASE = __import__("os").environ.get("WM_E3A_HTTP", "http://127.0.0.1:8006")   # private server: http://127.0.0.1:18006


def post(path, body, token=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main():
    manifest, probe = json.load(open(sys.argv[1])), open(sys.argv[2]).read()
    kind = sys.argv[3] if len(sys.argv) > 3 else "schema"
    commit = "--commit" in sys.argv
    scen = next(line.split(":", 1)[1].strip() for line in probe.splitlines() if line.startswith("# scenario:"))
    db = manifest[scen]["database"]
    assert db.startswith("wm-e3a-perf-")
    token = json.loads(post("/v1/signin", {"username": "admin", "password": "password"})[1])["token"]
    st, body = post("/v1/query", {"databaseName": db, "transactionType": kind, "query": probe, "commit": commit}, token)
    print(f"TypeDB HTTP API, database {db}, transaction {kind}, commit {commit}")
    print(f"HTTP {st}")
    print(body)


if __name__ == "__main__":
    main()
