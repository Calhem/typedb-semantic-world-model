"""Write classification.md from classification.json and correspondence.json (same folder by default).

    python3 -I make_report.py [<folder>]
"""
import json
import os
import sys
from collections import Counter

D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
cls = json.load(open(os.path.join(D, "classification.json")))
corr = json.load(open(os.path.join(D, "correspondence.json")))
recs = cls["records"]
CLASSES = ["demonstrably intended instant", "demonstrably explicit empty interval",
           "ambiguous or insufficient provenance"]
DBS = sorted(corr)


def short(t):
    return t[:16].replace("T", " ")


L = []
w = L.append
w("# DI-33: equal-ended `stated` attestations classified by builder replay")
w("")
w("Read-only provenance investigation of the 60 attestations in the 12 retained databases whose end basis is `stated`")
w("and whose end equals their start (listed in "
  "[equal-ended-all-retained.out.json](../../di33-compatibility-prerequisites/equal-ended-all-retained.out.json)).")
w("Each record is classified from the historical builder invocation that wrote it, found by replaying the builder at")
w("its build commit with instrumentation and matching the record to exactly one replayed write. Content type, writer")
w("category and default behaviour were never used on their own. Machine-readable evidence:")
w("[classification.json](classification.json) (one entry per record) and [correspondence.json](correspondence.json)")
w("(per database).")
w("")
w("## Summary")
w("")
total = Counter(r["class"] for r in recs)
w("| Class | Records |")
w("|---|---|")
for c in CLASSES:
    w(f"| {c} | {total.get(c, 0)} |")
w(f"| **total** | **{len(recs)}** |")
w("")
w("Per database:")
w("")
w("| Database | Build commit | Builder | Correspondence | Equal-ended | Intended instant | Explicit empty | Ambiguous |")
w("|---|---|---|---|---|---|---|---|")
for db in DBS:
    p = corr[db].get("provenance") or {}
    n = Counter(r["class"] for r in recs if r["database"] == db)
    cands = corr[db]["candidates"]
    good = [x for x in cands if x["signature_multisets_equal"]]
    res = (f"exact ({good[0]['retained_attestations']}/{good[0]['retained_attestations']} attestation signatures"
           + (", and recorded-at" if good[0].get("signature_and_recorded_at_multisets_equal") else "") + ")") \
        if good else "**not reproduced**"
    w(f"| `{db}` | {p.get('build_commit', '?')} | `{p.get('builder', '?')}` | {res} | {sum(n.values())} | "
      f"{n.get(CLASSES[0], 0)} | {n.get(CLASSES[1], 0)} | {n.get(CLASSES[2], 0)} |")
w("")
w("By writer (the outermost library function the builder called for the record):")
w("")
by_writer = Counter()
for r in recs:
    x = next(x for x in r["replays"] if x["database_reproduced"])
    by_writer[(x["writer"].split(".")[-1], r["class"])] += 1
w("| Writer | Invoked with an end? | Writer contract says no end = an instant? | Class | Records |")
w("|---|---|---|---|---|")
for (wr, c), n in sorted(by_writer.items()):
    rr = [next(x for x in r["replays"] if x["database_reproduced"]) for r in recs if r["class"] == c and
          next(x for x in r["replays"] if x["database_reproduced"])["writer"].endswith("." + wr)]
    ends = {x["end_passed"] for x in rr}
    says = {x["writer_contract_says_no_end_is_instant"] for x in rr}
    w(f"| `{wr}` | {'no' if ends == {False} else ends} | {'yes' if says == {True} else 'no' if says == {False} else says}"
      f" | {c} | {n} |")
w("")
w("The writer contracts, as read from each build commit:")
w("")
seen = {}
for r in recs:
    for x in r["replays"]:
        if x["database_reproduced"] and "writer" in x:
            seen.setdefault(x["writer"].split(".")[-1], {})[x["commit"]] = (x["writer_definition"],
                                                                             x["writer_contract_end_text"])
for wr, by in sorted(seen.items()):
    texts = {json.dumps(t) for _, t in by.values()}
    w(f"- `{wr}` (commits {', '.join(sorted(by))}; same text at every one: {'yes' if len(texts) == 1 else 'NO'}):")
    t = next(iter(by.values()))[1]
    w(f"  {('“' + t[0] + '”') if t else 'its docstring has no sentence about an end'}")
    if wr == "act_in_office":
        w("  Its whole docstring at these commits is one sentence: “A source's account of `official` acting in `office`"
          " within `context` (an `official-act` description).” It passes `end or start` to `account`.")
    if wr == "replace_part":
        w("  It says the description is attested over [start, end] but not what a missing end means; it passes"
          " `end or start` to `account`.")
w("")
w("So: every one of the 60 records was written by a builder call that gave **no end**. The 20 written through")
w("`account` are demonstrably intended instants (its contract says “an instant when end is None”). The 40 written")
w("through `act_in_office` (24) and `replace_part` (16) are ambiguous: the builder gave no end, but those writers'")
w("contracts do not say that a missing end means an instant; the equal end was supplied by the writer's own code")
w("(`end or start`) when it called `account`. No builder passed an explicit end equal to the start, so no record is")
w("a demonstrably explicit empty interval.")
w("")
w("## Owner decision (LABS-1.071)")
w("")
own = [r for r in recs if r.get("owner_decision")]
w(f"The {len(own)} records named in di33-design.md §6 stay unchanged whatever the evidence says; they carry")
w("`owner_decision: \"unchanged (LABS-1.071)\"` in classification.json. Their evidence-based classes:")
w(f"{dict(Counter(r['class'] for r in own))}.")
w("")
w("## Per record")
w("")
w("Call site: the builder statement at the build commit that called the writer (file:line, relative to the")
w("repository at that commit). `end passed` is whether that call named `end` (directly or through `**kwargs`).")
w("Correspondence for every database is exact (see above), and each record's signature is unique in the retained")
w("database and in the replay, and was logged once by the instrumentation.")
w("")
for db in DBS:
    rs = sorted([r for r in recs if r["database"] == db], key=lambda r: (r["content"], r["attestation"]))
    if not rs:
        continue
    p = corr[db].get("provenance") or {}
    w(f"### `{db}` (build commit {p.get('build_commit')})")
    w("")
    w("| Attestation | World | Attester | Content | Start = end (UTC) | Call site | Writer | End passed | Class | Owner |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        x = next(x for x in r["replays"] if x["database_reproduced"])
        cs = x["builder_call_site"]
        w(f"| `{r['attestation']}` | {r['world']} | {r['attester']} | {r['content_type']} `{r['content']}` | "
          f"{short(r['start'])} | `{cs['file']}:{cs['line']}` | `{x['writer'].split('.')[-1]}` | "
          f"{'yes' if x['end_passed'] else 'no'} | {r['class']} | "
          f"{'unchanged (LABS-1.071)' if r.get('owner_decision') else ''} |")
    w("")
    sites = {}
    for r in rs:
        x = next(x for x in r["replays"] if x["database_reproduced"])
        cs = x["builder_call_site"]
        sites.setdefault(f"{cs['file']}:{cs['line']}", cs["statement"])
    w("Call statements at the build commit:")
    w("")
    w("```python")
    for k, v in sorted(sites.items()):
        w(f"# {k}")
        w(v.strip("\n"))
    w("```")
    w("")
w("## Method")
w("")
w("1. **Build commit and builder** per database, from the project records, the builders' default or hard-coded")
w("   database names and the databases' own recorded-at times (see `provenance` in [replay_plan.json](replay_plan.json)")
w("   and correspondence.json). Where several commits were candidates, each was replayed.")
w("2. **Instrumented replay** ([replay_runner.py](replay_runner.py), driven by [replay_all.py](replay_all.py)): the")
w("   builder ran unmodified in a detached worktree at the commit, with that commit's library. Every database name was")
w("   rewritten in the driver layer to `wm-replay-<tag>-<name>` (no retained database could be opened, written or")
w("   deleted); every public library function was wrapped to record its parameters as invoked and its caller; every")
w("   attestation insert was logged with its id, the builder call site, the outermost library writer the builder")
w("   called (its parameters, whether `end` was passed, its docstring at that commit) and the inner calls.")
w("3. **Correspondence** ([wm_signatures.py](wm_signatures.py), [compare_classify.py](compare_classify.py)): one read")
w("   transaction per database. Signature per attestation: world, attester, content type, content key (event id or")
w("   proposition key), every attribute except wm-id and recorded-at, and every relation the attestation plays a role")
w("   in (relation type and role). The retained and replayed multisets were compared for the whole database.")
w("4. **Classification** (compare_classify.py; this file by [make_report.py](make_report.py)), by the binding rules.")
w("")
w("Candidates that did not reproduce: " + "; ".join(
    f"`{db}` by {x['run']} ({x['commit']}, `{x['builder']}`): {x['only_in_retained']} retained signatures missing, "
    f"{x['only_in_replay']} extra" for db in DBS for x in corr[db]["candidates"] if not x["signature_multisets_equal"])
  + ".")
w("")
w("## Limitations")
w("")
w("- **Signature equality cannot tell an omitted end from an explicit equal end.** The stored record is the same either")
w("  way. The classification therefore rests on the builder code at the build commit; it shows what the committed")
w("  code passes, and that this code reproduces the database exactly. It cannot exclude a different, uncommitted")
w("  builder that produced identical attestations.")
w("- **The five 11 November databases were built from the working tree, before their build commit existed:**")
for db in DBS:
    p = corr[db].get("provenance") or {}
    if db.startswith("wm-reference-"):
        w(f"  `{db}`: {p['timing_note']}")
w("- **Commit choice where the library did not change.** Several commits share the same library (noted per database in")
w("  replay_plan.json); one representative was replayed. For `wm-probe-pre-e-d-x` the checkout used with the probe")
w("  is not recorded; it must have had increment D (the probe asserts it), and 87f8310 was replayed.")
w("- **Correspondence covers attestations.** Non-attestation records differ in `wm-probe-pre-e-d`, `-d-u` and `-mp-u`")
w("  (module records, event-role constraints, one category, one multiplicity record): consistent with the upgrades")
w("  documented for `-d-u` and `-mp-u`; for `wm-probe-pre-e-d` no upgrade is documented in the records read here.")
w("  None of these differences is an attestation. Counts per type are in correspondence.json.")
w("- **Call site** is the line where the builder's call statement starts (Python reports the first line of a")
w("  multi-line call); the full statement is quoted. For the probe's helper functions (`act`, `swap` in")
w("  pre_e_d_examples.py) the outer builder frames are listed in classification.json (`builder_frames`).")
w("- **Contract test**: a writer's contract counts as saying “no end = an instant” only if its own docstring says so")
w("  (pattern in compare_classify.py, reviewed by hand for the three writers). A contract inherited by delegation is")
w("  not counted (no inference).")
w("- Replays ran now, against the current TypeDB server; recorded-at therefore differs, except for the fixed-clock")
w("  probe (`wm-probe-pre-e-d-x`), where it is equal too.")
w("")
open(os.path.join(D, "classification.md"), "w").write("\n".join(L) + "\n")
print("wrote classification.md")
