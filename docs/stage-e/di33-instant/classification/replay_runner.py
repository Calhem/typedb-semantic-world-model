"""Instrumented replay of a historical builder (DI-33 instant classification, provenance step 2).

    <worktree>/.venv/bin/python -I replay_runner.py <worktree> <tag> <log.jsonl> script <builder.py> [builder args ...]
    <worktree>/.venv/bin/python -I replay_runner.py <worktree> <tag> <log.jsonl> call <module> <function> [db name ...]

<worktree> is a detached git worktree at the build commit (with its own venv). The builder runs unmodified with that
commit's library, under three patches applied before it is imported:

1. Database-name guard. Every database name the builder (or the library) uses is rewritten by the TypeDB driver layer
   to `wm-replay-<tag>-<name>` (a name already starting with `wm-replay-` is kept). No transaction, create, get or
   delete can reach a database whose name does not start with `wm-replay-`; a delete of any other name raises. So
   a builder whose default or hard-coded name is a retained database writes only to its disposable replay copy.
2. Call recording. Every public function and method of the library package (`worldmodel`, except
   `worldmodel.examples`) is wrapped. On entry the wrapper records the function's qualified name, its parameters as
   invoked (`explicit`: the names the caller passed, including keys passed through **kwargs; `values`: the bound
   values with defaults applied) and the caller's site. A call whose nearest caller frame inside <worktree> is not
   library code is a call *from the builder*.
3. Write recording. `worldmodel.typeql.run` is wrapped: each query that inserts an `attestation` is logged with the
   attestation id(s) it inserts (the parameter bound to that attestation's `has wm-id`), the stack of library calls
   in progress (outermost first), the builder frames (file:line, function and source line, innermost first), and,
   for the innermost library call made from the builder (the "outermost library writer" for this write), its
   docstring at this commit. A write whose transaction is later rolled back is still logged; the comparison step
   keeps only ids that exist in the replayed database.

Each log line is one JSON object. File paths are relative to <worktree>. The replayed database is kept for the
comparison step and must be deleted afterwards (cleanup.py).
"""
import functools
import importlib
import inspect
import json
import linecache
import os
import pkgutil
import re
import runpy
import sys
import threading
from datetime import date, datetime

WORKTREE = os.path.realpath(sys.argv[1])
TAG = sys.argv[2]
LOG = open(sys.argv[3], "w")
MODE = sys.argv[4]
sys.path[:0] = [os.path.join(WORKTREE, "src"), WORKTREE]
LIB = os.path.join(WORKTREE, "src", "worldmodel") + os.sep
EXAMPLES = os.path.join(LIB, "examples") + os.sep
PREFIX = "wm-replay-"

# ---- 1. database-name guard --------------------------------------------------------------------------------------
from typedb.connection.driver import _Driver  # noqa: E402
from typedb.database.database import _Database  # noqa: E402
from typedb.database.database_manager import _DatabaseManager  # noqa: E402

MAPPED = {}


def mapped(name):
    out = name if name.startswith(PREFIX) else f"{PREFIX}{TAG}-{name}"
    MAPPED[name] = out
    return out


_tx = _Driver.transaction
_Driver.transaction = lambda self, name, *a, **k: _tx(self, mapped(name), *a, **k)
for meth in ("contains", "get", "create"):
    orig = getattr(_DatabaseManager, meth)
    setattr(_DatabaseManager, meth, (lambda o: lambda self, name, *a, **k: o(self, mapped(name), *a, **k))(orig))
_imp = _DatabaseManager.import_from_file
_DatabaseManager.import_from_file = lambda self, name, *a, **k: _imp(self, mapped(name), *a, **k)
_del = _Database.delete


def guarded_delete(self):
    if not self.name.startswith(PREFIX):
        raise RuntimeError(f"replay guard: refusing to delete {self.name!r}")
    return _del(self)


_Database.delete = guarded_delete
_all = _DatabaseManager.all
_DatabaseManager.all = lambda self: [d for d in _all(self) if d.name.startswith(PREFIX)]

# ---- 2. call recording -------------------------------------------------------------------------------------------
STATE = threading.local()


def stack():
    if not hasattr(STATE, "calls"):
        STATE.calls = []
    return STATE.calls


def rel(path):
    p = os.path.realpath(path)
    return os.path.relpath(p, WORKTREE) if p.startswith(WORKTREE + os.sep) else "<outside>/" + os.path.basename(p)


def is_library(path):
    p = os.path.realpath(path)
    return p.startswith(LIB) and not p.startswith(EXAMPLES)


def in_worktree(path):
    p = os.path.realpath(path)
    return p.startswith(WORKTREE + os.sep) and not p.startswith(os.path.join(WORKTREE, ".venv") + os.sep)


def plain(v, depth=0):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if depth > 3:
        return repr(v)[:200]
    if isinstance(v, dict):
        return {str(k): plain(x, depth + 1) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [plain(x, depth + 1) for x in v]
    if hasattr(v, "earliest") and hasattr(v, "latest"):
        return {"window": [plain(v.earliest), plain(v.latest)]}
    if callable(v):
        return f"<callable {getattr(v, '__qualname__', repr(v))[:80]}>"
    return repr(v)[:200]


def statement(path, line):
    """The source lines of the statement starting at `line` (until its brackets balance; at most 12 lines)."""
    out, depth = [], 0
    for n in range(line, line + 12):
        text = linecache.getline(path, n)
        if not text:
            break
        out.append(text.rstrip())
        code = text.split("#", 1)[0]
        depth += sum(code.count(c) for c in "([{") - sum(code.count(c) for c in ")]}")
        if depth <= 0:
            break
    return "\n".join(out)


def frame_info(f):
    path = f.f_code.co_filename
    return {"file": rel(path), "line": f.f_lineno, "function": f.f_code.co_name,
            "source": linecache.getline(path, f.f_lineno).strip(), "statement": statement(path, f.f_lineno)}


def builder_frames(f):
    """Builder (non-library) frames inside the worktree, from `f` outwards."""
    out = []
    while f is not None:
        if in_worktree(f.f_code.co_filename) and not is_library(f.f_code.co_filename):
            out.append(frame_info(f))
        f = f.f_back
    return out


def nearest_worktree_frame(f):
    while f is not None and not in_worktree(f.f_code.co_filename):
        f = f.f_back
    return f


def wrap(fn, qualname):
    sig = inspect.signature(fn)
    varkw = next((p.name for p in sig.parameters.values() if p.kind is p.VAR_KEYWORD), None)

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        caller = nearest_worktree_frame(sys._getframe(1))
        from_builder = caller is not None and not is_library(caller.f_code.co_filename)
        try:
            bound = sig.bind(*args, **kwargs)
            explicit = [n for n in bound.arguments if n != varkw and n != "self"]
            if varkw and varkw in bound.arguments:
                explicit += [f"{varkw}.{k}" for k in bound.arguments[varkw]]
            bound.apply_defaults()
            values = {k: plain(v) for k, v in bound.arguments.items() if k != "self"}
        except TypeError:
            explicit, values = None, None
        rec = {"function": qualname, "explicit": explicit, "values": values, "from_builder": from_builder,
               "caller": frame_info(caller) if caller is not None else None,
               "builder_frames": builder_frames(caller) if from_builder else None, "_fn": fn}
        stack().append(rec)
        try:
            return fn(*args, **kwargs)
        finally:
            stack().pop()

    wrapper.__replay_original__ = fn
    return wrapper


import worldmodel  # noqa: E402

ORIGINALS = {}
modules = [worldmodel] + [importlib.import_module(m.name) for m in
                          pkgutil.walk_packages(worldmodel.__path__, "worldmodel.")
                          if not m.name.startswith("worldmodel.examples")]
for mod in modules:
    for name, obj in list(vars(mod).items()):
        if name.startswith("_"):
            continue
        if inspect.isfunction(obj) and obj.__module__ == mod.__name__:
            w = wrap(obj, f"{mod.__name__}.{name}")
            ORIGINALS[id(obj)] = w
            setattr(mod, name, w)
        elif inspect.isclass(obj) and obj.__module__ == mod.__name__:
            for mname, m in list(vars(obj).items()):
                if mname.startswith("_"):
                    continue
                if isinstance(m, staticmethod):
                    setattr(obj, mname, staticmethod(wrap(m.__func__, f"{mod.__name__}.{name}.{mname}")))
                elif isinstance(m, classmethod):
                    continue
                elif inspect.isfunction(m):
                    setattr(obj, mname, wrap(m, f"{mod.__name__}.{name}.{mname}"))
for mod in modules:                       # re-exported names (e.g. in worldmodel/__init__) point to the wrappers
    for name, obj in list(vars(mod).items()):
        if inspect.isfunction(obj) and id(obj) in ORIGINALS:
            setattr(mod, name, ORIGINALS[id(obj)])

# ---- 3. write recording ------------------------------------------------------------------------------------------
from worldmodel import typeql as q  # noqa: E402

ATT = re.compile(r"\$(\w+)\s+isa\s+attestation\b([^;]*)", re.S)
ID = re.compile(r"has\s+wm-id\s*(?:==\s*)?\$(\w+)")
_run = q.run
SEQ = [0]


def contract(fn):
    doc = inspect.getdoc(fn) or ""
    sentences = re.split(r"(?<=[.;])\s+", doc.replace("\n", " "))
    return {"docstring": doc, "end_sentences": [s for s in sentences if re.search(r"\bend\b", s)]}


def logged_run(tx, body, params=None):
    head, sep, tail = body.rpartition("insert")
    ids = []
    if sep:
        for m in ATT.finditer(tail):
            idm = ID.search(m.group(2))
            if idm:
                rows = params if isinstance(params, list) else [params or {}]
                ids += [r.get(idm.group(1)) for r in rows]
            else:
                ids.append(None)
    result = _run(tx, body, params)
    if ids:
        calls = stack()
        writer = next((c for c in reversed(calls) if c["from_builder"]), None)
        for aid in ids:
            SEQ[0] += 1
            LOG.write(json.dumps({
                "seq": SEQ[0], "attestation": aid,
                "calls": [{k: v for k, v in c.items() if k not in ("_fn", "builder_frames")} for c in calls],
                "writer": None if writer is None else {
                    "function": writer["function"], "explicit": writer["explicit"], "values": writer["values"],
                    "call_site": writer["caller"], "builder_frames": writer["builder_frames"],
                    "contract": contract(writer["_fn"])},
                "attest_call": next(({"explicit": c["explicit"], "values": c["values"]} for c in reversed(calls)
                                     if c["function"].endswith(".attest")), None)}, default=str) + "\n")
        LOG.flush()
    return result


q.run = logged_run
for mod in modules:                       # modules that imported `run` by name
    if getattr(mod, "run", None) is _run:
        mod.run = logged_run

# ---- run the builder ---------------------------------------------------------------------------------------------
try:
    if MODE == "script":
        script = os.path.join(WORKTREE, sys.argv[5])
        sys.argv = [script] + sys.argv[6:]
        sys.path.insert(0, os.path.dirname(script))
        runpy.run_path(script, run_name="__main__")
    elif MODE == "call":
        modname, func = sys.argv[5], sys.argv[6]
        if modname.endswith(".py"):
            sys.path.insert(0, os.path.dirname(os.path.join(WORKTREE, modname)))
            ns = runpy.run_path(os.path.join(WORKTREE, modname), run_name="replay_import")
            getattr_fn = ns[func]
        else:
            getattr_fn = getattr(importlib.import_module(modname), func)
        getattr_fn(*sys.argv[7:])
    else:
        raise SystemExit(f"unknown mode {MODE}")
except SystemExit as e:
    if e.code not in (None, 0):
        raise
finally:
    LOG.close()
    print(json.dumps({"databases": MAPPED, "attestation_writes_logged": SEQ[0]}), file=sys.stderr)
