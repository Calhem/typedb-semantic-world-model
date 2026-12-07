"""LABS-1.075 per-part sweep attribution. Compares two causal sweeps (DI-28 probes/di28_causal_sweep.py output) answer by
answer and field by field. Attestation ids written without a fixture id are random per build (model.py: uuid), so they
are normalised to `att:*` first; an answer that differs only by such ids is `build-id`. Every other change must match a
rule of the part, or it is UNEXPLAINED (the gate fails)."""
import json, re, sys, gzip

def opn(p):
    return gzip.open(p, "rt") if p.endswith(".gz") else open(p)

def walk(x, y, p=""):
    if type(x) != type(y):
        yield p, x, y; return
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y), key=str):
            if k not in x or k not in y:
                yield f"{p}.{k}", x.get(k, "<absent>"), y.get(k, "<absent>")
            else:
                yield from walk(x[k], y[k], f"{p}.{k}")
    elif isinstance(x, list):
        if len(x) != len(y):
            yield p + "[len]", len(x), len(y); return
        for i, (u, v) in enumerate(zip(x, y)):
            yield from walk(u, v, f"{p}[{i}]")
    elif x != y:
        yield p, x, y

norm = lambda v: json.loads(re.sub(r'att:[0-9a-f]{16}', 'att:*', json.dumps(v, sort_keys=True, default=str)))

# rules: (part, name, predicate(key, diffs)) -> True when every field difference of the answer is explained
RULES = {
    "35a": [("SD-CAU-7 timeless causal claim judgement",
             lambda k, d: k[1] == "causes_of" and all(re.fullmatch(r"\[\d+\]\.(judgement|status)", p) for p, _, _ in d))],
    "35b": [("SD-CAU-1 effects_of transitions field added (additive)",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.transitions", p) for p, _, _ in d)),
            ("SD-CAU-1/6 accepted_change from world-state transitions",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.(transitions|state\.accepted_change)", p)
                                                       for p, _, _ in d) and _supported(k, d))],
    "35c1": [("SD-CAU-2 explain: accepted initiators under B-time, timing added",
              lambda k, d: k[1] == "explain" and all(p.startswith(".initiated_by") for p, _, _ in d)
              and _accepted_only(k, d))],
    "35c2": [("SD-CAU-2 explain: alternatives added (additive)",
              lambda k, d: k[1] == "explain" and all(p == ".alternatives" for p, _, _ in d) and _alternatives_ok(d))],
    "35b2": [("SD-CAU-1 effects_of entry attribution added (additive), equal to its transitions' summary",
              lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.attribution", p) for p, _, _ in d)
              and all(_entry_attr_ok(k, int(re.match(r"\[(\d+)\]", p).group(1))) for p, _, _ in d))],
    # temporal sweep (probes/di35_temporal_sweep.py)
    "t35a": [("SD-CAU-8 an empty window (t1 = t2) has no transitions",
              lambda k, d: k[1] == "changes" and k[2][1][0] == k[2][1][1] and _NEW[json.dumps(k)]["transitions"] == []
              and all(p.split("[")[0] in (".transitions", ".began", ".ended", ".unchanged") for p, _, _ in d))],
    "t35c1": [("SD-CAU-2 explain: accepted initiators under B-time, timing added",
               lambda k, d: k[1] == "explain" and all(p.startswith(".initiated_by") for p, _, _ in d)
               and _accepted_only(k, d) and _no_accepted_removed(k))],
    "t35c2": [("SD-CAU-2 explain: alternatives added (additive)",
               lambda k, d: k[1] == "explain" and all(p == ".alternatives" for p, _, _ in d) and _alternatives_ok(d))],
    # DI-36: field-pattern candidates; each is then confirmed against the fixture's accounts by di36_check.py (DB)
    "t36a": [("CHECK 36-A before: occurrence order by temporal kind (SD-CAU-5)",
              lambda k, d: k[1] == "before" and all(p == "" for p, _, _ in d))],
    "t36b": [("CHECK 36-B before: across every admissible account (SD-CAU-10)",
              lambda k, d: k[1] == "before" and all(p == "" for p, _, _ in d)),
             ("CHECK 36-B explain timing: across every admissible account (SD-CAU-10)",
              lambda k, d: k[1] == "explain" and all(re.match(r"\.(initiated_by|alternatives)", p) for p, _, _ in d)),
             ("CHECK 36-B changes timing: across every admissible account (SD-CAU-10)",
              lambda k, d: k[1] == "changes" and all(re.search(r"(explanations|claimed_events)", p) for p, _, _ in d))],
    "36b": [("SD-CAU-10 usable_accounts added (additive)",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(r"\[\d+\]\.usable_accounts", p) for p, _, _ in d)),
            ("CHECK 36-B effects_of transitions timing: across every admissible account (SD-CAU-10)",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(
                 r"\[\d+\]\.(usable_accounts|transitions.*|state\.accepted_change|attribution)", p) for p, _, _ in d))],
    # 36-C (D-33-D): candidates only; di36_check.py confirms an empty-interval account is involved and re-derives
    "t36c": [("CHECK 36-C before: an empty interval orders nothing (D-33-D)",
              lambda k, d: k[1] == "before" and all(p == "" for p, _, _ in d)),
             ("CHECK 36-C explain timing: an empty interval gives no time (D-33-D)",
              lambda k, d: k[1] == "explain" and all(re.match(r"\.(initiated_by|alternatives)", p) for p, _, _ in d)),
             ("CHECK 36-C changes timing: an empty interval gives no time (D-33-D)",
              lambda k, d: k[1] == "changes" and all(re.search(r"(explanations|claimed_events)", p) for p, _, _ in d))],
    "36c": [("CHECK 36-C effects_of: an empty interval gives no time (D-33-D)",
             lambda k, d: k[1] == "effects_of" and all(re.fullmatch(
                 r"\[\d+\]\.(transitions.*|state\.accepted_change|attribution)", p) for p, _, _ in d)),
            ("CHECK 36-C explain timing: an empty interval gives no time (D-33-D)",
             lambda k, d: k[1] == "explain" and all(re.match(r"\.(initiated_by|alternatives)", p) for p, _, _ in d)),
            ("CHECK 36-C changes timing: an empty interval gives no time (D-33-D)",
             lambda k, d: k[1] == "changes" and all(re.search(r"(explanations|claimed_events)", p) for p, _, _ in d))],
    # the DI-36 boundary (end of DI-35 -> end of DI-36): only the additive SD-CAU-10 field may appear, on the two readers
    # that report it; no existing field may change
    "di36": [("SD-CAU-10 usable_accounts added (additive; effects_of, process_steps)",
              lambda k, d: k[1] in ("effects_of", "process_steps") and all(
                  re.fullmatch(r"\[\d+\]\.usable_accounts", p) and x == "<absent>" and _accounts_ok(y)
                  for p, x, y in d)),
             # an empty list is right only when the entry's descriptions have no admissible account: candidates for
             # empty_accounts_check.py, which recomputes that from the stored accounts
             ("CHECK SD-CAU-10 usable_accounts added, some empty (no admissible account)",
              lambda k, d: k[1] in ("effects_of", "process_steps") and all(
                  re.fullmatch(r"\[\d+\]\.usable_accounts", p) and x == "<absent>" and (y == [] or _accounts_ok(y))
                  for p, x, y in d))],
    # the DI-35 boundary (DI-28 merge -> end of DI-35): every changed field must be explained by one of these
    "di35": [("DI-35 (field by field; see FIELD_RULES)", lambda k, d: _fields_explained(k, d))],
}

def _accounts_ok(y):
    """a non-empty list of accounts, each with its attestation, attester, start, end and end basis"""
    keys = {"attestation", "attester", "start", "end", "end_basis"}
    return isinstance(y, list) and len(y) > 0 and all(isinstance(a, dict) and keys <= set(a) for a in y)

FIELD_RULES = [   # (reader, path regex, decision, value check or None)
    ("causes_of", r"\[\d+\]\.(judgement|status)", "SD-CAU-7 timeless claim", None),
    ("effects_of", r"\[\d+\]\.(claim|claim_status)", "SD-CAU-7 timeless claim", None),
    ("effects_of", r"\[\d+\]\.transitions", "SD-CAU-1 transitions (additive)", None),
    ("effects_of", r"\[\d+\]\.attribution", "SD-CAU-1 entry attribution (additive)", None),
    ("effects_of", r"\[\d+\]\.state\.accepted_change", "SD-CAU-1/6 accepted_change", "supported"),
    ("explain", r"\.initiated_by.*", "SD-CAU-2 inclusion and timing", "accepted_only"),
    ("explain", r"\.alternatives", "SD-CAU-2 alternatives (additive)", "alternatives"),
    ("changes", r"\.(transitions|began|ended|unchanged).*", "SD-CAU-8 empty window", "empty_window"),
    ("changes", r"\.(transitions\[\d+\]\.explanations|began\[\d+\]\.claimed_events|ended\[\d+\]\.claimed_events).*",
     "SD-CAU-7 timeless effect claims in explanations", "accepted_explanations"),
    # mechanical.replacement copies effects_of's state.accepted_change, entry by entry (mechanical.py)
    ("replacement", r"\.effects\[\d+\]\.accepted_change", "SD-CAU-1/6 accepted_change via effects_of (replacement)",
     "passthrough"),
]
FIELD_COUNTS = {}

def _fields_explained(k, d):
    for p, x, y in d:
        for reader, rx, name, check in FIELD_RULES:
            if k[1] != reader or not re.fullmatch(rx, p):
                continue
            ok = (check is None or (check == "supported" and _supported(k, [q for q in d if q[0].endswith(("transitions", "accepted_change"))]))
                  or (check == "accepted_only" and _accepted_only(k, d) and _no_accepted_removed(k))
                  or (check == "alternatives" and _alternatives_ok([(p, x, y)]))
                  or (check == "empty_window" and isinstance(k[2][1], list) and k[2][1][0] == k[2][1][1])
                  or (check == "accepted_explanations" and _explanations_accepted(k))
                  or (check == "passthrough" and _passthrough(k, p, y)))
            if ok:
                FIELD_COUNTS[name] = FIELD_COUNTS.get(name, 0) + 1
                break
        else:
            return False
    return True

def _entry_attr_ok(k, i):
    e = _NEW[json.dumps(k)][i]
    seen = {tr["attribution"] for tr in e["transitions"]} - {None}
    return e["attribution"] == ("ambiguous" if "ambiguous" in seen else "unique" if seen else None)

def _explanations_accepted(k):
    new = _NEW[json.dumps(k)]
    return all(e.get("claim") == "accepted" for tr in new.get("transitions", []) for e in tr.get("explanations", []))

_OLD = {}

def _passthrough(k, p, y):
    """replacement's effects[i].accepted_change equals effects_of's [i].state.accepted_change for the same key, and that
    effects_of answer's own accepted_change change is explained (supported by its transitions)"""
    i = int(re.search(r"\[(\d+)\]", p).group(1))
    ek = json.dumps([k[0], "effects_of"] + k[2:])
    e = _NEW.get(ek)
    if e is None or i >= len(e) or not e[i]["state"] or e[i]["state"]["accepted_change"] != y:
        return False
    d = list(walk(norm(_OLD[ek]), norm(e)))
    return _supported(json.loads(ek), [q for q in d if q[0].endswith(("transitions", "accepted_change"))])

def _no_accepted_removed(k):
    old = {e["event"] for e in _OLD[json.dumps(k)]["initiated_by"] if e["claim"] == "accepted"}
    return old <= {e["event"] for e in _NEW[json.dumps(k)]["initiated_by"]}

def _accepted_only(k, d):
    """the new initiated_by holds accepted claims only, each with a timing, none certainly starting after t"""
    return _NEW[json.dumps(k)] is not None and all(
        e["claim"] == "accepted" and e["timing"] in ("consistent", "unresolved")
        and not (e["start"] and str(e["start"]["earliest"]).replace(" ", "T") > k[2][1])
        for e in _NEW[json.dumps(k)]["initiated_by"])

def _alternatives_ok(d):
    (p, x, y), = d
    return x == "<absent>" and all(e["claim"] != "accepted" for e in y)

_NEW = {}

def _supported(k, d):
    """every changed accepted_change agrees with the new transitions of the same entry: True iff one is a timing-consistent
    world-state transition and complete by t (the sweep key's t)"""
    trs = {p.split("]")[0]: y for p, x, y in d if p.endswith(".transitions")}
    for p, x, y in d:
        if p.endswith("accepted_change"):
            tr = trs.get(p.split("]")[0])
            if tr is None or not isinstance(tr, list):
                return False
            t = k[2][1].replace(" ", "T")
            ok = any(r["category"] == "world-state" and r["timing"] == "consistent"
                     and str(r["window"][1]).replace(" ", "T") <= t for r in tr)
            if bool(y) != ok and y is not None:
                return False
    return True

def main(old, new, part, out):
    a, b = json.load(opn(old))["answers"], json.load(opn(new))["answers"]
    _NEW.update({key: v for key, v in b.items()})
    _OLD.update(a)
    assert set(a) == set(b), "answer sets differ"
    rows, counts = [], {}
    for key in sorted(a):
        if json.dumps(a[key], sort_keys=True, default=str) == json.dumps(b[key], sort_keys=True, default=str):
            continue
        k = json.loads(key)
        if norm(a[key]) == norm(b[key]):
            cls = "build-id (random attestation ids, not a semantic change)"; diffs = []
        else:
            diffs = list(walk(norm(a[key]), norm(b[key])))
            cls = next((n for n, f in RULES.get(part, []) if f(k, diffs)), "UNEXPLAINED")
        counts[cls] = counts.get(cls, 0) + 1
        rows.append({"answer": k, "attribution": cls, "fields": [[p, x, y] for p, x, y in diffs]})
    if FIELD_COUNTS:
        counts["fields"] = dict(FIELD_COUNTS)
    res = {"old": old.split("/")[-1], "new": new.split("/")[-1], "part": part, "answers": len(a),
           "changed": len(rows), "counts": counts, "rows": rows}
    json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("answers", "changed", "counts")}))
    return 1 if "UNEXPLAINED" in counts else 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
