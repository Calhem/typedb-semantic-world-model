"""The native core judgement library (E3-B1): assembles the TypeQL text for one database.

    python3 -I library.py [--shared] [--modules M ...]   # print the library for the core slots (no database needed)

Layers 1-5 and 7 are plain TypeQL files in library/. Layer 6 (single-value constraints) is written here, because a
TypeQL function can take neither a role nor a type as an argument (TL-2): each declared slot needs its own functions.
They all come from one template, filled in from the database's own `functional-slot` records and installed profiles.
This file rearranges text. It holds no rule of the world model beyond the templates below, which run in TypeDB.

House rule for every function: one costly call per `match` stage, and never a call in the same stage as the records it
selects. In one stage TypeDB 3.14.1 may scan all records of the type first: a question over 2,400 statements took 2 s
instead of 0.08 s.

Two builds of the same rules:
- canonical (the default): the functions as written, with no self-recursion that the meaning does not need;
- shared: the canonical text after `share()`, a build step that works around TL-P-9 in TypeDB 3.14.1."""
import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent / "library"
PARAMS_VALUE = "@params"
# Player types of the slots' roles that are not particulars (and so have no identity): they are compared as stored.
PLAIN = {("anchored-to", "frame"), ("positioned-in", "frame"), ("frame-transform", "child"), ("frame-transform", "parent"),
         ("office-holding", "class")}
CTX = "$w: world, $p: string, $k: datetime-tz"
CORE_SLOTS = [("located-at", ("located",), "place"), ("anchored-to", ("frame",), "anchor"),
              ("positioned-in", ("frame", "positioned"), PARAMS_VALUE),
              ("frame-transform", ("child", "parent"), PARAMS_VALUE)]
# Attested constraints: (constraint type, constrained type, ((constraint role, constrained role), ...), value role,
# profile module). Mirrors judgement.py AttestedConstraint declarations of the installed profiles.
SCOPES = [("exclusive-office", "office-holding", (("office", "class"), ("context", "context")), "classified",
           "profile:organisation")]


def key_type(t, r):
    return {"frame": "spatial-frame", "child": "spatial-frame", "parent": "spatial-frame", "class": "concept"}[r] \
        if (t, r) in PLAIN else "particular"


def bind_keys(t, roles, frm="$x", to="$m"):
    """Every name of each key player: its identity class for a particular, itself otherwise."""
    return "\n".join(f"    let {to}{i} in wm_members({frm}{i}, $w, $p, $k);" if (t, r) not in PLAIN
                     else f"    {to}{i} isa {key_type(t, r)}; {to}{i} is {frm}{i};" for i, r in enumerate(roles))


def links(roles, v):
    return ", ".join(f"{r}: {v}{i}" for i, r in enumerate(roles))


def same_value(t, n, value):
    """wm_slot_*_agree($c, $c2) -> 1 when the two contents' values can both be true, else 0."""
    head = f"""
# 1 when the values of two contents of this slot agree for $p, else 0. Mirrors model.py _conflicts.
fun wm_slot_{n}_agree($c: {t}, $c2: {t}{"" if value == PARAMS_VALUE else ", " + CTX}) -> integer:
"""
    if value != PARAMS_VALUE:
        return head + f"""  match
    $c links ({value}: $v1); $c2 links ({value}: $v2);
    {{ $v1 is $v2; let $e = 1; }} or {{ let $m in wm_members($v1, $w, $p, $k); $m is $v2; let $e = 1; }} or {{ let $e = 0; }};
  return max($e);
"""
    # variables carry the axis: TypeDB reads one name used in several branches as one variable
    if t == "positioned-in":
        ranges = "".join(f"""{{ $c has {a}-min $n1{a}, has {a}-max $x1{a}; $c2 has {a}-min $n2{a}, has {a}-max $x2{a};
      let $g{a} = $n1{a} - $x2{a}; let $h{a} = $n2{a} - $x1{a}; {{ $g{a} > 0.000000001; }} or {{ $h{a} > 0.000000001; }};
      let $bad = 1; }} or
    """ for a in "xyz")
    else:
        ranges = "".join(f"""{{ $c has t{a} $t1{a}; $c2 has t{a} $t2{a}; let $g{a} = abs($t1{a} - $t2{a}); $g{a} > 0.000000001;
      let $bad = 1; }} or
    """ for a in "xyz")
    return head + f"""  match
    $c isa {t}; $c2 isa {t};
    {ranges}{{ let $turn = wm_slot_{n}_turned($c, $c2); $turn > 0; let $bad = 1; }} or
    {{ let $bad = 0; }};
  reduce $b = max($bad);
  match let $e = 1 - $b;
  return first $e;

# 1 when both give an orientation and the rotation between them is above 1e-9 rad. The angle is 2 atan2(|v|, |s|) of
# conj(q1) q2, so "above 2a" is |v| > |s| tan(a), compared squared. Mirrors spatial.py same_rotation.
fun wm_slot_{n}_turned($c: {t}, $c2: {t}) -> integer:
  match
    $c has qw $a0, has qx $a1, has qy $a2, has qz $a3; $c2 has qw $b0, has qx $b1, has qy $b2, has qz $b3;
    let $s = $a0 * $b0 + $a1 * $b1 + $a2 * $b2 + $a3 * $b3;
    let $x = $a0 * $b1 - $a1 * $b0 - $a2 * $b3 + $a3 * $b2;
    let $y = $a0 * $b2 + $a1 * $b3 - $a2 * $b0 - $a3 * $b1;
    let $z = $a0 * $b3 - $a1 * $b2 + $a2 * $b1 - $a3 * $b0;
    let $v2 = $x * $x + $y * $y + $z * $z; let $lim = $s * $s * 0.00000000000000000025; $v2 > $lim;
  return count($s);
"""


def slot(n, t, keys, value):
    xs = ", ".join(f"$x{i}: {key_type(t, r)}" for i, r in enumerate(keys))
    xv = ", ".join(f"$x{i}" for i in range(len(keys)))
    names = ", ".join(f"$i{i}: string" for i in range(len(keys)))
    named = " ".join(f"$x{i} isa {key_type(t, r)}, has wm-id == $i{i};" for i, r in enumerate(keys))
    plain = all((t, r) in PLAIN for r in keys)
    extra = "" if value == PARAMS_VALUE else ", $w, $p, $k"      # only named values depend on identity
    return f"""
# ---- slot: {t} ({", ".join(keys)} -> {value}) ----------------------------------------------------------------------

# The contents that fill the same slot as $c, $c included.
fun wm_slot_{n}_fillers($c: {t}{"" if plain else ", " + CTX}) -> {{ {t} }}:
  match
    $c links ({links(keys, "$x")});
{bind_keys(t, keys)}
  match $c2 isa {t}, links ({links(keys, "$m")});
  select $c2; distinct;
  return {{ $c2 }};

# What the slot makes of a content that holds at depth $d: "overridden" when a nearer world fills the slot, "conflict"
# when another value holds at the same depth, else "holds". Mirrors model.py _judge (exclusivity) and _conflicts.
fun wm_slot_{n}_state($c: {t}, $d: integer, {CTX}, $t: datetime-tz) -> {{ string }}:
  match
    let $c2 in wm_slot_{n}_fillers($c{"" if plain else ", $w, $p, $k"});
  match let $j2, $d2, $r2 in wm_decision($c2, $w, $p, $k, $t); $j2 == "holds";
  match
    {{ $d2 < $d; let $near = 1; let $riv = 0; }} or {{ $d2 > $d; let $near = 0; let $riv = 0; }} or
    {{ $d2 == $d; let $near = 0; let $same = wm_slot_{n}_agree($c, $c2{extra}); let $riv = 1 - $same; }};
  reduce $sn = sum($near), $sr = sum($riv);
  match
    {{ $sn > 0; let $s = "overridden"; }} or {{ $sn == 0; $sr > 0; let $s = "conflict"; }} or
    {{ $sn == 0; $sr == 0; let $s = "holds"; }};
  return {{ $s }};

# The contents $c, which holds at depth $d, conflicts with; each with its depth.
fun wm_slot_{n}_rivals($c: {t}, $d: integer, {CTX}, $t: datetime-tz) -> {{ {t}, integer }}:
  match
    let $c2 in wm_slot_{n}_fillers($c{"" if plain else ", $w, $p, $k"});
  match let $j2, $d2, $r2 in wm_decision($c2, $w, $p, $k, $t); $j2 == "holds"; $d2 == $d;
  match let $same = wm_slot_{n}_agree($c, $c2{extra}); $same == 0;
  return {{ $c2, $d2 }};
""" + same_value(t, n, value) + ("" if value == PARAMS_VALUE else f"""
# The slot's statements for named players, each once, with its final judgement.
fun wm_slot_{n}_asked({xs}, {CTX}, $t: datetime-tz) -> {{ proposition, string, integer }}:
  match
{bind_keys(t, keys)}
  match $c isa {t}, links ({links(keys, "$m")});
  select $c, $w, $p, $k, $t; distinct;
  match let $s in wm_statement($c, $w, $p, $k);
  select $s, $w, $p, $k, $t; distinct;
  match let $j, $d, $r in wm_judged($s, $w, $p, $k, $t);
  return {{ $s, $j, $d }};

# How many of them are in dispute.
fun wm_slot_{n}_unsettled({xs}, {CTX}, $t: datetime-tz) -> integer:
  match let $c, $j, $d in wm_slot_{n}_asked({xv}, $w, $p, $k, $t); {{ $j == "disputed"; }} or {{ $j == "conflict"; }};
  return count($c);

# The contents that give the slot one undisputed value other than the thing named $v: they make "the value is $v" false,
# also when nothing named $v is stored. Mirrors model.py _question (the value_of fallback).
fun wm_slot_{n}_excluding({xs}, $v: string, {CTX}, $t: datetime-tz) -> {{ proposition, integer }}:
  match
    let $u = wm_slot_{n}_unsettled({xv}, $w, $p, $k, $t); $u == 0;
  match let $c, $j, $d in wm_slot_{n}_asked({xv}, $w, $p, $k, $t); $j == "holds";
  match
    $c isa {t}, links ({value}: $v2);
    let $n = wm_slot_{n}_is($v, $v2, $w, $p, $k); $n == 0;
  return {{ $c, $d }};

fun wm_slot_{n}_is($v: string, $v2: particular, {CTX}) -> integer:
  match $x isa particular, has wm-id == $v;
  match let $m in wm_members($x, $w, $p, $k); $m is $v2;
  return count($m);

# How many there are, for key players given by name: 0 when the slot leaves the question open.
fun wm_slot_{n}_excluded({names}, $v: string, {CTX}, $t: datetime-tz) -> integer:
  match {named}
  match let $c, $d in wm_slot_{n}_excluding({xv}, $v, $w, $p, $k, $t);
  return count($c);
""")


def scope(n, ctype, t, key, value):
    ck = [a for a, _ in key]
    keys = [b for _, b in key]
    key_rows = " or\n    ".join(
        f'{{ $c links ({b}: $x); let $role = "{a}"; ' + ("$x has wm-id $id; }" if (t, b) in PLAIN else
        "$x isa particular; let $m in wm_members($x, $w, $p, $k); $m has wm-id $id; }") for a, b in key)
    return f"""
# ---- attested constraint: {ctype} gives {t} ({", ".join(keys)}) one {value} ------------------------------------------

# The contents under the same key as $c with another {value}.
fun wm_scope_{n}_others($c: {t}, {CTX}) -> {{ {t} }}:
  match
    $c links ({links(keys, "$x")}, {value}: $v1);
{bind_keys(t, keys)}
  match $c2 isa {t}, links ({links(keys, "$m")}, {value}: $v2);
  match let $same = wm_scope_{n}_is($v1, $v2, $w, $p, $k); $same == 0;
  select $c2; distinct;
  return {{ $c2 }};

fun wm_scope_{n}_is($v: particular, $v2: particular, {CTX}) -> integer:
  match let $m in wm_members($v, $w, $p, $k); $m is $v2;
  return count($m);

# The constraint statements that bind $c and are themselves established at $t (judged without attested constraints).
fun wm_scope_{n}_applying($c: {t}, {CTX}, $t: datetime-tz) -> {{ {ctype} }}:
  match
    $c links ({links(keys, "$x")});
{bind_keys(t, keys)}
  match $s isa {ctype}, links ({links(ck, "$m")});
  select $s, $w, $p, $k, $t; distinct;
  match let $j, $d, $r in wm_decision($s, $w, $p, $k, $t); $j == "holds";
  return {{ $s }};

fun wm_scope_{n}_rivals($c: {t}, {CTX}, $t: datetime-tz) -> {{ {t}, integer }}:
  match let $c2 in wm_scope_{n}_others($c, $w, $p, $k);
  match let $s in wm_scope_{n}_applying($c, $w, $p, $k, $t);
  match let $j, $d, $r in wm_decision($c2, $w, $p, $k, $t); $j == "holds";
  return {{ $c2, $d }};

fun wm_scope_{n}_state($c: {t}, {CTX}, $t: datetime-tz) -> {{ string }}:
  match let $n = wm_scope_{n}_count($c, $w, $p, $k, $t);
    {{ $n > 0; let $s = "conflict"; }} or {{ $n == 0; let $s = "holds"; }};
  return {{ $s }};

fun wm_scope_{n}_count($c: {t}, {CTX}, $t: datetime-tz) -> integer:
  match let $r, $rd in wm_scope_{n}_rivals($c, $w, $p, $k, $t);
  return count($r);

# When $c holds and the constraint puts it in conflict: the attestations that establish the constraint, and the key
# players that $c gives it, each by the smallest of its names. Mirrors model.py _constraint_support (DI-19).
fun wm_scope_{n}_cited($c: {t}, {CTX}, $t: datetime-tz) -> {{ attestation }}:
  match let $j, $d, $r in wm_decision($c, $w, $p, $k, $t); $j == "holds";
  match let $n = wm_scope_{n}_count($c, $w, $p, $k, $t); $n > 0;
  match let $s in wm_scope_{n}_applying($c, $w, $p, $k, $t);
  match let $js, $ds, $rs in wm_decision($s, $w, $p, $k, $t);
  match let $a in wm_support($s, $ds, $w, $p, $k, $t);
  return {{ $a }};

fun wm_scope_{n}_key($c: {t}, {CTX}) -> {{ string, string }}:
  match
    {key_rows};
  reduce $first = min($id) groupby $role, $x;
  return {{ $role, $first }};
"""

def dispatch(slots, scopes):
    """The constraint functions for any content. The last branch is required: without it every content of another type
    would silently disappear from the caller (TL-P-10)."""
    all_ = [(f"slot_{n}", s[0], "$d, ") for n, s in slots] + [(f"scope_{n}", s[1], "") for n, s in scopes]
    states = "\n".join(f"    {{ $c isa {t}; let $s{i} in wm_{f}_state($c, {d}$w, $p, $k, $t); let $s = $s{i}; }} or"
                       for i, (f, t, d) in enumerate(all_))
    other = " ".join(f"not {{ $c isa {t}; }};" for _, t, _ in all_)
    rivals = " or\n    ".join(f"{{ $c isa {t}; let $r, $rd{i} in wm_{f}_rivals($c, {d}$w, $p, $k, $t); let $rd = $rd{i}; }}"
                               for i, (f, t, d) in enumerate(all_))
    return f"""
# ---- for any content ---------------------------------------------------------------------------------------------------

# What the single-value constraints make of a content that holds at depth $d.
fun wm_constrained($c: proposition, $d: integer, {CTX}, $t: datetime-tz) -> {{ string }}:
  match
{states}
    {{ {other} let $s = "holds"; }};
  return {{ $s }};

# The contents that a content holding at depth $d conflicts with, each with its own depth.
fun wm_rivals($c: proposition, $d: integer, {CTX}, $t: datetime-tz) -> {{ proposition, integer }}:
  match
    {rivals};
  return {{ $r, $rd }};
"""


def numbered(items, label):
    """[(function name part, item)]: the type's name, with a number when a type declares several slots."""
    out, seen = [], {}
    for s in items:
        n = label(s).replace("-", "_")
        seen[n] = seen.get(n, 0) + 1
        out.append((n if seen[n] == 1 else f"{n}_{seen[n]}", s))
    return out


def scopes_for(modules):
    return numbered([s for s in SCOPES if s[4] in modules], lambda s: s[0])


def build(slots=None, modules=()):
    slots = CORE_SLOTS if slots is None else slots
    ns = numbered(slots, lambda s: s[0])
    sc = scopes_for(modules)
    six = ("# LAYER 6, SINGLE-VALUE CONSTRAINTS. Generated by library.py from the database's slot records: do not edit.\n"
           "define\n" + "".join(slot(n, *s) for n, s in ns) + "".join(scope(n, *s[:4]) for n, s in sc) + dispatch(ns, sc))
    return [(f.name, f.read_text()) for f in sorted(HERE.glob("[1-5]-*.tql"))] + [("6-constraints.tql", six)] + \
        [(f.name, f.read_text()) for f in sorted(HERE.glob("7-*.tql"))]


def one_text(parts, shared=False):
    """One define query: functions of several layers refer to each other, so they are defined together."""
    text = "define\n" + "\n".join(t.split("\ndefine\n", 1)[1] for _, t in parts)
    return share(text) if shared else text


# The functions several callers ask with the same arguments. Each is correct as written; share() only saves work.
SHARED = re.compile(r"wm_(link_state|members|considered|slot_\w+_asked)")


def share(text):
    """TL-P-9 workaround: TypeDB 3.14.1 keeps the results of recursive functions and evaluates any other function again at
    every call. For each listed function F this renames the body to F_once and defines F as "F_once, or F itself". The
    second branch adds no answers. To retire it when the engine shares calls: delete this function and SHARED."""
    def wrap(m):
        name, params, returns = m["name"], m["params"], m["returns"]
        if not SHARED.fullmatch(name):
            return m[0]
        args = ", ".join(re.findall(r"\$\w+", params))
        kinds = [k.strip() for k in returns.split(",")]
        copied = [k in ("string", "integer", "double", "boolean", "datetime-tz") for k in kinds]      # a value needs a copy per branch (TL-P-3)

        def branch(callee, tag):
            got = ", ".join(f"${tag}{i}" if c else f"$o{i}" for i, c in enumerate(copied))
            return f"{{ let {got} in {callee}({args}); " + "".join(
                f"let $o{i} = ${tag}{i}; " for i, c in enumerate(copied) if c) + "}"
        out = ", ".join(f"$o{i}" for i in range(len(kinds)))
        return (f"fun {name}({params})\n    -> {{ {returns} }}:\n  match\n    {branch(name + '_once', 'p')} or\n"
                f"    {branch(name, 'q')};\n  return {{ {out} }};\n\nfun {name}_once({params})\n    -> {{ {returns} }}:")
    return re.sub(r"^fun (?P<name>\w+)\((?P<params>[^)]*)\)\s*-> \{ (?P<returns>[^}]*) \}:", wrap, text, flags=re.M)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--modules", nargs="*", default=[])
    ap.add_argument("--shared", action="store_true", help="apply the TL-P-9 workaround")
    a = ap.parse_args()
    print(one_text(build(modules=a.modules), a.shared))
