"""Docker memory budget for experiments (LABS-1.085, after the 2026-12-17 OOM kill of the retained server).

The Docker VM is shared by every project on this machine. Containers without a memory limit (the retained server
wm-typedb and other projects' containers) can only be protected by keeping the experiments' limits small enough that
the VM never runs out as a whole. So every experiment container has a limit, and the limits of all running experiment
containers, plus fixed reserves, must fit in the VM:

    reserve, system and Docker            0.75 GiB
    reserve, other projects' containers   2.00 GiB  (measured 0.9 GiB on 2026-12-18)
    reserve, retained server wm-typedb    1.00 GiB  (measured 0.13 GiB idle after restart)
    experiment budget                     the rest: 4.00 GiB of a 7.75 GiB VM

    python3 -I membudget.py                   # report; exit 1 if over budget
    python3 -I membudget.py --add 2.5         # can a further container with a 2.5 GiB limit start? exit 1 if not

Experiment containers are those named wm-e3-*, wm-b2-* or wm-compat-*. An experiment container without a limit is
an error. Uncapped containers using more than their reserve are reported as an error too, since the reserve was
then wrong. One memory-intensive run at a time is a working rule, not something this script can see.
"""
import json
import os
import subprocess
import sys

DOCKER = os.path.expanduser("~/.docker/bin/docker")
GIB = 1024 ** 3
SYSTEM, OTHERS, RETAINED = 0.75, 2.00, 1.00
EXPERIMENT = ("wm-e3-", "wm-b2-", "wm-compat-")


def docker(*args):
    return subprocess.run([DOCKER, *args], check=True, capture_output=True, text=True).stdout


def main(argv):
    add = float(argv[argv.index("--add") + 1]) if "--add" in argv else 0.0
    total = int(docker("info", "--format", "{{.MemTotal}}")) / GIB
    names = docker("ps", "--format", "{{.Names}}").split()
    usage = {}
    for line in docker("stats", "--no-stream", "--format", "{{json .}}").splitlines():
        s = json.loads(line)
        used = s["MemUsage"].split("/")[0].strip()
        num, unit = float(used[:-3]), used[-3:]
        usage[s["Name"]] = num * {"KiB": 1 / 1024 ** 2, "MiB": 1 / 1024, "GiB": 1.0}.get(unit, 0) if unit != "0B" else 0
    caps = {n: int(docker("inspect", n, "--format", "{{.HostConfig.Memory}}")) / GIB for n in names}
    exp = {n: caps[n] for n in names if n.startswith(EXPERIMENT)}
    errors = [f"{n} is an experiment container without a memory limit" for n, c in exp.items() if c == 0]
    others = sum(usage.get(n, 0) for n in names if not n.startswith(EXPERIMENT) and n != "wm-typedb")
    retained = usage.get("wm-typedb", 0)
    budget = total - SYSTEM - OTHERS - RETAINED
    if others > OTHERS:
        errors.append(f"other projects' containers use {others:.2f} GiB, over their {OTHERS} GiB reserve")
    if retained > RETAINED:
        errors.append(f"wm-typedb uses {retained:.2f} GiB, over its {RETAINED} GiB reserve")
    used = sum(exp.values()) + add
    if used > budget + 1e-9:
        errors.append(f"experiment limits {used:.2f} GiB (running {sum(exp.values()):.2f} + new {add:.2f}) exceed the "
                      f"{budget:.2f} GiB budget")
    print(json.dumps({"vm_gib": round(total, 2), "experiment_budget_gib": round(budget, 2),
                      "experiment_limits_gib": {n: round(c, 2) for n, c in exp.items()}, "adding_gib": add,
                      "others_used_gib": round(others, 2), "wm_typedb_used_gib": round(retained, 2),
                      "ok": not errors, "errors": errors}, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
