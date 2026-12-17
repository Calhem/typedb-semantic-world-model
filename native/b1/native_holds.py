"""holds(), answered by TypeDB: the thin client of the native core judgement library (E3-B1).

What this file does, and nothing else (each step is classified in docs/stage-e/stage-e3-b1-review.md):
- mechanical: builds the query text that binds the question's players, sends it, sorts ids, converts types;
- orchestration: sends a further query only when it can add something. TypeDB says what the answer rests on
  (wm_outcome), and asking every query every time gives the same answers (harness/edges.py --all-queries checks it).
It holds no rule of the world model: what counts, what wins, what is disputed and what status that gives are all
decided by the TypeQL functions. It imports nothing from `worldmodel`."""
from datetime import datetime, timezone

NOW, TIMELESS = "2999-01-01T00:00:00Z", "0001-01-01T00:00:00Z"
SET_ROLES = {("same-as", "same"), ("connected-to", "endpoint")}      # roles with several players (@card(2..2))
# Roles a question may leave out (input checking only). Mirrors model.py OPTIONAL_ROLES; subtypes inherit them.
OPTIONAL = {"classified-as": {"context"}, "depends-on": {"kind"}, "has-quality": {"value", "unit"},
            "connected-to": {"joint-kind"}}


class Unsupported(Exception):
    """The question has no native answer: refused, never approximated."""


def stamp(t, default=NOW):
    if t is None:
        return default
    if isinstance(t, str):
        return t
    t = t.astimezone(timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{t.microsecond:06d}" if t.microsecond else "") + "Z"


HOLDS = {"true": True, "false": False, "null": None}       # a function cannot return "no value", so wm_status spells it


def quoted(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


class Native:
    """ask(text) -> rows as {variable: value}. One object per database."""

    def __init__(self, ask, slots, scopes=()):
        self.ask, self.round_trips, self.all_queries = ask, 0, False
        self.roles = {}                # type -> {role: {True if particulars play it (they have identity), False if others do}}
        for r in self._run("""match relation $T sub proposition; $T relates $r; $q plays $r; $q sub $top;
            { $top label particular; let $i = true; } or { $top label concept; let $i = false; } or
            { $top label reference-system; let $i = false; } or { $top label proposition; let $i = false; } or
            { $top label event; let $i = false; };
            select $T, $r, $i; distinct;"""):
            self.roles.setdefault(r["T"], {}).setdefault(r["r"].split(":")[-1], set()).add(r["i"])
        self.super = {}
        for r in self._run("match relation $T sub proposition; $T sub $S; select $T, $S;"):
            self.super.setdefault(r["T"], set()).add(r["S"])
        self.slots = [s for s in slots if s[2] != "@params"]
        self.scopes = list(scopes)           # library.scopes_for(modules): [(function name part, declaration)]

    def _run(self, text):
        self.round_trips += 1
        return self.ask(text)

    def head(self, type, roles, p, k, n=""):
        """TypeQL that binds $c{n} to every content with exactly these players, by any of their names."""
        out = [f'$w{n} isa world, has wm-id {quoted(self.world)};']
        link, i = [], 0
        for role, ids in sorted(roles.items()):
            bound = []
            for x in ids:
                v = f"{n}{i}"
                i += 1
                out.append(f"$x{v} has wm-id {quoted(x)};")
                kinds = self.roles[type][role]
                if type == "same-as" or kinds == {False}:    # ID-1: a link is asked about by its stated names
                    out[-1] = f"$m{v} has wm-id {quoted(x)};"
                elif kinds == {True}:
                    out[-1] = f"$x{v} isa particular, has wm-id {quoted(x)}; let $m{v} in wm_members($x{v}, $w{n}, {p}, {k});"
                else:                                        # `{ $m is $x; } or { call }` fails to plan (QPL1)
                    out.append(f"{{ $m{v} has wm-id $i{v}; $x{v} has wm-id $i{v}; }} or {{ $x{v} isa particular; "
                               f"let $y{v} in wm_members($x{v}, $w{n}, {p}, {k}); $m{v} is $y{v}; }};")
                link.append(f"{role}: $m{v}")
                bound.append(f"$m{v}")
            if (type, role) in SET_ROLES:
                out.append(f"not {{ $c{n} links ({role}: $z{n}); " + " ".join(f"not {{ $z{n} is {b}; }};" for b in bound) + " };")
        out.append(f"$c{n} isa {type}, links ({', '.join(link)});")
        every = {r for t, sup in self.super.items() if type in sup for r in self.roles.get(t, {})}
        out += [f"not {{ $c{n} links ({r}: $o{j}{n}); }};" for j, r in enumerate(sorted(every - set(roles)))]
        return "\n  ".join(out)

    def holds(self, world, type, roles, t, as_of=None, perspective="system"):
        self.world = world
        roles = {r: sorted({v} if isinstance(v, str) else set(v)) for r, v in roles.items() if v}
        if type not in self.roles or set(roles) - set(self.roles[type]):
            raise Unsupported(f"{type} {sorted(roles)}")
        optional = set().union(*(o for x, o in OPTIONAL.items() if x in self.super[type]))
        if set(self.roles[type]) - optional - set(roles):
            raise Unsupported(f"{type} needs {sorted(set(self.roles[type]) - optional - set(roles))}")
        p, k, t = quoted(perspective), stamp(as_of), stamp(t, TIMELESS)
        ctx = f"{p}, {k}, {t}"
        head = self.head(type, roles, p, k)
        rows = self._run(f"""match
  {head}
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;
match let $s, $h, $a, $role in wm_answer($st, $w, {ctx});
match $a has wm-id $id; $st has wm-id $cid;
select $s, $h, $role, $id, $cid; distinct;""")
        # a query of its own: one `or` over two function calls crashes TypeDB 3.14.1 (TL-P-1)
        alternatives = sorted({r["id"] for r in self._run(f"""match
  {head}
select $c, $w; distinct;
match let $a in wm_alternatives($c, $w, {ctx});
match $a has wm-id $id;
select $id; distinct;""")})
        if self.all_queries or len({r["cid"] for r in rows}) > 1:            # several decided contents: TypeDB combines them
            rows = self.combined(head, self.head(type, roles, p, k, "b"), ctx, p, k)
        if self.all_queries:
            o = self.outcome(type, roles, head, ctx, k)["o"]
            if (o == "statement") != bool(rows):
                raise AssertionError(f"wm_outcome says {o}, with {len(rows)} rows")
        if not rows:
            return {**self.undecided(type, roles, head, ctx, p, k), "conflicts": [], "alternatives": alternatives}
        return {"status": rows[0]["s"], "holds": HOLDS[rows[0]["h"]],
                "support": sorted({r["id"] for r in rows if r["role"] == "support"}),
                "conflicts": sorted({r["id"] for r in rows if r["role"] == "conflict"}), "alternatives": alternatives}

    def combined(self, head, again, ctx, p, k):
        return self._run(f"""match
  {head}
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;
match let $nd, $nh, $nn, $nx, $rh, $rn in wm_contribution($st, $w, {ctx});
reduce $d = sum($nd), $h1 = sum($nh), $n1 = sum($nn), $x1 = sum($nx), $r1 = max($rh), $r2 = max($rn);
match $d + $h1 + $n1 > 0; let $s, $h, $o in wm_combined($d, $h1, $n1, $x1, $r1, $r2);
match
  {again}
select $s, $h, $o, $cb, $wb; distinct;
match let $sb in wm_statement($cb, $wb, {p}, {k});
select $s, $h, $o, $sb, $wb; distinct;
match let $a, $role in wm_combined_cites($sb, $o, $wb, {ctx}); $a has wm-id $id;
select $s, $h, $role, $id; distinct;""")

    def slot_for(self, type, roles):
        """The single-value slot whose key and value the question names: (function name part, key names, value name)."""
        found = [(d.replace("-", "_"), [roles[k][0] for k in keys], roles[v][0]) for d, keys, v in self.slots
                 if d in self.super[type] and set(keys) <= set(roles) and v in roles]
        if len(found) > 1:
            raise Unsupported(f"{type}: several single-value slots apply, and the library defines no order between them")
        return found[0] if found else None

    def outcome(self, type, roles, head, ctx, k):
        """What the answer rests on. One query: TypeDB counts the three cases and wm_outcome decides between them. It is
        right for every question; holds() sends it only when no statement decided, to save a request."""
        slot = self.slot_for(type, roles)
        excluded = "let $e = 0;" if not slot else \
            f"let $e = wm_slot_{slot[0]}_excluded({', '.join(quoted(x) for x in slot[1] + [slot[2]])}, $w0, {ctx});"
        rows = self._run(f"""match
  {head}
select $c, $w; distinct;
match let $n = wm_recorded($c, $w, {k});
match let $m = wm_decides($c, $w, {ctx});
reduce $recorded = sum($n), $decided = sum($m);
match $w0 isa world, has wm-id {quoted(self.world)};
match {excluded}
match let $o, $s, $h in wm_outcome($decided, $e, $recorded);
select $o, $s, $h;""")
        return rows[0] if rows else {"o": "nothing", "s": "NOT_YET_KNOWN", "h": "null"}       # no such world

    def undecided(self, type, roles, head, ctx, p, k):
        r = self.outcome(type, roles, head, ctx, k)
        support = []
        if r["o"] == "excluded":
            slot = self.slot_for(type, roles)
            xs = " ".join(f"$x{i} has wm-id {quoted(x)};" for i, x in enumerate(slot[1]))
            support = sorted({a["id"] for a in self._run(f"""match $w isa world, has wm-id {quoted(self.world)}; {xs}
match let $c, $d in wm_slot_{slot[0]}_excluding({', '.join(f'$x{i}' for i in range(len(slot[1])))}, {quoted(slot[2])}, $w, {ctx});
select $c, $d, $w; distinct;
match let $a in wm_support($c, $d, $w, {ctx}); $a has wm-id $id;
select $id; distinct;""")})
        return {"status": r["s"], "holds": HOLDS[r["h"]], "support": support}

    # ---- detail on request: what Answer.evidence and Answer.constraint_support carry ----------------------------------
    def evidence(self, world, ids, as_of=None):
        """The stored fields of the cited attestations, and their visible replacements (decided in TypeDB)."""
        if not ids:
            return []
        self.world, k = world, stamp(as_of)
        any_ = " or ".join(f"{{ $a has wm-id {quoted(i)}; }}" for i in sorted(ids))
        rows = {r["id"]: r for r in self._run(f"""match
  $a isa attestation (attester: $who, context: $in), has wm-id $id, has stance $stance, has basis $basis,
    has polarity $polarity, has recorded-at $recorded;
  {any_};
  $who has wm-id $attester; $in has wm-id $world;
  try {{ $a has valid-from-earliest $se; }}; try {{ $a has valid-from-latest $sl; }};
  try {{ $a has valid-to-earliest $ee; }}; try {{ $a has valid-to-latest $el; }};
select $id, $stance, $basis, $polarity, $recorded, $attester, $world, $se, $sl, $ee, $el;""")}
        later = {}
        for r in self._run(f"""match
  $w isa world, has wm-id {quoted(world)}; $a isa attestation, has wm-id $id;
  {any_};
match let $n in wm_replacements($a, $w, {k});
match $n has wm-id $by;
select $id, $by; distinct;"""):
            later.setdefault(r["id"], []).append(r["by"])
        window = lambda a, b: None if a is None else [a, b]      # noqa: E731
        return [{"attestation": i, "attester": r["attester"], "stance": r["stance"], "basis": r["basis"],
                 "polarity": r["polarity"], "world": r["world"], "start": window(r.get("se"), r.get("sl")),
                 "end": window(r.get("ee"), r.get("el")), "recorded_at": r["recorded"],
                 "superseded_by_source": sorted(later.get(i, []))} for i, r in sorted(rows.items())]

    def constraint_support(self, world, type, roles, t, as_of=None, perspective="system"):
        """The attested constraints that put the answer in conflict, each with its key and its support."""
        self.world = world
        roles = {r: sorted({v} if isinstance(v, str) else set(v)) for r, v in roles.items() if v}
        p, k = quoted(perspective), stamp(as_of)
        ctx, out = f"{p}, {k}, {stamp(t, TIMELESS)}", []
        for name, (constraint, constrained, _, value, _) in self.scopes:
            if constrained not in self.super[type] and type not in self.super[constrained]:
                continue                     # the asked type, a more special one, or a more general one
            rows = self._run(f"""match
  {self.head(type, roles, p, k)}
select $c, $w; distinct;
match let $st in wm_statement($c, $w, {p}, {k});
select $st, $w; distinct;
match let $a in wm_scope_{name}_cited($st, $w, {ctx});
match let $role, $player in wm_scope_{name}_key($st, $w, {p}, {k}); $a has wm-id $id; $st has wm-id $cid;
select $cid, $id, $role, $player; distinct;""")
            for c in sorted({r["cid"] for r in rows}):
                mine, key = [r for r in rows if r["cid"] == c], {}
                for r in mine:
                    key.setdefault(r["role"], set()).add(r["player"])
                out.append({"constraint": constraint, "key": {r: sorted(v) for r, v in key.items()},
                            "value_role": value, "support": sorted({r["id"] for r in mine})})
        return sorted(out, key=lambda e: (e["constraint"], repr(sorted(e["key"].items()))))
