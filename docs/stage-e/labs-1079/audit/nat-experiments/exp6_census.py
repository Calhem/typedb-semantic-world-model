"""Experiment 6: query census. How many TypeQL queries (round trips through worldmodel.typeql.run) and how much time
each public reader spends on the reference gearbox world (examples.gearbox: build + extend_dynamics + extend_causality
+ extend_second_repair + extend_spatial + extend_qualities_agency + extend_mechanical), in a disposable database.
Measures the current architecture's round-trip profile; nothing is changed."""
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import PREFIX, driver, log  # noqa: E402
import worldmodel.typeql as tq  # noqa: E402
from worldmodel.model import CORE_MODULES, WorldModel  # noqa: E402
from worldmodel.examples import gearbox as g  # noqa: E402
from worldmodel import mechanical  # noqa: E402

COUNT = [0]
_run = tq.run


def counting_run(tx, body, params=None):
    COUNT[0] += 1
    return _run(tx, body, params)


class Clock:
    def __init__(self):
        self.now = datetime(2030, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        self.now += timedelta(seconds=1)
        return self.now


def main():
    drv = driver()
    name = f"{PREFIX}6"
    if drv.databases.contains(name):
        drv.databases.get(name).delete()
    wm = WorldModel.create(name, driver=drv, modules=CORE_MODULES, clock=Clock())
    wm.install_profile("mechanical")
    ids = g.build(wm)
    ids = g.extend_dynamics(wm, ids)
    ids = g.extend_causality(wm, ids)
    ids = g.extend_second_repair(wm, ids)
    ids = g.extend_spatial(wm, ids)
    ids = g.extend_qualities_agency(wm, ids)
    ids = g.extend_mechanical(wm, ids)
    w = ids["world"]
    tq.run = counting_run
    A = g.AFTER
    calls = {
        "holds(part-of)": lambda: wm.holds(w, "part-of", {"part": "bearing-3", "whole": "shaft-asm-in"}, A),
        "value_at(located-at)": lambda: wm.value_at(w, "located-at", "bearing-1", A),
        "facts_about(gbx-100)": lambda: wm.facts_about(w, "gbx-100", A),
        "parts(gbx-100)": lambda: wm.parts(w, "gbx-100", A),
        "parts_in_database(gbx-100)": lambda: wm.parts_in_database(w, "gbx-100"),
        "exists(bearing-1)": lambda: wm.exists(w, "bearing-1", A),
        "history(bearing-1)": lambda: wm.history(w, "bearing-1"),
        "identity(bearing-1)": lambda: wm.identity(w, None, "system", ids=["bearing-1"]),
        "changes(gbx-100, T0..AFTER)": lambda: wm.changes(w, "gbx-100", g.T0, A),
        "transform_between(f-gearbox,f-workshop)": lambda: wm.transform_between(w, "f-gearbox", "f-workshop", A),
        "where(housing, f-workshop)": lambda: wm.where(w, "housing", "f-workshop", A),
        "occurrence(o-bearing-replacement)": lambda: wm.occurrence(w, "o-bearing-replacement"),
        "causes_of(o-test-run)": lambda: wm.causes_of(w, "o-test-run", A),
        "effects_of(ev-worklog-replacement)": lambda: wm.effects_of(w, "ev-worklog-replacement", A),
        "explain(part-of bearing-3)": lambda: wm.explain(w, "part-of", {"part": "bearing-3", "whole": "shaft-asm-in"}, A),
        "measurements(housing, mass)": lambda: wm.measurements(w, "housing", "mass"),
        "compare_measurements(housing, mass)": lambda: wm.compare_measurements(w, "housing", "mass"),
        "dependencies(output-shaft)": lambda: wm.dependencies(w, "output-shaft", A),
        "mechanical.connections(housing)": lambda: mechanical.connections(wm, w, "housing", A),
        "capable(technician, ...)": lambda: wm.capable(w, "technician", "can-replace-bearing", A),
    }
    log(f"| reader | queries | ms | outcome |")
    log("|---|---|---|---|")
    for label, fn in calls.items():
        COUNT[0] = 0
        t0 = time.perf_counter()
        try:
            out = fn()
            outcome = type(out).__name__
        except Exception as e:      # a wrong id in this census is reported, not hidden
            outcome = f"error: {type(e).__name__}: {str(e)[:80]}"
        ms = (time.perf_counter() - t0) * 1000
        log(f"| `{label}` | {COUNT[0]} | {ms:.0f} | {outcome} |")
    tq.run = _run
    drv.databases.get(name).delete()


if __name__ == "__main__":
    main()
