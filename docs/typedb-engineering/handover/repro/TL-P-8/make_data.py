"""Standard-library generator for data.tql. Either replays an extracted graph (graph-<n>-<seed>.json, one perspective)
or, with --synthetic, uses exp2's generator shape (random pairs, random good/bad flags) with no USWM code.
    python3 -I make_data.py --graph graph-20-2.json --persp bob > data.tql
    python3 -I make_data.py --synthetic --names 20 --seed 2 --p-good 0.6 --p-bad 0.3 > data-syn.tql"""
import argparse, json, random
ap = argparse.ArgumentParser()
ap.add_argument("--graph"); ap.add_argument("--persp", default="bob")
ap.add_argument("--synthetic", action="store_true"); ap.add_argument("--names", type=int, default=20)
ap.add_argument("--seed", type=int, default=2); ap.add_argument("--p-good", type=float, default=0.6)
ap.add_argument("--p-bad", type=float, default=0.3)
a = ap.parse_args()
if a.graph:
    g = json.load(open(a.graph)); names = g["names"]; links = g["links"][a.persp]
else:
    rnd = random.Random(a.seed); names = [f"n{i}" for i in range(a.names)]
    pairs = sorted({tuple(sorted(rnd.sample(names, 2))) for _ in range(int(1.4 * a.names))})
    links = [[f"l{i}", x, y, rnd.random() < a.p_good, rnd.random() < a.p_bad] for i, (x, y) in enumerate(pairs)]
out = ["insert"] + [f'  $n{i} isa node, has name "{x}";' for i, x in enumerate(names)]
ix = {x: i for i, x in enumerate(names)}
for j, (lid, x, y, good, bad) in enumerate(links):
    out.append(f'  $l{j} isa link (same: $n{ix[x]}, same: $n{ix[y]}), has name "{lid}", has good {str(good).lower()}, '
               f'has bad {str(bad).lower()};')
print("\n".join(out))
