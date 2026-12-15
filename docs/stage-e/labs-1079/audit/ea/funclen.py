import ast, sys, pathlib
rows=[]
for f in sorted(pathlib.Path(sys.argv[1]).glob("*.py")):
    for n in ast.walk(ast.parse(f.read_text())):
        if isinstance(n,(ast.FunctionDef,)):
            rows.append((n.end_lineno-n.lineno+1, f"{f.name}:{n.lineno} {n.name}"))
for r in sorted(rows, reverse=True)[:15]: print(*r)
