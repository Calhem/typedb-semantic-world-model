## 5. What works well (positive findings)

These are summarised from the earlier audit. The figures are cited from its evidence and were not re-measured here.
- Evidence: `<repo>/docs/stage-e/labs-1079/audit/nat-experiments/*.out`, `py-independent-matrix.md` §2-3 and
  `http-results.json`.
- The function libraries are reproduced in the exported schemas in `perf/data/*/schema.tql`:
  - `exp2-*`: the epistemic library (`is_accepted`, `is_superseded`, `is_usable`, `inside`, `verdict_at`,
    `deciding`, `judged`) plus identity;
  - `exp3-*`: the epistemic library plus production functions;
  - `e2-*`: the pilot library `wm_*`.
- The pilot queries are in `perf/positive/`.

### Differential correctness: native TypeQL functions against the reference Python semantics
Random graphs, several seeds, 0 differences in every experiment.

| Experiment | What was compared | Comparisons | Differences |
|---|---|---|---|
| exp1 holds-at-time | judgement of every content (acceptance, supersession, polarity, uncertain and half-open validity, knowledge time, 2 perspectives) | 3,240 judgements (108 cases × 30 contents) | 0 |
| exp1b lineage | visibility and judgement through branching worlds (4 worlds) | 1,088 contents | 0 |
| exp2 identity | same-as classes, with conflicts blocking merges (recursive closure) | 24 cases × 10 names | 0 |
| exp3 production | `parts`, `value_at` (functional slots), `holds` with support and conflicts, against the production library | 2,320 comparisons (240 + 160 + 640 + 640 + 640) | 0 |
| pilot (py-independent) | 19 of 20 benchmark questions answered by TypeQL alone over HTTP | 19 questions | 0 |

So the semantics USWM needs (bitemporal judgement, perspectives, acceptance and supersession, identity closure,
functional-slot conflicts, ordering, causal lifting) are **expressible** in TypeDB 3.14.1 functions and give the
same answers.

### Where native execution is faster
The pilot measured HTTP medians, a single client and small data (`py-independent-matrix.md` §2).
- **Temporal ordering** (`wm_before`, PI-07a-d): 3.5-7.3 ms in 1 round trip, against 13.7-15.2 ms and 10 driver
  queries in Python (**2-4×**).
- **Identity check** (PI-05a, same-as judged timelessly): 15.4 ms and 3 round trips, against 30.5 ms and 33 queries
  (**2×**).
- **Causal lifting** (PI-08, DI-28): 73.0 ms in 1 round trip, against 146.7 ms, 128 queries and 40 transactions
  (**2×**).
- **Round trips** fall from 8-128 driver queries (1-40 transactions) per question to **1-3 HTTP queries**.

Section 3 covers where native execution is slower.
