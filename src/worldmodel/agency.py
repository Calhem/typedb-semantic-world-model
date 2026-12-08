"""Core 0.4 Stage C2 (LABS-1.016): capabilities, contextual roles and agency. Mixed into WorldModel.

Plan 9.5 (DX-3) and World Ontology v0.2 §3.1:
- a capability (`capability` concept: can-weigh) and a role (`social-role` concept: analyst) are held through
  classified-as(classified: holder, class: concept, context?) over an attested interval; a contextual one applies
  only in its context, a general one (no context) everywhere;
- agency is the category `agent`, held the same way: an entity can be an agent without a given capability, and have a
  capability (a balance can weigh) without being an agent;
- roles occupied within a particular event are its participant roles (actor, instrument...).
Classification never proves that an action was possible or performed: check_action() reports the account, the
occurrence's own status, the actor's agency and the capability separately, and concludes nothing beyond them. No
planning or prediction.
"""

from .judgement import combine, holding_label
from .semantics import Status
from .dynamics import _account_view, admissible_starts, agreed, judgement_label

SYSTEM = "system"
AGENT = "agent"


class AgencyMixin:
    def define_capability(self, name, id=None):
        return self.add_entity("capability", name, id=id)

    def grant(self, world, holder, concept, context=None, polarity=True, **attest):
        """Attest that `holder` holds the capability, role or category `concept` (optionally only in `context`), from
        `start` to `end` or until superseded. polarity False: a denial (revocation is an ended or superseded grant)."""
        roles = {"classified": holder, "class": concept}
        if context is not None:
            roles["context"] = context
        if "end" not in attest:
            attest.setdefault("until_superseded", True)
        return self.attest(world, "classified-as", roles, polarity=polarity, **attest)

    def _judgement(self, rec):
        """One content's judgement (a canonical record) in the capable() vocabulary, with its evidence: the shared
        per-content report of the profiles (organisation, LABS-1.026; laboratory, LABS-1.028). `_label` and `_record`
        are internal (dropped from reports); `_record` lets a report combine holdings by their deciding claims."""
        holds, status, judgement, _ = combine([rec], True)
        return {"judgement": judgement, "holds": holds, "status": status, "evidence": rec.claims(),
                "_label": holding_label(rec), "_record": rec}

    def _holdings(self, world, holder, concept, t, as_of, perspective, types=("classified-as",)):
        """Every classified-as content (or of `types`) of `holder` under `concept`, with its context and the
        perspective's judgement."""
        out = []
        for e in self._contents(world, holder, types, t, as_of, perspective,
                                where=lambda roles: concept in roles.get("class", ())):
            if e.about("classified") and concept in e.stated("class"):
                ctx = e.stated_roles.get("context", [None])[0]
                out.append({"context": ctx, "judgement": holding_label(e), "status": e.status,
                            "attestations": e.claims(), "_record": e})
        return sorted(out, key=lambda x: (x["context"] or "", x["judgement"]))

    def capable(self, world, holder, capability, t, context=None, as_of=None, perspective=SYSTEM):
        """Does `holder` hold `capability` at t, in `context` (or in general when context is None)? A general holding
        (no context) applies in every context; a contextual one only in its own. Holdings that apply only in other
        contexts are listed in `only_in`; every applicable holding is listed with its evidence in `applicable`.

        holds and status are the core judgement (no new statuses), combined over the applicable holdings by rule Q
        (judgement.combine, increment C): the status rests on the union of the deciding claims, listed in `support`;
        `judgement` names the case (LABS-1.019):
          established        holds True    an applicable holding is accepted at t
          denied             holds False   an accepted denial (polarity false) covers t
          expired            holds False   an accepted holding ended before t (no denial), as holds() treats any end
          not yet effective  holds None    an accepted holding begins after t
          disputed           holds None    DISPUTED: accepted grant and denial, or rival accepted attestations
          not established    holds None    nothing applicable is accepted (none at all, unreviewed or rejected ones,
                                           or holdings only in other contexts)
        A capability never establishes an action, and an action never establishes a capability."""
        found = self._holdings(world, holder, capability, t, as_of, perspective)
        applicable = [h for h in found if h["context"] is None or h["context"] == context]
        holds, status, judgement, support = combine([h["_record"] for h in applicable], bool(found))
        return {"holder": holder, "capability": capability, "context": context, "holds": holds, "status": status,
                "judgement": judgement, "support": list(support),
                "applicable": [{k: v for k, v in h.items() if not k.startswith("_")} for h in applicable],
                "only_in": sorted({h["context"] for h in found if h["context"] not in (None, context)
                                   and h["judgement"] == "accepted"})}

    def is_agent(self, world, x, t, as_of=None, perspective=SYSTEM):
        """Whether `x` is accepted as an agent at t (classified-as(x, agent)); agency is a classification."""
        return self.capable(world, x, AGENT, t, None, as_of, perspective)

    def roles_of(self, world, holder, t, as_of=None, perspective=SYSTEM):
        """The social roles `holder` is accepted as holding at t, each with its context."""
        from . import typeql as q
        from .model import READ
        out = []
        for f in self.facts_about(world, holder, t, as_of, perspective):
            if not self.is_a(f["type"], "classified-as") or holder not in f["roles"].get("classified", []):
                continue
            for c in f["roles"].get("class", []):
                with self._reading() as tx:
                    if q.rows(tx, "match $c isa social-role, has wm-id == $id;", {"id": c}):
                        out.append({"role": c, "context": f["roles"].get("context", [None])[0],
                                    "status": f["status"], "support": f["support"]})
        return sorted(out, key=lambda r: (r["role"], r["context"] or ""))

    def check_action(self, world, event, capability=None, context=None, as_of=None, perspective=SYSTEM):
        """A structured check of an event description as an action, for the perspective. Reports separately: whether
        its account is accepted (and its occurrence interval), its kinds (is it classified `action`), the occurrences
        it is accepted as describing and their own status, and for each actor whether it is accepted as an agent and
        (if `capability` is given) whether it held the capability in `context` when the event started. It does not
        conclude that the action was possible or performed: an accepted agent classification and a capability are
        not evidence that the event happened, and an accepted account is not an established occurrence."""
        span = self.interval(world, event, as_of, perspective)
        kinds = sorted({k for e in self.events(world, as_of=as_of, perspective=perspective) if e["event"] == event
                        for k in e["kinds"]})
        content = self.content(event) or {"roles": {}}
        # DI-39 39-B (SD-CAU-10): "when the event started" is judged at every admissible account's start, never at the
        # representative's (`start`/`end` stay its compatibility presentation): a judgement is reported only when it
        # is the same at every start, otherwise None, with each start's judgement in `by_start`
        accounts = self._admissible_accounts(world, event, as_of, perspective)
        starts = admissible_starts(accounts)
        actors = []
        for actor in content["roles"].get("actor", []):
            entry = {"actor": actor, "agent": None, "capability": None}
            if starts:
                per = [(s, self.is_agent(world, actor, s, as_of, perspective),
                        self.capable(world, actor, capability, s, context, as_of, perspective) if capability else None)
                       for s in starts]
                entry["agent"] = agreed([a for _, a, _ in per])
                if capability:
                    entry["capability"] = agreed([c for _, _, c in per])
                if len(per) > 1:
                    entry["by_start"] = [{"at": s, "agent": judgement_label(a), "capability": judgement_label(c)}
                                         for s, a, c in per]
            actors.append(entry)
        return {"event": event, "account": "accepted" if span else "not accepted",
                "start": span[0] if span else None, "end": span[1] if span else None,
                "kinds": kinds, "classified_action": "action" in kinds,
                # DI-39 39-A: every describes link visible in the context, with its judgement; a status only
                # through an ESTABLISHED link
                "occurrences": self._occurrence_entries(world, event, starts, as_of, perspective),
                "usable_accounts": [_account_view(a) for a in accounts],
                "participants": content["roles"], "actors": actors, "capability": capability, "context": context}

    def agency_report(self, world, as_of=None, perspective=SYSTEM):
        """Diagnostic (DX-5, report mode): sources of attestations in `world` that the perspective does not accept as
        agents at the time they recorded them. Nothing is rejected or changed; Core 0.3 behaviour is unaffected."""
        atts = self.visible(world, as_of, perspective)
        by = {}
        for a in atts.values():
            if a.attester != SYSTEM:
                by.setdefault(a.attester, []).append(a)
        out = []
        for who, recs in sorted(by.items()):
            first = min(a.recorded_at for a in recs)
            agent = self.is_agent(world, who, first, as_of, perspective)
            if agent["holds"] is not True:
                out.append({"attester": who, "attestations": len(recs), "agent": agent["status"],
                            "first_recorded": first})
        return out
