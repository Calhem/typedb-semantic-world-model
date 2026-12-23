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

from native.b2 import generated, lint  # noqa: E402

from native.b2.transport import DriverTransport, parse_datetime  # noqa: E402

from worldmodel.model import CORE_LABELS, PARAMS, SYSTEM, SlotQuestionError  # noqa: E402  (vocabulary constants)
from worldmodel.semantics import TIMELESS, Answer, AttestationRecord, Replacement, Status, Window  # noqa: E402

VALUES = {"true": True, "false": False, "disputed": "disputed", "null": None}     # wm_label's truth values, as Python's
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
        roles = {t: set(rs) for t, rs in self.client().roles.items()}
        parts.append(("9g-generated.tql", generated.text(slots, modules, roles)))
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
        lint.check(text)                            # refuse a library with a known engine-defect form (TL-P-11)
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
        return self._attestations(world, as_of, perspective)

    def _attestations(self, world, as_of=None, perspective=SYSTEM, ids=None, canonical=False):
        """{id: AttestationRecord} of the visible attestations, or of the visible ones among `ids`. canonical: also
        {id: {stated name: canonical name}} for its particular players (wm_canonical_name), for judgement records."""
        k, p = native_holds.stamp(as_of), native_holds.quoted(perspective)
        if ids is not None and not ids:
            return ({}, {}) if canonical else {}
        bind = (f"let $a, $d, $kl in wm_visible($w, {k});" if ids is None else
                " or ".join(f"{{ $a has wm-id {native_holds.quoted(i)}; }}" for i in sorted(ids))
                + f";\n  let $d, $kl in wm_seen($a, $w, {k});")
        canon = "" if not canonical else f""",
  "canon": [ match $c links ($crole: $cy); $cy isa particular, has wm-id $cyid;
             let $cn = wm_canonical_name($cy, $w, {p}, {k}); fetch {{ "r": $crole, "id": $cyid, "c": $cn }}; ]"""
        docs = self.transport.documents(f"""match
  $w isa world, has wm-id {native_holds.quoted(world)};
  {bind}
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
                             $nh has wm-id {p}; $nr <= $nkl; fetch {{ "v": $nv, "r": $nr }}; ] }}; ]{canon}
}};""")
        out, canon_names = {}, {}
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
            if canonical:
                canon_names[d["aid"]] = {x["id"]: x["c"] for x in d["canon"]}
        return (out, canon_names) if canonical else out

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

    # ---- judgement (B2.2b) ---------------------------------------------------------------------------------------
    # Steps: input check as holds. One query reports, for every statement that matches the question exactly
    # (wm_statement over B1's question head): its claims, their states and which are pending (wm_claim_report), its judgement
    # (wm_judged, wm_status), what it cites (wm_cited), why it does not hold or is undecided (wm_not_holding_reason,
    # wm_undecided_reason), the claims of the statements it conflicts with under
    # declared slots (wm_declared_rivals), and, for each attested constraint contested at its key, the constraint's
    # statements and the other holders (generated layer 9g). Further queries only when needed: the excluding holders
    # of a single-value slot (B1's wm_slot_*_excluding), a constraint statement's own report, the outcome when several
    # statements decide (B1's wm_combined), and the cited records (one fetch, with canonical names from TypeDB).
    # Every judgement, reason and truth value is named by TypeDB (wm_label), as are the constraint statements that apply
    # (wm_scope_*_applying) and the statements a combined answer rests on (wm_combined_cites).
    # Python arranges production's ContentJudgement: ids to records, records to class keys (type, roles under their
    # canonical names, parameters), statements in key order; it decides nothing.
    def judgement(self, world, type, roles, t, as_of=None, perspective=SYSTEM, attested=True):
        from worldmodel.judgement import NO_EVIDENCE, ContentJudgement, Judgement
        from worldmodel.keys import as_ids
        self.wm.check_roles(type, roles)
        self.wm.check_complete(type, roles)
        n = self.client()
        n.world = world
        rl = {r: sorted({v} if isinstance(v, str) else set(v)) for r, v in roles.items() if v}
        p, k = native_holds.quoted(perspective), native_holds.stamp(as_of)
        tt = native_holds.stamp(None if t is TIMELESS else t, native_holds.TIMELESS)
        ctx = (world, t, as_of, perspective)
        head = n.head(type, rl, p, k)
        bind = f"""match
  {head}
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;"""
        reports = [r for r in self._reports(bind, p, k, tt, attested) if r["claims"]]     # statements seen in this view
        decided = [r for r in reports if r["status"]]      # wm_status has no row for a statement that decides nothing
        if not reports:
            # the question's own label, as production writes it: the roles as asked, repeated ids kept
            key = (type, tuple(sorted((r, tuple(sorted(as_ids(v)))) for r, v in roles.items())), ())
            return ContentJudgement(key, ctx, Judgement.UNKNOWN, (NO_EVIDENCE,))
        excluding, excluded = [], None
        if not decided:        # nothing decides: does a single-value slot exclude the content (wm_outcome)?
            excluded = n.undecided(type, rl, head, f"{p}, {k}, {tt}", p, k)
            excluding = excluded["support"]
        nested = {}
        if attested:
            for r in decided:
                for name, sc in r.get("scopes", {}).items():
                    for c in sc:
                        nested.setdefault(name, None)
            for name in nested:
                nested[name] = [x for x in self._reports(bind + f"""
match let $s0 in wm_scope_{name}_statement($st, $w, {p}, {k});
select $s0, $w; distinct;
match let $stX in wm_statement($s0, $w, {p}, {k});
select $stX, $w; distinct;""", p, k, tt, False, var="$stX") if x["claims"]]
        o = None
        if len(decided) > 1:
            o = self._combined_members(n, head, n.head(type, rl, p, k, "b"), p, k, tt)
        ids = {c["id"] for r in reports for c in r["claims"]} | set(excluding)
        ids |= {c["id"] for r in reports for c in r["cited"]}
        ids |= {i for r in reports for i in r.get("rivals", [])}
        for r in reports:
            for sc in r.get("scopes", {}).values():
                for c in sc:
                    ids |= set(c["holders"])
        for rs in nested.values():
            ids |= {c["id"] for r in rs for c in r["claims"]} | {c["id"] for r in rs for c in r["cited"]}
        recs, names = self._attestations(world, as_of, perspective, ids=ids, canonical=True)
        stated = self.core_type(type) == "same-as"
        key = lambda i: self._class_key(recs[i], names.get(i, {}), stated)       # noqa: E731
        out = [self._record(r, recs, key, ctx, excluding, nested, excluded and excluded["status"]) for r in reports]
        by_key = sorted(out, key=lambda x: repr(x.key))
        decided_ = [x for x in by_key if x.value is not None]
        if len(decided_) == 1:
            return decided_[0]
        if decided_:
            return self._merged(decided_, o)
        return by_key[0]

    def meta(self):
        """(modules, slots) of the database, read once per object (schema data)."""
        if getattr(self, "_meta", None) is None:
            self._meta = metadata(self.transport.ask)
        return self._meta

    def _reports(self, bind, p, k, tt, attested, var="$st", listed=False):
        """One fetch: per statement bound to `var`, what its record needs (see judgement). listed: only statements that
        hold or are disputed or in conflict (a listing's rule, applied in TypeDB)."""
        ctx = f"{p}, {k}, {tt}"
        scopes = ""
        if attested:
            for name, s in library.scopes_for(self.meta()[0]):
                scopes += f""",
  "scope_{name}": [ match {var} isa {s[1]}; {{ $j == "holds"; }} or {{ $j == "conflict"; }};
    match let $sn = wm_scope_{name}_contested({var}, $w, {ctx}); $sn > 0;
    fetch {{ "holders": [ match let $h in wm_scope_{name}_holders({var}, $w, {ctx});
                         let $ha in wm_claims($h, $w, {p}, {k}); $ha has wm-id $hid; fetch {{ "id": $hid }}; ],
             "by": [ match let $q in wm_scope_{name}_applying({var}, $w, {ctx});
                     match let $qs in wm_statement($q, $w, {p}, {k}); $qs has proposition-key $qk;
                     fetch {{ "k": $qk }}; ] }}; ]"""
        # Nothing is worked out twice where one evaluation will do:
        # - each statement's judgement (wm_judged) once, optionally (an undecided statement has none), passed to the
        #   sub-queries that need it;
        # - its claims once: state and pending together (wm_claim_report);
        # - why it is undecided only when it is, and never for a listing, which leaves such statements out;
        # - its declared rivals only in a conflict: a statement that holds has none, because wm_judged calls it
        #   "conflict" as soon as one exists (library.py wm_slot_*_state and wm_slot_*_rivals test the same thing).
        judged = f"let $j, $d, $r in wm_judged({var}, $w, {ctx});"
        judged = f'{judged} $j != "overridden"; $j != "does-not-hold";' if listed else f"try {{ {judged} }};"
        unlisted = "" if listed else f""",
  "not_holding": [ match $j == "does-not-hold"; match let $u in wm_not_holding_reason({var}, $w, {p}, {k});
                   match let $lj, $lr, $lv in wm_label($u); fetch {{ "j": $lj, "r": $lr, "v": $lv }}; ],
  "undecided": [ match not {{ let $z = $j; $z != "overridden"; }}; match let $u in wm_undecided_reason({var}, $w, {ctx});
                 match let $lj, $lr, $lv in wm_label($u); fetch {{ "j": $lj, "r": $lr, "v": $lv }}; ]"""
        docs = self.transport.documents(f"""{bind}
match {var} has proposition-key $sk;
match {judged}
fetch {{
  "k": $sk, "j": $j, "d": $d, "r": $r,
  "claims": [ match let $a, $s, $pn in wm_claim_report({var}, $w, {ctx}); $a has wm-id $id;
              fetch {{ "id": $id, "s": $s, "pending": $pn }}; ],
  "status": [ match let $s, $h in wm_status($j, $r); fetch {{ "s": $s }}; ],
  "own": [ match $j == "conflict"; let $s, $h in wm_status("holds", $r); fetch {{ "s": $s }}; ],
  "cited": [ match let $a, $role in wm_cited({var}, $j, $d, $w, {ctx}); $a has wm-id $id;
             fetch {{ "id": $id, "role": $role }}; ],
  "rivals": [ match $j == "conflict";
              match let $rv in wm_declared_rivals({var}, $d, $w, {ctx});
              let $ra in wm_claims($rv, $w, {p}, {k}); $ra has wm-id $rid; fetch {{ "id": $rid }}; ],
  "label": [ match $j != "does-not-hold"; let $lj, $lr, $lv in wm_label($j); fetch {{ "j": $lj, "r": $lr, "v": $lv }}; ]{unlisted}{scopes}
}};""")
        for d in docs:
            d["rivals"] = sorted({x["id"] for x in d["rivals"]})
            d["scopes"] = {name: d.pop(f"scope_{name}") for name in [x[len("scope_"):] for x in list(d) if x.startswith("scope_")]}
            for sc in d["scopes"].values():
                for c in sc:
                    c["holders"] = sorted({x["id"] for x in c["holders"]})
        return docs

    @staticmethod
    def _class_key(a, names, stated):
        """Production's content class key of a claim: (type, roles under canonical names, parameters). Naming only:
        the canonical names come from TypeDB (wm_canonical_name); an identity link keeps its stated names (ID-1)."""
        name = (lambda x: x) if stated else (lambda x: names.get(x, x))        # noqa: E731
        return (a.ctype, tuple(sorted((r, tuple(sorted({name(x) for x in ids}))) for r, ids in a.roles.items())),
                tuple(sorted(a.params.items())))

    def _record(self, r, recs, key, ctx, excluding, nested, excluded_status=None):
        from worldmodel.judgement import Constraint, ContentJudgement, Judgement
        claims = [recs[c["id"]] for c in sorted(r["claims"], key=lambda c: c["id"]) if c["id"] in recs]
        cls = key(claims[0].id)
        state = {c["id"]: c["s"] for c in r["claims"]}
        cited = sorted(r["cited"], key=lambda c: c["id"])
        sup = tuple(recs[c["id"]] for c in cited if c["role"] == "support")
        rivals = tuple(recs[c["id"]] for c in cited if c["role"] == "conflict")
        players = dict(cls[1])
        modules, slots = self.meta()
        declared = {}
        for pred, ks, v in slots:
            declared.setdefault(pred, []).append((ks, v))
        rival_keys = tuple(sorted({key(i) for i in r["rivals"]}, key=repr))
        constraints = [Constraint("declared", t, ks, v, tuple(players.get(x) for x in ks), rivals=rival_keys)
                       for t in reversed(self.ancestors(cls[0])) for ks, v in sorted(declared.get(t, ()))]
        for name, sc in r.get("scopes", {}).items():
            if not sc:
                continue
            s = dict(library.scopes_for(modules))[name]
            ckey = tuple(players.get(cr) for _, cr in s[2])
            by = {x["k"] for c in sc for x in c["by"]}        # the constraint statements TypeDB says apply here
            own = sorted((self._record(x, recs, key, ctx, [], {}) for x in nested.get(name, []) if x["k"] in by),
                         key=lambda x: repr(x.key))
            if own:
                holders = tuple(sorted({key(i) for i in sc[0]["holders"]}, key=repr))
                constraints.append(Constraint("attested", s[0], tuple(kr for kr, _ in s[2]), s[3], ckey, True, own[0],
                                              holders))
        base = dict(attestations=tuple(claims), constraints=tuple(constraints))
        named = lambda x: (Judgement[x["j"]], () if x["r"] == "-" else (x["r"],), VALUES[x["v"]])      # noqa: E731
        if r["status"]:
            status = Status(r["status"][0]["s"])
            out = ContentJudgement(cls, ctx, *named((r["label"] or r["not_holding"])[0]), sup, status,
                                   Status(r["own"][0]["s"]) if r["own"] else status, conflicts=rivals, **base)
        elif excluding:                             # wm_outcome said "excluded", with this status
            label = r["label"][0] if r["label"] else {"j": "NOT_HOLDING", "r": "excluded", "v": "null"}
            out = ContentJudgement(cls, ctx, *named(label), support=tuple(recs[i] for i in sorted(excluding)),
                                   status=Status(excluded_status), support_status=Status(excluded_status), **base)
        else:
            out = ContentJudgement(cls, ctx, *named(r["undecided"][0]), **base)
        out._key = r["k"]
        out._claims = sorted(({"attestation": a.id, "attester": a.attester, "polarity": a.polarity, "basis": a.basis,
                               "stance": a.stance, "acceptance": state[a.id]} for a in claims),
                             key=lambda x: x["attestation"])
        out._pending = tuple(sorted(c["id"] for c in r["claims"] if c["pending"]))
        return out

    def _combined_members(self, n, head, again, p, k, tt):
        """When several statements decide: what the answer rests on ("disputed", "split", "holding" or "not-holding"),
        its status, and the statements it rests on, by key (B1's wm_combined and wm_combined_cites)."""
        ctx = f"{p}, {k}, {tt}"
        return self.transport.ask(f"""match
  {head}
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;
match let $nd, $nh, $nn, $nx, $rh, $rn in wm_contribution($st, $w, {ctx});
reduce $d = sum($nd), $h1 = sum($nh), $n1 = sum($nn), $x1 = sum($nx), $r1 = max($rh), $r2 = max($rn);
match $d + $h1 + $n1 > 0; let $s, $h, $o in wm_combined($d, $h1, $n1, $x1, $r1, $r2);
match
  {again}
select $s, $o, $cb, $wb; distinct;
match let $sb in wm_statement($cb, $wb, {p}, {k});
select $s, $o, $sb, $wb; distinct;
match let $a, $role in wm_combined_cites($sb, $o, $wb, {ctx}); $sb has proposition-key $sk;
select $s, $o, $sk; distinct;""")

    @staticmethod
    def _merged(recs, rows):
        """Several decided records as one: those that TypeDB says the answer rests on (rows of _combined_members) and
        their union, the first in key order as the base (mirrors the shape of model.py _combined)."""
        import dataclasses
        from worldmodel.judgement import Judgement
        o, status, part = rows[0]["o"], Status(rows[0]["s"]), {r["sk"] for r in rows}
        recs = [r for r in recs if r._key in part]

        def union(rs, attr):
            return tuple(sorted({a.id: a for r in rs for a in getattr(r, attr)}.values(), key=lambda a: a.id))

        # production's listing order: the records on the answer's own side first
        disputed = [r for r in recs if r.judgement is Judgement.DISPUTED]
        holding = [r for r in recs if r.value is True]
        rs = {"disputed": disputed + holding, "split": holding + [r for r in recs if r.value is False],
              "holding": holding, "not-holding": recs}[o]
        # each claim's state and each pending claim come from TypeDB per record; the merged record lists those of the
        # records it merges (production computes the same lists over the merged attestations)
        claims = sorted({c["attestation"]: c for r in rs for c in r._claims}.values(), key=lambda c: c["attestation"])
        named = {}
        if o == "split":                # wm_combined gave wm_status("disputed"): a polarity dispute
            named = dict(judgement=Judgement.DISPUTED, value="disputed", reasons=("polarity",))
        if o in ("split", "holding"):
            named.update(status=status, support_status=status)
        return dataclasses.replace(rs[0], **{
            "support": union(rs, "support"), "conflicts": union(rs, "conflicts"), "attestations": union(rs, "attestations"),
            "constraints": tuple(c for r in rs for c in r.constraints),
            "reasons": tuple(sorted({x for r in rs for x in r.reasons})), "_claims": claims,
            "_pending": tuple(sorted({i for r in rs for i in r._pending})), **named})

    # ---- value_at, value_of (B2.3) ---------------------------------------------------------------------------------
    # Steps: input checks as production (refusals, by the database's slot records and the installed profiles' attested
    # constraints). One fetch with four parts, each over the contents the question is about (its key players, by any of
    # their names):
    # - statements: each statement that counts, with its state (wm_decision; for a declared slot, "overridden" or
    #   "conflict" among the question's own contents: wm_slot_*_value_*), its values under their canonical names
    #   (wm_player_name) and its deciding attestations with their verdicts (wm_deciding);
    # - sides: each value given, and whether any statement giving it is disputed (wm_value_side);
    # - status: the statements' tallies added up (wm_slot_*_tally_*) with the visible records, and the status they give
    #   (wm_value_outcome);
    # - alternatives (wm_alternatives).
    # Then the cited records (B1's evidence query). Python arranges: values in order, each value's attestations by the
    # verdict TypeDB gave, ids in order. It counts, ranks and decides nothing.
    def _slots_of(self, type):
        """Production's _constraints, from the database's slot records: (declaring type, key roles, value role) for
        the type and its ancestors, root first."""
        slots = self.meta()[1]
        return [(t, ks, v) for t in reversed(self.ancestors(type)) for (st, ks, v) in slots if st == t]

    def _scopes_of(self, type):
        anc = set(self.ancestors(type))
        return [s for _, s in library.scopes_for(self.meta()[0]) if s[1] in anc]

    def value_at(self, world, type, subject, t, as_of=None, perspective=SYSTEM, key_role=None, value_role=None):
        self.wm.check_roles(type, [r for r in (key_role, value_role) if r])
        if bool(key_role) != bool(value_role):
            raise SlotQuestionError(type, "half-specified", key_role, value_role)
        if key_role and not self._slots_of(type) and self._scopes_of(type):
            raise SlotQuestionError(type, "no-declared-slot", key_role, value_role)
        if not key_role:
            simple = sorted({(ks, v) for _, ks, v in self._slots_of(type) if len(ks) == 1})
            if len(simple) != 1:
                raise ValueError(f"{type!r} has {len(simple)} one-role functional constraints {simple}: name key_role "
                                 f"and value_role (composite constraints: use value_of)")
            (key_role,), value_role = simple[0]
        return self._value(world, type, {key_role: subject}, value_role, t, as_of, perspective)

    def value_of(self, world, type, key, t, as_of=None, perspective=SYSTEM):
        self.wm.check_roles(type, key)
        found = sorted({v for _, ks, v in self._slots_of(type) if set(ks) == set(key)})
        if found == ["@params"]:
            raise ValueError(f"{type!r}: the constraint's value is the content's parameters; ask with where/poses")
        if len(found) != 1:
            raise ValueError(f"{type!r}: key must name exactly the key roles of one functional constraint "
                             f"{sorted({ks for _, ks, _ in self._slots_of(type)})}")
        return self._value(world, type, key, found[0], t, as_of, perspective)

    def _about(self, type, key, p, k):
        """TypeQL binding $c to every content of `type` (subtypes included) whose key roles each have a player named,
        or co-referring with, the key's players (wm_subject_ids)."""
        out, link = [], []
        for i, (role, x) in enumerate(sorted(key.items())):
            out.append(f"let $mi{i} in wm_subject_ids({native_holds.quoted(x)}, $w, {p}, {k});")
            link.append(f"{role}: $m{i}")
        # The names in a stage of their own: in one stage with the content match, TypeDB 3.14.1 re-evaluated them per
        # candidate content (over 300 s instead of 0.13 s in a 40-name identity group; B2.3 review).
        ids = ", ".join(f"$mi{i}" for i in range(len(key)))
        out.append(f"\nselect $w, {ids}; distinct;\nmatch")
        out += [f"$m{i} has wm-id == $mi{i};" for i in range(len(key))]
        out.append(f"$c isa {type}, links ({', '.join(link)});")
        return " ".join(out)

    def _value_state(self, type, key):
        """The functions that give a statement's state and its tally for this question (see generated.value_states), and
        their extra arguments; wm_decision for a type no declared slot applies to. Unsupported: a type with several
        applicable slots, or whose subtypes declare slots of their own (no such schema yet)."""
        slots = library.numbered(self.meta()[1], lambda s: s[0])
        anc = set(self.ancestors(type))
        mine = [(n, s) for n, s in slots if s[0] in anc]
        below = [s for _, s in slots if s[0] not in anc and type in self.ancestors(s[0])]
        if len(mine) > 1 or below:
            raise native_holds.Unsupported(f"value question on {type!r}: slots {[s for _, s in mine]}, below {below}")
        if not mine:
            return "wm_decision", "wm_decision_tally", ""
        n, (t, keys, _) = mine[0]
        tag = generated.value_tag(key, keys)
        if tag == "key":
            return f"wm_slot_{n}_value_key", f"wm_slot_{n}_tally_key", ""
        if not set(key) <= set(self.client().roles.get(t, ())):
            raise native_holds.Unsupported(f"value question on {type!r} by roles {sorted(key)}")
        extra = "".join(f"{native_holds.quoted(key[r])}, " for r in sorted(key))
        return f"wm_slot_{n}_value_{tag}", f"wm_slot_{n}_tally_{tag}", extra

    def _typed_by_any(self, world, type, subjects, p, k):
        """Whether any name standing for one of the subjects (wm_subject_ids) plays a role in some stored content of
        `type`, in any world, at any time: the condition under which production's selective load sends a query."""
        for x in subjects:
            if self.transport.ask(f"""match
  $w isa world, has wm-id {native_holds.quoted(world)};
  let $mi in wm_subject_ids({native_holds.quoted(x)}, $w, {p}, {k});
select $w, $mi; distinct;
match $m has wm-id == $mi; $c isa {type}, links ($m);
limit 1;"""):
                return True
        return False

    def _value(self, world, type, key, value_role, t, as_of, perspective):
        p, k = native_holds.quoted(perspective), native_holds.stamp(as_of)
        tt = native_holds.stamp(None if t is TIMELESS else t, native_holds.TIMELESS)
        if t is TIMELESS and self._typed_by_any(world, type, [key[r] for r in sorted(key)], p, k):
            # Production's refusal, under production's condition: its selective load passes the timeless marker to
            # the driver as a query parameter, which the driver refuses (a quirk, not a designed refusal; see the
            # B2.3 review). The load skips the query, and so answers, when no name of a key player plays a role in
            # any stored content of the type (model.py _absent); TypeDB decides that here.
            raise TypeError(f"unsupported parameter type: {t.__class__.__name__}")
        n = self.client()
        n.world = world
        ctx = f"$w, {p}, {k}, {tt}"
        fn, tally, extra = self._value_state(type, key)
        about = self._about(type, key, p, k)
        # A value's name: its canonical name (wm_player_name); an identity link keeps its stated names (ID-1).
        name = ("$y has wm-id $v;" if "same-as" in self.ancestors(type) else
                f"$y has wm-id $ya; let $yi = $ya; let $v = wm_player_name($yi, $w, {p}, {k});")
        world_q = f"$w isa world, has wm-id {native_holds.quoted(world)};"
        statements = f"""match
  {world_q}
  {about}
select $c, $w; distinct;
match let $s in wm_statement($c, $w, {p}, {k});
select $s, $w; distinct;
match let $st, $d, $r in {fn}($s, {extra}{ctx});
  $st != "overridden"; $st != "does-not-hold";"""
        got = self.transport.documents(f"""match $one isa world, has wm-id {native_holds.quoted(world)};
fetch {{
"statements": [ {statements}
fetch {{
  "values": [ match $s links ({value_role}: $y); {name}
              fetch {{ "v": $v }}; ],
  "support": [ match let $a, $verdict in wm_deciding($s, $d, {ctx}); $a has wm-id $id;
               fetch {{ "id": $id, "v": $verdict }}; ]
}}; ],
"sides": [ {statements}
match $s links ({value_role}: $y); {name}
match {{ $st == "disputed"; let $x = 1; }} or {{ $st != "disputed"; let $x = 0; }};
reduce $n = sum($x) groupby $v;
match let $side in wm_value_side($n);
fetch {{ "v": $v, "j": $side }}; ],
"status": [ match
  {world_q}
  {about}
select $c, $w; distinct;
match let $rec = wm_recorded($c, $w, {k});
match let $s in wm_statement($c, $w, {p}, {k});
reduce $recs = sum($rec) groupby $s, $w;
match let $cd, $c2, $c1, $ck = {tally}($s, {extra}{ctx});
match {{ $s links ({value_role}: $y); let $has = 1; }} or {{ not {{ $s links ({value_role}: $z); }}; let $has = 0; }};
match let $cv = $ck * $has;
reduce $nd = sum($cd), $n2 = sum($c2), $n1 = sum($c1), $nv = sum($cv), $nrec = sum($recs);
match let $o in wm_value_outcome($nd, $n2, $n1, $nv, $nrec);
fetch {{ "s": $o }}; ],
"alternatives": [ match
  {world_q}
  {about}
select $c, $w; distinct;
match let $alt in wm_alternatives($c, {ctx}); $alt has wm-id $id;
select $id; distinct;
fetch {{ "id": $id }}; ]
}};""")
        if not got:                                 # no such world: nothing is recorded in it
            return Answer(Status.NOT_YET_KNOWN)
        got, = got
        status, docs = Status(got["status"][0]["s"]), got["statements"]
        alternatives = tuple(sorted({r["id"] for r in got["alternatives"]}))
        judged = {x["v"]: x["j"] for x in got["sides"]}
        if not judged:
            return Answer(status, alternatives=alternatives)
        support = sorted({a["id"] for d in docs for a in d["support"]})
        ev = {e["attestation"]: e for e in n.evidence(world, support, as_of)}
        sides = []
        for v in sorted(judged):
            its = [a for d in docs if any(x["v"] == v for x in d["values"]) for a in d["support"]]
            sides.append({"value": v, "judgement": judged[v],
                          "for": tuple(sorted({a["id"] for a in its if a["v"] is True})),
                          "against": tuple(sorted({a["id"] for a in its if a["v"] is False}))})
        return Answer(status, values=tuple(sorted(judged)), support=tuple(support), alternatives=alternatives,
                      evidence=tuple(self._evidence(ev[i]) for i in support), value_sides=tuple(sides))

    # ---- facts_about, history (B2.3) ------------------------------------------------------------------------------
    def _subject(self, subject, p, k, var="$m"):
        """TypeQL binding `var` to the subject and every name co-referring with it for the perspective (a name that
        is not a particular stands only for itself), by wm_subject_ids (no call inside an inline disjunction: TL-P-1)."""
        return (f"let {var}i in wm_subject_ids({native_holds.quoted(subject)}, $w, {p}, {k});\n"
                f"select $w, {var}i; distinct;\nmatch {var} has wm-id == {var}i;")    # own stage: see _about

    # Steps: one fetch reports every statement whose contents name the subject (wm_statement over them; events and
    # identity links left out), with the same sub-queries as judgement (_reports: wm_judged, wm_status, wm_cited,
    # declared rivals, attested constraints); a second report for the attested constraints' own statements when one is
    # contested; the cited records. TypeDB keeps only the statements that hold or are disputed. Python builds the judgement
    # records as judgement does, sorted by type and roles.
    def facts_about(self, world, subject, t, as_of=None, perspective=SYSTEM):
        if t is TIMELESS:
            # Production's refusal, at the same point (its first step, the selective load); as in _value.
            raise TypeError(f"unsupported parameter type: {t.__class__.__name__}")
        p, k = native_holds.quoted(perspective), native_holds.stamp(as_of)
        tt = native_holds.stamp(None if t is TIMELESS else t, native_holds.TIMELESS)
        ctx = (world, t, as_of, perspective)
        bind = f"""match
  $w isa world, has wm-id {native_holds.quoted(world)};
  {self._subject(subject, p, k)}
  $c isa proposition, links ($m); not {{ $c isa same-as; }};
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;"""
        decided = self._reports(bind, p, k, tt, True, listed=True)       # those that hold or are disputed: TypeDB's filter
        if not decided:
            return []
        nested = {}
        for r in decided:
            for name in r.get("scopes", {}):
                if r["scopes"][name]:
                    nested.setdefault(name, None)
        for name in nested:
            nested[name] = [x for x in self._reports(bind + f"""
match let $s0 in wm_scope_{name}_statement($st, $w, {p}, {k});
select $s0, $w; distinct;
match let $stX in wm_statement($s0, $w, {p}, {k});
select $stX, $w; distinct;""", p, k, tt, False, var="$stX") if x["claims"]]
        ids = {c["id"] for r in decided for c in r["claims"]} | {c["id"] for r in decided for c in r["cited"]}
        ids |= {i for r in decided for i in r.get("rivals", [])}
        for r in decided:
            for sc in r.get("scopes", {}).values():
                for c in sc:
                    ids |= set(c["holders"])
        for rs in nested.values():
            ids |= {c["id"] for r in rs for c in r["claims"]} | {c["id"] for r in rs for c in r["cited"]}
        recs, names = self._attestations(world, as_of, perspective, ids=ids, canonical=True)
        key = lambda i: self._class_key(recs[i], names.get(i, {}), False)       # noqa: E731
        out = []
        for rec in (self._record(r, recs, key, ctx, [], nested) for r in decided):
            out.append({"type": rec.key[0], "roles": rec.roles, "params": rec.params, "support": rec.support_ids,
                        "status": rec.status, "conflicts": rec.conflict_ids, "support_status": rec.support_status,
                        "judgement": rec.judgement.value, "assertions": rec.assertion_ids,
                        "denials": rec.denial_ids, "constraint_support": list(self._constraint_entries(rec))})
        return sorted(out, key=lambda f: (f["type"], str(f["roles"])))

    @staticmethod
    def _constraint_entries(rec):
        """Formatting only, as production's Answer.constraint_support (DI-19): one entry per attested constraint that
        the native record marks as applying with a judgement (both decided in TypeDB, see _record), citing the
        attestations that decide it, sorted. Kept here so that the native reader does not call production's code."""
        out = []
        for c in rec.constraints:
            if c.kind != "attested" or not c.applies or c.judgement is None:
                continue
            sup = sorted(c.judgement.support, key=lambda a: a.id)
            out.append({"constraint": c.type, "key": dict(zip(c.key_roles, c.key)), "value_role": c.value_role,
                        "support": tuple(a.id for a in sup), "evidence": tuple(a.evidence() for a in sup)})
        return tuple(sorted(out, key=lambda e: (e["constraint"], repr(sorted(e["key"].items())))))

    # Steps: one query: every visible attestation (wm_seen) of a content of the type that names the subject or a name
    # co-referring with it, with its acceptance state (wm_acceptance) and whether it is superseded for the perspective
    # (wm_superseded); the records (B2.1's fetch). Python orders them by start, recording time and id.
    def history(self, world, subject, type=None, as_of=None, perspective=SYSTEM):
        if type is not None and type not in self.lattice()[0] and type not in ("proposition", "event"):
            return []                                   # production: no content is of a type the schema lacks
        p, k = native_holds.quoted(perspective), native_holds.stamp(as_of)
        rows = self.transport.ask(f"""match
  $w isa world, has wm-id {native_holds.quoted(world)};
  {self._subject(subject, p, k)}
  $c links ($m);{f" $c isa {type};" if type else ""}
  $a isa attestation (content: $c);
select $a, $w; distinct;
match let $d, $kl in wm_seen($a, $w, {k});
match let $s in wm_acceptance($a, {p}, $kl); let $sup = wm_superseded($a, $w, {p}, {k}); $a has wm-id $id;
select $id, $s, $sup;""")
        if not rows:
            return []
        state = {r["id"]: (r["s"], r["sup"]) for r in rows}
        recs = self._attestations(world, as_of, perspective, ids=set(state))
        from datetime import datetime, timezone
        far = datetime.min.replace(tzinfo=timezone.utc)
        out = [{**a.evidence(), "content": a.content, "type": a.ctype, "roles": a.roles, "state": state[i][0],
                "superseded": state[i][1], "world_depth": a.depth} for i, a in recs.items()]
        return sorted(out, key=lambda r: (r["start"].earliest if r["start"] else far, r["recorded_at"], r["attestation"]))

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
