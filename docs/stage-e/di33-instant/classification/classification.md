# DI-33: equal-ended `stated` attestations classified by builder replay

Read-only provenance investigation of the 60 attestations in the 12 retained databases whose end basis is `stated`
and whose end equals their start (listed in [equal-ended-all-retained.out.json](../../di33-compatibility-prerequisites/equal-ended-all-retained.out.json)).
Each record is classified from the historical builder invocation that wrote it, found by replaying the builder at
its build commit with instrumentation and matching the record to exactly one replayed write. Content type, writer
category and default behaviour were never used on their own. Machine-readable evidence:
[classification.json](classification.json) (one entry per record) and [correspondence.json](correspondence.json)
(per database).

## Summary

| Class | Records |
|---|---|
| demonstrably intended instant | 20 |
| demonstrably explicit empty interval | 0 |
| ambiguous or insufficient provenance | 40 |
| **total** | **60** |

Per database:

| Database | Build commit | Builder | Correspondence | Equal-ended | Intended instant | Explicit empty | Ambiguous |
|---|---|---|---|---|---|---|---|
| `wm-probe-pre-e-d` | bf8bb34 | `probes/pre_e_b_snapshot.py <checkout> --build --db wm-probe-pre-e-d` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-probe-pre-e-d-new` | 2c1874d | `probes/pre_e_b_snapshot.py <checkout> --build` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-probe-pre-e-d-u` | bf8bb34 | `probes/pre_e_b_snapshot.py <checkout> --build` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-probe-pre-e-d-x` | 87f8310 | `probes/pre_e_d_examples.py <checkout> wm-probe-pre-e-d-x` | exact (102/102 attestation signatures, and recorded-at) | 30 | 4 | 0 | 26 |
| `wm-probe-pre-e-mp-new` | ef230d4 | `probes/pre_e_b_snapshot.py <checkout> --build` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-probe-pre-e-mp-u` | dd58b25 | `probes/pre_e_b_snapshot.py <checkout> --build` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-probe-stage-e` | 8663cb2 | `probes/pre_e_b_snapshot.py <checkout> --build` | exact (322/322 attestation signatures) | 4 | 2 | 0 | 2 |
| `wm-reference-gearbox` | 568ff8c (8c60f04 reproduces too) | `scripts/show_dynamics.py (default --database)` | exact (159/159 attestation signatures) | 1 | 1 | 0 | 0 |
| `wm-reference-gearbox-c` | 568ff8c (8c60f04 reproduces too) | `scripts/show_qualities_agency.py (hard-coded database names)` | exact (143/143 attestation signatures) | 1 | 1 | 0 | 0 |
| `wm-reference-gearbox-d1` | 568ff8c | `scripts/show_mechanical.py (default --database)` | exact (145/145 attestation signatures) | 1 | 1 | 0 | 0 |
| `wm-reference-lab` | 568ff8c (8c60f04 reproduces too) | `scripts/show_qualities_agency.py` | exact (45/45 attestation signatures) | 0 | 0 | 0 | 0 |
| `wm-reference-organisation` | 6a7bc56 | `scripts/show_organisation.py (default --database)` | exact (33/33 attestation signatures) | 3 | 1 | 0 | 2 |

By writer (the outermost library function the builder called for the record):

| Writer | Invoked with an end? | Writer contract says no end = an instant? | Class | Records |
|---|---|---|---|---|
| `account` | no | yes | demonstrably intended instant | 20 |
| `act_in_office` | no | no | ambiguous or insufficient provenance | 24 |
| `replace_part` | no | no | ambiguous or insufficient provenance | 16 |

The writer contracts, as read from each build commit:

- `account` (commits 2c1874d, 568ff8c, 6a7bc56, 8663cb2, 87f8310, 8c60f04, bf8bb34, dd58b25, ef230d4; same text at every one: yes):
  “A source's account of a happening: an event description with its participants, attested by `attester` over [start, end] (an instant when end is None), optionally classified (`kind`: a category or list) and linked to an `occurrence` by a describes claim of the same source.”
- `act_in_office` (commits 2c1874d, 6a7bc56, 8663cb2, 87f8310, bf8bb34, dd58b25, ef230d4; same text at every one: yes):
  its docstring has no sentence about an end
  Its whole docstring at these commits is one sentence: “A source's account of `official` acting in `office` within `context` (an `official-act` description).” It passes `end or start` to `account`.
- `replace_part` (commits 87f8310; same text at every one: yes):
  “A source's account of replacing `removed` by `fitted` in `assembly`: a `replacement` description (attested over [start, end], optionally describing `occurrence`) and the effects the source claims for it: it terminates part-of(removed, assembly) and initiates part-of(fitted, assembly).”
  It says the description is attested over [start, end] but not what a missing end means; it passes `end or start` to `account`.

So: every one of the 60 records was written by a builder call that gave **no end**. The 20 written through
`account` are demonstrably intended instants (its contract says “an instant when end is None”). The 40 written
through `act_in_office` (24) and `replace_part` (16) are ambiguous: the builder gave no end, but those writers'
contracts do not say that a missing end means an instant; the equal end was supplied by the writer's own code
(`end or start`) when it called `account`. No builder passed an explicit end equal to the start, so no record is
a demonstrably explicit empty interval.

## Owner decision (LABS-1.071)

The 8 records named in di33-design.md §6 stay unchanged whatever the evidence says; they carry
`owner_decision: "unchanged (LABS-1.071)"` in classification.json. Their evidence-based classes:
{'demonstrably intended instant': 4, 'ambiguous or insufficient provenance': 4}.

## Per record

Call site: the builder statement at the build commit that called the writer (file:line, relative to the
repository at that commit). `end passed` is whether that call named `end` (directly or through `**kwargs`).
Correspondence for every database is exact (see above), and each record's signature is unique in the retained
database and in the replay, and was logged once by the instrumentation.

### `wm-probe-pre-e-d` (build commit bf8bb34)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:d641818c8c624100` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant |  |
| `att:9577b6cf839241a4` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:4763b249ea0b429c` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:47733533aa5c4da7` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-probe-pre-e-d-new` (build commit 2c1874d)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:ebf7784916ae4215` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant |  |
| `att:7decb882da2e4cf5` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:f4d8f8835124433d` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:e60ec010691f4269` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-probe-pre-e-d-u` (build commit bf8bb34)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:668fb496bc5e499f` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant |  |
| `att:e8122cb3e70a4dec` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:bbabc3c383fc4c56` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:d73ddfa3297d43b2` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-probe-pre-e-d-x` (build commit 87f8310)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:fc745f162fad4352` | w | clerk | official-act `act-act-alias-w-clerk` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:6224a426b3564605` | w | hr | official-act `act-act-alias-w-hr` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:9aebeeb6e0344e80` | w | clerk | official-act `act-act-link-w-clerk` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:21898565d870497c` | w | hr | official-act `act-act-link-w-hr` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:8e9b4002f34d4627` | w | clerk | official-act `act-act-pending-w-clerk` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:44880ea95187482b` | w | hr | official-act `act-act-pending-w-hr` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:3ae1282f4d3c4522` | plan-late | system | official-act `act-act-plan-late-system` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:d32bb2d3cf564a38` | plan | system | official-act `act-act-plan-system` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:fd98ba78fb54481a` | w | clerk | official-act `act-act-w-clerk` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:77449c857ef44479` | w | hr | official-act `act-act-w-hr` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:86` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:827890de563548b2` | w | hr | event `ev-act-generic` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:105` | `account` | no | demonstrably intended instant |  |
| `att:0278133417b245d5` | w | system | event `ev-swap-1for1-worklog` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:128` | `account` | no | demonstrably intended instant |  |
| `att:ede6a74af7934b6f` | w | system | event `ev-swap-late-worklog` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:128` | `account` | no | demonstrably intended instant |  |
| `att:8a1209ac74c54abb` | w | system | event `ev-swap-worklog` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:128` | `account` | no | demonstrably intended instant |  |
| `att:1f0dd94e30b444e6` | w | cmms | replacement `rep-job-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:eaa04c25f58b4c84` | w | cmms | replacement `rep-job-cmms-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:94e230b976394083` | w | cmms | replacement `rep-k-disputed-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:aab249c1b5fa4e97` | w | insp | replacement `rep-k-disputed-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:f7a547cafe3046ee` | w | cmms | replacement `rep-k-ended-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:ea78e6182d4f4aba` | w | insp | replacement `rep-k-ended-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:adda62b757d444be` | w | cmms | replacement `rep-k-pending-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:b4680efe18984f86` | w | insp | replacement `rep-k-pending-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:57be2f5ab24c41c9` | w | cmms | replacement `rep-swap-1for1-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:b7c86ccbbe934a5b` | w | insp | replacement `rep-swap-1for1-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:59768519ed714661` | w | cmms | replacement `rep-swap-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:e6984365cd6c47c4` | w | insp | replacement `rep-swap-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:ce979ee1f68b410c` | w | cmms | replacement `rep-swap-late-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:e6c56c3dc0a34b8c` | w | insp | replacement `rep-swap-late-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:4b84e3653b694c5d` | w | cmms | replacement `rep-swap-plan-cmms-b1` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |
| `att:2c21e99541434ee0` | w | insp | replacement `rep-swap-plan-insp-b2` | 2026-11-05 09:00 | `probes/pre_e_d_examples.py:93` | `replace_part` | no | ambiguous or insufficient provenance |  |

Call statements at the build commit:

```python
# probes/pre_e_d_examples.py:105
    gen = wm.account(w, {"actor": "dan", "location": "depot"}, T(5), occurrence="o-act", attester="hr",
                     id="ev-act-generic")
# probes/pre_e_d_examples.py:128
        wm.account(w, {"actor": "dan", "patient": "b3"}, T(5), occurrence=occ, attester="system",
                   id=f"ev-{occ[2:]}-worklog")                          # core naming: the fitted part as patient
# probes/pre_e_d_examples.py:86
        e = org.act_in_office(wm, world, official, "site-manager", "depot", T(5), occurrence=occ, attester=attester,
                              id=f"act-{occ[2:]}-{world}-{attester}", **kw)
# probes/pre_e_d_examples.py:93
        r = mech.replace_part(wm, world, "housing", removed, fitted, T(5), occurrence=occ, attester=attester,
                              id=f"rep-{occ[2:]}-{attester}-{removed}")
```

### `wm-probe-pre-e-mp-new` (build commit ef230d4)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:e8bfac23a7234d12` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant |  |
| `att:9eb0ccab501f4ace` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:5130dcab41ff498b` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:f4aff0a2080b49ee` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-probe-pre-e-mp-u` (build commit dd58b25)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:a80732fa60274a39` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant |  |
| `att:8e85672479194135` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:de444477d9d34bd5` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance |  |
| `att:8d65d7063c5b4bd3` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-probe-stage-e` (build commit 8663cb2)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:0a809644416342ca` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant | unchanged (LABS-1.071) |
| `att:716fb1d1ebb04b68` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance | unchanged (LABS-1.071) |
| `att:574cc64d958d4390` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance | unchanged (LABS-1.071) |
| `att:2565e19fcc354d2a` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant | unchanged (LABS-1.071) |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

### `wm-reference-gearbox` (build commit 568ff8c (8c60f04 reproduces too))

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:5817ee467a234b47` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant | unchanged (LABS-1.071) |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
```

### `wm-reference-gearbox-c` (build commit 568ff8c (8c60f04 reproduces too))

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:93b44eefee6d46ac` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
```

### `wm-reference-gearbox-d1` (build commit 568ff8c)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:d8b0703867d44559` | actual | inspector | event `ev-sign-off` | 2026-11-05 16:00 | `src/worldmodel/examples/gearbox.py:262` | `account` | no | demonstrably intended instant |  |

Call statements at the build commit:

```python
# src/worldmodel/examples/gearbox.py:262
    wm.account(w, {"actor": "inspector", "patient": "gbx-100"}, RESTORED, kind="sign-off", occurrence="o-sign-off",
               attester="inspector", id="ev-sign-off")
```

### `wm-reference-organisation` (build commit 6a7bc56)

| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `att:33af1acacfe04ef7` | org | acme | event `ev-appoint-fay` | 2026-11-06 09:00 | `src/worldmodel/examples/organisation.py:86` | `account` | no | demonstrably intended instant | unchanged (LABS-1.071) |
| `att:c219682cba2b470d` | org | bea | official-act `ev-bea-signs` | 2026-11-05 09:00 | `src/worldmodel/examples/organisation.py:78` | `act_in_office` | no | ambiguous or insufficient provenance | unchanged (LABS-1.071) |
| `att:9dd2145159764579` | org | cal | official-act `ev-cal-signs` | 2026-11-09 09:00 | `src/worldmodel/examples/organisation.py:80` | `act_in_office` | no | ambiguous or insufficient provenance | unchanged (LABS-1.071) |

Call statements at the build commit:

```python
# src/worldmodel/examples/organisation.py:78
    ids["act_bea"] = o.act_in_office(wm, w, "bea", "site-manager", "depot-7", T(5), attester="bea", id="ev-bea-signs")
# src/worldmodel/examples/organisation.py:80
    ids["act_cal"] = o.act_in_office(wm, w, "cal", "site-manager", "depot-7", T(9), occurrence="o-signoff-9",
                                     attester="cal", id="ev-cal-signs")
# src/worldmodel/examples/organisation.py:86
    ids["fay_event"] = wm.account(w, {"actor": "acme", "patient": "fay"}, T(6), kind="organisation:appointment",
                                  attester="acme", id="ev-appoint-fay")
```

## Method

1. **Build commit and builder** per database, from the project records, the builders' default or hard-coded
   database names and the databases' own recorded-at times (see `provenance` in [replay_plan.json](replay_plan.json)
   and correspondence.json). Where several commits were candidates, each was replayed.
2. **Instrumented replay** ([replay_runner.py](replay_runner.py), driven by [replay_all.py](replay_all.py)): the
   builder ran unmodified in a detached worktree at the commit, with that commit's library. Every database name was
   rewritten in the driver layer to `wm-replay-<tag>-<name>` (no retained database could be opened, written or
   deleted); every public library function was wrapped to record its parameters as invoked and its caller; every
   attestation insert was logged with its id, the builder call site, the outermost library writer the builder
   called (its parameters, whether `end` was passed, its docstring at that commit) and the inner calls.
3. **Correspondence** ([wm_signatures.py](wm_signatures.py), [compare_classify.py](compare_classify.py)): one read
   transaction per database. Signature per attestation: world, attester, content type, content key (event id or
   proposition key), every attribute except wm-id and recorded-at, and every relation the attestation plays a role
   in (relation type and role). The retained and replayed multisets were compared for the whole database.
4. **Classification** (compare_classify.py; this file by [make_report.py](make_report.py)), by the binding rules.

Candidates that did not reproduce: `wm-reference-gearbox` by r01 (568ff8c, `scripts/show_reference_world.py`): 69 retained signatures missing, 2 extra; `wm-reference-gearbox` by r02 (568ff8c, `scripts/show_spatial_reasoning.py`): 60 retained signatures missing, 1 extra.

## Limitations

- **Signature equality cannot tell an omitted end from an explicit equal end.** The stored record is the same either
  way. The classification therefore rests on the builder code at the build commit; it shows what the committed
  code passes, and that this code reproduces the database exactly. It cannot exclude a different, uncommitted
  builder that produced identical attestations.
- **The five 11 November databases were built from the working tree, before their build commit existed:**
  `wm-reference-gearbox`: Built from the working tree between 8c60f04 (D0 merge, 14:38) and 568ff8c (D-1 commit, 15:55): before the build commit was made. Replays at both commits reproduce the database; the builder call statement for ev-sign-off (src/worldmodel/examples/gearbox.py:262-263) is identical at both. show_reference_world and show_spatial_reasoning (same default database) were replayed and do not reproduce it.
  `wm-reference-gearbox-c`: As wm-reference-gearbox: built between 8c60f04 and 568ff8c; both replays reproduce it; the ev-sign-off call statement is identical at both.
  `wm-reference-gearbox-d1`: Built about 48 minutes before 568ff8c was committed (the script does not exist at 8c60f04, so only 568ff8c can be replayed). The ev-sign-off call statement (gearbox.py:262-263, extend_dynamics) is identical at 8c60f04 and 568ff8c.
  `wm-reference-lab`: As wm-reference-gearbox-c. Holds no equal-ended record.
  `wm-reference-organisation`: Built about 13 minutes before 6a7bc56 (which adds the organisation profile, example and script) was committed; no earlier commit contains the builder, so the build-time code cannot be bracketed from both sides. The replay at 6a7bc56 reproduces the database exactly.
- **Commit choice where the library did not change.** Several commits share the same library (noted per database in
  replay_plan.json); one representative was replayed. For `wm-probe-pre-e-d-x` the checkout used with the probe
  is not recorded; it must have had increment D (the probe asserts it), and 87f8310 was replayed.
- **Correspondence covers attestations.** Non-attestation records differ in `wm-probe-pre-e-d`, `-d-u` and `-mp-u`
  (module records, event-role constraints, one category, one multiplicity record): consistent with the upgrades
  documented for `-d-u` and `-mp-u`; for `wm-probe-pre-e-d` no upgrade is documented in the records read here.
  None of these differences is an attestation. Counts per type are in correspondence.json.
- **Call site** is the line where the builder's call statement starts (Python reports the first line of a
  multi-line call); the full statement is quoted. For the probe's helper functions (`act`, `swap` in
  pre_e_d_examples.py) the outer builder frames are listed in classification.json (`builder_frames`).
- **Contract test**: a writer's contract counts as saying “no end = an instant” only if its own docstring says so
  (pattern in compare_classify.py, reviewed by hand for the three writers). A contract inherited by delegation is
  not counted (no inference).
- Replays ran now, against the current TypeDB server; recorded-at therefore differs, except for the fixed-clock
  probe (`wm-probe-pre-e-d-x`), where it is equal too.

