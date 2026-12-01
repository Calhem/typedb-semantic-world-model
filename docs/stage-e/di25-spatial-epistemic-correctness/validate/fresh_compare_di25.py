"""DI-25: fresh-build snapshots (DI-37 build on 2026-11-30, DI-25 build on 2026-12-01): generated ids, both build
dates' wall-clock times, list order and compare_measurements' symmetric reason sides masked."""
import importlib.util, json, re, sys
spec = importlib.util.spec_from_file_location("cc", "scripts/e2_correction_compare.py"); CC = importlib.util.module_from_spec(spec); spec.loader.exec_module(CC)
A = re.compile(r"att:[0-9a-f]{16}"); W = re.compile(r"2026-(11-30|12-01)T[0-9:.]+\+00:00")
def canon(v, key=None):
    if isinstance(v, dict): return {k: ("*" if k == "recorded_at" else canon(x, k)) for k, x in v.items()}
    if isinstance(v, list): return sorted((canon(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(v, str):
        v = W.sub("<build-time>", A.sub("att:*", v))
        return CC.symmetric_reason(v) if key == "reason" else v
    return v
pa, pb = json.load(open(sys.argv[1]))["answers"], json.load(open(sys.argv[2]))["answers"]
diff = [k for k in pa if json.dumps(canon(pa[k]), sort_keys=True) != json.dumps(canon(pb[k]), sort_keys=True)]
print("answers", len(pa), len(pb), "same keys", pa.keys() == pb.keys(), "| differ after normalisation:", len(diff))
for k in diff[:10]: print(" ", k)
