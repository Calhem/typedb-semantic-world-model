"""Static size of a query's call tree: how many function bodies TypeDB 3.14.1 may instantiate for one evaluation.

    python3 harness/calltree.py [NAME ...]

A plain function is instantiated once per call site (TL-P-9), so nesting multiplies. A recursive function is tabled:
its body is instantiated once per distinct argument, so each call to it counts as 1. This is a design metric."""
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
import library  # noqa: E402


def calls(text):
    out = {}
    for m in re.finditer(r"^fun ([\w-]+)\((.*?)(?=^fun |\Z)", text, re.M | re.S):
        body = re.sub(r"#.*", "", m[2])
        out[m[1]] = re.findall(r"\b(wm_\w+)\(", body)
    return out


def size(name, g, memo):
    if name not in memo:
        memo[name] = 0
        memo[name] = 1 + sum(1 if c in g.get(c, []) else size(c, g, memo) for c in g.get(name, []))
    return memo[name]


if __name__ == "__main__":
    g = calls(library.one_text(library.build(modules=["profile:organisation"])))
    memo = {}
    for n in sys.argv[1:] or g:
        print(f"{size(n, g, memo):8d}  {n}")
