"""Delete every database whose name starts with `wm-replay-` (and nothing else); list what remains with that prefix.

    uv run --offline python -I cleanup.py [--list]
"""
import os
import sys

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TypeDB

driver = TypeDB.driver(os.environ.get("WM_TYPEDB_ADDRESS", "127.0.0.1:1735"),
                       Credentials(os.environ.get("WM_TYPEDB_USERNAME", "admin"),
                                   os.environ.get("WM_TYPEDB_PASSWORD", "password")),
                       DriverOptions(DriverTlsConfig.disabled()))
try:
    names = sorted(d.name for d in driver.databases.all())
    replay = [n for n in names if n.startswith("wm-replay-")]
    if "--list" not in sys.argv:
        for n in replay:
            assert n.startswith("wm-replay-")
            driver.databases.get(n).delete()
            print("deleted", n)
    left = [d.name for d in driver.databases.all() if d.name.startswith("wm-replay-")]
    print("wm-replay-* databases remaining:", left)
finally:
    driver.close()
