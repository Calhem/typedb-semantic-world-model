"""B2's generated TypeQL (layer 9g): functions per single-value slot and per attested constraint that native `judgement`
(B2.2b) needs, built from the same declarations as B1's layer 6 (library.numbered over the database's slots, and
library.scopes_for). Like layer 6 it depends on the database's own slot records. Do not edit the output: change this
file. Every function mirrors a step of judgement.py JudgementMixin._records."""
from library import CTX, PARAMS_VALUE, PLAIN, bind_keys, links, numbered, scopes_for


def declared_rivals(slots):
    """wm_declared_rivals: the contents a content holding at depth $d conflicts with under the type's own (declared)
    single-value slots: the union over the slots, as model.py _conflicts. No row for a type without slots."""
    ns = numbered(slots, lambda s: s[0])
    if not ns:
        return ""
    branches = " or\n    ".join(
        f"{{ $c isa {s[0]}; let $r, $rd{i} in wm_slot_{n}_rivals($c, $d, $w, $p, $k, $t); }}"
        for i, (n, s) in enumerate(ns))
    return f"""
# The contents that $c, holding at depth $d, conflicts with under declared single-value slots (each content once).
# Mirrors model.py _conflicts as judgement.py _records uses it for Constraint("declared").rivals.
fun wm_declared_rivals($c: proposition, $d: integer, {CTX}, $t: datetime-tz) -> {{ proposition }}:
  match
    {branches};
  select $r; distinct;
  return {{ $r }};
"""


def scope(n, ctype, t, key, value):
    ck = [a for a, _ in key]
    keys = [b for _, b in key]
    return f"""
# ---- attested constraint {ctype} ({t}) for judgement records -----------------------------------------------------------

# Other contents under $c's key that give another {value} and hold at $t, before constraints. Above 0 the constraint is
# evaluated for $c (judgement.py _attested_conflicts: only keys whose holders give two or more values).
fun wm_scope_{n}_contested($c: {t}, {CTX}, $t: datetime-tz) -> integer:
  match let $c2 in wm_scope_{n}_holders($c, $w, $p, $k, $t);
  return count($c2);

# The same contents: the rivals the constraint gives $c when it applies.
fun wm_scope_{n}_holders($c: {t}, {CTX}, $t: datetime-tz) -> {{ {t} }}:
  match let $c2 in wm_scope_{n}_others($c, $w, $p, $k);
  match let $j, $d, $r in wm_decision($c2, $w, $p, $k, $t); $j == "holds";
  return {{ $c2 }};

# The statements of the {ctype} constraint under $c's key, whatever their judgement (judgement.py _judge_constraints).
fun wm_scope_{n}_statement($c: {t}, {CTX}) -> {{ proposition }}:
  match
    $c links ({links(keys, "$x")});
{bind_keys(t, keys)}
  match $s isa {ctype}, links ({links(ck, "$m")});
  select $s, $w, $p, $k; distinct;
  match let $st in wm_statement($s, $w, $p, $k);
  select $st; distinct;
  return {{ $st }};
"""


def value_holders(slots):
    """B2.3: per declared slot, the contents in $c's slot that hold before constraints, with their depth and whether
    they give $c's value; and the dispatch over every declared slot of a content's type. The value readers apply only
    declared slots (model.py _value), and only among the contents a question is about, so the caller restricts these
    rows to its own contents. No row for a type without declared slots."""
    ns = numbered(slots, lambda s: s[0])
    if not ns:
        return ""
    out = []
    for n, (t, keys, value) in ns:
        plain = all((t, r) in PLAIN for r in keys)
        extra = "" if value == PARAMS_VALUE else ", $w, $p, $k"
        out.append(f"""
# The contents filling the same {t} slot as $c that hold at $t before constraints: each with its world depth, and 1 when
# it gives the same value as $c (else 0). $c itself is among them when it holds.
fun wm_slot_{n}_holders($c: {t}, {CTX}, $t: datetime-tz) -> {{ {t}, integer, integer }}:
  match let $c2 in wm_slot_{n}_fillers($c{"" if plain else ", $w, $p, $k"});
  match let $j2, $d2, $r2 in wm_decision($c2, $w, $p, $k, $t); $j2 == "holds";
  match let $same = wm_slot_{n}_agree($c, $c2{extra});
  return {{ $c2, $d2, $same }};
""")
    branches = " or\n    ".join(f"{{ $c isa {s[0]}; let $h, $hd{i}, $hs{i} in wm_slot_{n}_holders($c, $w, $p, $k, $t); "
                                  f"let $hd = $hd{i}; let $hs = $hs{i}; }}" for i, (n, s) in enumerate(ns))
    out.append(f"""
# For any content: the holders of every declared slot of its type (see wm_slot_*_holders). Mirrors the slots that
# model.py _judge (nearer-world override) and _conflicts (one value per slot) compare.
fun wm_value_holders($c: proposition, {CTX}, $t: datetime-tz) -> {{ proposition, integer, integer }}:
  match
    {branches};
  return {{ $h, $hd, $hs }};
""")
    return "".join(out)


def subsets(roles):
    from itertools import combinations
    return [set(c) for n in range(1, len(roles) + 1) for c in combinations(sorted(roles), n)]


def value_tag(asked, keys):
    """The name part of a value-state function: "key" when the question's roles are among the slot's key roles (its
    contents are then exactly the slot's fillers), else the question's roles."""
    return "key" if set(asked) <= set(keys) else "_".join(r.replace("-", "_") for r in sorted(asked))


def value_states(slots, roles):
    """B2.3: per declared slot and per set of roles a value question can name, the state of one statement: its polarity
    decision (wm_decision), then, if it holds, the slot among the question's own contents: "overridden" when one of them
    holds nearer, "conflict" when one at the same depth gives another value (wm_value_state). The question's contents
    are the slot's fillers when it names only key roles; otherwise the holders are kept to those naming the question's
    players (by wm_subject_ids). The branch on the decision is inside these functions, never inline in a reader's
    query (TL-P-1). Mirrors model.py _value with _judge and _conflicts."""
    out = []
    for n, (t, keys, value) in numbered(slots, lambda s: s[0]):
        done = set()
        for asked in subsets(roles.get(t, keys)):
            tag = value_tag(asked, keys)
            if tag in done:                             # one "key" function per slot
                continue
            done.add(tag)
            names = [] if tag == "key" else sorted(asked)
            args = "".join(f"$i{j}: string, " for j in range(len(names)))
            pass_ = "".join(f"$i{j}, " for j in range(len(names)))
            keep = "".join(f"\n    $h links ({r}: $n{j}); $n{j} has wm-id == $ni{j}; let $ni{j} in wm_subject_ids($i{j}, $w, $p, $k);"
                           for j, r in enumerate(names))
            out.append(f"""
# A {t} statement's state for a value question naming {"key roles only" if tag == "key" else ", ".join(names)}: (state, depth, basis rank).
fun wm_slot_{n}_value_{tag}($s: {t}, {args}{CTX}, $t: datetime-tz) -> {{ string, integer, integer }}:
  match let $j0, $d, $r in wm_decision($s, $w, $p, $k, $t);
  match
    {{ $j0 != "holds"; let $st = $j0; }} or
    {{ $j0 == "holds"; let $st0 in wm_slot_{n}_within_{tag}($s, $d, {pass_}$w, $p, $k, $t); let $st = $st0; }};
  return {{ $st, $d, $r }};

# What the statement adds to the question's status (wm_value_tally); 0s when nothing decides it.
fun wm_slot_{n}_tally_{tag}($s: {t}, {args}{CTX}, $t: datetime-tz) -> integer, integer, integer, integer:
  match let $st, $d, $r in wm_slot_{n}_value_{tag}($s, {pass_}$w, $p, $k, $t);
  match let $nd, $n2, $n1, $nk in wm_value_tally($st, $r);
  return sum($nd), sum($n2), sum($n1), sum($nk);

fun wm_slot_{n}_within_{tag}($s: {t}, $d: integer, {args}{CTX}, $t: datetime-tz) -> {{ string }}:
  match let $h, $hd, $hs in wm_slot_{n}_holders($s, $w, $p, $k, $t);{keep}
  match
    {{ $hd < $d; let $near = 1; let $riv = 0; }} or {{ $hd == $d; let $near = 0; let $riv = 1 - $hs; }} or
    {{ $hd > $d; let $near = 0; let $riv = 0; }};
  reduce $sn = sum($near), $sr = sum($riv);
  match let $st in wm_value_state("holds", $sn, $sr);
  return {{ $st }};
""")
    return "".join(out)


def text(slots, modules, roles=None):
    """Layer 9g for a database: the declared-rivals dispatch, the attested-constraint functions and (B2.3) the value
    readers' slot holders."""
    return ("# LAYER 9g, JUDGEMENT RECORDS AND VALUES, GENERATED by native/b2/generated.py from the database's slots and "
            "profiles: do not edit.\ndefine\n" + declared_rivals(slots)
            + "".join(scope(n, *s[:4]) for n, s in scopes_for(modules)) + value_holders(slots)
            + value_states(slots, roles or {}))
