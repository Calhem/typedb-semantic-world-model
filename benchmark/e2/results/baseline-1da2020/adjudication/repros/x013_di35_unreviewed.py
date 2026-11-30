import sys, json
sys.path[:0]=['.', 'src']
from evaluation.loader import load, drop, T
from evaluation.e2.values import normalise
base=[{"op":"world","id":"w","kind":"actual"},
 {"op":"entity","kind":"physical-object","id":"pump-p2"},
 {"op":"entity","kind":"person","id":"tech-ines","name":"A"},{"op":"entity","kind":"person","id":"insp-olu","name":"B"},
 {"op":"entity","kind":"category","id":"primed"},
 {"op":"entity","kind":"occurrence","id":"occ-flush-1"},{"op":"entity","kind":"occurrence","id":"occ-prime-2"},
 {"op":"account","id":"acc-flush-1","world":"w","roles":{"actor":"tech-ines","patient":"pump-p2"},"start":"T13","end":"T13h12","occurrence":"occ-flush-1"},
 {"op":"claim_effect","id":"eff-flush","world":"w","event":"acc-flush-1","kind":"initiates","type":"classified-as","roles":{"classified":"pump-p2","class":"primed"}}]
tail=[{"op":"claim_effect","id":"eff-prime","world":"w","event":"acc-prime-2","kind":"initiates","type":"classified-as","roles":{"classified":"pump-p2","class":"primed"},"attester":"insp-olu"},
 {"op":"attest","id":"cls-primed","world":"w","type":"classified-as","roles":{"classified":"pump-p2","class":"primed"},"start":"T14","until_superseded":True}]
accA={"op":"account","id":"acc-prime-2","world":"w","roles":{"actor":"insp-olu","patient":"pump-p2"},"start":"T13h18","end":"T13h20","occurrence":"occ-prime-2","attester":"insp-olu"}
accB=dict(accA); accB.pop("attester")
for name,acc in (("A-account-by-insp-olu (as X-013)",accA),("B-account-by-system",accB)):
    L=load({"id":"di35","profiles":["organisation"],"steps":base+[acc]+tail})
    try:
        wm=L.wm; names=L.evidence_names()
        r=normalise(wm.explain("w","classified-as",{"classified":"pump-p2","class":"primed"},T("T15")))
        print(name, "initiated_by:", [(i["event"],i["claim"],i["claimed_by"]) for i in r["initiated_by"]])
        pid=wm.proposition_id(__import__('worldmodel.keys',fromlist=['x']).proposition_key("classified-as",{"classified":"pump-p2","class":"primed"}))
        raw=wm._events_claiming("w",pid,"initiates",T("T15"),None,"system")
        print("   raw _events_claiming:", [(e["event"],e["claim"],e["end"] is None) for e in normalise(raw)])
    finally:
        drop(L)
