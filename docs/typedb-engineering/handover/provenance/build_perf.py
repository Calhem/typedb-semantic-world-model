"""PROVENANCE ONLY (needs the USWM repository): builds the performance datasets of the handover on the lab server
with the audit's own generators, unchanged (nat-experiments exp2_identity.py and exp3_production.py), and defines
their candidate functions. The databases are then dumped to plain TypeQL by tools/dump_typeql.py.

    cd <repo> && uv run --offline python -I <handover>/provenance/build_perf.py --address 127.0.0.1:1736 exp2 exp3
Databases: b0-tlp-perf-exp2-s<seed> (seeds 1-6), b0-tlp-perf-exp3-s<seed> (seeds 11, 12).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path.cwd()
NAT = ROOT / "docs/stage-e/labs-1079/audit/nat-experiments"
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(NAT)]
FULL_SCHEMA = ROOT / "docs/stage-e/labs-1078/schema-export/uswm-full-schema.tql"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", required=True)
    ap.add_argument("which", nargs="+")
    a = ap.parse_args()
    assert a.address.endswith(":1736"), "lab server only"
    import nat
    from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TypeDB
    drv = TypeDB.driver(a.address, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled()))
    nat.driver = lambda: drv            # noqa: E731  (the audit scripts default to another server)
    from exp1_holds import FUNCTIONS as EPISTEMIC
    if "exp2" in a.which:
        import exp2_identity as e2
        for seed in range(1, 7):
            name = f"b0-tlp-perf-exp2-s{seed}"
            if drv.databases.contains(name):
                drv.databases.get(name).delete()
            drv.databases.create(name)
            nat.define(drv, name, FULL_SCHEMA.read_text())
            nat.define(drv, name, EPISTEMIC)
            nat.define(drv, name, e2.IDENTITY)
            e2.load(drv, name, *e2.generate(seed))
            print("built", name, flush=True)
    if "exp3" in a.which:
        import exp3_production as e3
        for seed in (11, 12):
            name = f"b0-tlp-perf-exp3-s{seed}"
            wm, w, things, places, parts, last = e3.build(drv, name, seed)
            nat.define(drv, name, EPISTEMIC)
            nat.define(drv, name, e3.NATIVE)
            mid = last - (last - e3.h(0)) / 2
            print("built", name, "mid-knowledge-time", e3.lit(mid), flush=True)


if __name__ == "__main__":
    main()
