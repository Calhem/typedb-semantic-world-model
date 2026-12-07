"""INFRA-1 (LABS-1.076): one child test execution, started by tests/test_zz_infra1_isolation.py (not collected by the
suite: its name does not start with test_). It creates databases in its run, reports them in INFRA1_OUT, waits until
INFRA1_RELEASE exists, then checks that its own databases still exist."""
import json
import os
import time
from pathlib import Path

import wm_runs


def test_child_keeps_its_databases(driver, wm):
    extra = wm_runs.db_name("extra-")
    driver.databases.create(extra)
    run = wm_runs.CURRENT["run"]
    mine = [wm.database, extra]
    Path(os.environ["INFRA1_OUT"]).write_text(json.dumps({"run": run.id, "pid": os.getpid(), "databases": mine}))
    release = Path(os.environ["INFRA1_RELEASE"])
    deadline = time.time() + 180
    while not release.exists() and time.time() < deadline:
        time.sleep(0.1)
    existing = {db.name for db in driver.databases.all()}
    assert set(mine) <= existing, f"databases of this run were deleted: {set(mine) - existing}"
