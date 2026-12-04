"""DI-33 (LABS-1.073 item 60): the registered defects, observed on a given checkout, through APIs that exist before and
after DI-33. Run it on the pre-DI-33 code and on the DI-33 code: each line names the defect and what was observed.
A disposable database (wm-test-di33-defects-*) is created and dropped.

    uv run --offline python -I probes/di33_defects.py <checkout> [--json OUT]
"""

import argparse
import importlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("checkout")
ap.add_argument("--json")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.checkout).resolve() / "src"))
model = importlib.import_module("worldmodel.model")
WorldModel, CORE_MODULES = model.WorldModel, model.CORE_MODULES


def T(hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(2026, 11, 9, h, m, tzinfo=timezone.utc)


driver = model.connect()
name = f"wm-test-di33-defects-{uuid.uuid4().hex[:8]}"
wm = WorldModel.create(name, driver=driver, modules=CORE_MODULES)
out = {"checkout_modules": list(CORE_MODULES)}
try:
    w = wm.create_world("actual", id="w")
    for kind, i in (("physical-object", "box"), ("place", "shelf"), ("social-object", "ann")):
        wm.add_entity(kind, i, id=i)
    wm.add_entity("category", "measurement", id="measurement")
    wm.define_quality_kind("mass", dimension="mass", id="mass")
    wm.define_unit("kilogram", "mass", id="kg")

    # D-33 (SD-CAU / instant): an account without an end is an instant at its start
    ev = wm.account(w, {"actor": "ann", "patient": "box"}, T("10:00"), id="ev")
    wm.accept(wm.account_attestations(w, ev)[0])
    start, end, rec = wm.interval(w, ev)
    out["account without an end: stored end basis"] = rec.end_basis
    out["account without an end: stored end"] = None if end is None else str(end.earliest)
    out["account without an end: in_interval at its start"] = \
        importlib.import_module("worldmodel.semantics").in_interval(rec, T("10:00"))

    # SD-MEA-2: a measurement without an end reported a value that held at no time
    m = wm.measure(w, "box", "mass", 2.0, "kg", 0.1, start=T("12:00"))
    out["measurement without an end: values at 11:59, 12:00, 12:01"] = [
        len(wm.measurements(w, "box", "mass", t)) for t in (T("11:59"), T("12:00"), T("12:01"))]

    # explicit end = start stays an explicit empty interval (both before and after)
    ex = wm.account(w, {"actor": "ann", "patient": "box"}, T("13:00"), T("13:00"), id="ev-empty")
    wm.accept(wm.account_attestations(w, ex)[0])
    _, end2, rec2 = wm.interval(w, ex)
    out["explicit end = start: stored end basis and end"] = [rec2.end_basis, None if end2 is None else str(end2.earliest)]
finally:
    driver.databases.get(name).delete()
text = json.dumps(out, indent=1, default=str)
print(text)
if a.json:
    Path(a.json).write_text(text)
