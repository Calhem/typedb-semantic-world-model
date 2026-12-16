"""Minimal TypeDB 3.x HTTP client (standard library only). This is the whole native query path's client: it sends
TypeQL text and returns answer rows; it imports nothing from `worldmodel`.

    python3 -I native/harness/typedb_http.py <base-url> <database> <file.tql> [read|schema]   # ad-hoc probe
"""
import json
import sys
import time
import urllib.error
import urllib.request


class ServerDown(Exception):
    """The HTTP endpoint did not answer (connection refused or reset): the server is down, e.g. after a panic."""


class Client:
    def __init__(self, base, username="admin", password="password", timeout=300, tx_timeout_ms=None):
        self.base, self.timeout, self.tx_timeout_ms = base.rstrip("/"), timeout, tx_timeout_ms
        self.credentials = {"username": username, "password": password}
        self.signin()

    def signin(self):
        st, raw = self._post("/v1/signin", self.credentials)
        if st != 200:
            raise RuntimeError(f"sign-in failed: HTTP {st} {raw[:200]!r}")
        self.token = json.loads(raw)["token"]

    def _post(self, path, body, token=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              **({"Authorization": f"Bearer {token}"} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            raise ServerDown(str(e)) from None

    def get(self, path):
        req = urllib.request.Request(self.base + path, headers={"Authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read()
                try:
                    return r.status, json.loads(raw)
                except ValueError:
                    return r.status, raw.decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (urllib.error.URLError, ConnectionError) as e:
            raise ServerDown(str(e)) from None

    def query(self, db, text, kind="read", commit=False):
        """(HTTP status, parsed body, milliseconds): one one-shot transaction, i.e. one round trip. An expired token
        (AUT3) is renewed once and the query repeated; the timing is of the repeated query."""
        st, body, ms = self._query(db, text, kind, commit)
        if st != 200 and isinstance(body, dict) and body.get("code") == "AUT3":
            self.signin()
            st, body, ms = self._query(db, text, kind, commit)
        return st, body, ms

    def _query(self, db, text, kind, commit):
        t0 = time.perf_counter()
        st, raw = self._post("/v1/query", {"databaseName": db, "transactionType": kind, "query": text,
                                           "commit": commit, "queryOptions": {"includeInstanceTypes": True},
                                           **({"transactionOptions": {"transactionTimeoutMillis": self.tx_timeout_ms}}
                                              if self.tx_timeout_ms else {})},
                             self.token)
        ms = (time.perf_counter() - t0) * 1000
        try:
            body = json.loads(raw)
        except ValueError:
            body = {"text": raw.decode(errors="replace")}
        return st, body, ms

    def alive(self):
        try:
            st, _ = self.get("/v1/databases")
            return st == 200
        except ServerDown:
            return False


def rows(body):
    """Answer rows as {variable: value, or type label, or iid}; None for an optional variable left unbound."""
    out = []
    for ans in (body.get("answers") or []) if isinstance(body, dict) else []:
        row = {}
        for k, v in (ans.get("data") or {}).items():
            if v is None:
                row[k] = None
            elif "value" in v:
                row[k] = v["value"]
            elif "label" in v and "iid" not in v:
                row[k] = v["label"]
            else:
                row[k] = v.get("iid")
        out.append(row)
    return out


if __name__ == "__main__":
    c = Client(sys.argv[1], tx_timeout_ms=int(__import__("os").environ.get("TX_MS", "20000")))
    st, body, ms = c.query(sys.argv[2], open(sys.argv[3]).read(), sys.argv[4] if len(sys.argv) > 4 else "read",
                           commit=len(sys.argv) > 4 and sys.argv[4] == "schema" and "--commit" in sys.argv)
    print(st, round(ms, 1), "ms")
    print(json.dumps(rows(body) if st == 200 else body, indent=1, default=str)[:6000])
