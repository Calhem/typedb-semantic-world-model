"""Statements following return/raise/continue/break in the same block; duplicate defs in a class or module."""
import ast, sys, pathlib, collections
for f in sorted(pathlib.Path(sys.argv[1]).rglob("*.py")):
    tree = ast.parse(f.read_text())
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list):
                for i, st in enumerate(block[:-1]):
                    if isinstance(st, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
                        print(f"unreachable {f}:{block[i+1].lineno}-{block[-1].end_lineno} after line {st.lineno}")
                        break
        if isinstance(node, (ast.ClassDef, ast.Module)):
            names = collections.Counter(n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)))
            for n, c in names.items():
                if c > 1:
                    print(f"duplicate def {f}: {getattr(node,'name','<module>')}.{n} x{c}")
