# LABS-1.080 F: hygiene regression gate

`gate.sh` ran the hygiene branch (commit e4fc36d) against unchanged main (9b77344), under the INFRA-1 exclusive
lock and caffeinate, on 2026-12-15 17:11-18:28 UTC (no system sleep in the window):

| Check | main 9b77344 | hygiene e4fc36d |
|---|---|---|
| Freezes (all 10, before and after) | — | ok |
| E1 original | 267/272 | 267/272 |
| E1 revised | 272/272 | 272/272 |
| E2 under e2-r2 | 191/192, 0 unattributed | 191/192, 0 unattributed |
| e2s under e2-r2 | 29/29 | 29/29 |
| Test suite, 4 configurations | — | 1,983 passed in each |

**Zero semantic differences.** Two comparisons were made.

1. `compare.py` (output `compare.txt`) covers verdicts, failures, wrong fields, evidence scores, agreement, r1 view,
   attribution, concealment and cited ids per role: 0 of 229 E2 and 0 of 31 e2s records differ. It does **not** cover
   the returned answers, so an earlier version of this file overstated it ("identical on everything except timing").
2. `compare_full.py` (output `compare-full.txt`, LABS-1.081) compares the complete records including the returned
   answers, dropping only timing fields and normalising ids minted on each load:
   - E1 original and revised (272 records each) and e2s (31): identical.
   - E2: 218 of 229 identical; 11 measurement and shared-evidence records differ **in listing order only** (which
     measurement is labelled first, and list positions inside citation paths). 0 differ beyond order.

**Control.** The order follows the minted ids, which change on every load. `control.sh` ran unchanged main against
itself three more times: 7 to 9 records differ in order between runs of the same code, and 0 beyond order. The
variation is therefore not caused by the hygiene change. The same loads also explain why this order is not stable
in production; it is a pre-existing property, recorded here and not changed.

The single suite warning (`sel1-prof0`) is a `SyntaxWarning` in the installed `typedb` driver package, not project code.
