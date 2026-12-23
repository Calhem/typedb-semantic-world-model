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
# The listed functions whose work a finished native reader already does in TypeDB, and which increment did it.
# A function listed here still cannot be deleted while it has callers.
NATIVE = {"visible": "B2.1 (native visible)", "identity": "B2.1 (native identity)",
          "Identity": "B2.1 (TypeDB functions wm_link_state, wm_reach, wm_members, wm_identity_conflicts)",
          "_world_chain": "B2.1 (wm_chain)", "_filters": "B2.1 (wm_visible)", "_level": "B2.1 (wm_visible)",
          "_supersessions": "B2.1 (wm_listed_replacements)", "decide": "B2.1 for identity links (wm_link_state)",
          "holds": "B2.2a (native holds)", "_answer": "B2.2a (wm_answer, wm_status)",
          "_alternatives": "B2.2a (wm_alternatives)", "_constraint_support": "B2.2a (wm_scope_*_cited, _key)",
          "_combined": "B2.2a for holds (wm_contribution, wm_combined, wm_combined_cites)",
          "judgement": "B2.2b (native judgement)", "_class": "B2.2b (wm_canonical_name)",
          "_judge": "B2.2b for judgement (wm_judged, wm_undecided_reason, wm_not_holding_reason, wm_claim_state)",
          "_records": "B2.2b (wm_statement, wm_claim_report)",
          "_judge_constraints": "B2.2b (wm_scope_*_statement, nested reports)",
          "_attested_conflicts": "B2.2b (wm_scope_*_contested, wm_scope_*_holders)",
          "without_attested": "B2.2b (nested reports without attested scopes)",
          "attested_conflict": "B2.2b (wm_scope_*_holders)", "_slot_rivals": "B2.2b for judgement (wm_declared_rivals)",
          "value_at": "B2.3 (native value_at)", "value_of": "B2.3 (native value_of)",
          "_value": "B2.3 (wm_slot_*_value_*, wm_slot_*_within_*, wm_slot_*_tally_*, wm_value_side, wm_value_outcome, wm_deciding, wm_player_name)",
          "_conflicts": "B2.3 for value questions (wm_slot_*_within_*: conflicts among the holding classes)",
          "facts_about": "B2.3 (native facts_about: the judgement functions, per subject)",
          "history": "B2.3 (native history: wm_seen, wm_acceptance, wm_superseded)"}
for names, group, stage in [
    (["holds", "judgement", "value_at", "value_of", "_value", "_question", "_answer", "_combined", "_judge", "_class",
      "_conflicts", "_alternatives", "_constraint_support", "facts_about", "_contents", "_slot_rivals", "history"],
     "core reader paths (model.py, judgement.py mixin)", "B2 integration approved, switch on for one evaluation cycle"),
    (["without_attested", "attested_conflict", "collection_status", "_records", "_attested_conflicts",
      "_judge_constraints"], "judgement.py rules",
     "B2 integration approved, switch on for one evaluation cycle"),
    (["_load", "_level", "_filters", "_world_chain", "_supersessions", "_anchored", "_absent", "_view", "visible",
      "identity", "_identity_links", "_linked_ids", "_selective_identity", "_role_maps", "Identity"], "the loader",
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
                    "callers": callers, "caller_count": len(callers), "removable_after": stage,
                    "native_replacement": NATIVE.get(name)})
    (ROOT / "native/b2/results").mkdir(exist_ok=True)
    (ROOT / "native/b2/results/deletion-register.json").write_text(json.dumps(out, indent=1) + "\n")
    for e in out:
        print(f'{e["function"]:22} {e["caller_count"]:3} callers  {e["group"]:45} {e["native_replacement"] or ""}')


if __name__ == "__main__":
    main()
