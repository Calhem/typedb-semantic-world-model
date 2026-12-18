"""LABS-1.084 §4: the complexity baseline, measured from the source (no database needed).

    cd <repo> && python3 -I native/b2/complexity.py --out native/b2/results/complexity.json

Measures, from the files as they are:
- Python production code (`src/worldmodel`), per module and per role: code lines (not blank, comment or docstring),
  functions and methods, classes.
- A static call map. For each production reader: the functions it can reach, whether it reaches the Python loader
  (`WorldModel._load`, which reads attestation records into Python), which rules of `semantics.py` and `judgement.py`
  it applies in Python, and how many query sites it can reach. Calls are resolved by name through `self`, `wm` and
  module aliases, so the map is an over-approximation: a reachable function is not always called.
- TypeQL: production schema files, the B0 experimental functions and the B1 library (canonical text, the generated
  layer 6, and what the shared build adds), in lines and functions.
- Duplicated semantic logic: every B1 function names the Python it mirrors ("Mirrors ..."); each such pair is one rule
  that exists twice today.
- External dependencies, from pyproject.toml and the imports.
Standard library only.
"""
import argparse
import ast
import io
import json
import re
import sys
import tokenize
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src/worldmodel"
sys.path[:0] = [str(ROOT / "native/b1")]

ROLE = {   # what each production module is for
    "semantics": "semantic rules (pure Python)", "judgement": "semantic rules (pure Python)",
    "model": "facade: loader, readers, writers, schema",
    "dynamics": "domain readers and writers", "physical": "domain readers and writers",
    "spatial": "domain readers and writers", "qualities": "domain readers and writers",
    "agency": "domain readers and writers", "organisation": "profile (readers, vocabulary)",
    "laboratory": "profile (readers, vocabulary)", "mechanical": "profile (readers, vocabulary)",
    "profiles": "schema, profiles, compatibility", "compatibility": "schema, profiles, compatibility",
    "migration": "schema, profiles, compatibility", "operations": "schema, profiles, compatibility",
    "keys": "query helpers and keys", "typeql": "query helpers and keys", "__init__": "query helpers and keys",
}
# Production readers: the E2 reader templates (evaluation/e2/readers.py) and the extra ones the B0 harness calls.
# reader -> entry function (WorldModel method unless qualified)
READERS = {
    "holds": "holds", "value_at": "value_at", "value_of": "value_of", "judgement": "judgement", "visible": "visible",
    "identity": "identity", "history": "history", "facts_about": "facts_about", "parts": "parts",
    "transform_between": "transform_between", "where": "where", "poses": "poses", "frame_info": "frame_info",
    "measurements": "measurements", "compare_measurements": "compare_measurements",
    "measurement_calibration": "laboratory.measurement_calibration",
    "calibration_status": "laboratory.calibration_status", "convert": "convert", "causes_of": "causes_of",
    "effects_of": "effects_of", "explain": "explain", "changes": "changes", "process_steps": "process_steps",
    "before": "before", "interval": "interval", "occurrence": "occurrence", "occurrence_status": "occurrence_status",
    "office_holders": "organisation.office_holders",
}
QUERY_CALLS = {"run", "rows", "documents"}          # typeql helpers
SEMANTIC_MODULES = {"semantics", "judgement"}


def code_lines(text):
    """Lines holding code: not blank, not only a comment, not part of a docstring."""
    doc = set()
    tree = ast.parse(text)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                    and isinstance(first.value.value, str):
                doc.update(range(first.lineno, first.end_lineno + 1))
    lines = set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT,
                            tokenize.ENDMARKER, tokenize.ENCODING):
            lines.update(range(tok.start[0], tok.end[0] + 1))
    return len(lines - doc)


def python():
    mods, nodes, calls, queries, imports = {}, {}, defaultdict(set), defaultdict(int), set()
    for p in sorted(SRC.rglob("*.py")):
        rel = p.relative_to(SRC).with_suffix("")
        mod = ".".join(rel.parts)
        text = p.read_text()
        tree = ast.parse(text)
        aliases = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    imports.add(a.name.split(".")[0])
            elif isinstance(n, ast.ImportFrom):
                if n.level == 0 and n.module:
                    imports.add(n.module.split(".")[0])
                for a in n.names:
                    if n.level and (n.module is None):
                        aliases[a.asname or a.name] = a.name
                    elif n.level and n.module:
                        aliases[a.asname or a.name] = n.module.split(".")[-1] + "." + a.name
        for a, target in list(aliases.items()):
            if (SRC / f"{target}.py").exists():
                aliases[a] = target                                  # a module alias, e.g. `from . import semantics as S`
        funcs, classes = 0, 0
        for top in tree.body:
            items = []
            if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
                items.append((f"{mod}.{top.name}", top))
            elif isinstance(top, ast.ClassDef):
                classes += 1
                for m in top.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        items.append((f"{mod}.{top.name}.{m.name}", m))
            for name, fn in items:
                funcs += 1
                nodes[name] = {"module": mod, "lines": fn.end_lineno - fn.lineno + 1}
                for c in ast.walk(fn):
                    if not isinstance(c, ast.Call):
                        continue
                    f = c.func
                    if isinstance(f, ast.Name):
                        calls[name].add(("bare", aliases.get(f.id, f.id), mod))
                    elif isinstance(f, ast.Attribute):
                        v = f.value
                        if isinstance(v, ast.Name) and v.id in ("self", "wm", "cls"):
                            calls[name].add(("method", f.attr, None))
                        elif isinstance(v, ast.Name) and v.id in aliases:
                            calls[name].add(("module", aliases[v.id], f.attr))
                        elif isinstance(v, ast.Attribute) and v.attr == "wm":
                            calls[name].add(("method", f.attr, None))
                        if f.attr in QUERY_CALLS and isinstance(v, ast.Name) and aliases.get(v.id) == "typeql" or \
                                f.attr == "query" and isinstance(v, ast.Name) and v.id == "tx":
                            queries[name] += 1
        mods[mod] = {"file": str(p.relative_to(ROOT)), "role": ROLE.get(mod.split(".")[0] if "." not in mod else
                     ("tooling (schema export)" if mod.startswith("schema_export") else "examples (demo worlds)"),
                     "tooling (schema export)" if mod.startswith("schema_export") else "examples (demo worlds)"),
                     "code_lines": code_lines(text), "functions": funcs, "classes": classes}
    by_last = defaultdict(list)
    for n in nodes:
        by_last[n.split(".")[-1]].append(n)

    def resolve(kind, a, b):
        if kind == "method":                          # any method of WorldModel or its mixins with that name
            return [n for n in by_last.get(a, []) if n.count(".") == 2 or n.startswith("model.")]
        if kind == "module":                          # module alias: S.decide -> semantics.decide
            return [x for x in (f"{a}.{b}",) if x in nodes] + [n for n in by_last.get(b, []) if n.startswith(a + ".")]
        if kind == "bare":                            # same module first, then an imported name
            same = f"{b}.{a}"
            if same in nodes:
                return [same]
            return [x for x in (a,) if x in nodes] + [n for n in by_last.get(a.split(".")[-1], [])
                                                      if "." in a and n.startswith(a.split(".")[0] + ".")]
        return []
    graph = {n: sorted({t for c in calls[n] for t in resolve(*c)}) for n in nodes}
    return mods, nodes, graph, queries, imports


def closure(graph, start):
    seen, todo = set(), list(start)
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo.extend(graph.get(n, []))
    return seen


def entry(nodes, name):
    if "." in name:
        return [n for n in nodes if n.endswith(name) or n == name]
    return [n for n in nodes if n.split(".")[-1] == name and (n.count(".") == 2)]


def tql_stats(text):
    body = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return {"lines": len(body), "functions": len(re.findall(r"^\s*fun \w+\(", text, re.M))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    mods, nodes, graph, queries, imports = python()
    roles = defaultdict(lambda: {"modules": 0, "code_lines": 0, "functions": 0, "classes": 0})
    for m in mods.values():
        r = roles[m["role"]]
        r["modules"] += 1
        for k in ("code_lines", "functions", "classes"):
            r[k] += m[k]
    loader = [n for n in nodes if n.endswith("WorldModel._load")]
    readers = {}
    for r, e in READERS.items():
        start = entry(nodes, e)
        if not start:
            readers[r] = {"entry": e, "found": False}
            continue
        reach = closure(graph, start)
        sem = sorted(n for n in reach if n.split(".")[0] in SEMANTIC_MODULES)
        readers[r] = {"entry": sorted(start), "reachable_functions": len(reach),
                      "uses_python_loader": any(n in reach for n in loader),
                      "python_semantic_functions": len(sem), "python_semantic": sem,
                      "query_sites": sum(queries[n] for n in reach)}

    import library
    hand = {f.name: f.read_text() for f in sorted((ROOT / "native/b1/library").glob("*.tql"))}
    six_core = dict(library.build(library.CORE_SLOTS, []))["6-constraints.tql"]
    six_org = dict(library.build(library.CORE_SLOTS, ["profile:organisation"]))["6-constraints.tql"]
    canon = library.one_text(library.build(library.CORE_SLOTS, ["profile:organisation"]), False)
    shared = library.one_text(library.build(library.CORE_SLOTS, ["profile:organisation"]), True)
    schema_files = sorted((ROOT / "schema").rglob("*.tql"))
    tql = {
        "production_schema_files": {"files": len(schema_files),
                                    **{k: sum(tql_stats(p.read_text())[k] for p in schema_files)
                                       for k in ("lines", "functions")}},
        "b0_experimental_functions": {k: sum(tql_stats(p.read_text())[k] for p in (ROOT / "native/functions").glob("*.tql"))
                                      for k in ("lines", "functions")},
        "b1_hand_written_layers": {k: sum(tql_stats(t)[k] for t in hand.values()) for k in ("lines", "functions")},
        "b1_generated_layer6_core_slots": tql_stats(six_core),
        "b1_generated_layer6_organisation": tql_stats(six_org),
        "b1_canonical_organisation": tql_stats(canon),
        "b1_shared_organisation": tql_stats(shared),
        "b1_shared_adds": {k: tql_stats(shared)[k] - tql_stats(canon)[k] for k in ("lines", "functions")},
    }
    # duplicated semantic logic: B1 function -> the Python it mirrors
    mirrors = []
    for name, text in hand.items():
        for m in re.finditer(r"((?:^#.*\n)+)fun (\w+)\(", text, re.M):
            comment = " ".join(ln.lstrip("# ") for ln in m[1].splitlines())
            mm = re.search(r"Mirrors (.*?)(?:\.\s|\.$|$)", comment)
            if mm:
                mirrors.append({"function": m[2], "layer": name, "mirrors": mm[1].strip()})
    deps = {"pyproject": re.findall(r'dependencies = \[(.*?)\]', (ROOT / "pyproject.toml").read_text())[0],
            "third_party_imports_in_src": sorted(i for i in imports if i in {"typedb", "yaml", "numpy", "requests"}
                                                 or (i not in sys.stdlib_module_names and i != "worldmodel"))}
    out = {"python_modules": mods, "python_by_role": dict(roles),
           "python_total": {k: sum(m[k] for m in mods.values()) for k in ("code_lines", "functions", "classes")},
           "readers": readers, "typeql": tql, "duplicated_rules": mirrors, "dependencies": deps,
           "notes": "Static over-approximation of reachability; see the module docstring."}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"python_total": out["python_total"], "by_role": out["python_by_role"], "typeql": tql,
                      "mirrors": len(mirrors), "deps": deps}, indent=1))
    for r, v in readers.items():
        print(f"{r:24} loader={v.get('uses_python_loader')} reach={v.get('reachable_functions')} "
              f"sem={v.get('python_semantic_functions')} qsites={v.get('query_sites')}")


if __name__ == "__main__":
    main()
