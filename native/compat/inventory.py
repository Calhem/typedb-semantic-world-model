"""Every use of has-quality's role `value` in the tracked files, by file and kind. Read-only.

    uv run --offline python -I native/compat/inventory.py <repo> > inventory.json

TypeQL: the declaration, scoped labels `has-quality:value` and role bindings `value: $x`. JSON data: has-quality
contents with a `value` player, and proposition keys `has-quality|...|value=...`. Python: a string player for the
role (`"value": "open"`, `{**cond, "value": ...}`), `roles["value"]`, a slot declared on it, or the optional-role
tables. Prose: Markdown lines naming has-quality and value together (candidates, read by hand). A measurement's number (`"value": 1.5`, measure()) is a parameter, not the role, and is not counted."""
import json, re, subprocess, sys
from collections import defaultdict
root = sys.argv[1] if len(sys.argv) > 1 else "."
files = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True).stdout.split()
TQL = [("declaration", re.compile(r"\brelates value\b|plays has-quality:value\b")),
       ("scoped label", re.compile(r"has-quality:value\b")),
       ("role binding in TypeQL", re.compile(r"[(,]\s*value\s*:\s*\$"))]
HQ = None
out = defaultdict(lambda: defaultdict(int))
def walk(o, path, f):
    if isinstance(o, dict):
        ty = o.get("type") or o.get("ctype") or o.get("content_type")
        roles = o.get("roles")
        if isinstance(ty, str) and "quality" in ty and isinstance(roles, dict) and "value" in roles:
            out[f]["data: has-quality content with a value player"] += 1
        for k, v in o.items(): walk(v, path + [k], f)
    elif isinstance(o, list):
        for v in o: walk(v, path, f)
for f in files:
    p = f"{root}/{f}"
    try: t = open(p, encoding="utf-8").read()
    except Exception: continue
    for name, rx in TQL:
        n = len(rx.findall(t))
        if n: out[f][name] += n
    if f.endswith(".json"):
        try: walk(json.loads(t), [], f)
        except Exception: pass
    if f.endswith(".jsonl"):
        for line in t.splitlines():
            try: walk(json.loads(line), [], f)
            except Exception: pass
    if f.endswith(".md"):
        n = len(re.findall(r"has-quality[^\n]{0,80}\bvalue\b|\bvalue\b[^\n]{0,40}has-quality", t))
        if n: out[f]["prose: has-quality with value"] += n
        for m in re.finditer(r"has-quality\|[^\"]*\bvalue=", t): out[f]["data: proposition key with value="] += 1
    if f.endswith(".py"):
        for line in t.splitlines():
            if (re.search(r"""["']value["']\s*:\s*["'{a-z_]""", line) and re.search(r"has-quality|cond\b|quality", line)) \
                    or re.search(r"""roles["']?\]?\[["']value["']\]""", line) \
                    or re.search(r"""declare_slot\(["']has-quality["'].*["']value["']""", line) \
                    or re.search(r"""["']has-quality["']\s*:\s*(frozenset\()?\{["']value["']""", line):
                out[f]["python: the role by name"] += 1
json.dump(out, sys.stdout, indent=1, sort_keys=True)
