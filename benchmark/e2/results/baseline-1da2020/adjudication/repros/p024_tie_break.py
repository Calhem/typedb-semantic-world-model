import sys, json, copy
sys.path[:0] = ['.', 'src']
from evaluation.loader import load, drop
fx = json.load(open('benchmark/e2/fixtures/e2-p-accounts.json'))
fx = copy.deepcopy(fx); fx['id'] = 'e2-p-accounts-swap'
st = {s.get('id'): s for s in fx['steps']}
x, y = st['acc-x'], st['acc-y']
# nurse's account written first (account), clerk's second (account_again): the clerk's attestation id now sorts first
x.update(start=["T14h13", "T14h14"], end="T14h15", attester="duty-nurse")
y.update(start="T14h09", end="T14h11", attester="ward-clerk")
L = load(fx)
try:
    r = L.wm.interval('w', 'acc-x')
    print('picked', r[2].id, r[0].earliest, r[1].latest, 'before(x,e)=', L.wm.before('w', 'acc-x', 'acc-e'), flush=True)
finally:
    drop(L)
