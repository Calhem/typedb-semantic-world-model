"""LABS-1.078 items 109-113: a preliminary quantitative baseline of the production code (read only).

Production Python = src/worldmodel/**/*.py (tests, benchmarks, evaluation, probes, scripts, docs and generated files
excluded; example worlds reported apart). Production TypeQL = schema/**/*.tql (module and profile files) plus TypeQL
embedded in Python string literals (queries the readers and writers send).

Measures use Python's own ast and tokenize (no third-party tool is installed in the project):
- code lines: physical lines holding at least one token other than a comment, newline or docstring;
- functions: every def / async def (methods and nested functions included), lambdas excluded;
- cyclomatic complexity: McCabe's count per function, 1 + decision points (if/elif, for, while, except, with-free
  boolean operators counted per extra operand, comprehension ifs and loops, conditional expressions, assert, match
  case); nested functions are counted separately, not in their parent;
- embedded TypeQL: string literals (f-strings included, joined literal parts) containing a TypeQL clause keyword at
  a word boundary (match, insert, define, delete, fetch, put, update, redefine, undefine, reduce, select, fun) and
  `isa` or `$`; lines counted as the literal's physical lines.
Usage: python3 -I e3_baseline.py <repo> <out.json> <out.md>
"""
import ast
import io
import json
import re
import sys
import tokenize
from collections import Counter
from pathlib import Path

REPO, OUTJ, OUTM = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
PKG = REPO / "src" / "worldmodel"
KW = re.compile(r"\b(match|insert|define|delete|fetch|put|update|redefine|undefine|reduce|select|fun)\b")


def code_lines(text, tree):
    doc = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            b = node.body[0]
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                doc.update(range(b.lineno, b.end_lineno + 1))
    lines = set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                        tokenize.ENDMARKER):
            continue
        for ln in range(tok.start[0], tok.end[0] + 1):
            if ln not in doc:
                lines.add(ln)
    return len(lines), len(doc)


class CC(ast.NodeVisitor):
    def __init__(self):
        self.n = 1

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.Assert, ast.ExceptHandler)):
            self.n += 1
        elif isinstance(node, ast.BoolOp):
            self.n += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            self.n += 1 + len(node.ifs)
        elif isinstance(node, ast.match_case):
            self.n += 1
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                self.visit(child)


def complexity(fn):
    v = CC()
    for child in fn.body:
        v.visit(child)
    return v.n


def literal_text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
    return None


def typeql_literals(tree):
    out, seen = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                seen.add(id(v))
        if id(node) in seen:
            continue
        t = literal_text(node)
        if t and KW.search(t) and ("isa" in t or "$" in t):
            out.append((node.lineno, node.end_lineno - node.lineno + 1))
    return out


def analyse(path):
    text = path.read_text()
    tree = ast.parse(text)
    code, doc = code_lines(text, tree)
    fns = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    cc = sorted(((complexity(f), f.name, f.lineno) for f in fns), reverse=True)
    tq = typeql_literals(tree)
    return {"physical_lines": len(text.splitlines()), "code_lines": code, "docstring_lines": doc,
            "functions": len(fns), "classes": sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree)),
            "complexity_max": cc[0][0] if cc else 0,
            "complexity_mean": round(sum(c for c, _, _ in cc) / len(cc), 2) if cc else 0,
            "functions_complexity_over_10": sum(1 for c, _, _ in cc if c > 10),
            "functions_complexity_over_20": sum(1 for c, _, _ in cc if c > 20),
            "most_complex": [f"{n} (line {ln}): {c}" for c, n, ln in cc[:3]],
            "typeql_literals": len(tq), "typeql_literal_lines": sum(n for _, n in tq)}


def tql_stats(path):
    lines = path.read_text().splitlines()
    body = [ln for ln in lines if ln.strip() and not ln.strip().startswith("#")]
    return {"physical_lines": len(lines), "typeql_lines": len(body),
            "functions": sum(1 for ln in body if ln.lstrip().startswith("fun "))}


py = {str(p.relative_to(REPO)): analyse(p) for p in sorted(PKG.rglob("*.py")) if "__pycache__" not in p.parts}
tql = {str(p.relative_to(REPO)): tql_stats(p) for p in sorted((REPO / "schema").rglob("*.tql"))}

# public readers and writers of WorldModel: methods defined on its mixins and on WorldModel itself
classes = {}
for p in PKG.glob("*.py"):
    for node in ast.parse(p.read_text()).body:
        if isinstance(node, ast.ClassDef) and (node.name.endswith("Mixin") or node.name == "WorldModel"):
            classes[node.name] = (p.name, node)
methods = {}
for cname, (fname, node) in classes.items():
    for f in node.body:
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = {c.func.attr for c in ast.walk(f) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                     and isinstance(c.func.value, ast.Name) and c.func.value.id == "self"}
            args = [a.arg for a in f.args.args]
            methods.setdefault(f.name, []).append({"module": fname, "class": cname, "calls": calls, "args": args,
                                                   "line": f.lineno})
writers = {n for n, ds in methods.items() if any("operation" in d["calls"] for d in ds)}
changed = True
while changed:                                            # a method that calls a writer writes
    new = {n for n, ds in methods.items() if n not in writers and any(d["calls"] & writers for d in ds)}
    changed = bool(new)
    writers |= new
inventory = {"readers": {}, "writers": {}, "administration and introspection": {}}
for n, ds in sorted(methods.items()):
    if n.startswith("_"):
        continue
    d = ds[-1]
    kind = ("writers" if n in writers else "readers" if "world" in d["args"] else
            "administration and introspection")
    inventory[kind][n] = f"{d['module']} ({d['class']}, line {d['line']})"
# profile readers and writers: module-level public functions taking the model as `wm`
for fname in ("mechanical.py", "organisation.py", "laboratory.py"):
    for f in ast.parse((PKG / fname).read_text()).body:
        if isinstance(f, ast.FunctionDef) and not f.name.startswith("_") and f.args.args and f.args.args[0].arg == "wm":
            calls = {c.func.attr for c in ast.walk(f) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                     and isinstance(c.func.value, ast.Name) and c.func.value.id == "wm"}
            kind = ("writers" if calls & (writers | {"operation"}) else
                    "readers" if "world" in [a.arg for a in f.args.args] else "administration and introspection")
            inventory[kind][f"{fname[:-3]}.{f.name}"] = f"{fname} (profile function, line {f.lineno})"
by_module = {k: Counter(v.split(" ")[0] for v in vs.values()) for k, vs in inventory.items()}

res = {"python": py, "typeql_files": tql, "inventory": inventory, "inventory_by_module": by_module}
OUTJ.write_text(json.dumps(res, indent=1, default=list) + "\n")

core = {k: v for k, v in py.items() if "/examples/" not in k}
ex = {k: v for k, v in py.items() if "/examples/" in k}
tot = lambda d, key: sum(v[key] for v in d.values())
md = ["# E3 preliminary architectural baseline (LABS-1.078 items 109-113)", "",
      "Measured on main at the integrated DI-29 revision, read only. Method and definitions: the header of "
      "`e3-baseline.json`'s generator (`e3_baseline.py`, recorded beside it).", "",
      "## Totals", "", "| Measure | Value |", "|---|---|",
      f"| Production Python files (excluding example worlds) | {len(core)} |",
      f"| Python code lines | {tot(core, 'code_lines'):,} |",
      f"| Python docstring lines | {tot(core, 'docstring_lines'):,} |",
      f"| Python functions (incl. methods and nested) | {tot(core, 'functions'):,} |",
      f"| Functions with cyclomatic complexity > 10 / > 20 | {tot(core, 'functions_complexity_over_10')} / "
      f"{tot(core, 'functions_complexity_over_20')} |",
      f"| TypeQL embedded in Python: literals / lines | {tot(core, 'typeql_literals')} / "
      f"{tot(core, 'typeql_literal_lines'):,} |",
      f"| TypeQL schema files: files / TypeQL lines (excluding comments, blank) | {len(tql)} / "
      f"{sum(v['typeql_lines'] for v in tql.values()):,} |",
      f"| Schema-defined TypeQL functions | {sum(v['functions'] for v in tql.values())} |",
      f"| Example worlds (Python, reported apart): files / code lines | {len(ex)} / {tot(ex, 'code_lines'):,} |",
      "", "## Python modules", "",
      "| Module | Code lines | Docstring lines | Functions | Classes | CC max | CC mean | CC>10 | CC>20 | "
      "TypeQL literals (lines) | Most complex |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for k, v in sorted(core.items(), key=lambda kv: -kv[1]["code_lines"]):
    md.append(f"| `{k.replace('src/worldmodel/', '')}` | {v['code_lines']:,} | {v['docstring_lines']:,} | "
              f"{v['functions']} | {v['classes']} | {v['complexity_max']} | {v['complexity_mean']} | "
              f"{v['functions_complexity_over_10']} | {v['functions_complexity_over_20']} | "
              f"{v['typeql_literals']} ({v['typeql_literal_lines']}) | {'; '.join(v['most_complex'][:2])} |")
md += ["", "## TypeQL schema files", "", "| File | TypeQL lines | Functions |", "|---|---|---|"]
md += [f"| `{k}` | {v['typeql_lines']} | {v['functions']} |" for k, v in tql.items()]
md += ["", "## Public readers and writers of `WorldModel`", "",
       "Classified from the code: a **writer** opens `self.operation(...)` or calls a writer; a **reader** is any other "
       "public method taking a `world`; everything else is administration and introspection (schema, modules, "
       "identity of types). Methods come from the mixins named; profile readers and writers are module-level functions "
       "taking the model as `wm`, classified by the same rule.", ""]
for kind, items in inventory.items():
    md += [f"### {kind.capitalize()} ({len(items)})", "",
           "By module: " + ", ".join(f"`{m}` {c}" for m, c in by_module[kind].most_common()), "",
           ", ".join(f"`{n}`" for n in items), ""]
OUTM.write_text("\n".join(md) + "\n")
print(md[4:16])
