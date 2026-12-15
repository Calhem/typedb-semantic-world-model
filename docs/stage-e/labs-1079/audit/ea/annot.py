import ast, sys, pathlib
fn=ann=ret=0
for f in pathlib.Path(sys.argv[1]).rglob("*.py"):
    for n in ast.walk(ast.parse(f.read_text())):
        if isinstance(n, ast.FunctionDef):
            fn+=1
            args=[a for a in n.args.args if a.arg not in ("self","cls")]
            if any(a.annotation for a in args): ann+=1
            if n.returns: ret+=1
print("functions", fn, "with any param annotation", ann, "with return annotation", ret)
