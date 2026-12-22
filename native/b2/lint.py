"""Checks of the native TypeQL against known TypeDB 3.14.1 engine defects: the library before it is installed
(NativeReaders.install) and every query a native reader generates before it is sent (transport.DriverTransport).

TL-P-11 (B2.3): inside a disjunction branch, a function call that leaves one of the callee's returned columns unused,
with an argument bound only in that branch (a literal, or a variable first bound there), can panic the server. Avoid
the form: return only the columns the caller needs, or bind the arguments outside the disjunction.

The check reads text, not TypeDB's plan. It follows TypeQL's scoping: a fetch subquery `[ ... ]` sees its own pipeline
and the pipelines around it, not its siblings; a disjunction branch does not see its sibling branches; `select` and
`reduce` drop what they do not name. In doubt it refuses: a name bound only in a sibling branch, or first used in a
later stage, does not count as bound outside. What it cannot see: the same form reached in another way inside the
engine (the exact plan that panics is not known), so it lowers the risk and does not remove it."""
import re
from functools import lru_cache

CALL = re.compile(r"let\s+((?:\$[\w-]+\s*,\s*)+\$[\w-]+)\s*(?:\bin\b|=)\s*([\w-]+)\s*\(([^()]*)\)")
LITERAL = re.compile(r'^(".*"|-?\d+(\.\d+)?(dec)?|\d{4}-\d{2}-\d{2}(T[\w:.+-]+)?|true|false)$')
STAGE = re.compile(r"(?<![$\w-])(match|select|reduce|fetch|return|sort|limit|offset|distinct|insert|delete|put|update)(?![\w-])")
DROPS = re.compile(r"(?<![$\w-])(select|reduce)(?![\w-])([^;]*);")


class EngineDefectForm(ValueError):
    """TypeQL refused before it reaches the server: it contains a form that can panic TypeDB 3.14.1."""


def _mask(text):
    """The text with comments blanked and the contents of strings replaced, at the same positions."""
    return re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*',
                  lambda m: " " * len(m.group()) if m.group()[0] == "#" else '"' + "_" * (len(m.group()) - 2) + '"', text)


def _groups(text):
    """((start, end) of every { } group, the same for [ ]), innermost first."""
    out, stack = {"{": [], "[": []}, []
    for i, ch in enumerate(text):
        if ch in "{[":
            stack.append((ch, i))
        elif ch in "}]" and stack:
            kind, s = stack.pop()
            out[kind].append((s, i + 1))
    return out["{"], out["["]


def _chains(text, braces):
    """Every disjunction: the list of its branches, which are { } groups joined by `or`."""
    by_start, chains, joined = {s: (s, e) for s, e in braces}, [], set()
    for s, e in sorted(braces):
        if (s, e) in joined:
            continue
        chain = [(s, e)]
        while m := re.match(r"\s*or\s*(?=\{)", text[chain[-1][1]:]):
            chain.append(by_start[chain[-1][1] + m.end()])
        joined.update(chain)
        if len(chain) > 1:
            chains.append(chain)
    return chains


def _blank(text, spans):
    for s, e in spans:
        text = text[:s] + " " * (e - s) + text[e:]
    return text


def _has(name, text):
    return re.search(re.escape(name) + r"(?![\w-])", text) is not None


def _in_scope(text, brackets, at):
    """The text with everything a position cannot see blanked: subqueries that do not contain it."""
    return _blank(text, [(s, e) for s, e in brackets if not s <= at < e])


def _until_dropped(name, text, at, own):
    """The end of `name`'s life after `at` in its own pipeline: the first select or reduce that does not name it."""
    s, e = own
    braces, _ = _groups(text[at:e])
    flat = _blank(text[at:e], braces)                # stages of this pipeline only
    for m in DROPS.finditer(flat):
        if not _has(name, m.group(2)):
            return at + m.start()
    return e


def _body_sites(body):
    """[call text] for each call of the TL-P-11 form in one function or one query."""
    text = _mask(body)
    braces, brackets = _groups(text)
    found = []
    for chain in _chains(text, braces):
        for s, e in chain:
            for call in CALL.finditer(text, s, e):
                seen = _in_scope(text, brackets, call.start())
                own = min((b for b in brackets if b[0] <= call.start() < b[1]), key=lambda b: b[1] - b[0],
                          default=(0, len(text)))
                if own[0] > s:                       # a subquery inside the branch has its own pipeline
                    continue
                alone = _blank(seen, [b for b in chain if b != (s, e)])                    # without sibling branches
                cols = [c.strip() for c in call.group(1).split(",")]
                rest = _blank(alone, [call.span()])
                unused = [c for c in cols if not _has(c, rest[:_until_dropped(c, rest, e, own)])]
                around = _blank(alone, [(s, e)])
                stage = STAGE.search(_blank(around, [g for g in braces if g[0] >= e]), e)  # the end of this stage
                outside = around[:stage.start() if stage else len(around)]
                args = [a.strip() for a in call.group(3).split(",") if a.strip()]
                local = [a for a in args if LITERAL.match(a) or (a.startswith("$") and not _has(a, outside))]
                if unused and local:
                    found.append((call.start(), body[call.start():call.end()]))
    return [c for _, c in sorted(set(found))]


def _bodies(text):
    """[(name, body)] of the functions a text defines, then of the query after them, if any."""
    out, rest = [], text
    masked = _mask(text)
    starts = [m.start() for m in re.finditer(r"(?<![\w$-])fun\s+[\w-]+\s*\(", masked)]
    if starts:
        for a, b in zip(starts, starts[1:] + [len(text)]):
            end = re.search(r"(?<![$\w-])return(?![\w-])[^;]*;", masked[a:b])
            stop = a + end.end() if end else b
            out.append((re.match(r"fun\s+([\w-]+)", text[a:]).group(1), text[a:stop]))
        rest = text[stop:]
    if rest.strip():
        out.append(("query", rest))
    return out


def tlp11_sites(text):
    """[(function or "query", call)] for each call of the TL-P-11 form in a library text or a query."""
    return [(name, call) for name, body in _bodies(text) for call in _body_sites(body)]


def check(text, what="native library"):
    sites = tlp11_sites(text)
    if sites:
        raise EngineDefectForm(f"{what} refused: TL-P-11 form (a call in a disjunction branch leaving a returned column "
                               "unused, with a branch-local argument) in " + "; ".join(f"{f}: {c}" for f, c in sites))


@lru_cache(maxsize=4096)
def _check_shape(shape):
    check(shape, "native query")


def check_query(text):
    """The check for a generated query, once per query shape: the contents of strings do not matter to it."""
    _check_shape(re.sub(r'"_*"', '""', _mask(text)))
