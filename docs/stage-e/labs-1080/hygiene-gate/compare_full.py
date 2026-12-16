"""Strict comparison of every result record of two runs, including the full returned answers (compare.py covers the
verdict, evidence and attribution fields only). Dropped: timing fields. Normalised: ids minted on every load
(<prefix>:<16 hex>) become '<raw>', and lists are compared as multisets, because minted ids change list order.
A second pass checks that minted ids correspond one to one (same id-linkage structure) where order allows."""
import json, re, sys
TIMING = {'ms', 'latency_ms', 'full_ms', 'latency_censored', 'elapsed', 'seconds', 'first_ms', 'times_ms'}
RAW = re.compile(r'[a-z]+:[0-9a-f]{16}')
seen = set()
def canon(o):
    if isinstance(o, dict):
        for k in o:
            if k in TIMING: seen.add(k)
        return {RAW.sub('<raw>', k): canon(v) for k, v in o.items() if k not in TIMING}
    if isinstance(o, list): return sorted((canon(x) for x in o), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(o, str): return RAW.sub('<raw>', o)
    return o
def unorder(o):
    """Second view: also ignore which of two measurements is listed first (pair labels a/b, "x vs y" in a reason) and
    the list position inside a path ("measurements[1]")."""
    if isinstance(o, dict): return {k: unorder(v) for k, v in o.items()}
    if isinstance(o, list): return sorted((unorder(x) for x in o), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(o, str):
        m = re.fullmatch(r'(.*?\()(.+) vs (.+)(\))', o)
        if m: o = m[1] + ' vs '.join(sorted((m[2], m[3]))) + m[4]
        return re.sub(r'\[\d+\]', '[#]', o)
    return o
def raws(o): return len(RAW.findall(json.dumps(o))), len(set(RAW.findall(json.dumps(o))))
total = 0
for run in sys.argv[3:]:
    A = json.load(open(f'{sys.argv[1]}/{run}/results.json'))['results']
    B = json.load(open(f'{sys.argv[2]}/{run}/results.json'))['results']
    A = list(A.values()) if isinstance(A, dict) else A; B = list(B.values()) if isinstance(B, dict) else B
    ids = [a.get('id') or a.get('question') for a in A]
    assert len(A) == len(B) and ids == [b.get('id') or b.get('question') for b in B]
    bad = [i for i, a, b in zip(ids, A, B) if canon(a) != canon(b)]
    real = [i for i, a, b in zip(ids, A, B) if unorder(canon(a)) != unorder(canon(b))]
    link = [i for i, a, b in zip(ids, A, B) if raws(a) != raws(b)]
    total += len(real) + len(link)
    print(f'{run}: {len(A)} full records; differing in order only or more: {bad}; differing beyond order: {real}; differing minted-id counts: {link}')
print('fields dropped as timing:', sorted(seen))
sys.exit(1 if total else 0)
