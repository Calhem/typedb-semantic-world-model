"""Delete this audit's disposable databases (names starting wm-e3a-perf-) over HTTP, and list what remains.

    python3 -I drop_databases.py [--list-only]

Only names with the prefix wm-e3a-perf- are ever deleted (RULES.md rule 2).
"""
import json
import sys
import urllib.request

BASE = __import__("os").environ.get("WM_E3A_HTTP", "http://127.0.0.1:8006")   # private server: http://127.0.0.1:18006
PREFIX = "wm-e3a-perf-"


def call(method, path, token=None, body=None):
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def main():
    token = call("POST", "/v1/signin", body={"username": "admin", "password": "password"})["token"]
    names = [d["name"] for d in call("GET", "/v1/databases", token)["databases"]]
    mine = sorted(n for n in names if n.startswith(PREFIX))
    print("present with prefix:", mine)
    if "--list-only" in sys.argv:
        return
    for n in mine:
        call("DELETE", f"/v1/databases/{n}", token)
        print("deleted", n)
    left = [d["name"] for d in call("GET", "/v1/databases", token)["databases"] if d["name"].startswith(PREFIX)]
    print("remaining with prefix:", left)


if __name__ == "__main__":
    main()
