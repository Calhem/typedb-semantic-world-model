"""expserver: the only way to start an experimental TypeDB server, and a memory watchdog for anything run against it
(LABS-1.085, owner decision of 2026-12-21 after the 1 GiB test server was killed for memory).

    python3 -I native/b2/expserver.py start wm-b2-mem --gib 2.5 --port 1740 [--http 8011] [--heap SO] [--env K=V]
    python3 -I native/b2/expserver.py guard wm-b2-mem [--soft 0.80] [--hard 0.90] [--out FILE] [--restarts yes] -- COMMAND ...
    python3 -I native/b2/expserver.py stop wm-b2-mem

`start` refuses, before anything is started, unless every condition holds:
  - the name is an experiment name (wm-e3-*, wm-b2-*, wm-compat-*), never the retained server;
  - the limit is at least MIN_GIB (1.5 GiB: enough to load test worlds);
  - no other experiment server is running (one at a time; `--second REASON` overrides and records the reason);
  - the memory budget check (membudget.py --add GIB) passes.
An existing container is reused only if its limit equals the one asked for. Each decision is appended to
native/b2/results/expserver-log.jsonl.

`guard` runs COMMAND (loading fixtures, a differential, a stress run) and samples the container's memory
(cgroup memory.current, which counts page cache too, so it errs high) every 0.2 s. Above SOFT x limit it stops
the command (SIGTERM to its process group, then SIGKILL after 10 s); above HARD x limit it also stops the server
(`docker stop`), so the kernel's out-of-memory killer is never reached. It records the peak, the stop and the
container's state before and after. With `--restarts yes` (a test that stops the server on purpose) a stopped
server is waited for instead of ending the command, unless it was killed for memory. Exit status: the command's, 70 after a soft stop, 71 after a hard stop, 72 if
the server was found stopped or killed.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time

DOCKER = os.path.expanduser("~/.docker/bin/docker")
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "results", "expserver-log.jsonl")
IMAGE = "typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680"
EXPERIMENT = ("wm-e3-", "wm-b2-", "wm-compat-")
MIN_GIB = 1.5
SOFT, HARD, PERIOD = 0.80, 0.90, 0.2


def docker(*args, check=True):
    return subprocess.run([DOCKER, *args], check=check, capture_output=True, text=True).stdout.strip()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(entry):
    with open(LOG, "a") as f:
        f.write(json.dumps({"time": now(), **entry}) + "\n")


def refusal(name, gib, running, budget_ok, second=None):
    """Why `start` must not start NAME with GIB, or None. `running`: the other experiment containers running."""
    if not name.startswith(EXPERIMENT):
        return f"{name} is not an experiment name ({', '.join(p + '*' for p in EXPERIMENT)})"
    if gib < MIN_GIB:
        return f"{gib} GiB is below the {MIN_GIB} GiB minimum for experimental servers"
    others = [n for n in running if n != name]
    if others and not second:
        return f"another experiment server is running ({', '.join(others)}); one at a time, or --second REASON"
    if not budget_ok:
        return "the memory budget check failed (membudget.py)"
    return None


def state(name):
    out = docker("inspect", "-f", "{{.State.Status}} {{.State.OOMKilled}} {{.State.ExitCode}} {{.HostConfig.Memory}}",
                 name, check=False)
    if not out:
        return None
    s, oom, code, mem = out.split()
    return {"status": s, "oom_killed": oom == "true", "exit": int(code), "limit_bytes": int(mem)}


def start(argv):
    name = argv[0]
    opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1, 2)}
    gib, port = float(opt["--gib"]), opt["--port"]
    running = [n for n in docker("ps", "--format", "{{.Names}}").split() if n.startswith(EXPERIMENT)]
    if name in running:
        print(f"{name} is already running"); return 0
    budget = subprocess.run([sys.executable, "-I", os.path.join(HERE, "membudget.py"), "--add", str(gib)],
                            capture_output=True, text=True)
    why = refusal(name, gib, running, budget.returncode == 0, opt.get("--second"))
    if why is None and (st := state(name)) and st["limit_bytes"] != int(gib * 1024 ** 3):
        why = f"{name} exists with a {st['limit_bytes'] / 1024 ** 3:.2f} GiB limit, not {gib}; remove it first"
    log({"action": "start", "name": name, "gib": gib, "running": running, "second": opt.get("--second"),
         "budget": json.loads(budget.stdout) if budget.stdout.strip().startswith("{") else budget.stdout,
         "refused": why})
    if why:
        print("refused:", why, file=sys.stderr); return 1
    if state(name):
        docker("start", name)
    else:
        mb = int(gib * 1024)
        args = ["run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:1729", "--memory", f"{mb}m",
                "--memory-swap", f"{mb}m", "-v", f"{name}-data:/var/lib/typedb/data"]
        if "--http" in opt:
            args += ["-p", f"127.0.0.1:{opt['--http']}:8000"]
        if "--heap" in opt:
            args += ["-v", f"{opt['--heap']}:/opt/heapprobe.so:ro", "-e", "LD_PRELOAD=/opt/heapprobe.so"]
        if "--env" in opt:
            args += ["-e", opt["--env"]]
        docker(*args, IMAGE)
    print(f"started {name} ({gib} GiB)"); return 0


def memory(name):
    out = docker("exec", name, "sh", "-c", "cat /sys/fs/cgroup/memory.current /sys/fs/cgroup/memory.max", check=False)
    p = out.split()
    if len(p) < 2 or not p[1].isdigit():
        return None
    return int(p[0]), int(p[1])


def guard(argv):
    cut = argv.index("--")
    name, opt, cmd = argv[0], dict(zip(argv[1:cut:2], argv[2:cut:2])), argv[cut + 1:]
    soft, hard = float(opt.get("--soft", SOFT)), float(opt.get("--hard", HARD))
    before = state(name)
    if not before or before["status"] != "running":
        print(f"refused: {name} is not running", file=sys.stderr); return 72
    rec = {"action": "guard", "name": name, "command": cmd, "soft": soft, "hard": hard, "state_before": before,
           "started": now(), "peak_mb": 0, "stopped": None, "samples": []}
    proc = subprocess.Popen(cmd, start_new_session=True)
    done = threading.Event()
    t0 = time.time()

    def watch():
        last = -10
        while not done.is_set():
            m = memory(name)
            if m is None and opt.get("--restarts") == "yes" and not (state(name) or {}).get("oom_killed"):
                rec["restarts_seen"] = rec.get("restarts_seen", 0) + 1
                while not done.is_set() and memory(name) is None:
                    time.sleep(PERIOD)
                continue
            if m is None:                       # the server stopped (or was killed) under the command
                if not done.is_set() and rec["stopped"] is None:
                    rec["stopped"] = "server-gone"
                    os.killpg(proc.pid, signal.SIGTERM)
                return
            cur, limit = m
            rec["peak_mb"] = max(rec["peak_mb"], round(cur / 1e6))
            if time.time() - last >= 10:
                rec["samples"].append([round(time.time() - t0), round(cur / 1e6)]); last = time.time()
            if cur > hard * limit:
                rec["stopped"] = rec["stopped"] or "hard"
                os.killpg(proc.pid, signal.SIGTERM)
                docker("stop", "-t", "5", name, check=False)
                return
            if cur > soft * limit and rec["stopped"] is None:
                rec["stopped"] = "soft"
                os.killpg(proc.pid, signal.SIGTERM)
                threading.Timer(10, lambda: proc.poll() is None and os.killpg(proc.pid, signal.SIGKILL)).start()
            time.sleep(PERIOD)

    w = threading.Thread(target=watch, daemon=True)
    w.start()
    code = proc.wait()
    done.set(); w.join(5)
    rec.update(ended=now(), seconds=round(time.time() - t0), exit=code, state_after=state(name),
               limit_mb=round((memory(name) or (0, 0))[1] / 1e6) or None)
    log({k: v for k, v in rec.items() if k != "samples"})
    if "--out" in opt:
        with open(opt["--out"], "w") as f:
            json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("peak_mb", "stopped", "exit", "state_after")}), file=sys.stderr)
    after = rec["state_after"] or {}
    if after.get("oom_killed") or rec["stopped"] == "server-gone":
        return 72
    return {"soft": 70, "hard": 71}.get(rec["stopped"], code)


def stop(argv):
    docker("stop", argv[0]); log({"action": "stop", "name": argv[0], "state": state(argv[0])}); return 0


if __name__ == "__main__":
    sys.exit({"start": start, "guard": guard, "stop": stop}[sys.argv[1]](sys.argv[2:]))
