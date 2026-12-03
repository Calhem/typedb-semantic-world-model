"""Correspondence and per-record classification (DI-33 instant classification, provenance steps 3 and 4).

    python3 -I compare_classify.py <plan.json> <worktrees dir> <scratch dir> <retained-sigs.json> <replay-sigs.json> \
        <equal-ended.json> <out dir>

Inputs: the replay plan; the worktrees (only to locate each writer's `def` line at its commit); the replay logs
(<scratch>/log-<tag>.jsonl from replay_runner.py); the signatures of the retained and the replayed databases
(wm_signatures.py); the list of equal-ended `stated` records (di33_ambiguous_records.py output).
Outputs <out dir>/correspondence.json and <out dir>/classification.json.

Rules applied (binding, from the task):
- A database corresponds to a replay only if the multiset of attestation signatures is exactly equal.
- A record is matched only if its signature occurs exactly once in the retained database and exactly once in the
  replayed one, and the replayed attestation was logged exactly once by the instrumented writer.
- `demonstrably intended instant`: the matched write's outermost library writer (called from builder code) was
  invoked WITHOUT `end`, and that writer's docstring at the build commit says that no end means an instant.
- `demonstrably explicit empty interval`: the writer was invoked with an explicit `end` equal to its `start`.
- otherwise `ambiguous or insufficient provenance` (with the reason).
Content type, writer category and default behaviour are never used on their own.
"""
import json
import os
import re
import sys
from collections import Counter

PLAN, TREES, SCRATCH, RET, REP, EQ, OUT = sys.argv[1:8]
OWNER_UNCHANGED = {("wm-probe-stage-e", a) for a in ("att:0a809644416342ca", "att:2565e19fcc354d2a",
                                                    "att:574cc64d958d4390", "att:716fb1d1ebb04b68")} | \
    {("wm-reference-gearbox", "att:5817ee467a234b47")} | \
    {("wm-reference-organisation", a) for a in ("att:33af1acacfe04ef7", "att:9dd2145159764579",
                                                "att:c219682cba2b470d")}
INSTANT_CONTRACT = re.compile(r"instant when end is None|an instant when end is none|end None[^.]*instant|"
                              r"no end[^.]*instant|without an end[^.]*instant|missing end[^.]*instant", re.I)

PLANDOC = json.load(open(PLAN))
plan = PLANDOC["runs"]
PROV = PLANDOC.get("provenance", {})
ret = json.load(open(RET))
rep = json.load(open(REP))
eq = json.load(open(EQ))


def load_log(tag):
    out = {}
    for line in open(os.path.join(SCRATCH, f"log-{tag}.jsonl")):
        e = json.loads(line)
        out.setdefault(e["attestation"], []).append(e)
    return out


def def_line(commit, qualname):
    parts = qualname.split(".")
    for i in range(len(parts) - 1, 0, -1):
        path = os.path.join(TREES, "wm-replay-" + commit, "src", *parts[:i]) + ".py"
        if os.path.exists(path):
            name = parts[-1]
            for n, text in enumerate(open(path), 1):
                if re.match(rf"\s*def {re.escape(name)}\(", text):
                    return {"file": os.path.relpath(path, os.path.join(TREES, "wm-replay-" + commit)), "line": n,
                            "source": text.strip()}
    return None


# ---- correspondence ----------------------------------------------------------------------------------------------
corr = {}
runs_for = {}
for run in plan:
    log = load_log(run["tag"])
    for retained, used in run["targets"].items():
        rdb = f"wm-replay-{run['tag']}-{used}"
        a, b = ret[retained], rep[rdb]
        ca = Counter(r["signature"] for r in a["records"].values())
        cb = Counter(r["signature"] for r in b["records"].values())
        only_ret, only_rep = ca - cb, cb - ca
        logged = {aid for aid in log if aid in b["records"]}
        types = {k: [a["type_counts"].get(k), b["type_counts"].get(k)] for k in
                 sorted(set(a["type_counts"]) | set(b["type_counts"]))
                 if a["type_counts"].get(k) != b["type_counts"].get(k)}
        entry = {"run": run["tag"], "commit": run["commit"], "builder": " ".join(run["argv"][1:]).replace(
            os.path.join(TREES, "wm-replay-" + run["commit"]), "<worktree>"), "replay_database": rdb,
            "retained_attestations": a["attestations"], "replayed_attestations": b["attestations"],
            "retained_distinct_signatures": len(ca), "replayed_distinct_signatures": len(cb),
            "signature_multisets_equal": ca == cb,
            "only_in_retained": sum(only_ret.values()), "only_in_replay": sum(only_rep.values()),
            "differences": {"only_in_retained": sorted(only_ret.elements())[:40],
                            "only_in_replay": sorted(only_rep.elements())[:40]},
            "replayed_attestations_logged_by_instrumentation": len(logged),
            "replayed_attestations_not_logged": b["attestations"] - len(logged),
            "retained_recorded_at": [a["recorded_at_min"], a["recorded_at_max"]],
            "replayed_recorded_at": [b["recorded_at_min"], b["recorded_at_max"]],
            "instance_count_differences_other_than_attestation_signatures (retained, replay)": types}
        if a["recorded_at_min"] and a["recorded_at_min"].startswith("2030-"):   # fixed clock: compare recorded-at too
            ra = Counter((r["signature"], r["recorded_at"]) for r in a["records"].values())
            rb = Counter((r["signature"], r["recorded_at"]) for r in b["records"].values())
            entry["signature_and_recorded_at_multisets_equal"] = ra == rb
        corr.setdefault(retained, {"candidates": []})["candidates"].append(entry)
        runs_for.setdefault(retained, []).append((run, rdb, log))
for db, c in corr.items():
    eqs = [x for x in c["candidates"] if x["signature_multisets_equal"]]
    c["reproduced_by"] = [f"{x['run']} ({x['commit']}: {x['builder']})" for x in eqs]
    c["provenance"] = PROV.get(db)
    c["result"] = ("exact: the replay's attestation signature multiset equals the retained database's"
                   if eqs else "NOT reproduced by any candidate replay")
for db in ret:
    corr.setdefault(db, {"candidates": [], "reproduced_by": [], "result": "no candidate replay"})

# ---- classification ----------------------------------------------------------------------------------------------
records = []
for db, v in eq.items():
    if not isinstance(v, dict):
        continue
    for r in v["records"]:
        aid = r["attestation"]
        sig = ret[db]["records"][aid]["signature"]
        n_ret = sum(1 for x in ret[db]["records"].values() if x["signature"] == sig)
        rec = {"database": db, "attestation": aid, "world": r["world"], "attester": r["attester"],
               "content_type": r["content_type"].replace("RelationType(", "").rstrip(")"), "content": r["content"],
               "start": r["start"][0], "end": r["end"][0], "basis": r["basis"], "stance": r["stance"],
               "acceptances": r["acceptances"], "supersession_links": r["supersession_links"],
               "signature": json.loads(sig), "signature_occurrences_in_retained": n_ret,
               "correspondence": corr[db]["result"], "build_provenance": PROV.get(db), "replays": []}
        for run, rdb, log in runs_for.get(db, []):
            reproduced = next(x for x in corr[db]["candidates"] if x["run"] == run["tag"])["signature_multisets_equal"]
            hits = [k for k, x in rep[rdb]["records"].items() if x["signature"] == sig]
            one = {"run": run["tag"], "commit": run["commit"], "replay_database": rdb,
                   "database_reproduced": reproduced, "replayed_attestations_with_this_signature": hits}
            if len(hits) == 1 and len(log.get(hits[0], [])) == 1:
                e = log[hits[0]][0]
                w = e["writer"]
                one["logged_write"] = {"seq": e["seq"], "replayed_attestation": hits[0]}
                if w is not None:
                    explicit = w["explicit"] or []
                    end_given = any(x == "end" or x.endswith(".end") for x in explicit)
                    end_value = w["values"].get("end") if "end" in (w["values"] or {}) else \
                        next((vv.get("end") for vv in (w["values"] or {}).values() if isinstance(vv, dict)
                              and "end" in vv), None)
                    contract = w["contract"]
                    one.update({
                        "builder_call_site": {k: w["call_site"][k] for k in ("file", "line", "function", "source",
                                                                              "statement")},
                        "builder_frames": [f"{f['file']}:{f['line']} ({f['function']})" for f in w["builder_frames"]],
                        "writer": w["function"], "writer_definition": def_line(run["commit"], w["function"]),
                        "writer_parameters_passed": explicit, "writer_parameter_values": w["values"],
                        "end_passed": end_given, "end_value_as_invoked": end_value,
                        "start_value_as_invoked": (w["values"] or {}).get("start"),
                        "writer_contract_end_text": contract["end_sentences"],
                        "writer_contract_says_no_end_is_instant": bool(
                            INSTANT_CONTRACT.search(" ".join(contract["end_sentences"]))),
                        "library_call_chain": [
                            {"function": c["function"],
                             "called_from": f"{c['caller']['file']}:{c['caller']['line']}" if c["caller"] else None,
                             "end_passed": any(n == "end" or n.endswith(".end") for n in (c["explicit"] or [])),
                             "end": (c["values"] or {}).get("end")} for c in e["calls"]],
                        "attest_call_as_invoked_by_writer": e["attest_call"]})
            rec["replays"].append(one)
        # decide on the replays that reproduce the database (all must agree)
        verdicts, reasons = [], []
        good = [x for x in rec["replays"] if x["database_reproduced"]]
        if not good:
            reasons.append("no candidate replay reproduces the database")
        for x in good:
            if len(x["replayed_attestations_with_this_signature"]) != 1 or n_ret != 1:
                reasons.append(f"{x['run']}: signature not unique (retained {n_ret}, replay "
                               f"{len(x['replayed_attestations_with_this_signature'])})")
                verdicts.append("ambiguous")
            elif "writer" not in x:
                reasons.append(f"{x['run']}: no builder-called writer logged for the matched write")
                verdicts.append("ambiguous")
            elif not x["end_passed"]:
                if x["writer_contract_says_no_end_is_instant"]:
                    verdicts.append("demonstrably intended instant")
                else:
                    inner = [f"{c['function'].split('.')[-1]} (called from {c['called_from']}) with end={c['end']}"
                             for c in x["library_call_chain"][1:] if c["end_passed"]]
                    reasons.append(f"{x['run']}: the builder gave no end to {x['writer'].split('.')[-1]}, but that "
                                   "writer's contract at this commit does not say that no end means an instant "
                                   f"(contract sentences mentioning an end: {x['writer_contract_end_text'] or 'none'}); "
                                   "the end the record holds was supplied inside the library: "
                                   + ("; ".join(inner) or "not recorded") + ". Intent not determinable.")
                    verdicts.append("ambiguous")
            elif x["end_value_as_invoked"] is not None and x["end_value_as_invoked"] == x["start_value_as_invoked"]:
                verdicts.append("demonstrably explicit empty interval")
            else:
                reasons.append(f"{x['run']}: end passed as {x['end_value_as_invoked']!r}, start "
                               f"{x['start_value_as_invoked']!r}: intent not determinable")
                verdicts.append("ambiguous")
        if verdicts and len(set(verdicts)) == 1 and verdicts[0] != "ambiguous":
            rec["class"] = verdicts[0]
        else:
            rec["class"] = "ambiguous or insufficient provenance"
            if len(set(verdicts)) > 1:
                reasons.append(f"reproducing replays disagree: {verdicts}")
        rec["class_reasons"] = reasons
        rec["decided_on_replays"] = [x["run"] for x in good]
        if (db, aid) in OWNER_UNCHANGED:
            rec["owner_decision"] = "unchanged (LABS-1.071)"
        records.append(rec)

os.makedirs(OUT, exist_ok=True)
json.dump(corr, open(os.path.join(OUT, "correspondence.json"), "w"), indent=1, sort_keys=True)
json.dump({"records": records, "counts": Counter(r["class"] for r in records),
           "counts_per_database": {db: Counter(r["class"] for r in records if r["database"] == db)
                                   for db in sorted({r["database"] for r in records})}},
          open(os.path.join(OUT, "classification.json"), "w"), indent=1, default=str)
print(json.dumps(Counter(r["class"] for r in records)))
for db, c in sorted(corr.items()):
    print(db, c["result"], c["reproduced_by"])
