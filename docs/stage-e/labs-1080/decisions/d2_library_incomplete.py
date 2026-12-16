"""D-2 (LABS-1.080): does the CURRENT library let a writer store content without a mandatory role?

`check_complete` (model.py:629-635) guards questions only. This probe writes `part-of` with no `whole` and
`classified-as` with no `class` through the public `attest`, then asks about them, on a disposable `b0-sem-d2l-*`
database on the LAB server (deleted).

  WM_TYPEDB_ADDRESS=127.0.0.1:1736 uv run --offline python docs/stage-e/labs-1080/decisions/d2_library_incomplete.py
"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
assert os.environ.get("WM_TYPEDB_ADDRESS") == "127.0.0.1:1736", "run against the LAB server only"

from evaluation import loader  # noqa: E402
from evaluation.loader import T  # noqa: E402

loader.PREFIX = "b0-sem-d2l-"


def attempt(label, fn):
    try:
        print(f"{label}: {fn()!r}")
    except Exception as e:      # noqa: BLE001
        print(f"{label}: refused {type(e).__name__}: {' '.join(str(e).split())[:200]}")


def main():
    L = loader.load({"id": "d2l", "steps": [{"op": "world", "id": "w", "kind": "actual"},
                                            {"op": "entity", "kind": "physical-object", "id": "bolt"}]})
    wm = L.wm
    try:
        attempt("attest part-of {part: bolt} (no whole)", lambda: wm.attest("w", "part-of", {"part": "bolt"}, start=T("T1")))
        attempt("attest classified-as {classified: bolt} (no class)",
                lambda: wm.attest("w", "classified-as", {"classified": "bolt"}, start=T("T1")))
        with wm._reading() as tx:
            n = len(list(tx.query("match $c isa part-of; not { $c links (whole: $w); };").resolve().as_concept_rows()))
        print(f"stored part-of contents without a whole: {n}")
        attempt("holds('w','part-of',{part: bolt}, T2)", lambda: wm.holds("w", "part-of", {"part": "bolt"}, T("T2")))
    finally:
        loader.drop(L)
        print("dropped")


if __name__ == "__main__":
    main()
