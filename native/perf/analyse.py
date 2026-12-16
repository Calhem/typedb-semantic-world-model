"""LABS-1.080 D: tables and scaling exponents from data/compare.jsonl (markdown to stdout; also data/tables.md and an
SVG per dimension in data/plots/).

    python3 -I native/perf/analyse.py [data/compare.jsonl]

Scaling exponent b: least-squares slope of log(p50) against log(x), x = attestations (things, history, conflict) or
the dimension's value + 1 (perspectives, worlds, idchain).
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMS = ["production", "F0-audit", "F1-tally", "F3-once", "F2-rows"]
COLORS = {"production": "#444444", "F0-audit": "#c0392b", "F1-tally": "#2471a3", "F2-rows": "#229954", "F3-once": "#8e44ad"}


def xval(rec):
    if rec["dim"] in ("things", "history", "conflict", "base"):
        return rec["counts"]["attestation"]
    return float(rec["value"]) + 1


def slope(pts):
    pts = [(math.log(x), math.log(y)) for x, y in pts if x > 0 and y and y > 0]
    if len(pts) < 2:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    return round(sum((p[0] - mx) * (p[1] - my) for p in pts) / den, 2) if den else None


def svg(dim, kind, series, xlabel):
    W, H, L, B = 420, 260, 55, 40
    xs = [x for s in series.values() for x, _ in s]
    ys = [y for s in series.values() for _, y in s if y]
    if not xs or not ys:
        return ""
    lx0, lx1 = math.log10(min(xs)), math.log10(max(xs)) + 1e-9
    ly0, ly1 = math.floor(math.log10(min(ys))), math.ceil(math.log10(max(ys)) + 1e-9)
    X = lambda x: L + (math.log10(x) - lx0) / max(lx1 - lx0, 1e-9) * (W - L - 10)       # noqa: E731
    Y = lambda y: H - B - (math.log10(y) - ly0) / max(ly1 - ly0, 1e-9) * (H - B - 20)    # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="10">',
           f'<text x="{L}" y="12" font-size="11">{kind}: p50 ms vs {xlabel} ({dim}), log-log</text>']
    for e in range(ly0, ly1 + 1):
        y = H - B - (e - ly0) / max(ly1 - ly0, 1e-9) * (H - B - 20)
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{y:.1f}" y2="{y:.1f}" stroke="#ddd"/>'
                   f'<text x="{L - 4}" y="{y + 3:.1f}" text-anchor="end">{10 ** e:g}</text>')
    for x in sorted(set(xs)):
        out.append(f'<text x="{X(x):.1f}" y="{H - B + 14}" text-anchor="middle">{x:g}</text>')
    for i, (name, pts) in enumerate(series.items()):
        pts = [(x, y) for x, y in sorted(pts) if y]
        if not pts:
            continue
        c = COLORS.get(name, "#888")
        out.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" points="'
                   + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts) + '"/>')
        out.append(f'<text x="{W - 12}" y="{30 + 12 * i}" text-anchor="end" fill="{c}">{name}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data" / "compare.jsonl"
    recs = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    by_dim = defaultdict(list)
    for r in recs:
        by_dim[r["dim"]].append(r)
    md = []
    (HERE / "data" / "plots").mkdir(exist_ok=True)
    exps = {}
    for dim, rs in by_dim.items():
        rs.sort(key=xval)
        md.append(f"\n### Dimension `{dim}`\n")
        md.append("| value | attestations | load start/end | server mem peak MiB | kind | form | p50 | p95 | max | first p50 |"
                  " queries | rows | HTTP bytes | client CPU p50 | checked/mismatch |")
        md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        series = defaultdict(lambda: defaultdict(list))
        for r in rs:
            for kind, forms in r["results"].items():
                for f in FORMS:
                    v = forms.get(f)
                    if not v:
                        continue
                    ms = v.get("ms", {})
                    if "skipped" in v and not ms:
                        md.append(f"| {r['value']} | {r['counts']['attestation']} | | | {kind} | {f} | skipped | | | | | | | | |")
                        continue
                    series[kind][f].append((xval(r), ms.get("p50")))
                    ld = r.get("load_start"), r.get("load_end")
                    md.append(f"| {r['value']} | {r['counts']['attestation']} | "
                              f"{ld[0][0] if ld[0] else '-'}/{ld[1][0] if ld[1] else '-'} | {r.get('mem_peak_mib', '-')} | "
                              f"{kind} | {f} | {ms.get('p50')} | {ms.get('p95')} | {ms.get('max')} | "
                              f"{v.get('first_ms', {}).get('p50')} | {v.get('queries', {}).get('p50')} | "
                              f"{v.get('rows', {}).get('p50')} | {v.get('bytes', {}).get('p50', '-')} | "
                              f"{v.get('cpu_ms', {}).get('p50')} | {v.get('checked', '-')}/{v.get('mismatches', '-')} |")
        if dim != "base":
            md.append("\nScaling exponent b (p50 ~ x^b):\n")
            md.append("| kind | " + " | ".join(FORMS) + " |")
            md.append("|---|" + "---|" * len(FORMS))
            for kind, fs in series.items():
                row = [str(slope(fs.get(f, []))) for f in FORMS]
                exps[(dim, kind)] = dict(zip(FORMS, row))
                md.append(f"| {kind} | " + " | ".join(row) + " |")
                xl = "attestations" if dim in ("things", "history", "conflict") else f"{dim} + 1"
                (HERE / "data" / "plots" / f"{dim}-{kind}.svg").write_text(svg(dim, kind, fs, xl))
    text = "\n".join(md) + "\n"
    (HERE / "data" / "tables.md").write_text(text)
    (HERE / "data" / "exponents.json").write_text(json.dumps({f"{d}/{k}": v for (d, k), v in exps.items()}, indent=1))
    print(text)


if __name__ == "__main__":
    main()
