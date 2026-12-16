"""Minimal TypeDB 3.x HTTP API client (Python standard library only). Used by every script in this package.

    from tdbhttp import Server
    s = Server("http://127.0.0.1:8000")          # signs in as admin/password (local default)
    status, body = s.query(db, "read", "match ...;")

A transport failure (connection refused / reset / closed without response) is returned as status None with the
exception text in body: that is how the scripts detect that the server process died.
"""
import json
import time
import urllib.error
import urllib.request


class Server:
    def __init__(self, base, username="admin", password="password", timeout=300):
        self.base = base.rstrip("/")
        self.username, self.password, self.timeout = username, password, timeout
        self.token = None

    def _call(self, method, path, body=None, auth=True):
        headers = {"Content-Type": "application/json"}
        if auth and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.base + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()
        except Exception as e:  # noqa: BLE001  transport failure: the server is not answering
            return None, f"{type(e).__name__}: {e}"

    def signin(self):
        st, body = self._call("POST", "/v1/signin", {"username": self.username, "password": self.password}, False)
        if st != 200:
            raise RuntimeError(f"sign-in failed: {st} {body[:200]}")
        self.token = json.loads(body)["token"]

    def alive(self):
        st, _ = self._call("GET", "/v1/version", auth=False)
        return st == 200

    def wait_ready(self, seconds=60):
        t0 = time.time()
        while time.time() - t0 < seconds:
            if self.alive():
                try:
                    self.signin()
                    return True
                except RuntimeError:
                    pass
            time.sleep(0.5)
        return False

    def version(self):
        return self._call("GET", "/v1/version", auth=False)

    def databases(self):
        st, body = self._call("GET", "/v1/databases")
        return [d["name"] for d in json.loads(body)["databases"]] if st == 200 else None

    def create_database(self, name):
        return self._call("POST", f"/v1/databases/{name}", {})

    def delete_database(self, name):
        return self._call("DELETE", f"/v1/databases/{name}")

    def query(self, db, kind, text, commit=None, tx_options=None):
        if self.token is None:
            self.signin()
        body = {"databaseName": db, "transactionType": kind, "query": text}
        if tx_options:
            body["transactionOptions"] = tx_options
        if commit is not None:
            body["commit"] = commit
        st, out = self._call("POST", "/v1/query", body)
        if st == 401:                      # token expired
            self.signin()
            st, out = self._call("POST", "/v1/query", body)
        return st, out


def rows(body):
    """The answers of a conceptRows response, as a list of {var: concept-json}."""
    return [a["data"] for a in json.loads(body).get("answers", [])]


def cell(c):
    """A compact printable form of one concept in a row."""
    if c is None:
        return None
    if c.get("kind") in ("attribute", "value"):
        return c.get("value")
    if "iid" in c:
        return f"{c.get('type', {}).get('label', '?')}:{c['iid']}"
    return c.get("label")
