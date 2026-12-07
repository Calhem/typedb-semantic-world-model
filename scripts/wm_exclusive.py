"""INFRA-1 (LABS-1.076): run a command with exclusive use of the TypeDB server, for benchmarks, gates and performance
validation, which stay sequential. Refuses to start while any test session (shared lock) or another exclusive run holds
the server; processes the command starts (test sessions included) inherit the lock through WM_RUN_LOCK_TOKEN.

    python3 -I scripts/wm_exclusive.py --label gate -- zsh gate.sh REV PART
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import wm_runs  # noqa: E402


def main(argv):
    label = ""
    if argv[:1] == ["--label"]:
        label, argv = argv[1], argv[2:]
    if argv[:1] == ["--"]:
        argv = argv[1:]
    if not argv:
        print(__doc__)
        return 2
    lock = wm_runs.ServerLock("exclusive", label=label or Path(argv[0]).name)
    try:
        lock.acquire()
    except wm_runs.LockRefused as e:
        print(e, file=sys.stderr)
        return 3
    try:
        return subprocess.call(argv, env={**os.environ, wm_runs.TOKEN_ENV: lock.token})
    finally:
        lock.release()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
