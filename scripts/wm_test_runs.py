"""INFRA-1 (LABS-1.076): list test runs and their databases; delete a stale run's databases on explicit request only.

    uv run --offline python -I scripts/wm_test_runs.py list
    uv run --offline python -I scripts/wm_test_runs.py clean RUN_ID            # a dry run: what would be deleted
    uv run --offline python -I scripts/wm_test_runs.py clean RUN_ID --yes      # delete

`list` shows each recorded run (live or stale) with its databases that still exist, and every `wm-test-*` database
that no ledger records (uncertain ownership: never deleted by this tool). `clean` refuses a live run and deletes only
the databases that pass the ownership rule (`wm_runs.deletable`); the run's ledger is removed once nothing is left.
Other databases (evaluation, reference, retained, migration copies) are listed for information and never touched."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import wm_runs  # noqa: E402
from worldmodel import connect  # noqa: E402


def survey(driver):
    existing = sorted(db.name for db in driver.databases.all())
    address = wm_runs.server_address()
    runs, recorded = [], set()
    for led in wm_runs.ledgers():
        if led.get("address") not in (None, address):
            continue
        dbs = [n for n in led.get("databases", []) if n in existing]
        recorded.update(led.get("databases", []))
        runs.append({"run": led["run"], "live": wm_runs.run_alive(led["run"]), "started": led.get("started"),
                     "finished": led.get("finished"), "command": led.get("command"),
                     "deletable": [n for n in dbs if wm_runs.deletable(n, led["run"], led["databases"])],
                     "not_deletable": [n for n in dbs if not wm_runs.deletable(n, led["run"], led["databases"])],
                     "cleanup_failed": led.get("cleanup_failed") or {}})
    uncertain = [n for n in existing if n.startswith(wm_runs.PREFIX) and n not in recorded]
    other = [n for n in existing if not n.startswith(wm_runs.PREFIX) and n not in recorded]
    return {"address": address, "runs": runs, "uncertain_ownership": uncertain, "other_databases": other}


def clean(driver, run_id, yes):
    s = survey(driver)
    (run,) = [r for r in s["runs"] if r["run"] == run_id] or [None]
    if run is None:
        return {"refused": f"no ledger for run {run_id} on {s['address']}"}
    if run["live"]:
        return {"refused": f"run {run_id} is still running"}
    out = {"run": run_id, "would_delete" if not yes else "deleted": [], "failed": {},
           "not_deletable": run["not_deletable"]}
    for name in run["deletable"]:
        if yes:
            try:
                driver.databases.get(name).delete()
                out["deleted"].append(name)
            except Exception as e:
                out["failed"][name] = repr(e)
        else:
            out["would_delete"].append(name)
    if yes and not out["failed"] and not run["not_deletable"]:
        (wm_runs.state_dir() / f"run-{run_id}.json").unlink(missing_ok=True)
        (wm_runs.state_dir() / f"run-{run_id}.lock").unlink(missing_ok=True)
        out["ledger_removed"] = True
    return out


def main(argv):
    driver = connect()
    if argv[:1] == ["list"]:
        print(json.dumps(survey(driver), indent=1))
        return 0
    if argv[:1] == ["clean"] and len(argv) >= 2:
        out = clean(driver, argv[1], "--yes" in argv)
        print(json.dumps(out, indent=1))
        return 1 if "refused" in out or out.get("failed") else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
