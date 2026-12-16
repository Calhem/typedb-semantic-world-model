"""holds(), answered by TypeDB: the thin client of the native core judgement library (E3-B1).

What this file does, and nothing else (each step is classified in docs/stage-e/stage-e3-b1-review.md):
- mechanical: builds the query text that binds the question's players, sends it, sorts ids, converts types;
- orchestration: sends the second query only when the first returns no decision.
It holds no rule of the world model: what counts, what wins, what is disputed and what status that gives are all
decided by the TypeQL functions. It imports nothing from `worldmodel`."""
from datetime import datetime, timezone

NOW, TIMELESS = "2999-01-01T00:00:00Z", "0001-01-01T00:00:00Z"
SET_ROLES = {("same-as", "same"), ("connected-to", "endpoint")}      # roles with several players (@card(2..2))


class Unsupported(Exception):
    """The question has no native answer: refused, never approximated."""


def stamp(t, default=NOW):
    if t is None:
        return default
    if isinstance(t, str):
        return t
    t = t.astimezone(timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{t.microsecond:06d}" if t.microsecond else "") + "Z"


def quoted(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


class Native:
    """ask(text) -> rows as {variable: value}. One object per database."""

    def __init__(self, ask, slots):
        self.ask, self.round_trips = ask, 0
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
        p, k, t = quoted(perspective), stamp(as_of), stamp(t, TIMELESS)
        ctx = f"{p}, {k}, {t}"
        rows = self._run(f"""match
  {self.head(type, roles, p, k)}
select $c, $w; distinct;
match let $nd, $nh, $nn, $nx, $rh, $rn in wm_contribution($c, $w, {ctx});
reduce $d = sum($nd), $h1 = sum($nh), $n1 = sum($nn), $x1 = sum($nx), $r1 = max($rh), $r2 = max($rn);
match $d + $h1 + $n1 > 0; let $s, $h, $o in wm_outcome($d, $h1, $n1, $x1, $r1, $r2);
match
  {self.head(type, roles, p, k, "b")}
select $s, $h, $o, $cb, $wb; distinct;
match let $a, $role in wm_cites($cb, $o, $wb, {ctx}); $a has wm-id $id;
select $s, $h, $role, $id; distinct;""")
        answer = {"status": None, "holds": None, "support": [], "conflicts": [], "alternatives": self.alternatives(type, roles, ctx, p, k)}
        if rows:
            answer["status"], answer["holds"] = rows[0]["s"], {"true": True, "false": False, "null": None}[rows[0]["h"]]
            answer["support"] = sorted({r["id"] for r in rows if r["role"] == "support"})
            answer["conflicts"] = sorted({r["id"] for r in rows if r["role"] == "conflict"})
            return answer
        return {**answer, **self.undecided(type, roles, ctx, p, k)}

    def alternatives(self, type, roles, ctx, p, k):
        return sorted({r["id"] for r in self._run(f"""match
  {self.head(type, roles, p, k)}
select $c, $w; distinct;
match let $a in wm_alternatives($c, $w, {ctx}); $a has wm-id $id;
select $id; distinct;""")})

    def undecided(self, type, roles, ctx, p, k):
        """Nothing decides: is the slot's value something else (then "no"), is it unknown, or not yet known?"""
        for decl, keys, value in self.slots:
            if decl in self.super[type] and set(keys) <= set(roles) and value in roles:
                ks = [roles[r][0] for r in keys]
                found = self._run("match\n  " + f"$w isa world, has wm-id {quoted(self.world)};\n  "
                                  + "\n  ".join(f"$x{i} has wm-id {quoted(x)};" for i, x in enumerate(ks))
                                  + f"\n  $v isa particular, has wm-id {quoted(roles[value][0])};\n  "
                                  f"let $c in wm_slot_{decl.replace('-', '_')}_excluding({', '.join(f'$x{i}' for i in range(len(ks)))}, $v, $w, {ctx});\n"
                                  f"select $c, $w; distinct;\nmatch let $a in wm_support($c, $w, {ctx}); $a has wm-id $id;\nselect $id; distinct;")
                if found:
                    return {"status": "INFERRED", "holds": False, "support": sorted({r["id"] for r in found})}
        n = self._run(f"""match
  {self.head(type, roles, p, k)}
select $c, $w; distinct;
match let $n = wm_recorded($c, $w, {k}); $n > 0; let $s = "UNKNOWN";
select $s; distinct;""")
        return {"status": n[0]["s"] if n else "NOT_YET_KNOWN", "holds": None}
