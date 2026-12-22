"""Install-time checks of the native library text against known TypeDB 3.14.1 engine defects.

TL-P-11 (B2.3): inside a disjunction branch, a function call that leaves one of the callee's returned columns unused,
with an argument bound only in that branch (a literal, or a variable first bound there), can panic the server. The
library must avoid that form: return only the columns the caller needs, or bind the arguments outside the
disjunction. NativeReaders.install refuses a library that contains it."""
import re

CALL = re.compile(r"let\s+((?:\$\w+\s*,\s*)+\$\w+)\s+in\s+(\w+)\(([^()]*)\)")
LITERAL = re.compile(r'^(".*"|-?\d+(\.\d+)?|\d{4}-\d{2}-\d{2}T[\w:.+-]+|true|false)$')


def _branches(body):
    """(start, end) of every brace group that is a disjunction branch: directly followed or preceded by `or`."""
    spans, stack = [], []
    for i, ch in enumerate(body):
        if ch == "{":
            stack.append(i)
        elif ch == "}" and stack:
            spans.append((stack.pop(), i + 1))
    def is_branch(s, e):
        return re.match(r"\s*or\b", body[e:]) or re.search(r"\bor\s*$", body[:s])
    return [(s, e) for s, e in spans if is_branch(s, e)]


def tlp11_sites(text):
    """[(function, call)] for each call of the TL-P-11 form in a library text."""
    found = []
    for fun in re.split(r"\n(?=fun )", text):
        m = re.match(r"fun (\w+)\(", fun)
        if not m:
            continue
        for s, e in _branches(fun):
            branch = fun[s:e]
            outside = fun[:s] + fun[e:]
            for call in CALL.finditer(branch):
                cols = [c.strip() for c in call.group(1).split(",")]
                rest = fun.replace(call.group(0), "", 1)
                unused = [c for c in cols if not re.search(re.escape(c) + r"\b", rest)]
                args = [a.strip() for a in call.group(3).split(",") if a.strip()]
                local = [a for a in args if LITERAL.match(a) or
                         (a.startswith("$") and not re.search(re.escape(a) + r"\b", outside))]
                if unused and local:
                    found.append((m.group(1), call.group(0)))
    return found


def check(text):
    sites = tlp11_sites(text)
    if sites:
        raise ValueError("native library refused: TL-P-11 form (a call in a disjunction branch leaving a returned column "
                         "unused, with a branch-local argument) in " + "; ".join(f"{f}: {c}" for f, c in sites))
