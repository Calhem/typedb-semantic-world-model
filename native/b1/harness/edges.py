"""Questions at the edges: nothing stored, unknown names, unsupported types and roles, general and special types.

    cd <repo> && WM_TYPEDB_ADDRESS=127.0.0.1:1738 NATIVE_HTTP=http://127.0.0.1:8009 [B1_BUILD=shared] \\
        uv run --offline python native/b1/harness/edges.py

Each question goes to the production reader and to the native adapter. They must give the same full answer (evidence and
attested constraints included) or both refuse. Writes results/edges-<build>.json."""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

B1 = Path(__file__).resolve().parents[1]
ROOT = B1.parents[1]
sys.path[:0] = [str(B1 / "harness"), str(B1), str(ROOT / "native/harness"), str(ROOT), str(ROOT / "src")]
import differential as DF  # noqa: E402
import native_holds as H  # noqa: E402
import questions as Q  # noqa: E402
from databases import OUT as DATABASES, guard  # noqa: E402
from typedb_http import Client  # noqa: E402

WORLDS = ["nx-lineage", "nx-constraints", "nx-random-1", "org-offices", "conf-location", "e2-x-lab-1", "e2-c-plant"]
T = datetime(2026, 11, 8, 9, tzinfo=timezone.utc)
EARLY, LATE = datetime(1900, 1, 1, tzinfo=timezone.utc), datetime(2900, 1, 1, tzinfo=timezone.utc)


def cases(wm, w, atts):
    """(group, world, type, roles, t, as_of, perspective)"""
    out, types = [], sorted(t for t in wm.proposition_types())
    by = {}
    for a in atts.values():
        if wm.is_a(a.ctype, "proposition"):
            by.setdefault(a.ctype, a)
    for ctype, a in sorted(by.items()):
        r = {k: list(v) for k, v in a.roles.items()}
        out += [("stored type, before anything", w, ctype, r, EARLY, None, "system"), ("stored type, far future", w, ctype, r, LATE, None, "system"),
                ("known before the world began", w, ctype, r, T, EARLY, "system"), ("a perspective nobody holds", w, ctype, r, T, None, "nobody"),
                ("a world that does not exist", "no-such-world", ctype, r, T, None, "system")]
        for role in r:
            out += [("a name that does not exist", w, ctype, {**r, role: ["no-such-thing"]}, T, None, "system"),
                    ("a role left out", w, ctype, {k: v for k, v in r.items() if k != role}, T, None, "system")]
        out.append(("a role the type does not have", w, ctype, {**r, "no-such-role": ["x"]}, T, None, "system"))
        for sup in wm.ancestors(ctype):
            if sup != ctype:
                out.append(("more general type", w, sup, r, T, None, "system"))
        for sub in types:
            if sub != ctype and wm.is_a(sub, ctype):
                out.append(("more special type", w, sub, r, T, None, "system"))
    some = next(iter(by.values()))
    for t in types:
        if t not in by:                                          # a type with nothing stored: the empty result
            out.append(("type with nothing stored", w, t, {r: [f"none-{r}"] for r in wm.mandatory_roles(t)}, T, None, "system"))
    for t in ("no-such-type", "attestation", "event", "world", "particular"):
        out.append(("not a kind of statement", w, t, dict(some.roles), T, None, "system"))
    return out


def main():
    guard()
    from worldmodel import WorldModel, connect
    res, bad = {}, []
    for i in WORLDS:
        subprocess.run([sys.executable, str(B1 / "harness/databases.py"), i], cwd=ROOT, check=True, capture_output=True)
        x = json.loads(DATABASES.read_text())[i]
        c, wm = Client(DF.HTTP, timeout=120, tx_timeout_ms=60000), WorldModel.open(x["database"], driver=connect())
        DF.install(c, x)
        n = DF.native(c, x)
        n.all_queries = "--all-queries" in sys.argv         # Python skips nothing: every query is sent for every question
        for group, w, type, roles, t, as_of, p in cases(wm, "w" if i != "e2-x-lab-1" else sorted({a.world for a in wm.visible("w").values()} or {"w"})[0], wm.visible("w")):
            r = res.setdefault(group, {"questions": 0, "same_answer": 0, "both_refuse": 0, "production_error": 0, "different": 0, "statuses": {}})
            r["questions"] += 1
            q = {"world": w, "type": type, "roles": roles, "t": Q.iso(t), "as_of": Q.iso(as_of), "perspective": p}
            try:
                a = wm.holds(w, type, roles, t, as_of, p)
                q["answer"] = {"status": a.status.value, "holds": a.holds, "support": sorted(a.support), "conflicts": sorted(a.conflicts),
                               "alternatives": sorted(a.alternatives), "evidence": [Q.plain(e) for e in a.evidence],
                               "constraint_support": [{"constraint": e["constraint"], "key": {z: list(v) for z, v in e["key"].items()},
                                                       "value_role": e["value_role"], "support": sorted(e["support"])} for e in a.constraint_support]}
            except Exception as e:
                refused = f"{type_name(e)}: {str(e)[:160]}"
            else:
                refused = None
            try:
                got = n.holds(*DF.params(q))
            except (H.Unsupported, DF.QueryError) as e:
                got = e
            if refused and isinstance(got, H.Unsupported):
                r["both_refuse"] += 1
                r["statuses"]["refused: " + refused.split(":")[0]] = r["statuses"].get("refused: " + refused.split(":")[0], 0) + 1
            elif refused or isinstance(got, Exception):
                r["different"] += 1
                bad.append({"fixture": i, "group": group, "question": {k: v for k, v in q.items() if k != "answer"}, "production": refused or q["answer"], "native": str(got)[:400]})
            else:
                diff = {k: [got[k], q["answer"][k]] for k in DF.FIELDS if got[k] != q["answer"][k]}
                diff.update(DF.detail(n, q, got))
                r["same_answer" if not diff else "different"] += 1
                r["statuses"][got["status"]] = r["statuses"].get(got["status"], 0) + 1
                if diff:
                    bad.append({"fixture": i, "group": group, "question": {k: v for k, v in q.items() if k != "answer"}, "native_vs_python": diff})
        subprocess.run([sys.executable, str(B1 / "harness/databases.py"), "--drop", i], cwd=ROOT, capture_output=True)
        print(i, "different", len(bad), flush=True)
    for g, r in res.items():
        print(f"{g:34s}", r)
    for b in bad[:12]:
        print(json.dumps(b, default=str)[:600])
    (B1 / f"results/edges-{os.environ.get('B1_BUILD', 'canonical')}{'-all-queries' if '--all-queries' in sys.argv else ''}.json").write_text(json.dumps({"groups": res, "different": bad}, indent=1, default=str) + "\n")
    return bool(bad)


def type_name(e):
    return type(e).__name__


if __name__ == "__main__":
    sys.exit(main())
