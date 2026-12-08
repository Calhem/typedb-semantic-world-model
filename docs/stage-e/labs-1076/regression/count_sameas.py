"""Read-only: same-as attestations in a retained database, and which of their ids bear positions or measured values."""
import sys
from worldmodel import WorldModel, connect
from worldmodel import typeql as q
wm = WorldModel(connect(), sys.argv[1])
with wm._reading() as tx:
    worlds = sorted({q.opt(r, "id") for r in q.rows(tx, "match $w isa world, has wm-id $id;")})
for w in worlds:
    atts = wm.visible(w)
    sa = [a for a in atts.values() if a.kind == "same-as"]
    ids = {x for a in sa for v in a.roles.values() for x in v}
    pos = {x for a in atts.values() if wm.is_a(a.ctype, "positioned-in") or "positioned" in a.roles for x in a.roles.get("positioned", [])}
    bea = {x for a in atts.values() if wm.is_a(a.ctype, "has-quality") for x in a.roles.get("bearer", [])}
    print(w, "same-as", len(sa), "ids", sorted(ids)[:12], "positioned", sorted(ids & pos), "bearers", sorted(ids & bea))
