"""Reserved-word compatibility of TypeQL text across TypeDB 3.x, and the has-quality role rename for the export.

    uv run --offline python -I native/compat/reserved.py FILE.tql ...      # report identifiers reserved in any 3.x

TypeDB rejects a reserved word used as a type, role or function name with SYR16 ("The reserved keyword '{identifier}'
cannot be used as an identifier.", query/definable_resolution.rs). Which words are reserved depends on the TypeQL
version the server is built with (typeql::is_reserved_keyword, rust/typeql.rs):

- TypeQL 3.0.0 to 3.8.2 (TypeDB 3.0.0 to 3.8.3): every name of token::Kind, token::Keyword, token::Order and
  token::BooleanValue, which includes `value`, `label`, `check`, `let`, `abstract` and `groupby`;
- TypeQL 3.8.4-rc0 onwards (TypeDB 3.10.0-rc2 onwards, 3.14.1 included): the explicit KEYWORDS list below, introduced
  by typedb/typeql commit daee7bf7 (#439, 2026-04-15). `value` is not in it.
Both lists are copied from the TypeQL source at the tags named; nothing here asks a server."""
import re
import sys

# TypeQL 3.8.2 rust/common/token.rs: Kind, Keyword, Order, BooleanValue (the identifier-shaped names)
RESERVED_3_0_TO_3_8 = frozenset("""entity relation attribute role abstract as alias check first from fun has iid in is
    isa label last let links not of or owns plays relates return struct sub try value groupby asc desc true false""".split())
# TypeQL 3.8.4-rc0 to 3.16.0-rc0 and master rust/typeql.rs: KEYWORDS (42 words, unchanged across those tags)
RESERVED_3_10_ON = frozenset("""with given match fetch update define undefine redefine insert put delete end entity
    relation attribute role asc desc struct fun return alias sub owns as plays relates iid isa links has is or not try
    in true false of from first last""".split())
LISTS = {"TypeDB 3.0.0-3.8.x (TypeQL <= 3.8.2)": RESERVED_3_0_TO_3_8,
         "TypeDB 3.10.0-rc2 onwards (TypeQL >= 3.8.4-rc0)": RESERVED_3_10_ON}

NAME = r"[A-Za-z_][A-Za-z0-9_-]*"


def strip(text):
    """The text without comments and string literals, which never hold identifiers."""
    text = re.sub(r'"(?:[^"\\]|\\.)*"', '""', text)
    return re.sub(r"#[^\n]*", "", text)


def identifiers(text):
    """(kind, name) for every name in an identifier position: type, role and function names."""
    t, out = strip(text), set()
    for m in re.finditer(rf"\b(entity|relation|attribute|struct)\s+({NAME})", t):
        out.add(("type", m[2]))
    for m in re.finditer(rf"\b(sub!?|isa!?|owns|has|label)\s+({NAME})(?!\s*:)", t):
        out.add(("type", m[2]))
    for m in re.finditer(rf"\brelates\s+({NAME})(?:\s+as\s+({NAME}))?", t):
        out.add(("role", m[1]))
        if m[2]:
            out.add(("role", m[2]))
    for m in re.finditer(rf"\b({NAME}):({NAME})\b", t):          # scoped role labels: has-quality:value
        out.add(("type", m[1]))
        out.add(("role", m[2]))
    for m in re.finditer(rf"[(,]\s*({NAME})\s*:\s*\$", t):          # role bindings: links (value: $v)
        out.add(("role", m[1]))
    for m in re.finditer(rf"\bfun\s+({NAME})\s*\(", t):
        out.add(("function", m[1]))
    for m in re.finditer(r"(?<![\w$-])([A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]*)\s*\(", t):   # calls: names have a _
        out.add(("function", m[1]))
    return out


def conflicts(text):
    """{version range: sorted [(kind, name)]} for the identifiers that range reserves."""
    ids = identifiers(text)
    return {label: sorted(i for i in ids if i[1] in words) for label, words in LISTS.items()}


# ---- the compatibility rename -----------------------------------------------------------------------------------------
OLD_ROLE, NEW_ROLE = "value", "measured-value"


def rename_value_role(text):
    """has-quality's role `value` as `measured-value`, in schema text: the declaration `relates value` inside
    `relation has-quality` and every scoped label `has-quality:value`. Nothing else named `value` changes (an
    attribute's `value string` is the value-type keyword). Raises if the text has a role binding `value: $x`, which
    would need the relation's type to rename safely."""
    if re.search(r"[(,]\s*value\s*:\s*\$", strip(text)):
        raise ValueError("a `value:` role binding: rename it by hand")

    def relation(m):
        return re.sub(r"\brelates value\b", f"relates {NEW_ROLE}", m[0])
    out = re.sub(r"\brelation has-quality\b[^;]*;", relation, text)
    out = re.sub(r"\bhas-quality:value\b", f"has-quality:{NEW_ROLE}", out)
    return out


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        for label, found in conflicts(open(p, encoding="utf-8").read()).items():
            if found:
                bad += 1
                print(f"{p}: {label}: {found}")
    sys.exit(1 if bad else 0)
