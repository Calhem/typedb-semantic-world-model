"""LABS-1.066: name the fixture step at which a frozen E2 fixture stops loading (diagnosis only; nothing is changed).

    cd <checkout of the freeze commit> && uv run --offline python <this script> <fixture id> ...

Loads each fixture with the harness loader into a fresh database, records every step as it is run, and reports the
step that raised, the error and where it was raised. A fixture that loads is dropped again at once (a failing load is
dropped by the loader itself).
"""
import json, sys, traceback
sys.path[:0] = [".", "src"]
import evaluation.loader as ld
out = {}
for fid in sys.argv[1:]:
    seen = []
    orig = ld._run
    def tracking(loaded, step, _o=orig):
        seen.append(step)
        return _o(loaded, step)
    ld._run = tracking
    try:
        L = ld.load(f"benchmark/e2/fixtures/{fid}.json")
        ld.drop(L)
        out[fid] = {"loaded": True}
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        out[fid] = {"loaded": False, "step_index": len(seen) - 1, "step": seen[-1] if seen else None,
                    "error": f"{type(e).__name__}: {e}",
                    "raised_in": [f"{f.filename.split('/')[-1]}:{f.lineno} {f.name}" for f in tb[-4:]]}
    finally:
        ld._run = orig
print(json.dumps(out, indent=1))
