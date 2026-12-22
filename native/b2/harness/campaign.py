"""campaign: run a list of checks on the one experimental server and say honestly whether they all finished.

    CONTAINER=wm-b2-mem WM_TYPEDB_ADDRESS=127.0.0.1:1740 PYTHONPATH=.:native/b2/harness \\
        uv run --offline python native/b2/harness/campaign.py run NAME PLAN.json
    uv run --offline python native/b2/harness/campaign.py verify NAME

Replaces batch.sh and the shell scripts around it, after a run stopped by the memory watchdog was reported as finished
(incident-2026-12-22-judgement-memory.md). The rules:
- The record native/b2/results/campaign-NAME.json says "running" from the first moment, and "complete" only when every
  planned step has passed. A run that is stopped, killed or fails can therefore never read as complete.
- A step passes only if its command, run directly (no pipe), exits 0, the watchdog did not stop it, the server is still
  running, AND the step's own new result file shows the planned worlds, the expected number of questions and 0 wrong.
- The first step that fails ends the campaign. It is never retried by itself. The one exception is a step during which
  the Mac left mains power or slept: it is marked invalid and repeated once mains power is back.
- `run` with the same NAME continues after the steps already passed, if plan and code are unchanged; else it refuses.
Exit status: 0 complete, 1 anything else. The last line printed is always the verdict.

A plan is a list of steps: {"id", "kind": "compare", "reader", "build", "worlds", optional "tree" (another checkout
whose code and harness are used)}, or {"id", "kind": "load", "worlds"} (fresh server, worlds kept for what follows), or
{"id", "kind": "stress" | "memcompare" | "script", "args", "result", "worlds"}."""
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "native/b2/results"
HERE = "native/b2/harness"
EXPSERVER = str(ROOT / "native/b2/expserver.py")
WATCHDOG = {70: "stopped by the memory watchdog (soft limit)", 71: "stopped by the memory watchdog (hard limit)",
            72: "the server stopped or was killed"}


class Failed(Exception):
    """A step did not pass. The text is the reason shown in the verdict."""


class PowerLost(Exception):
    """The Mac left mains power or slept during the step: its measurements do not count."""


def on_mains():
    return "AC Power" in subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout


class Power:
    """Watches mains power and sleep while a step runs. Sleep shows as wall time moving on without the process clock."""

    def __enter__(self):
        self.lost, self.stop = None, threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)
        self.thread.start()
        return self

    def watch(self):
        gap = time.time() - time.monotonic()
        while True:
            if not on_mains():
                self.lost = self.lost or f"battery power at {now()}"
            if time.time() - time.monotonic() - gap > 5:
                self.lost = self.lost or f"slept before {now()}"
            if self.stop.wait(3):
                return

    def __exit__(self, *exc):
        self.stop.set()
        self.thread.join()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def code_digest(root=ROOT):
    """The code under test: native/ without results, and src/."""
    h = hashlib.sha256()
    for base in ("native", "src"):
        for f in sorted((Path(root) / base).rglob("*")):
            if f.suffix in (".py", ".tql", ".json") and "results" not in f.parts and "__pycache__" not in f.parts:
                h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


# ---- what a result file must show ---------------------------------------------------------------------------------
def check_compare(files, worlds, expected):
    """files: the step's result files, loaded. Each must cover exactly the planned worlds with 0 different; together at
    least `expected` questions."""
    calls = 0
    for name, r in files.items():
        s = r["summary"]
        if sorted(r["fixtures"]) != sorted(worlds):
            raise Failed(f"{name}: covers {len(r['fixtures'])} worlds, planned {len(worlds)}")
        if s["different"] or s.get("errors"):
            raise Failed(f"{name}: {s['different']} answers differ from production, {s.get('errors', 0)} errors")
        if len(r["calls"]) != s["calls"] or not s["calls"]:
            raise Failed(f"{name}: {len(r['calls'])} calls recorded, {s['calls']} counted")
        calls += s["calls"]
    if calls < expected:
        raise Failed(f"{calls} questions compared, {expected} expected")
    return {"questions": calls, "different": 0}


def check_stress(r, a):
    if not r.get("finished") or not r.get("calls_planned"):
        raise Failed("the stress run has no finish time or planned nothing")
    if r["mode"] == "kill":
        ok = r["kills"] == a["n"] == r["interrupted"] and r["checked_after"] and not r["wrong_before"] + r["wrong_after"]
    elif r["mode"] == "first":
        ok = {x["run"] for x in r["runs"]} == set(range(a["n"])) and not sum(x["wrong"] for x in r["runs"])
    else:
        ok = r["mode"] == "soak" and r["calls"] and not r["wrong"]
    if not ok:
        raise Failed(f"stress {r['mode']}: wrong, missing or unfinished calls")
    return {k: r[k] for k in ("kills", "interrupted", "wrong_after", "checked_after", "calls", "wrong") if k in r}


def check_memcompare(r, paths, clients):
    want = [(p, c) for p in paths for c in clients]
    if not r.get("finished") or [(x["path"], x["clients"]) for x in r["levels"]] != want:
        raise Failed(f"memcompare: {len(r['levels'])} of {len(want)} levels")
    for x in r["levels"]:
        at = f"{x['path']} at {x['clients']} clients"
        if x["stopped"]:
            raise Failed(f"memcompare: {at} stopped at the {x['stopped']} memory limit")
        if x["wrong"] or x["failed"] or x["completed"] != x["planned"]:
            raise Failed(f"memcompare: {at}: {x['wrong']} wrong, {len(x['failed'])} failed, {x['completed']} of {x['planned']}")
    return {"levels": len(want), "peak_mb": max(x["peak_current_mb"] for x in r["levels"])}


# ---- running ------------------------------------------------------------------------------------------------------
class Runner:
    def __init__(self, name):
        self.name, self.box = name, os.environ["CONTAINER"]
        self.address = os.environ["WM_TYPEDB_ADDRESS"]
        if self.address.endswith(":1735") or not self.box.startswith("wm-b2-"):
            raise SystemExit("refused: only a disposable wm-b2-* server, never the retained one")
        self.record_file = RESULTS / f"campaign-{name}.json"

    def save(self):
        tmp = self.record_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.rec, indent=1) + "\n")
        tmp.replace(self.record_file)

    def expserver(self, *args):
        p = subprocess.run([sys.executable, "-I", EXPSERVER, *args], capture_output=True, text=True)
        if p.returncode:
            raise Failed(f"expserver {args[0]} refused or failed: {(p.stderr or p.stdout).strip()[-200:]}")

    def fresh_server(self):
        self.expserver("stop", self.box)
        self.expserver("start", self.box, "--gib", "2.5", "--port", self.address.split(":")[1])
        from worldmodel import connect
        for _ in range(60):
            try:
                connect(self.address).databases.all()
                break
            except Exception:      # noqa: BLE001 - not ready yet
                time.sleep(2)
        else:
            raise Failed("the server did not accept connections within 120 s")
        time.sleep(3)

    def guarded(self, cmd, tree=ROOT, build="canonical", restarts=False):
        """Run cmd under the memory watchdog, in `tree`. Its exit status is the watchdog's, read directly."""
        out = RESULTS / f".guard-{os.getpid()}.json"
        out.unlink(missing_ok=True)
        env = {**os.environ, "PYTHONPATH": f".{os.pathsep}native/b2/harness", "WM_NATIVE_BUILD": build}
        g = [sys.executable, "-I", EXPSERVER, "guard", self.box, "--out", str(out)]
        g += ["--restarts", "yes"] if restarts else []
        with open(RESULTS / f".campaign-{self.name}.log", "a") as log:
            log.write(f"\n## {now()} {' '.join(cmd)}\n")
            log.flush()
            code = subprocess.run([*g, "--", sys.executable, *cmd], cwd=tree, env=env, stdout=log, stderr=log).returncode
        got = json.loads(out.read_text()) if out.exists() else {}
        out.unlink(missing_ok=True)
        if code or not got or got.get("stopped") or got.get("exit"):
            raise Failed(f"{WATCHDOG.get(code, f'exit status {code}')}, peak {got.get('peak_mb')} MB: {' '.join(cmd[:3])}")
        st = got["state_after"]
        if st["status"] != "running" or st["oom_killed"]:
            raise Failed(f"the server is not running after the step: {st}")
        return got

    def load(self, worlds, tree=ROOT):
        self.fresh_server()
        self.guarded(["native/b1/harness/databases.py", "--drop"], tree)
        return self.guarded(["native/b1/harness/databases.py", *worlds], tree)["peak_mb"]

    def step(self, s):
        tree, kind = Path(s.get("tree", ROOT)), s["kind"]
        if kind == "load":
            return {"loaded_mb": self.load(s["worlds"], tree)}
        if kind != "compare":
            f = RESULTS / s["result"]
            f.unlink(missing_ok=True)
            got = self.guarded([*s["args"], *s.get("worlds", [])], build=s.get("build", "canonical"), restarts=kind != "script")
            r = json.loads(self.result(f))
            if kind == "stress":
                out = check_stress(r, s)
            elif kind == "memcompare":
                out = check_memcompare(r, s["paths"], s["clients"])
            else:
                out = {}
            return {**out, "guard_peak_mb": got["peak_mb"], "seconds": got["seconds"]}
        loaded = self.load(s["worlds"], tree)
        res, tag = tree / "native/b2/results", f"{self.name}-{s['id']}"
        if s["reader"] == "b23":
            files = {f"b23-{tag}-{r}.json": None for r in ("value", "facts", "history")}
            cmd = [f"{HERE}/b23_step.py", "--out", tag]
        elif s["reader"] == "b21":
            files, cmd = {f"b21-{tag}.json": None}, [f"{HERE}/b21_differential.py", "--install", "--out", tag]
        else:
            files = {f"b22-{tag}.json": None}
            cmd = [f"{HERE}/b22_differential.py", "--reader", s["reader"], "--install", "--edges", "--out", tag]
        for f in files:
            (res / f).unlink(missing_ok=True)
        got = self.guarded([*cmd, *s["worlds"]], tree, s.get("build", "canonical"))
        files = {f: json.loads(self.result(res / f)) for f in files}
        return {**check_compare(files, s["worlds"], self.expected(s, tree)), "loaded_mb": loaded,
                "peak_mb": got["peak_mb"], "seconds": got["seconds"]}

    @staticmethod
    def result(f):
        if not f.exists():
            raise Failed(f"no result file {f.name}")
        return f.read_text()

    @staticmethod
    def expected(s, tree):
        """How many questions the step must have compared, from the question files, not from the comparison."""
        if s["reader"] == "b21":
            return 1
        if s["reader"] == "b23":
            return sum(len(json.loads((tree / f"native/b2/results/questions-b23/{w}.json").read_text())) for w in s["worlds"])
        from common import questions
        return sum(len(questions(w)) for w in s["worlds"])

    def run(self, plan):
        ids = [s["id"] for s in plan]
        if len(set(ids)) != len(ids) or not ids:
            raise SystemExit("the plan is empty or repeats an id")
        code = {str(t): code_digest(t) for t in {s.get("tree", ".") for s in plan}}
        key = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:16]
        old = json.loads(self.record_file.read_text()) if self.record_file.exists() else None
        if old and (old["plan"] != key or list(old["code"].values()) != [code[k] for k in old["code"] if k in code]):
            raise SystemExit(f"CAMPAIGN {self.name}: INCOMPLETE - refused: the plan or the code changed; use another name")
        self.rec = {"campaign": self.name, "status": "running", "plan": key, "code": code, "planned": ids,
                    "passed": (old or {}).get("passed", {}), "invalid": (old or {}).get("invalid", []),
                    "failure": None, "started": (old or {}).get("started") or now()}
        self.save()
        try:
            for s in plan:
                if s["id"] in self.rec["passed"] and s["kind"] != "load":
                    continue
                self.passed(s, code)
            self.rec["status"] = "complete"
        except Failed as e:
            self.rec.update(status="incomplete", failure=str(e))
        except BaseException as e:      # noqa: BLE001 - an interrupted campaign says so, then ends
            self.rec.update(status="incomplete", failure=f"{type(e).__name__}: {str(e)[:300]}")
            raise
        finally:
            self.rec["ended"] = now()
            self.save()
        return verdict(self.rec)

    def passed(self, s, code):
        for _ in range(4):
            while not on_mains():
                time.sleep(20)
            began, problem = now(), None
            with Power() as power:
                try:
                    out = self.step(s)
                except Failed as e:
                    problem = e
            if problem and any(w in str(problem) for w in ("watchdog", "server", "differ", "wrong")):
                raise Failed(f"step {s['id']}: {problem}")      # a real stop, whatever the power did
            if power.lost:
                self.rec["invalid"].append({"step": s["id"], "began": began, "why": power.lost})
                self.save()
                print(s["id"], "invalid:", power.lost, flush=True)
                continue
            if problem:
                raise Failed(f"step {s['id']}: {problem}")
            if code_digest(Path(s.get("tree", ROOT))) != code[str(s.get("tree", "."))]:
                raise Failed(f"step {s['id']}: the code changed while it ran")
            self.rec["passed"][s["id"]] = {"began": began, "ended": now(), **out}
            self.save()
            print(s["id"], json.dumps(out), flush=True)
            return
        raise Failed(f"step {s['id']}: mains power was lost four times")


def verdict(rec):
    """0 only for a record that is complete and lists every planned step as passed."""
    missing = [i for i in rec["planned"] if i not in rec["passed"]]
    ok = rec["status"] == "complete" and not missing and not rec["failure"]
    print(f"CAMPAIGN {rec['campaign']}: " + (f"COMPLETE - {len(rec['planned'])} of {len(rec['planned'])} steps passed" if ok
          else f"INCOMPLETE - {len(rec['planned']) - len(missing)} of {len(rec['planned'])} steps passed; "
               f"{rec['failure'] or 'status ' + rec['status']}"), flush=True)
    return 0 if ok else 1


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "run":
        return Runner(sys.argv[2]).run(json.loads(Path(sys.argv[3]).read_text()))
    if len(sys.argv) == 3 and sys.argv[1] == "verify":
        f = RESULTS / f"campaign-{sys.argv[2]}.json"
        if not f.exists():
            print(f"CAMPAIGN {sys.argv[2]}: INCOMPLETE - no record")
            return 1
        return verdict(json.loads(f.read_text()))
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.path[:0] = [str(ROOT), str(ROOT / "src")]
    sys.exit(main())
