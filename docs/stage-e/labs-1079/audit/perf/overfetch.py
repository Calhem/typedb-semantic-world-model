"""E3-A performance audit (LABS-1.079, tag perf): whole-world loading and Python-side filtering, measured.

    cd <WT> && uv run --offline python -I <OUT>/perf/overfetch.py --root <OUT>/perf/rev-7249684 --out <file.json>

Runtime instrumentation only (no production code changed). For every E2 class-H question on the selective path, on
disposable databases (wm-e3a-perf-*, built by the unchanged loader and dropped), it records every
`WorldModel._load` call: its caller (the first frame outside `_load`/`_view`), its filters (types, number of
subjects, contents, at), the attestations returned, and the queries, rows, payload proxy and time spent inside it.
For the call sites that load more than the caller uses it also records what the caller uses and replays the
filtered alternative that already exists in the library, on the same database and transaction state, measured with the
same counters (the replay's result is discarded, so no answer changes):

- `_admissible_accounts` without a memo (whole-world event load, one description kept):
  used = the attestations whose content is the description; alternative `_load(types=["event"], contents=[d])`.
- `_view(..., type=None)` called from `_contents` (every type for the subject, filtered by type in Python):
  used = the attestations of the requested types; alternative `_load(types=<the requested types>, subjects=members)`.
- `_Memo.occurrences` (whole-world describes load, used for a few descriptions): used = the links of the descriptions
  asked about; alternative `_load(types=["describes"], subjects=<those descriptions>)`.
Write side: queries per `attest` call and per `_kinds_of` call during fixture loading (one query per role-player id).
"""
import argparse
import collections
import json
import statistics
import sys
import time
from pathlib import Path

pc = time.perf_counter


class C:
    db = 0.0
    nq = 0
    rows = 0
    size = 0
    off = 0          # >0 while a replay runs: counters still count, records are attributed to the replay


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--scenarios", default="")
    a = ap.parse_args()
    root = a.root.resolve()
    sys.path[:0] = [str(root), str(root / "src")]
    import evaluation.loader as loader
    loader.PREFIX = "wm-e3a-perf-"
    import worldmodel.typeql as q
    import worldmodel.model as model
    import worldmodel.dynamics as dyn
    import evaluation.e2.plan as plan
    from evaluation.e2.check import read_fixtures, read_questions
    from evaluation.e2.names import fixture_names
    assert str(Path(q.__file__).resolve()).startswith(str(root)), q.__file__
    WM = model.WorldModel

    orig_run = q.run

    def size_rows(rs):
        n = 0
        for r in rs:
            for col in r.column_names():
                try:
                    c = r.get(col)
                except Exception:
                    c = None
                if c is not None:
                    n += len(str(c))
        return n

    def mk(kind):
        def wrapped(tx, body, params=None):
            t0 = pc()
            out = orig_run(tx, body, params)
            out = list(out.as_concept_rows() if kind == "rows" else out.as_concept_documents())
            C.db += pc() - t0
            C.nq += 1
            C.rows += len(out)
            C.size += size_rows(out) if kind == "rows" else len(json.dumps(out, default=str))
            return out
        return wrapped

    def run(tx, body, params=None):
        t0 = pc()
        r = orig_run(tx, body, params)
        C.db += pc() - t0
        C.nq += 1
        return r

    q.run, q.rows, q.documents = run, mk("rows"), mk("documents")

    def snap():
        return (C.db, C.nq, C.rows, C.size, pc())

    def delta(s):
        return {"db_ms": round((C.db - s[0]) * 1000, 3), "queries": C.nq - s[1], "rows": C.rows - s[2],
                "size": C.size - s[3], "wall_ms": round((pc() - s[4]) * 1000, 3)}

    loads = []          # every _load record of the current question
    ctx = {"q": None, "reader": None}
    orig_load, orig_occ = WM._load, dyn._Memo.occurrences

    def site_of(frame):
        f = frame
        while f is not None:
            fn = f.f_code.co_filename
            name = f.f_code.co_name
            if "/worldmodel/" in fn and name not in ("_load", "_view", "visible", "wrapped_load"):
                return f, f"{Path(fn).stem}.{name}:{f.f_lineno}"
            f = f.f_back
        return None, "?"

    def replay(fn):
        C.off += 1
        s = snap()
        try:
            res = fn()
        finally:
            C.off -= 1
        d = delta(s)
        d["returned"] = len(res)
        return d

    def wrapped_load(self, world, as_of=None, types=None, subjects=None, at=None, perspective=model.SYSTEM,
                     contents=None):
        s = snap()
        res = orig_load(self, world, as_of, types, subjects, at, perspective, contents)
        if C.off:
            return res
        d = delta(s)
        frame, site = site_of(sys._getframe(1))
        rec = {"q": ctx["q"], "reader": ctx["reader"], "site": site, "types": list(types) if types else None,
               "subjects": len(subjects) if subjects else 0, "contents": len(contents) if contents is not None else None,
               "at": at is not None, "returned": len(res), **d}
        fname = frame.f_code.co_name if frame else ""
        loc = frame.f_locals if frame else {}
        if fname == "_admissible_accounts" and not subjects and contents is None and loc.get("_memo") is None:
            desc = loc["description"]
            rec["kind"] = "admissible-accounts-whole-world"
            rec["used"] = sum(1 for x in res.values() if x.content == desc)
            rec["alt"] = replay(lambda: orig_load(self, world, as_of, ["event"], None, None, perspective, [desc]))
        elif fname == "_contents" and types is None and subjects:
            want = tuple(loc["types"])
            rec["kind"] = "contents-all-types"
            rec["want"] = list(want)
            rec["used"] = sum(1 for x in res.values() if any(self.is_a(x.ctype, ty) for ty in want))
            subs = list(subjects)
            rec["alt"] = replay(lambda: orig_load(self, world, as_of, list(want), subs, at, perspective, None))
        elif not subjects and contents is None:
            rec["kind"] = "whole-world"
        loads.append(rec)
        return res

    WM._load = wrapped_load

    occ_state = {}      # id(memo) -> {"rec": load record, "asked": set()}

    def wrapped_occ(self, description):
        first = self._occurrences is None
        n0 = len(loads)
        out = orig_occ(self, description)
        st = occ_state.setdefault(id(self), {"rec": None, "asked": set(), "memo": self})
        if first and len(loads) > n0:
            st["rec"] = loads[n0]
            st["rec"]["kind"] = "memo-occurrences-whole-world"
        st["asked"].add(description)
        return out

    dyn._Memo.occurrences = wrapped_occ

    def finish_occ():
        for st in occ_state.values():
            rec, memo = st["rec"], st["memo"]
            if rec is None:
                continue
            rec["used_descriptions"] = len(st["asked"])
            rec["descriptions_loaded"] = len(memo._occurrences or {})
            asked = sorted(st["asked"])
            C.off += 1
            s = snap()
            try:
                res = orig_load(memo.wm, memo.world, memo.as_of, ["describes"], asked, None, memo.perspective, None)
            finally:
                C.off -= 1
            alt = delta(s)
            alt["returned"] = len(res)
            rec["used"] = len(res)
            rec["alt"] = alt
        occ_state.clear()

    # write side: queries per attest call and per _kinds_of call (fixture loading)
    writes = collections.Counter()
    w_attest, w_kinds = [], []
    orig_attest, orig_kinds = WM.attest, WM._kinds_of

    def attest(self, *args, **kw):
        s = snap()
        try:
            return orig_attest(self, *args, **kw)
        finally:
            w_attest.append(delta(s))

    def kinds(self, tx, ids):
        s = snap()
        try:
            return orig_kinds(self, tx, ids)
        finally:
            d = delta(s)
            d["ids"] = len(set(ids))
            w_kinds.append(d)

    WM.attest, WM._kinds_of = attest, kinds

    orig_reader = plan.reader

    def reader(name, extra=None):
        r = orig_reader(name, extra)

        def call(wm, p, _c=r.call):
            ctx["reader"] = name
            return _c(wm, p)
        import dataclasses
        return dataclasses.replace(r, call=call)

    plan.reader = reader

    fixtures = read_fixtures(root / "benchmark/e2/fixtures")
    qs = [x for _, _, x in read_questions(sorted((root / "benchmark/e2/questions").glob("*.jsonl")))]
    qs = [x for x in qs if x["class"] == "H" and x["plan"]]
    scen = sorted({x["scenario"] for x in qs})
    if a.scenarios:
        scen = [s for s in scen if s in a.scenarios.split(",")]
    out_loads, created, question_totals = [], [], []
    for sid in scen:
        w0 = (len(w_attest), len(w_kinds))
        L = loader.load(fixtures[sid])
        created.append(L.wm.database)
        names, _, _ = fixture_names(L, fixtures[sid])
        try:
            mine = [x for x in qs if x["scenario"] == sid]
            for x in mine:                                  # warm-up, discarded
                plan.run_plan(L, x, True, None, names)
            loads.clear()
            occ_state.clear()
            for x in mine:
                ctx["q"] = x["id"]
                s = snap()
                plan.run_plan(L, x, True, None, names)
                finish_occ()
                d = delta(s)
                d["id"] = x["id"]
                question_totals.append(d)
            out_loads.extend(loads)
            loads.clear()
        finally:
            loader.drop(L)
        print(f"{sid}: {len(mine)} questions; database {L.wm.database} dropped; writes: "
              f"{len(w_attest) - w0[0]} attest calls", flush=True)
    a.out.write_text(json.dumps({"loads": out_loads, "questions": question_totals,
                                 "writes": {"attest": w_attest, "kinds_of": w_kinds},
                                 "databases": created}, default=str) + "\n")
    print("created and dropped:", ", ".join(created))


if __name__ == "__main__":
    main()
