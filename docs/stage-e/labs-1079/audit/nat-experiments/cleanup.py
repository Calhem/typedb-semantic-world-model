"""Delete exactly the databases this audit created (wm-e3a-nat-<n>) and list them."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nat import PREFIX, driver  # noqa: E402

drv = driver()
mine = sorted(d.name for d in drv.databases.all() if d.name.startswith(PREFIX))
for name in mine:
    drv.databases.get(name).delete()
print("deleted:", mine)
print("remaining with prefix:", [d.name for d in drv.databases.all() if d.name.startswith(PREFIX)])
