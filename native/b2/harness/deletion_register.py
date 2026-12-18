"""The B2 deletion register, computed from the code: for each Python function that the native readers make
redundant, where it is defined, every function in src/ that calls it, and the stage after which it can go.

    python3 -I native/b2/harness/deletion_register.py      # writes native/b2/results/deletion-register.json

A call is found statically (`name(` or `.name(` inside a function body, by the ast). Dynamic calls (getattr) are not
seen; none of the listed functions is called that way (checked by grep for each name as a string)."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src/worldmodel"

# function -> (group, the stage after which it can be deleted, why), from the B2 proposal §5
REGISTER = {}
for names, group, stage in [
    (["holds", "judgement", "value_at", "value_of", "_value", "_question", "_answer", "_combined", "_judge", "_class",
      "_conflicts", "_alternatives", "_constraint_support", "facts_about", "_contents", "_slot_rivals", "history"],
     "core reader paths (model.py, judgement.py mixin)", "B2 integration approved, switch on for one evaluation cycle"),
    (["without_attested", "attested_conflict", "collection_status"], "judgement.py rules",
     "B2 integration approved, switch on for one evaluation cycle"),
    (["_load", "_level", "_filters", "_world_chain", "_supersessions", "_anchored", "_absent", "_view", "visible",
      "identity", "_identity_links", "_linked_ids", "_selective_identity", "_role_maps"], "the loader",
     "the last caller moved: B3-B5 readers, move, destroy, exists"),
    (["acceptance_state", "superseded", "usable", "in_interval", "verdict", "applicability", "decide", "answer_status"],
     "semantics.py rules", "the last caller moved (B3-B5); temporal ordering stays until B4 is native"),
]:
    for n in names:
        REGISTER[n] = (group, stage)


def functions(tree, path):
    """(qualified name, node) of every function, methods as Class.name."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append((f"{path.stem}.{node.name}.{f.name}", f))
    for f in tree.body:
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((f"{path.stem}.{f.name}", f))
    return out


def main():
    defs, calls = {}, {}
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text())
        for qual, fn in functions(tree, path):
            short = qual.split(".")[-1]
            if short in REGISTER:
                defs.setdefault(short, []).append(f"{path.relative_to(ROOT)}:{fn.lineno} ({qual})")
            for node in ast.walk(fn):
                if isinstance(node, ast.Call):
                    f = node.func
                    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
                    if name in REGISTER and name != short:
                        calls.setdefault(name, set()).add(qual)
    out = []
    for name, (group, stage) in REGISTER.items():
        callers = sorted(calls.get(name, ()))
        out.append({"function": name, "group": group, "defined": defs.get(name, ["not found"]),
                    "callers": callers, "caller_count": len(callers), "removable_after": stage})
    (ROOT / "native/b2/results").mkdir(exist_ok=True)
    (ROOT / "native/b2/results/deletion-register.json").write_text(json.dumps(out, indent=1) + "\n")
    for e in out:
        print(f'{e["function"]:22} {e["caller_count"]:3} callers  {e["group"]}')


if __name__ == "__main__":
    main()
