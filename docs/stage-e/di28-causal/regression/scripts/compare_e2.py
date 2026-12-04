"""Compare two e2-r1 results.json files per question (LABS-1.074 §6): correctness, failures, forbidden citations,
evidence, agreement. Usage: python3 -I compare_e2.py OLD.json NEW.json [TARGET_IDS...]"""
import json
import sys

old, new = (json.load(open(p)) for p in sys.argv[1:3])
targets = sys.argv[3:]
O = {r["id"]: r for r in old["results"]}
N = {r["id"]: r for r in new["results"]}


def ev(r):
    e = r.get("evidence") or {}
    s = e.get("supporting") or {}
    return {"forbidden": sorted(e.get("forbidden_cited") or []), "cited": sorted(s.get("cited") or []),
            "required": sorted(s.get("required") or []), "found": sorted(s.get("found") or []),
            "recall": s.get("recall"), "precision": s.get("precision"),
            "alt_as_support": e.get("alternative_as_support") or []}


print("correct:", sum((r.get("correct") is True) for r in old["results"]), "->", sum((r.get("correct") is True) for r in new["results"]),
      "of", len(N))
gained = [q for q in N if (N[q].get("correct") is True) and not (O[q].get("correct") is True)]
lost = [q for q in N if (O[q].get("correct") is True) and not (N[q].get("correct") is True)]
print("gained:", gained)
print("lost:", lost)
fo = {q: ev(O[q])["forbidden"] for q in O if ev(O[q])["forbidden"]}
fn = {q: ev(N[q])["forbidden"] for q in N if ev(N[q])["forbidden"]}
print("forbidden (questions) old:", fo)
print("forbidden (questions) new:", fn)
newly = {q: sorted(set(fn.get(q, [])) - set(fo.get(q, []))) for q in fn}
print("newly forbidden:", {q: v for q, v in newly.items() if v})
print("fabricated:", [q for q in N if "fabricated-derivation" in (N[q].get("failures") or [])])
print("agreement:", sum(r.get("agreement") == "agree" for r in new["results"]), "/", len(N),
      [r["id"] for r in new["results"] if r.get("agreement") != "agree"])
changed = [q for q in N if ((O[q].get("correct") is True), O[q].get("failures"), ev(O[q])) != ((N[q].get("correct") is True), N[q].get("failures"), ev(N[q]))]
print("questions with any verdict/evidence change:", changed)
for q in sorted((set(targets) & set(N)) | set(changed)):
    a, b = O[q], N[q]
    print(f"\n== {q} targets={b.get('targets')} correct {a.get('correct')} -> {b.get('correct')}")
    print("  failures", a.get("failures"), "->", b.get("failures"))
    print("  wrong_fields", json.dumps(b.get("wrong_fields"))[:600])
    ea, eb = ev(a), ev(b)
    for k in ea:
        if ea[k] != eb[k]:
            print(f"  {k}: {ea[k]} -> {eb[k]}")
        elif k in ("forbidden", "recall", "precision"):
            print(f"  {k}: {eb[k]} (unchanged)")
print("\nsummary.criteria new:", json.dumps(new["summary"].get("criteria"), indent=0)[:3000])
print("summary.all old/new:", json.dumps(old["summary"].get("all"))[:800], "\n", json.dumps(new["summary"].get("all"))[:800])
