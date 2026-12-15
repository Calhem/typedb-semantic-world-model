"""For each dict literal with >=3 string-constant keys, the innermost enclosing function (module:function)."""
import ast, sys, pathlib, collections
root = pathlib.Path(sys.argv[1])
owner = collections.Counter(); keys = collections.defaultdict(set); underscore = collections.Counter()
for f in sorted(root.glob("*.py")):
    tree = ast.parse(f.read_text())
    def visit(node, fn):
        for ch in ast.iter_child_nodes(node):
            nfn = f"{f.stem}.{ch.name}" if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
            if isinstance(ch, ast.Dict) and len(ch.keys) >= 3 and all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in ch.keys if k is not None):
                owner[fn] += 1
                ks = [k.value for k in ch.keys if k is not None]
                keys[fn].add(tuple(sorted(ks)))
                if any(k.startswith("_") for k in ks): underscore[fn] += 1
            visit(ch, nfn)
    visit(tree, f"{f.stem}.<module>")
for fn, n in sorted(owner.items()):
    print(f"{n:3d} {len(keys[fn]):3d} {underscore[fn]:2d} {fn}")
print("total", sum(owner.values()))
