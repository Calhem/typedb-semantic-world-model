"""Compare two E2 result sets question by question on everything except timing, with minted raw ids (att:<hex>)
replaced and lists sorted (raw ids differ per load and change list order)."""
import json, re, sys
K = ['id', 'wrong_fields', 'first_wrong_step', 'evidence', 'completed', 'correct', 'failure', 'failures', 'agreement',
     'agreement_reason', 'r1', 'changed', 'attribution', 'concealed']
RAW = re.compile(r'^[a-z]+:[0-9a-f]{16}$')
def canon(o):
    if isinstance(o, dict): return {k: canon(v) for k, v in o.items()}
    if isinstance(o, list): return sorted((canon(x) for x in o), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(o, str) and RAW.match(o): return '<raw>'
    return o
def roles(c):   # cited ids per role with raw ids counted, not compared (unnamed attestations get new ids on every load)
    return {r: sorted('<raw>' if RAW.match(x) else x for x in c.get(r, [])) for r in ('supporting', 'conflicting', 'alternative', 'undetermined')}
def view(a): return canon({**{k: a.get(k) for k in K}, 'cited': [roles(s.get('cited') or {}) for s in a.get('steps', [])]})
for run in sys.argv[3:]:
    A = json.load(open(f'{sys.argv[1]}/{run}/results.json'))['results']
    B = json.load(open(f'{sys.argv[2]}/{run}/results.json'))['results']
    assert [a['id'] for a in A] == [b['id'] for b in B]
    bad = [a['id'] for a, b in zip(A, B) if view(a) != view(b)]
    print(run, len(A), 'records; differing (non-timing):', bad)
