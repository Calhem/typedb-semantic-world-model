"""Count dict literals with only string-constant keys (>=3 keys) in production modules: implicit record shapes."""
import ast, sys, pathlib, collections
root = pathlib.Path(sys.argv[1])
shapes = collections.defaultdict(list)
total = 0
for f in sorted(root.glob("*.py")):
    tree = ast.parse(f.read_text())
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict) and len(n.keys) >= 3 and all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in n.keys if k is not None):
            keys = tuple(sorted(k.value for k in n.keys if k is not None))
            shapes[keys].append(f"{f.name}:{n.lineno}")
            total += 1
print("dict literals (>=3 string keys):", total, "distinct key sets:", len(shapes))
for k, locs in sorted(shapes.items(), key=lambda i: -len(i[1])):
    print(len(locs), k[:8], locs[:4])
