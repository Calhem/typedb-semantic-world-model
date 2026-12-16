"""Dump the data of a TypeDB 3.x database as ONE TypeQL insert query (standard library, HTTP API).

    python3 -I dump_typeql.py --url http://127.0.0.1:8000 --database NAME > data.tql

Reads every entity and relation instance (`match $x isa $t;`), every ownership (`match $x has $a;`) and every role
player (`match $r links ($role: $p);`), then writes entities first and relations in dependency order (a relation that
plays a role in another is inserted before it). Instance identity is preserved by variables; IIDs are not.
Used to turn the fixture databases into plain TypeQL so the reproduction runs over HTTP with no driver.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tdbhttp import Server, rows  # noqa: E402


def literal(a):
    vt, v = a["valueType"], a["value"]
    if vt == "string":
        return json.dumps(v, ensure_ascii=False)
    if vt == "boolean":
        return "true" if v else "false"
    if vt == "double":
        r = repr(float(v))
        return r if ("." in r or "e" in r or "inf" in r or "nan" in r) else r + ".0"
    if vt == "decimal":
        return f"{v}dec" if not str(v).endswith("dec") else str(v)
    return str(v)          # integer, datetime-tz, datetime, date, duration print as TypeQL literals


def dump(server, db):
    things = {}
    for r in rows(server.query(db, "read", "match $x isa $t;")[1]):
        x = r["x"]
        if x["kind"] in ("entity", "relation"):
            things[x["iid"]] = {"kind": x["kind"], "type": x["type"]["label"], "has": [], "links": []}
    for r in rows(server.query(db, "read", "match $x has $a;")[1]):
        if r["x"]["iid"] in things:
            things[r["x"]["iid"]]["has"].append((r["a"]["type"]["label"], literal(r["a"])))
    for r in rows(server.query(db, "read", "match $r links ($role: $p);")[1]):
        things[r["r"]["iid"]]["links"].append((r["role"]["label"].split(":", 1)[1], r["p"]["iid"]))
    var = {iid: f"$v{i}" for i, iid in enumerate(sorted(things, key=lambda k: (things[k]["kind"], k)))}
    order, done = [], set()

    def visit(iid, stack=()):
        if iid in done:
            return
        if iid in stack:
            raise RuntimeError("cyclic role players")
        for _, p in things[iid]["links"]:
            visit(p, stack + (iid,))
        done.add(iid)
        order.append(iid)
    for iid in sorted(things, key=lambda k: (things[k]["kind"] != "entity", k)):
        visit(iid)
    out = ["insert"]
    for iid in order:
        t = things[iid]
        s = f"{var[iid]} isa {t['type']}"
        if t["links"]:
            s += " (" + ", ".join(f"{role}: {var[p]}" for role, p in sorted(t["links"])) + ")"
        for lab, lit in sorted(t["has"]):
            s += f", has {lab} {lit}"
        out.append("  " + s + ";")
    return "\n".join(out) + "\n", {"entities": sum(t["kind"] == "entity" for t in things.values()),
                                    "relations": sum(t["kind"] == "relation" for t in things.values()),
                                    "ownerships": sum(len(t["has"]) for t in things.values()),
                                    "role_players": sum(len(t["links"]) for t in things.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--database", required=True)
    a = ap.parse_args()
    s = Server(a.url)
    s.signin()
    text, counts = dump(s, a.database)
    sys.stdout.write(text)
    print(json.dumps(counts), file=sys.stderr)


if __name__ == "__main__":
    main()
