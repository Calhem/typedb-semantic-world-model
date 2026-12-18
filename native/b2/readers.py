"""The native core readers (E3-B2). One place for the query templates and for arranging rows into production's
answer types. Every step here is classified, as B1's client is:
- input check: the same refusals as production, raised before any query;
- mechanical: query text, sorting ids, converting values into production's dataclasses;
- orchestration: which query to send next.
No rule of the world model lives here; each reader's module section lists its steps. Readers are added one increment
at a time (B2.1 onwards); a reader that is not defined here cannot be switched on (switch.py)."""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "b1")]
import library  # noqa: E402
import native_holds  # noqa: E402

from native.b2.transport import DriverTransport, parse_datetime  # noqa: E402

from worldmodel.model import CORE_LABELS, PARAMS, SYSTEM  # noqa: E402  (vocabulary constants)
from worldmodel.semantics import Answer, AttestationRecord, Replacement, Status, Window  # noqa: E402  (answer types)

RETAINED = "127.0.0.1:1735"           # the retained server: the library is never installed there


def metadata(ask):
    """(modules, slots) of a database, read by two queries: what the library build needs (mechanical)."""
    modules = sorted({r["n"] for r in ask("match $m isa schema-module, has module-name $n;")})
    found = {}
    for r in ask("""match $s isa functional-slot, has slot-id $id, has slot-predicate $p, has value-role $v,
        has slot-role $k;"""):
        found.setdefault(r["id"], (r["p"], r["v"], set()))[2].add(r["k"])
    slots = sorted((p, tuple(sorted(k)), v) for p, v, k in found.values())
    return modules, slots


class NativeReaders:
    """The native readers of one WorldModel's database. `build`: "canonical" (the default; the build the gates use) or
    "shared" (TL-P-9 workaround; measured only, see G7)."""

    def __init__(self, wm, build=None):
        self.wm = wm
        self.build = build or os.environ.get("WM_NATIVE_BUILD", "canonical")
        if self.build not in ("canonical", "shared"):
            raise ValueError(f"WM_NATIVE_BUILD must be canonical or shared, not {self.build!r}")
        self.transport = DriverTransport(wm.driver, wm.database)
        self._client = None

    # ---- the library ----------------------------------------------------------------------------------------------
    def library_text(self):
        modules, slots = metadata(self.transport.ask)
        if "core-0.4-a0" not in modules:
            raise native_holds.Unsupported("the database predates propositions with ids (core-0.4-a0)")
        parts = library.build(slots, modules) + [(f.name, f.read_text()) for f in sorted((HERE / "library").glob("*.tql"))]
        return library.one_text(parts, self.build == "shared"), modules, slots

    def installed(self):
        return set(re.findall(r"^\s*fun (wm_\w+)\(", self.wm.driver.databases.get(self.wm.database).schema(), re.M))

    def install(self):
        """Define the library in the database (a schema write). Refused on the retained server. An earlier version is
        undefined first, by the names the schema lists."""
        if os.environ.get("WM_TYPEDB_ADDRESS", RETAINED) == RETAINED:
            raise SystemExit("refusing to install the native library on the retained server (set WM_TYPEDB_ADDRESS)")
        from typedb.driver import TransactionType
        text, _, _ = self.library_text()
        old = sorted(self.installed())
        with self.wm.driver.transaction(self.wm.database, TransactionType.SCHEMA) as tx:
            if old:
                tx.query("undefine " + " ".join(f"fun {n};" for n in old)).resolve()
            tx.query(text).resolve()
            tx.commit()
        self._client = None

    def client(self):
        """B1's client over the driver transport (built once per object: it reads the role lattice once)."""
        if self._client is None:
            modules, slots = metadata(self.transport.ask)
            self._client = native_holds.Native(self.transport.ask, slots, library.scopes_for(modules))
        return self._client

    # ---- the schema lattice: naming only ---------------------------------------------------------------------------
    def lattice(self):
        """(type parents, role parents), read by two queries once and kept (mechanical: the names production reports).
        Which labels are core comes from production's vocabulary constant CORE_LABELS (the core schema files)."""
        if getattr(self, "_lattice", None) is None:
            parents, roles = {}, {}
            for r in self.transport.ask("""match { entity $t; $t sub! $s; } or { relation $t; $t sub! $s; };"""):
                parents[r["t"]] = r["s"]
            for r in self.transport.ask("match relation $u; $u relates $t; $t sub! $s;"):
                roles[r["t"]] = r["s"]
            self._lattice = (parents, roles)
        return self._lattice

    def ancestors(self, label):
        parents, _ = self.lattice()
        out = [label]
        while out[-1] in parents:
            out.append(parents[out[-1]])
        return out

    def core_type(self, label):
        return next((t for t in self.ancestors(label) if t in CORE_LABELS), label)

    def core_role(self, scoped):
        _, parents = self.lattice()
        r = scoped
        while r.split(":")[0] not in CORE_LABELS and r in parents:
            r = parents[r]
        return (r if r.split(":")[0] in CORE_LABELS else scoped).split(":")[-1]

    # ---- visible (B2.1) ------------------------------------------------------------------------------------------
    # The second `match` stage is deliberate: in one stage the 3.14.1 planner binds the attestation's own constraints
    # first and calls wm_visible once per attestation (430 ms instead of 21 ms for 78 records; register R-6).
    # Steps: one query (wm_visible, wm_listed_replacements decide what is listed; TypeDB filters the acceptances by each
    # level's knowledge limit); then mechanical only: parse times, map role labels to core names, pick the parameter
    # attributes production reports, build AttestationRecord / Replacement.
    def visible(self, world, as_of=None, perspective=SYSTEM):
        k, p = native_holds.stamp(as_of), native_holds.quoted(perspective)
        docs = self.transport.documents(f"""match
  $w isa world, has wm-id {native_holds.quoted(world)};
  let $a, $d, $kl in wm_visible($w, {k});
match
  $a isa attestation (content: $c, context: $x, attester: $who), has wm-id $aid, has recorded-at $r;
  $who has wm-id $wid; $x has wm-id $xw; $c isa! $t;
  {{ $c has proposition-key $ck; }} or {{ $c isa event, has wm-id $ck; }};
fetch {{
  "aid": $aid, "wid": $wid, "xw": $xw, "t": $t, "ck": $ck, "rec": $r, "d": $d,
  "st": $a.stance, "pol": $a.polarity, "bs": $a.basis, "eb": $a.end-basis, "sfe": $a.valid-from-earliest,
  "sfl": $a.valid-from-latest, "tte": $a.valid-to-earliest, "ttl": $a.valid-to-latest, "cr": $a.credence,
  "roles": [ match $c links ($role: $y); $y has wm-id $yid; fetch {{ "r": $role, "id": $yid }}; ],
  "params": [ match $c has $pa; $pa isa! $pt; fetch {{ "t": $pt, "v": $pa }}; ],
  "acc": [ match $acc isa acceptance (holder: $h, accepted: $a), has verdict $vd, has recorded-at $vr;
           $h has wm-id {p}; $vr <= $kl; fetch {{ "v": $vd, "r": $vr }}; ],
  "rep": [ match let $n, $sr, $nkl in wm_listed_replacements($a, $w, {k});
           $n isa attestation (attester: $nwho), has wm-id $nid, has stance $nst; $nwho has wm-id $nwid;
           fetch {{ "id": $nid, "rec": $sr, "att": $nwid, "st": $nst,
                    "acc": [ match $na isa acceptance (holder: $nh, accepted: $n), has verdict $nv, has recorded-at $nr;
                             $nh has wm-id {p}; $nr <= $nkl; fetch {{ "v": $nv, "r": $nr }}; ] }}; ]
}};""")
        out = {}
        for d in docs:
            ctype = d["t"]["label"]
            scoped = {}
            for r in d["roles"]:
                scoped.setdefault(r["r"]["label"], set()).add(r["id"])
            core, concrete = {}, {}
            for label, ids in scoped.items():
                core.setdefault(self.core_role(label), set()).update(ids)
                concrete.setdefault(label.split(":")[-1], set()).update(ids)
            core = {r: sorted(v) for r, v in core.items()}
            concrete = {r: sorted(v) for r, v in concrete.items()}
            names = next((PARAMS[t] for t in self.ancestors(ctype) if t in PARAMS), ())
            params = {x["t"]["label"]: x["v"] for x in d["params"] if x["t"]["label"] in names}
            reps, seen = [], set()
            for x in d["rep"]:
                if x["id"] in seen:
                    continue
                seen.add(x["id"])
                reps.append(Replacement(x["id"], parse_datetime(x["rec"]), x["att"], x["st"],
                                        [(perspective, y["v"], parse_datetime(y["r"])) for y in x["acc"]]))
            sfe, sfl, tte, ttl = (parse_datetime(d[k_]) for k_ in ("sfe", "sfl", "tte", "ttl"))
            out[d["aid"]] = AttestationRecord(
                id=d["aid"], content=d["ck"], ctype=ctype, base=None if ctype in CORE_LABELS else self.core_type(ctype),
                roles=core, concrete_roles=None if concrete == core else concrete, params=params, attester=d["wid"],
                world=d["xw"], stance=d["st"], polarity=d["pol"], basis=d["bs"],
                start=Window(sfe, sfl) if sfe is not None else None, end=Window(tte, ttl) if tte is not None else None,
                end_basis=d["eb"], recorded_at=parse_datetime(d["rec"]), credence=d["cr"], depth=d["d"],
                acceptances=[(perspective, y["v"], parse_datetime(y["r"])) for y in d["acc"]], superseded_by=reps)
        return out

    # ---- identity (B2.1) -----------------------------------------------------------------------------------------
    # Steps: three queries. TypeDB judges every link (wm_link_state), names its deciding attestations and depth
    # (wm_link_support) and its proposed attestations (wm_link_proposed); gives every name's reach and members
    # (wm_reach, wm_members) and whether its group is in conflict (wm_identity_conflicts). Python renames the
    # judgement labels, sorts, groups names that TypeDB says reach each other, and names each class by its first member
    # in sort order (production's canonical name is the same choice: Identity._union keeps the smaller root).
    # Flat rows, not nested fetch: per-name fetch subqueries took 1.3 s instead of 0.18 s on nx-identity-10 (register R-9).
    def identity(self, world, as_of=None, perspective=SYSTEM, ids=None):
        k, p, w = native_holds.stamp(as_of), native_holds.quoted(perspective), native_holds.quoted(world)
        links = self.transport.documents(f"""match
  $w isa world, has wm-id {w};
match
  $c isa same-as (same: $x, same: $y); $x has wm-id $xi; $y has wm-id $yi; $xi < $yi;
fetch {{
  "x": $xi, "y": $yi,
  "j": [ match let $j in wm_link_state($c, $w, {p}, {k}); fetch {{ "j": $j }}; ],
  "sup": [ match let $a, $d in wm_link_support($c, $w, {p}, {k}); $a has wm-id $aid; fetch {{ "a": $aid, "d": $d }}; ],
  "prop": [ match let $a in wm_link_proposed($c, $w, {p}, {k}); $a has wm-id $aid; fetch {{ "a": $aid }}; ]
}};""")
        names = f"""match
  $w isa world, has wm-id {w};
match
  $c isa same-as (same: $x); $x has wm-id $xi; select $w, $x, $xi; distinct;
"""
        groups = self.transport.ask(names + f"""match
  {{ let $ry in wm_reach($x, $w, {p}, {k}); $ry has wm-id $ya; let $yi = $ya; let $kind = "reach"; }} or
  {{ let $my in wm_members($x, $w, {p}, {k}); $my has wm-id $yb; let $yi = $yb; let $kind = "members"; }};
select $xi, $kind, $yi;""")
        conflicts = self.transport.ask(names + f"""match
  let $n = wm_identity_conflicts($x, $w, {p}, {k});
select $xi, $n;""")
        return NativeIdentity(links, groups, conflicts)

    # ---- holds (B2.2) --------------------------------------------------------------------------------------------
    # Steps: input check with production's own checks (role names and mandatory roles: validation, raised before any
    # query, so the refusals are identical); then B1's client: TypeDB decides the status, the polarity, the support,
    # the conflicts, the alternatives (wm_statement, wm_answer, wm_combined, wm_outcome, wm_alternatives), the cited
    # attestations' stored fields and replacements, and the applied attested constraints with their support. Python
    # only arranges them into production's Answer: ids sorted, evidence in id order, times as Windows.
    def holds(self, world, type, roles, t, as_of=None, perspective=SYSTEM):
        self.wm.check_roles(type, roles)
        self.wm.check_complete(type, roles)
        n = self.client()
        got = n.holds(world, type, roles, t, as_of, perspective)
        cited = got["support"] + got.get("conflicts", [])
        ev = {e["attestation"]: e for e in n.evidence(world, cited, as_of)}
        # Production lists the evidence of support and conflicts together, in id order; an attestation on both sides
        # (two disputing contents citing each other) appears twice, as there.
        order = sorted(got["support"] + got["conflicts"]) if got["conflicts"] else sorted(got["support"])
        evidence = tuple(self._evidence(ev[i]) for i in order)
        cs = tuple({"constraint": c["constraint"], "key": {r: tuple(v) for r, v in c["key"].items()},
                    "value_role": c["value_role"], "support": tuple(c["support"]),
                    "evidence": tuple(self._evidence(x) for x in n.evidence(world, c["support"], as_of))}
                   for c in (n.constraint_support(world, type, roles, t, as_of, perspective) if got["support"] else []))
        return Answer(Status(got["status"]), got["holds"], support=tuple(got["support"]),
                      alternatives=tuple(got["alternatives"]), evidence=evidence, conflicts=tuple(got["conflicts"]),
                      constraint_support=cs)

    @staticmethod
    def _evidence(e):
        win = lambda w: None if w is None else Window(*w)      # noqa: E731
        return {**e, "start": win(e["start"]), "end": win(e["end"])}

LABELS = {"holds": "established", "does-not-hold": "denied", "disputed": "disputed"}     # production's names


class NativeIdentity:
    """The interface of semantics.Identity, filled from TypeDB's answers (no union-find, no judging in Python)."""

    def __init__(self, links, groups, conflicts):
        self.judged, self.proposed = {}, []
        for x in links:
            pair = (x["x"], x["y"])
            self.proposed += [(a["a"], *pair) for a in x["prop"]]
            if x["j"]:
                depth = x["sup"][0]["d"] if x["sup"] else None
                self.judged[pair] = (LABELS[x["j"][0]["j"]], tuple(sorted({a["a"] for a in x["sup"]})), depth)
        reach, members = {}, {}
        for r in groups:
            (reach if r["kind"] == "reach" else members).setdefault(r["xi"], {r["xi"]}).add(r["yi"])
        self._reach = {x: sorted(v) for x, v in reach.items()}
        self._members = {x: sorted(v) for x, v in members.items()}
        in_conflict = {r["xi"] for r in conflicts if r["n"] > 0}
        link = lambda p, j: {"same": list(p), "judgement": j[0], "support": list(j[1]), "depth": j[2]}   # noqa: E731
        groups_in_conflict = sorted({tuple(self.reach(x)) for x in in_conflict})
        self.conflicts = [{"names": list(g),
                           "links": [link(p, j) for p, j in sorted(self.judged.items()) if j[0] == "established" and set(p) <= set(g)],
                           "against": [link(p, j) for p, j in sorted(self.judged.items()) if j[0] != "established" and set(p) <= set(g)]}
                          for g in groups_in_conflict]
        self.links = [{**link(p, j), "merges": p[0] not in in_conflict}
                      for p, j in sorted(self.judged.items()) if j[0] == "established"]

    def canonical(self, x):
        return self.members(x)[0]

    def members(self, x):
        return self._members.get(x, [x])

    def reach(self, x):
        return self._reach.get(x, [x])

    def report(self, x):
        names = set(self.reach(x))
        conflict = next((c for c in self.conflicts if x in c["names"]), None)
        return {"links": [link for link in self.links if set(link["same"]) <= names], "conflict": conflict}
