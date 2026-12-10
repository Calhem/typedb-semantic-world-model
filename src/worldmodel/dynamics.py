"""Core 0.4 Stage B (LABS-1.010): dynamics and causality on the v0.2 core. Mixed into WorldModel.

Four distinctions are kept explicit (v0.2 §3.2, plan 9.3):
- an **occurrence** (something that happens: an id only) vs an **event description** (a source's account of it, with
  participants and, on its attestation, an interval); `describes` links them, as a judgement usable per perspective;
- an **asserted effect** (`initiates` / `terminates` claims about a description) vs an **accepted world-state change**
  (the outcome proposition's own attestations, judged before and after the event);
- **temporal succession** (occurrences ordered by occurrence_precedes, DI-36) vs **causation** (`causes` claims, asserted by a
  source, never inferred from order or transitively);
- a **source's account** (attestations, each with attester and basis) vs a **perspective's judgement** (acceptance,
  supersession, world and knowledge time).

Writing goes through the ordinary attestation path. Reading uses the core's loading and judgement, so selective and
full-load answers are the same.
"""

from datetime import timedelta

from .operations import atomic
from .judgement import DENIED, ENDED, NOT_YET_EFFECTIVE, SILENT, UNACCEPTED, Judgement, claim_label
from .semantics import (TIMELESS, Status, acceptance_state, answer_status, b_time_across, occurrence_start,
                        precedes_across,
                        superseded, usable, verdict)

SYSTEM = "system"
EPS = timedelta(microseconds=1)


def link_state(rec):
    """DI-28 (LABS-1.074): the state of one describes link, from the canonical record of its content
    describes(description, occurrence) in the context (world, t, as_of, perspective). `rec` is None when nothing
    about the pair is visible in that context.

    - established: the canonical judgement is ESTABLISHED. The only state that lifts.
    - missing: no visible attestation. A link recorded after `as_of`, in another world or not visible to the
      perspective is "missing" in this context by design: reporting it would leak knowledge the context does not have.
    - denied: an accepted denial decides it.
    - disputed: an accepted assertion against an accepted denial.
    - unreviewed: only unreviewed attestations bear on it.
    - not accepted: only rejected, retracted or superseded attestations bear on it.
    - not in effect: accepted, but its valid time does not cover t (not yet effective, ended, or only a denial that
      begins after t). An explicitly empty interval [s, s) is in effect at no time, and an instant only at its instant.
    - not established: anything else that does not decide t (an unknown end, a doubt or hypothesis, an exclusion).
    No state other than "established" says anything about whether a causal relationship holds."""
    if rec is None:
        return "missing"
    j, reason = rec.judgement, (rec.reasons[0] if rec.reasons else None)
    if j is Judgement.ESTABLISHED:
        return "established"
    if j is Judgement.DISPUTED:
        return "disputed"
    if j is Judgement.NOT_HOLDING:
        return "denied" if reason == DENIED else "not in effect" if reason == ENDED else "not established"
    if j is Judgement.PENDING:
        return "unreviewed"
    if reason == UNACCEPTED:
        return "unreviewed" if claim_label(rec) == "unreviewed" else "not accepted"
    if reason in (NOT_YET_EFFECTIVE, SILENT):
        return "not in effect"
    return "not established"


def link_report(description, occurrence, rec, side=None):
    """One describes link as a causal reader reports it (DI-28):
    - `state` (link_state) and `judgement` (the claims vocabulary);
    - `support`: the attestations that decide it. For an established link, these are the accepted assertions it rests
      on;
    - `attestations`: every attestation of it with its acceptance, as `claims()`.
    Reporting a link never establishes it."""
    out = {"description": description, "occurrence": occurrence, "state": link_state(rec),
           "judgement": claim_label(rec) if rec is not None else None,
           "status": rec.status if rec is not None else None,
           "support": rec.support_ids if rec is not None else [],
           "attestations": rec.claims() if rec is not None else []}
    return out if side is None else {"side": side, **out}


class _Memo:
    """World-wide loads reused within one question (LABS-1.012): the event attestations (for intervals and accounts)
    and the describes links (for occurrences_of), each loaded at most once for one world, knowledge time and
    perspective. Created by a read operation and passed down; it never outlives the question, so nothing is cached
    across writes.

    `descriptions` (O-3, LABS-1.057) scopes `events()` to those event descriptions: their attestations are loaded by
    content id (with the same world, knowledge-time and perspective rules) instead of every event in the world. A
    scoped memo answers only for those descriptions, so it is created only by a reader that knows its descriptions
    beforehand (`occurrence()`)."""

    def __init__(self, wm, world, as_of, perspective, descriptions=None):
        self.wm, self.world, self.as_of, self.perspective = wm, world, as_of, perspective
        self._events = self._occurrences = None
        self._scope = None if descriptions is None else sorted(set(descriptions))
        self.links = {}          # DI-28: (subject, side, t) -> [(description, occurrence, record)]
        self.statuses = {}       # DI-28: (occurrence, t) -> occurrence status label

    def events(self):
        """{description id: [attestation records of it]} for every event description visible in the world (or, when
        scoped, for each of the memo's descriptions that is visible)."""
        if self._events is None:
            self._events = {}
            scope = {} if self._scope is None else {"contents": self._scope}    # unscoped: the call as before O-3
            for a in self.wm._load(self.world, self.as_of, types=["event"], perspective=self.perspective,
                                   **scope).values():
                self._events.setdefault(a.content, []).append(a)
        return self._events

    def occurrences(self, description):
        """The occurrences the description is accepted (by the perspective) as describing."""
        if self._occurrences is None:
            self._occurrences = {}
            links = self.wm._load(self.world, self.as_of, types=["describes"], perspective=self.perspective)
            for a in links.values():
                if a.polarity and usable(a, self.perspective, self.as_of):
                    for d in a.roles.get("description", []):
                        self._occurrences.setdefault(d, set()).update(a.roles.get("occurrence", []))
        return sorted(self._occurrences.get(description, ()))


def account_state(recs, perspective, as_of):
    """A description's account for the perspective, in occurrence_status's vocabulary: accepted, unreviewed, rejected
    (any other decision against it), or none (no attestation of it in the world)."""
    return ("accepted" if any(a.polarity and usable(a, perspective, as_of) for a in recs) else
            "unreviewed" if any(acceptance_state(a, perspective, as_of) == "unreviewed" for a in recs)
            else "rejected" if recs else "none")


class DynamicsMixin:
    # ---- writing ---------------------------------------------------------------------------------------------------
    @atomic
    def account(self, world, roles, start, end=None, kind=None, occurrence=None, attester=SYSTEM, id=None,
                type="event", **attest):
        """A source's account of a happening: an event description with its participants, attested by `attester`
        over [start, end), or at the instant `start` when end is None (DI-33: an explicit instant, written with the
        instant end basis; before DI-33 it was stored as the empty interval [start, start)), optionally classified
        (`kind`: a category or list) and linked to an `occurrence` by a describes claim of the same source. An explicit
        end is kept as given: end equal to start is an explicitly empty interval. Returns the description id."""
        batch = attest.get("batch")              # measure(): one transaction for the whole measurement
        eid = self.describe_event(roles, id=id, type=type, batch=batch)
        self.attest(world, event=eid, start=start, end=end, instant=end is None and start is not None,
                    attester=attester, **attest)
        for k in ([kind] if isinstance(kind, str) else kind or []):
            self.attest(world, "classified-as", {"classified": eid, "class": k}, until_superseded=True,
                        attester=attester, batch=batch)
        if occurrence is not None:
            self.describe_occurrence(world, eid, occurrence, attester=attester, batch=batch)
        return eid

    def describe_occurrence(self, world, description, occurrence, **attest):
        """Claim that an event description describes an occurrence (an identity judgement, usable per perspective)."""
        if attest.get("end") is None:                  # DI-37: an explicit end is kept (no until-superseded default)
            attest.setdefault("until_superseded", True)
        return self.attest(world, "describes", {"description": description, "occurrence": occurrence}, **attest)

    @atomic
    def claim_effect(self, world, event, kind, type, roles, params=None, polarity=True, **attest):
        """Claim that the event description initiated or terminated (`kind`) the proposition (type, roles, params).
        This is an asserted effect: it says nothing about whether the state actually changed, which is judged from
        the proposition's own attestations. Returns the claim's attestation id."""
        if kind not in ("initiates", "terminates"):
            raise ValueError("kind is 'initiates' or 'terminates'")
        if not self.has_proposition_ids():
            raise ValueError("effects need proposition ids (the core-0.4-a0 module)")
        pid = self.proposition_id(self.proposition(type, roles, params))
        if attest.get("end") is None:                  # DI-37: an explicit end is kept (no until-superseded default)
            attest.setdefault("until_superseded", True)
        return self.attest(world, kind, {"event": event, "outcome": pid}, polarity=polarity, **attest)

    # ---- reading: helpers ------------------------------------------------------------------------------------------
    def _proposition_by_id(self, pid):
        """{type, roles, params, key} of a stored proposition, by its A0.1 id."""
        from . import typeql as q
        from .model import READ
        with self._reading() as tx:
            rows = q.rows(tx, "match $p isa proposition, has wm-id == $id, has proposition-key $k;", {"id": pid})
        if not rows:
            return None
        key = q.opt(rows[0], "k")
        return {**self.content(key), "key": key}

    def interval(self, world, description, as_of=None, perspective=SYSTEM, _memo=None):
        """The occurrence interval given by an attestation of the description that the perspective can use (start
        Window, end Window, record), or None. An unaccepted account's times are never used for a judgement."""
        # DI-36 36-B (SD-CAU-10; LABS-1.075-A A3, A4; kept out of the docstring, which renders the frozen E2 reader
        # docs): the representative (the lowest-id admissible account) is a compatibility presentation only and
        # establishes no temporal certainty; every admissible account is `temporal_accounts()`'s
        return _representative(self._admissible_accounts(world, description, as_of, perspective, _memo))

    def _admissible_accounts(self, world, description, as_of=None, perspective=SYSTEM, _memo=None):
        """DI-36 36-B (SD-CAU-10; LABS-1.075-A A3): THE admissible temporal accounts of a description, the one
        mechanism every temporal reader uses (`interval`, `temporal_accounts`, `before`, B-time in `changes`,
        `effects_of` and `explain`, `process_steps`): its occurrence attestations that the perspective can use at
        `as_of` (accepted, visible, not superseded for it, a supporting stance, positive). Sorted by id for
        presentation only: no judgement may depend on the order."""
        found = (_memo.events().get(description, []) if _memo else
                 [a for a in self._load(world, as_of, types=["event"], perspective=perspective).values()
                  if a.content == description])
        return sorted((a for a in found if a.polarity and usable(a, perspective, as_of)), key=lambda a: a.id)

    def temporal_accounts(self, world, description, as_of=None, perspective=SYSTEM):
        """Every admissible temporal account of an event description (DI-36, SD-CAU-10): the accounts of its
        occurrence that the perspective can use at `as_of` (accepted, visible, not superseded for it). Returns
        {description, usable_accounts}; each account is {attestation, attester, start, end, end_basis}, where start
        and end are Windows (or None) and end_basis is "stated", "instant", "unknown" or "until-superseded". Temporal
        certainty (`before`, B-time timing) holds only if it holds under every one of these accounts; an empty list
        establishes nothing. `interval()` reports one of them (the lowest id) for compatibility, which establishes no
        certainty. Several accounts of one description are accounts of one occurrence, not several occurrences."""
        return {"description": description,
                "usable_accounts": [_account_view(a) for a in self._admissible_accounts(world, description, as_of,
                                                                                        perspective)]}

    def account_attestations(self, world, description, attester=None, as_of=None):
        """Ids of the attestations that make up an account: of the description itself (its occurrence interval), and
        of its classifications and describes links, optionally only those by `attester` (e.g. to accept them)."""
        out = [a.id for a in self._load(world, as_of, types=["event"]).values() if a.content == description
               and (attester is None or a.attester == attester)]
        out += [h["attestation"] for h in self.history(world, description, as_of=as_of)
                if self.is_a_any(h["type"], ("classified-as", "describes"))
                and (attester is None or h["attester"] == attester)]
        return sorted(out)

    # ---- reading: effects and changes (B1) --------------------------------------------------------------------------
    def effects_of(self, world, event, t, as_of=None, perspective=SYSTEM):
        """The effects claimed for an event description: for each initiates / terminates claim, who claims it and the
        perspective's judgement of the claim (accepted, unreviewed, rejected, denied, disputed), and separately the
        judged state of the outcome just before the event starts and when it ends: the accepted world-state change.
        A claim can be accepted while the state change is not (and the reverse); neither implies the other."""
        accounts = self._admissible_accounts(world, event, as_of, perspective)      # DI-36 36-B: the canonical set
        span = _representative(accounts)
        # DI-28 / SD-CAU-9 (additive; kept out of the docstring, which renders the frozen E2 reader docs): each entry
        # carries `occurrence_status` ({occurrence: status} for the occurrences `event` has an ESTABLISHED describes
        # link to at t) and `applies` (False if one is denied, None if one is disputed, True otherwise).
        memo = _Memo(self, world, as_of, perspective)
        occ_status, applies = self._applicability(
            world, self._established_occurrences(world, event, t, as_of, perspective, memo), t, as_of, perspective,
            memo)
        out = []
        # DI-35 35-A (SD-CAU-7): effect claims are judged timelessly; t still selects the links and occurrence statuses
        for entry in self._contents(world, event, ("initiates", "terminates"), TIMELESS, as_of, perspective):
            if not entry.about("event"):
                continue
            pid = entry.stated_roles["outcome"][0]
            outcome = self._proposition_by_id(pid)
            kind = self.core_type(entry.type)
            change, transitions = None, []
            if span is not None and span[0] is not None:
                before = self.holds(world, outcome["type"], outcome["roles"], span[0].earliest - EPS, as_of, perspective)
                after = self.holds(world, outcome["type"], outcome["roles"], (span[1] or span[0]).latest, as_of,
                                   perspective)
                # DI-35 35-B (SD-CAU-1, SD-CAU-6; kept out of the docstring, which renders the frozen E2 reader docs):
                # `before` and `after` are still the judged states at the event's start and end, but
                # `accepted_change` now comes from the canonical world-state transitions of `changes()`: true only
                # when a world-state transition of the outcome in the claimed direction is certainly at or after the
                # event's start (B-time: simultaneity allowed) and certainly by t. A move into or out of UNKNOWN or
                # DISPUTED is a judgement transition and never counts; A, UNKNOWN, B != A is one world-state
                # transition (SD-CAU-6); a delayed effect counts. `transitions` (additive) lists every transition of
                # the outcome in the claimed direction from the event's start to t, with its category, window,
                # timing against the event's start, the attribution of this event's claim (`changes()`'s unique /
                # ambiguous, None when the claim is not accepted or does not fit) and every event an accepted claim
                # explains it with. None of these says that this event caused the change.
                # DI-36 36-B (SD-CAU-10): `before` and `after` stay the judged states at the representative's start
                # and end (a compatibility presentation); the transitions and their timing are judged across every
                # admissible account (b_time_across), and the entry lists them in `usable_accounts`
                transitions = self._outcome_transitions(world, pid, outcome, kind, event,
                                                        [occurrence_start(a) for a in accounts], t, as_of, perspective)
                changed = any(tr["established"] for tr in transitions)
                change = {"before": before, "after": after, "accepted_change": changed}
            out.append({"kind": kind, "outcome_id": pid,
                        "outcome": {k: outcome[k] for k in ("type", "roles", "params")},
                        "claim": claim_label(entry), "claim_status": entry.status,
                        "claimed_by": sorted({x["attester"] for x in entry.claims()}),
                        "attestations": entry.claims(), "state": change,
                        "occurrence_status": dict(occ_status), "applies": applies,
                        # DI-29 29-G (additive): every describes link of the event judged for `occurrence_status`
                        "links_considered": self._links_considered(world, [("event", event, "description")], t,
                                                                   as_of, perspective, memo),
                        "transitions": [{k: v for k, v in tr.items() if k != "established"} for tr in transitions],
                        # SD-CAU-1's reserved entry field (gaps.md): how this event's accepted claim is attributed
                        # by changes(): "unique" if it fits one activation of the outcome, "ambiguous" if several,
                        # None if it explains no reported transition (not accepted, or no transition fits)
                        "attribution": _entry_attribution(transitions),
                        # SD-CAU-10's reserved field (gaps.md): every admissible account of the event (DI-36 36-B)
                        "usable_accounts": [_account_view(a) for a in accounts]})
        return out

    def _outcome_transitions(self, world, pid, outcome, kind, event, starts, t, as_of, perspective):
        """DI-35 35-B: the transitions of the outcome `pid` in the claimed direction (`kind`) that `changes()` reports
        between the event's earliest possible start and t (DI-36 36-B: `starts` are the start windows of every
        admissible account; timing is judged across all of them). Each: category, window, within, timing (B-time against the
        start: "consistent" if the start is certainly not later than the transition, "unresolved" if it may be, never
        listed when the start is certainly later), attribution, explained_by, and `established` (a world-state
        transition, consistent and certainly by t)."""
        bounded = [x for x in starts if x is not None]
        if not bounded:
            return []
        t1 = min(x.earliest for x in bounded) - EPS
        if t <= t1:
            return []
        players = [x for _, ids in sorted(outcome["roles"].items()) for x in (ids if isinstance(ids, list) else [ids])]
        if not players:
            return []
        ch = self.changes(world, players[0], t1, t, as_of, perspective)
        out = []
        for item in ch["began" if kind == "initiates" else "ended"]:
            same = item["outcome_id"] == pid or (
                item["type"] == outcome["type"] and item["params"] == (outcome.get("params") or {})
                and {r: sorted(v if isinstance(v, list) else [v]) for r, v in item["roles"].items()}
                == {r: sorted(v if isinstance(v, list) else [v]) for r, v in outcome["roles"].items()})
            if not same:
                continue
            early, late = item["window"]
            timing = b_time_across(starts, early, late)     # DI-36 36-B: B-time across every admissible account
            if timing is None:
                continue                                    # certainly before the event started
            mine = [e for e in item["claimed_events"] if e["event"] == event]
            # DI-29 29-C (C-013; additive): `support`, the outcome's own attestations that decide the state the
            # transition enters in the claimed direction: those saying it holds after an initiation, those saying it
            # no longer holds (a denial or a stated end) after a termination. `sides` gives both states
            after = item["sides"]["after"]
            out.append({"support": after["for"] if kind == "initiates" else after["against"],
                        "sides": item["sides"],
                        "category": item["category"], "window": item["window"], "within": item["within"],
                        "timing": timing, "attribution": mine[0]["attribution"] if mine else None,
                        "explained_by": sorted({e["event"] for e in item["claimed_events"]}),
                        "established": item["category"] == "world-state" and timing == "consistent" and late <= t})
        return out

    def changes(self, world, subject, t1, t2, as_of=None, perspective=SYSTEM):
        """State transitions of `subject` whose valid time intersects (t1, t2], judged for the world, perspective and
        knowledge time (LABS-1.015 contract).

        The subject's records are loaded once. Every start and end bound of their windows is a boundary; the judged
        state is constant between boundaries, so judging at each boundary gives the whole timeline (no extra queries).
        Tracks: each functional slot whose key includes the subject (values judged as in value_at, conflicts
        included), and each other content involving the subject (holds / does not hold / UNKNOWN / DISPUTED).
        - category "world-state": between two accepted states; "judgement": into or out of UNKNOWN or DISPUTED, never
          presented as proof of physical change. Accepted A, then only UNKNOWN, then accepted B != A is one world-state
          transition whose window is the UNKNOWN gap: the instant is never invented.
        - window [earliest, latest] and `within`: "certain" if inside (t1, t2], "possible" if it overlaps it;
          transitions outside are not returned.
        - explanations: only accepted initiates / terminates claims about a content that began / ended in the
          transition, and only if the event did not certainly start after the transition. A claim that fits several
          activations of the same content is listed on each as "ambiguous"; never chosen, never inferred from
          proximity. `began` / `ended` are views over the returned transitions."""
        from .keys import proposition_id
        from .model import PARAMS_VALUE
        from .semantics import answer_status
        # DI-35 35-A (SD-CAU-8; kept out of the docstring, which renders the frozen E2 reader docs): an inverted window
        # (t1 > t2) is malformed and refused; an empty window (t1 = t2) contains no instant, so no transition
        if t1 > t2:
            raise ValueError(f"changes: t1 ({t1}) is after t2 ({t2}); the window (t1, t2] must not be inverted")
        empty = t1 == t2                      # (t, t] contains no instant: nothing is returned (`outside` below)

        def outside(early, late):
            return empty or late <= t1 or early > t2
        atts, ident = self._view(world, as_of, perspective, None, [subject])
        me = set(ident.members(subject))
        mine = {ident.canonical(x) for x in me}
        recs = [a for a in atts.values() if a.kind not in ("event", "same-as") and any(me & set(ids) for ids in
                                                                                     a.roles.values())]
        slot_rivals = self._slot_rivals(world, as_of, perspective, recs, me, ident,
                                   pool=None if self.selective else atts)          # Q-B2: slot rivals
        slot_rivals += self._scope_rivals(world, as_of, perspective, recs + slot_rivals, ident,
                                          pool=None if self.selective else atts)   # attested constraints
        attester = {a.id: a.attester for a in recs}
        contents = {}
        for a in recs:
            contents.setdefault(self._class(a, ident), set()).add(a.content)
        tracks, member = {}, {}
        for cls in contents:
            players = dict(cls[1])
            keys_ = []
            for decl, ks, v in self._constraints(cls[0]):
                if any(mine & set(players.get(r, ())) for r in ks):
                    key = ("slot", decl, ks, v, tuple(players.get(r) for r in ks))
                    tracks[key] = {"kind": "slot", "type": decl, "key": {r: list(players.get(r, ())) for r in ks},
                                   "value_role": v}
                    keys_.append(key)
            if not keys_:
                key = ("content", cls)
                tracks[key] = {"kind": "content", "type": cls[0], "roles": {r: list(i) for r, i in cls[1]},
                               "params": dict(cls[2])}
                keys_.append(key)
            member[cls] = keys_
        bounds = sorted({x for a in recs + slot_rivals for w in (a.start, a.end) if w is not None
                         for x in (w.earliest, w.latest) if x is not None})
        # DI-33: just after each certain instant, so that the state it gives is not carried to the next boundary
        # DI-33: a certain instant holds at its time only, so it is also judged just after its time, and the return to
        # "no information" is reported at the instant itself (an instant ends at its start): it never seems to hold
        # until the next boundary. (Kept out of the docstring: the docstring renders the frozen E2 reader docs.)
        after_instant = {a.start.latest + EPS: a.start.latest for a in recs + slot_rivals
                         if a.end_basis == "instant" and a.start is not None and a.start.earliest == a.start.latest}
        samples = sorted(set(([bounds[0] - EPS] if bounds else []) + bounds) | set(after_instant))

        memo_c = {}

        def state_at(s):
            judged = self._judge(recs + slot_rivals, ident, s, perspective, as_of)
            holding = [c for c, (val, _, _) in judged.items() if val is True]
            conf = self._conflicts(holding)
            # the canonical constraint layer: an established attested constraint (e.g. an exclusive office) too
            for c, cs in self._attested_conflicts(world, holding, ident, s, as_of, perspective, memo_c).items():
                for x in cs:
                    if x.rivals:
                        conf.setdefault(c, set()).update(x.rivals)
            out = {}
            for key, info in tracks.items():
                classes = [c for c in member if key in member[c] and c in judged]
                held = {c for c in classes if judged[c][0] is True}
                support = sorted({a.id for c in classes if judged[c][0] in (True, "disputed") for a in judged[c][1]})
                rivals = sorted({a.id for c in classes for r in conf.get(c, ()) for a in judged[r][1]})
                disputed = any(judged[c][0] == "disputed" or c in conf for c in classes)
                # a slot's status: the core rule over the support of the values held, as value_of (increment C,
                # C-6); an accepted denial of another value is not support for the value held
                sup = [a for c in classes if judged[c][0] is True for a in judged[c][1]]
                if info["kind"] == "slot":
                    v = info["value_role"]
                    values = sorted((dict(c[2]) if v == PARAMS_VALUE else list(dict(c[1]).get(v, ())))
                                    for c in classes if judged[c][0] in (True, "disputed"))
                    values = [x for i, x in enumerate(values) if x not in values[:i]]
                    status = Status.DISPUTED if disputed else answer_status(sup) if values else Status.UNKNOWN
                    sig = ("disputed" if disputed else "accepted" if values else "unknown", str(values))
                    state = {"status": status, "values": values}
                else:
                    c = key[1]
                    val = judged[c][0] if c in judged else None
                    holds = None if disputed or val is None else val
                    status = (Status.DISPUTED if disputed else Status.UNKNOWN if val is None else
                              answer_status(judged[c][1]))
                    sig = ("disputed" if disputed else "unknown" if val is None else "accepted", holds)
                    state = {"status": status, "holds": holds}
                # DI-29 29-B (DX-13, D-CH-1; additive, `support` unchanged): the deciding attestations of every
                # content of the track that is decided at s, by what each says at s: `for` (it holds) and `against`
                # (it does not: an accepted denial, or a stated end). A state that does not hold cites what decides
                # it; a disputed one cites both sides (the {for, against} form of DI-27's value_sides)
                decided = [a for c in classes if judged[c][0] in (True, False, "disputed") for a in judged[c][1]]
                sides = {"for": sorted({a.id for a in decided if verdict(a, s) is True}),
                         "against": sorted({a.id for a in decided if verdict(a, s) is False})}
                # DI-29 29-C (additive): the same sides per content of the track, for `began` / `ended`
                per_class = {c: {"for": sorted({a.id for a in judged[c][1] if verdict(a, s) is True}),
                                 "against": sorted({a.id for a in judged[c][1] if verdict(a, s) is False})}
                             for c in classes if judged[c][0] in (True, False, "disputed")}
                out[key] = (sig, {**state, "support": support, "conflicts": rivals, "sides": sides}, held, per_class)
            return out

        timeline = [(after_instant.get(s, s), state_at(s)) for s in samples]   # reported at the instant itself
        found = []                                          # every transition on the whole timeline
        for key, info in tracks.items():
            segs = []
            for s, st in timeline:
                if not segs or segs[-1][1][0] != st[key][0]:
                    segs.append((s, st[key]))
            i = 0
            while i + 1 < len(segs):
                prev, nxt = segs[i], segs[i + 1]
                if prev[1][0][0] == "accepted" and nxt[1][0][0] == "unknown":
                    j = i + 1
                    while j < len(segs) and segs[j][1][0][0] == "unknown":
                        j += 1
                    if j < len(segs) and segs[j][1][0][0] == "accepted" and segs[j][1][0] != prev[1][0]:
                        found.append((key, prev[1], segs[j][1], nxt[0], segs[j][0], "world-state"))
                        i = j
                        continue
                cat = "world-state" if prev[1][0][0] == nxt[1][0][0] == "accepted" else "judgement"
                found.append((key, prev[1], nxt[1], nxt[0], nxt[0], cat))
                i += 1
        # explanations: accepted effect claims, attributed only to compatible activations of the claimed content
        memo = _Memo(self, world, as_of, perspective)
        claims = {}

        def claims_for(cls, kind):
            if (cls, kind) not in claims:
                claims[(cls, kind)] = [e for k in sorted(contents[cls]) for e in self._events_claiming(
                    world, proposition_id(k), kind, t2, as_of, perspective, memo) if e["claim"] == "accepted"]
            return claims[(cls, kind)]

        def timing(ev, early, late):
            """The approved Stage B causal rule (LABS-1.016): an event cannot explain a transition that certainly
            precedes the start of its occurrence. Occurrence time is the event's accepted occurrence interval (valid
            time), never the time its account was recorded. None: excluded (the transition is certainly earlier);
            "consistent": the occurrence certainly started by the transition's earliest time; "unresolved": the
            occurrence time is unavailable or overlaps the transition window, so applicability is reported, not
            rejected."""
            # DI-36 36-B (SD-CAU-10): across every admissible account of the event, never its representative alone
            return b_time_across(ev["_starts"], early, late)

        activations = {}
        for n, (key, before, after, early, late, cat) in enumerate(found):
            for cls in after[2] - before[2]:
                activations.setdefault((cls, "initiates"), []).append((n, early, late))
            for cls in before[2] - after[2]:
                activations.setdefault((cls, "terminates"), []).append((n, early, late))
        # Claims are looked up only for contents that change in a returned transition; attribution still counts every
        # activation of the content on the whole timeline.
        returned = {n for n, (key, before, after, early, late, cat) in enumerate(found) if not outside(early, late)}
        explained = {}
        for (cls, kind), acts in activations.items():
            if not any(n in returned for n, _, _ in acts):
                continue
            for ev in claims_for(cls, kind):
                fits = {n: timing(ev, early, late) for n, early, late in acts}
                fits = {n: tm for n, tm in fits.items() if tm is not None}
                # DI-28 / SD-CAU-9 (additive): the status at t2 of each occurrence the event has an established link
                # to (ev["occurrences"]), and `applies` by the causes_of rule
                occ_status, applies = self._applicability(world, ev["occurrences"], t2, as_of, perspective, memo)
                for n, tm in fits.items():
                    explained.setdefault(n, []).append({
                        "event": ev["event"], "effect": kind, "content": {"type": cls[0], "roles": dict(cls[1])},
                        "class": cls, "claim": ev["claim"], "claim_status": ev["claim_status"],
                        "claimed_by": ev["claimed_by"], "start": ev["start"], "end": ev["end"],
                        "occurrences": ev["occurrences"], "attribution": "unique" if len(fits) == 1 else "ambiguous",
                        "timing": tm, "occurrence_status": dict(occ_status), "applies": applies,
                        # DI-29 29-B (SD-CAU-4, the reserved field; additive): every attestation of the explanation's
                        # (accepted) effect claim with its acceptance, and the ids its judgement rests on
                        "attestations": ev["_attestations"], "claim_support": ev["_claim_support"],
                        # DI-29 29-G (additive): every describes link of the event judged for `occurrence_status`
                        "links_considered": ev["_links_considered"]})

        def describe(cls):
            return {"type": cls[0], "roles": {r: list(i) for r, i in cls[1]}, "params": dict(cls[2])}

        transitions, began, ended = [], [], []
        for n, (key, before, after, early, late, cat) in enumerate(found):
            if outside(early, late):
                continue
            within = "certain" if early > t1 and late <= t2 else "possible"
            exps = sorted(explained.get(n, []), key=lambda e: (e["effect"], e["event"]))
            tr = {"track": tracks[key], "category": cat, "before": before[1], "after": after[1],
                  "window": (early, late), "within": within,
                  "began": [describe(c) for c in sorted(after[2] - before[2])],
                  "ended": [describe(c) for c in sorted(before[2] - after[2])],
                  "explanations": [{k: v for k, v in e.items() if k != "class"} for e in exps]}
            transitions.append(tr)
            for kind, side, lst in (("initiates", after, began), ("terminates", before, ended)):
                changed = (after[2] - before[2]) if kind == "initiates" else (before[2] - after[2])
                for cls in sorted(changed):
                    sup = [i for i in side[1]["support"]]
                    lst.append({**describe(cls), "status": side[1]["status"],
                                "stated_by": sorted({attester[i] for i in sup if i in attester}),
                                "support": sup, "outcome_id": proposition_id(sorted(contents[cls])[0]),
                                "category": cat, "within": within, "window": (early, late),
                                "claimed_events": [{k: v for k, v in e.items() if k not in ("class", "content")}
                                                   for e in exps if e["class"] == cls and e["effect"] == kind],
                                # DI-29 29-C (additive): this content's own deciding attestations before and after
                                # the transition, by what each says ({for, against}; none: not decided there)
                                "sides": {"before": before[3].get(cls, {"for": [], "against": []}),
                                          "after": after[3].get(cls, {"for": [], "against": []})},
                                "content": (cls[0], {r: list(i) for r, i in cls[1]})})
        transitions.sort(key=lambda x: (x["window"][0], x["window"][1], str(x["track"])))
        moved = {str(tr["track"]) for tr in transitions}
        return {"subject": subject, "from": t1, "to": t2,
                "context": {"world": world, "perspective": perspective, "as_of": as_of},
                "transitions": transitions, "began": began, "ended": ended,
                "unchanged": sum(1 for info in tracks.values() if str(info) not in moved)}

    def _key_of(self, fact):
        from .keys import proposition_key
        return proposition_key(fact["type"], fact["roles"], fact["params"] or None)

    # ---- DI-28 (LABS-1.074): describes links as the causal readers use them ------------------------------------------
    def _links(self, world, subject, side, t, as_of, perspective, memo):
        """[(description, occurrence, record)]: every describes content visible in the context with `subject` (or
        anything its identity class names) in role `side` ("description" or "occurrence"), with its canonical record
        at t. Loaded once per question (memo)."""
        key = (subject, side, t)
        if key not in memo.links:
            out = []
            for rec in self._contents(world, subject, ("describes",), t, as_of, perspective):
                if rec.about(side):
                    roles = rec.stated_roles
                    out += [(d, o, rec) for d in roles.get("description", []) for o in roles.get("occurrence", [])]
            memo.links[key] = out
        return memo.links[key]

    def describes_link(self, world, description, occurrence, t, as_of=None, perspective=SYSTEM):
        """The state of the link "`description` describes `occurrence`" for the perspective at t and `as_of` (DI-28):
        a link report (`link_report`): state (established, missing, denied, disputed, unreviewed, not accepted, not in
        effect, not established), judgement, the deciding attestations (`support`) and every attestation with its
        acceptance. Only an established link lets a causal claim cross between a description and an occurrence."""
        memo = _Memo(self, world, as_of, perspective)
        ident = self.identity(world, as_of, perspective, ids=[occurrence])
        occs = set(ident.members(occurrence))
        recs = [rec for d, o, rec in self._links(world, description, "description", t, as_of, perspective, memo)
                if o in occs]
        rec = next((r for r in recs if r.judgement is Judgement.ESTABLISHED), recs[0] if recs else None)
        return link_report(description, occurrence, rec)

    def _established_occurrences(self, world, description, t, as_of, perspective, memo):
        """{occurrence: record} for the occurrences `description` has an ESTABLISHED describes link to at t."""
        return {o: rec for d, o, rec in self._links(world, description, "description", t, as_of, perspective, memo)
                if rec.judgement is Judgement.ESTABLISHED}

    # ---- DI-39 39-A (LABS-1.077, owner decision (b)): describes links in listings and profile readers -----------------
    def _description_links(self, world, description, at, as_of, perspective, memo):
        """{occurrence: link report} for every describes link of `description` visible in the context (world,
        knowledge time, perspective, supersession; any judgement), each judged canonically (DI-28, `link_report`) at
        `at`. With no time (`at` None) every visible link is listed and none is judged (report None), as
        `occurrence()` does for an account with no time. Listing a link never establishes it."""
        visible = sorted({o for _, o, _ in self._links(world, description, "description", TIMELESS, as_of,
                                                       perspective, memo)})
        if at is None:
            return {o: None for o in visible}
        recs = {}
        for _, o, rec in self._links(world, description, "description", at, as_of, perspective, memo):
            recs.setdefault(o, rec)
        return {o: link_report(description, o, recs.get(o)) for o in visible}

    def _occurrence_entries(self, world, description, starts, as_of=None, perspective=SYSTEM, _memo=None):
        """A profile reader's `occurrences` (DI-39): one entry per describes link of the description visible in the
        context, {occurrence, status, link}.

        39-A: `link` is the link report (DI-28); `status` is the occurrence's own status, given only through an
        ESTABLISHED link: through any other link, or with no time, it is None. A profile reader draws no conclusion
        about an occurrence from a link that is not established.

        39-B (SD-CAU-10): both are judged at every admissible account's start (`starts`, from `admissible_starts`),
        never at one representative account's. `link` is the report when its state is the same at every start
        (presented as judged at the earliest start), else None; `status` only when the link is ESTABLISHED at every
        start and the status is the same at every start, else None. With several starts, `by_start` lists the link
        state and status at each, ordered by time."""
        memo = _memo or _Memo(self, world, as_of, perspective)
        starts = sorted(set(starts))
        per = [(s, self._description_links(world, description, s, as_of, perspective, memo)) for s in starts] or \
            [(None, self._description_links(world, description, None, as_of, perspective, memo))]
        out = []
        for o in sorted(per[0][1]):
            rows = []
            for s, links in per:
                rep = links.get(o)
                est = rep is not None and rep["state"] == "established"
                rows.append((s, rep, self._status_at(world, o, s, as_of, perspective, memo) if est else None))
            states = {r[1]["state"] if r[1] else None for r in rows}
            all_est = states == {"established"}
            entry = {"occurrence": o,
                     "status": rows[0][2] if all_est and len({r[2] for r in rows}) == 1 else None,
                     "link": rows[0][1] if len(states) == 1 else None}
            if len(rows) > 1:
                entry["by_start"] = [{"at": s, "link": rep["state"] if rep else None, "status": st}
                                     for s, rep, st in rows]
            out.append(entry)
        return out

    def _links_considered(self, world, sides, t, as_of, perspective, memo):
        """DI-29 29-G (LABS-1.075 item 11; after DI-39): the describes links a causal reader judged for an answer, as
        link reports (DI-28) at t: for each (side, id, role) in `sides`, every describes link visible in the context
        with `id` in `role` ("description" or "occurrence"), whatever its state. Sorted by side, description and
        occurrence. A considered link is reported, never established by being reported: only `state` "established"
        lets a claim cross (DI-28)."""
        out, seen = [], set()
        for side, subject, role in sides:
            for d, o, rec in self._links(world, subject, role, t, as_of, perspective, memo):
                if (side, d, o) not in seen:
                    seen.add((side, d, o))
                    out.append(link_report(d, o, rec, side=side))
        return sorted(out, key=lambda r: (r["side"], r["description"], r["occurrence"]))

    def _status_at(self, world, occurrence, t, as_of, perspective, memo):
        key = (occurrence, t)
        if key not in memo.statuses:
            memo.statuses[key] = self.occurrence_status(world, occurrence, t, as_of, perspective,
                                                         details=False)["status"]
        return memo.statuses[key]

    def _applicability(self, world, occurrences, t, as_of, perspective, memo):
        """SD-CAU-9 / LABS-1.011: ({occurrence: status}, applies). applies is False when one is denied, None when
        one is disputed, True otherwise (the causes_of rule)."""
        st = {o: self._status_at(world, o, t, as_of, perspective, memo) for o in sorted(set(occurrences))}
        return st, (False if "denied" in st.values() else None if "disputed" in st.values() else True)

    def _events_claiming(self, world, pid, kind, t, as_of, perspective, _memo=None):
        """Event descriptions claimed to have initiated / terminated the proposition `pid`, with claim judgements and
        the occurrences each description is accepted as describing (DI-28: an ESTABLISHED describes link at t)."""
        memo = _memo or _Memo(self, world, as_of, perspective)
        out = []
        # DI-35 35-A (SD-CAU-7): the effect claim is judged timelessly; the describes links stay judged at t (D-OS-3)
        for entry in self._contents(world, pid, (kind,), TIMELESS, as_of, perspective):
            if not entry.about("outcome"):
                continue
            for ev in entry.stated_roles.get("event", []):
                accounts = self._admissible_accounts(world, ev, as_of, perspective, _memo=memo)
                span = _representative(accounts)            # start / end: compatibility presentation (DI-36 36-B)
                # DI-29 29-A/29-B (additive): the claim's own attestations, each with its acceptance (`claims()`),
                # and the ids its judgement rests on; a reader decides which of them it reports
                out.append({"_starts": [occurrence_start(a) for a in accounts], "_attestations": entry.claims(),
                            "_claim_support": entry.support_ids,
                            "event": ev, "claim": claim_label(entry), "claim_status": entry.status,
                            "claimed_by": sorted({x["attester"] for x in entry.claims()}),
                            "start": span[0] if span else None, "end": span[1] if span else None,
                            "occurrences": sorted(self._established_occurrences(world, ev, t, as_of, perspective,
                                                                                memo)),
                            "_links_considered": self._links_considered(world, [("event", ev, "description")], t,
                                                                        as_of, perspective, memo)})
        return out

    def occurrences_of(self, world, description, as_of=None, perspective=SYSTEM, _memo=None):
        """The occurrences a description is accepted (by the perspective) as describing."""
        if _memo is not None:
            return _memo.occurrences(description)
        links = self._load(world, as_of, types=["describes"], subjects=[description], perspective=perspective)
        return sorted({o for a in links.values() if a.polarity and usable(a, perspective, as_of)
                       and description in a.roles.get("description", []) for o in a.roles.get("occurrence", [])})

    def before(self, world, a, b, as_of=None, perspective=SYSTEM):
        """Temporal succession of two descriptions: True if a certainly ends before b starts, False if b certainly
        before a, None if they overlap or cannot be ordered. Succession says nothing about causation."""
        # DI-36 36-A (SD-CAU-5; kept out of the docstring, which renders the frozen E2 reader docs): strict occurrence
        # precedence by temporal kind (occurrence_precedes); an open account precedes nothing, an instant precedes
        # only what certainly starts after it. 36-B (SD-CAU-10): across every pair of admissible accounts, never a
        # representative; no admissible account on either side gives None
        return precedes_across(self._admissible_accounts(world, a, as_of, perspective),
                               self._admissible_accounts(world, b, as_of, perspective))

    # ---- writing and reading: causation, processes, actions (B2) -----------------------------------------------------
    def claim_cause(self, world, cause, effect, polarity=True, **attest):
        """A source's claim that `cause` caused `effect` (event descriptions or occurrences, in any mix), or with
        polarity False a denial. Timeless content; its acceptance is per perspective. Never inferred by the model."""
        if cause == effect:
            raise ValueError("a happening does not cause itself")
        if attest.get("end") is None:                  # DI-37: an explicit end is kept (no until-superseded default)
            attest.setdefault("until_superseded", True)
        return self.attest(world, "causes", {"cause": cause, "effect": effect}, polarity=polarity, **attest)

    def _kind_of_id(self, i):
        from .model import READ
        with self._reading() as tx:
            return self._kinds_of(tx, [i])[i]

    def occurrence_status(self, world, occurrence, t, as_of=None, perspective=SYSTEM, details=True, _memo=None):
        """Whether the occurrence happened, for the perspective (LABS-1.011): judged only from attestations of its own
        existence (existence(existent: occurrence)), never from accepted descriptions, describes links or causal
        claims. `status` is accepted, denied, disputed or "not established". Each description that some source links
        to it is reported separately: its source, whether the perspective accepts the account (the description's own
        attestation) and the describes link. An accepted account of a denied occurrence is representable and reported
        as such."""
        # One judgement for both APIs (LABS-1.012): the status is read from exists(), which judges an occurrence only
        # from its own existence attestations.
        answer = self.exists(world, occurrence, t, as_of, perspective)
        status = ("disputed" if answer.status == Status.DISPUTED else "accepted" if answer.holds is True else
                  "denied" if answer.holds is False else "not established")
        if not details:
            return {"occurrence": occurrence, "status": status, "answer": answer}
        existence = [e for e in self._contents(world, occurrence, ("existence",), t, as_of, perspective)
                     if e.about("existent")]
        memo = _memo or _Memo(self, world, as_of, perspective)
        descs = []
        for link in self._contents(world, occurrence, ("describes",), t, as_of, perspective):
            if not link.about("occurrence"):
                continue
            for d in link.stated_roles.get("description", []):
                recs = memo.events().get(d, [])
                account = account_state(recs, perspective, as_of)
                descs.append({"description": d, "account": account,
                              "account_by": sorted({a.attester for a in recs}),
                              "describes": claim_label(link),
                              "describes_by": sorted({x["attester"] for x in link.claims()})})
        return {"occurrence": occurrence, "status": status, "answer": answer,
                "existence": [{"judgement": claim_label(e), "status": e.status,
                               "attestations": e.claims()} for e in existence],
                "descriptions": sorted(descs, key=lambda x: x["description"])}

    # ---- event roles (LABS-1.043, DI-2: ER-1 to ER-5) -------------------------------------------------------------------
    def _event_roles(self, world, occurrence, memo, as_of=None, perspective=SYSTEM, ident=None, links=None):
        """(accounts, roles) for `occurrence()`. Every description linked to the occurrence (or to anything the
        perspective's identity makes the same occurrence) by a visible describes claim is an account, accepted or not.
        Its link is judged by the canonical record of the describes content at the start of the account (the time it
        is about); its account state is occurrence_status's. Compared accounts (ER-3): link ESTABLISHED and account
        accepted. For each event-role constraint of a compared account's type (ER-1), with its kind's classification
        of the occurrence judged by the canonical record at the occurrence's start (ER-2), the role is judged by rule Q
        (ER-4) over the compared accounts of the nearest world, players under the perspective's identity. Roles are
        keyed by stored role label, with the core role alongside (ER-5).

        Multiplicity (LABS-1.049, DI-13, MP-2/MP-3): each compared account gives a *set* of players. Under a `one`
        declaration the role is DISPUTED when more than one player is named, with `reason` "several players in one
        account" and/or "accounts name different players"; under `set` it is established when every compared account
        names the same set, otherwise DISPUTED ("accounts name different sets of players", each account's set in
        `sets`). For one event type and role, an applicable kind-scoped declaration overrides an unconditional one,
        which is listed with applies False and why."""
        from . import typeql as q
        ident = ident or self.identity(world, as_of, perspective, ids=[occurrence])
        members = set(ident.members(occurrence))
        if links is None:   # occurrence() passes the same load (O-3)
            links = self._load(world, as_of, types=["describes"], subjects=sorted(members), perspective=perspective)
        linked = sorted({d for a in links.values() if members & set(a.roles.get("occurrence", []))
                         for d in a.roles.get("description", [])})
        events = memo.events()
        accounts = []
        with self._reading() as tx:
            for d in linked:
                recs = events.get(d, [])
                use = [a for a in recs if a.polarity and usable(a, perspective, as_of)]
                starts = [a.start.earliest for a in (use or recs) if a.start is not None]
                roles, etype = {}, None
                for r in q.rows(tx, """match $e isa! $t, has wm-id == $id; $e links ($role: $x); $x has wm-id $xid;""",
                                {"id": d}):
                    etype = r.get("t").get_label()
                    label = r.get("role").get_label()
                    roles.setdefault(label, (self.core_role(label), set()))[1].add(q.opt(r, "xid"))
                accounts.append({"description": d, "type": etype or (recs[0].ctype if recs else None),
                                 "attesters": sorted({a.attester for a in recs}),
                                 "account": account_state(recs, perspective, as_of),
                                 "depth": min(a.depth for a in use) if use else None,
                                 "_use": use, "_start": min(starts) if starts else None,
                                 "_roles": {k: (c, sorted(v)) for k, (c, v) in roles.items()}})
        # links: the canonical record of describes(description, occurrence), at the start of each account
        records = {}
        for t in sorted({x["_start"] for x in accounts if x["_start"] is not None}):
            for rec in self._contents(world, occurrence, ("describes",), t, as_of, perspective):
                if members & set(rec.stated_roles.get("occurrence", [])):
                    for d in rec.stated_roles.get("description", []):
                        records.setdefault((d, t), rec)
        for x in accounts:
            rec = records.get((x["description"], x["_start"]))
            x["describes"] = claim_label(rec) if rec is not None else None      # None: no account time to judge it at
            x["describes_by"] = sorted({c["attester"] for c in rec.claims()}) if rec is not None else []
            x["_compared"] = (rec is not None and rec.judgement is Judgement.ESTABLISHED
                              and x["account"] == "accepted")
        compared = [x for x in accounts if x["_compared"]]
        starts = [x["_start"] for x in compared if x["_start"] is not None]
        at = min(starts) if starts else None
        players = sorted({p for x in accounts for _, ids in x["_roles"].values() for p in ids})
        pid = self.identity(world, as_of, perspective, ids=players) if players else ident
        scopes = {}
        for x in compared:
            for decl, role, kind, module, mult in self._event_constraints(x["type"]):
                scopes.setdefault((decl, role, kind), (module, mult))
        judged = []
        for (decl, role, kind), (module, mult) in sorted(scopes.items(),
                                                         key=lambda i: (i[0][0], i[0][1], i[0][2] or "")):
            group = [x for x in compared if self.is_a(x["type"], decl)
                     and any(c == role for c, _ in x["_roles"].values())]
            entry = {"event_type": decl, "role": role, "kind": kind, "declared_by": module, "applies": True,
                     "why": "declared for the event type", "classification": None, "judgement": None, "status": None,
                     "support": [], "players": [], "overridden": [], "multiplicity": mult, "reason": None,
                     "sets": None, "_group": group,
                     "_labels": sorted({lab for x in group for lab, (c, _) in x["_roles"].items() if c == role})}
            if kind is not None:
                rec = self.judgement(world, "classified-as", {"classified": occurrence, "class": kind}, at, as_of,
                                     perspective)
                entry["classification"] = {"at": at, "judgement": rec.judgement.value, "reasons": list(rec.reasons),
                                           "support": rec.support_ids}
                if rec.judgement is Judgement.ESTABLISHED:
                    entry["why"] = f"the occurrence is established as {kind} at its start"
                else:
                    entry.update(applies=False, why=f"the occurrence is not established as {kind} at its start "
                                                    f"({rec.judgement.value}): the role is a union")
            judged.append(entry)
        # MP-3: for one event type and role, an applicable kind-scoped declaration wins over an unconditional one
        winning = {}
        for e in judged:
            if e["kind"] is not None and e["applies"]:
                winning.setdefault((e["event_type"], e["role"]), []).append(e["kind"])
        for e in judged:
            kinds = winning.get((e["event_type"], e["role"]))
            if e["kind"] is None and e["applies"] and kinds:
                e.update(applies=False, why=f"overridden by the declaration for {', '.join(sorted(kinds))}, which "
                                            f"applies to the occurrence (MP-3)")
        applying = {(e["event_type"], e["role"]) for e in judged if e["applies"]}
        for e in judged:      # a kind-scoped declaration that does not apply, while another one does: not a union
            if e["kind"] is not None and not e["applies"] and (e["event_type"], e["role"]) in applying:
                e["why"] = (f"the occurrence is not established as {e['kind']} at its start "
                            f"({e['classification']['judgement']}): this declaration does not apply")
        for entry in judged:
            group, role = entry["_group"], entry["role"]
            if not (entry["applies"] and group):
                continue
            depth = min(x["depth"] for x in group)
            near = [x for x in group if x["depth"] == depth]
            entry["overridden"] = sorted(x["description"] for x in group if x["depth"] != depth)
            by, sets = {}, []
            for x in near:
                mine = set()
                for c, ids in x["_roles"].values():
                    if c != role:
                        continue
                    for p in ids:
                        mine.add(pid.canonical(p))
                        g = by.setdefault(pid.canonical(p), {"names": set(), "accounts": set(), "recs": {}})
                        g["names"].add(p)
                        g["accounts"].add((x["description"], tuple(sorted({a.attester for a in x["_use"]}))))
                        g["recs"].update({a.id: a for a in x["_use"]})
                sets.append((x, frozenset(mine)))
            entry["players"] = [{"names": sorted(g["names"]),
                                 "accounts": [{"description": d, "attesters": list(w)}
                                              for d, w in sorted(g["accounts"])],
                                 "status": answer_status(g["recs"].values())}
                                for _, g in sorted(by.items())]
            recs = {i: a for g in by.values() for i, a in g["recs"].items()}
            # MP-2: each compared account gives a set of players, under the perspective's identity
            if entry["multiplicity"] == "set":
                entry["sets"] = [{"description": x["description"], "attesters": sorted({a.attester for a in x["_use"]}),
                                  "players": sorted(mine)} for x, mine in sorted(sets, key=lambda i: i[0]["description"])]
                if len({mine for _, mine in sets}) == 1:
                    entry.update(judgement="established", status=answer_status(recs.values()), support=sorted(recs))
                else:
                    entry.update(judgement="disputed", status=Status.DISPUTED, support=[],
                                 reason="accounts name different sets of players")
            elif len(by) > 1:
                reasons = []
                if any(len(mine) > 1 for _, mine in sets):
                    reasons.append("several players in one account")
                if len({mine for _, mine in sets}) > 1:
                    reasons.append("accounts name different players")
                entry.update(judgement="disputed", status=Status.DISPUTED, support=[], reason="; ".join(reasons))
            else:
                entry.update(judgement="established", status=answer_status(recs.values()), support=sorted(recs))
        roles = {}
        for x in accounts:
            for label, (core, ids) in x["_roles"].items():
                e = roles.setdefault(label, {"name": label.split(":")[-1], "core_role": core, "players": {}})
                for p in ids:
                    e["players"].setdefault(p, []).append(x["description"])
        for label, e in roles.items():
            e["players"] = {p: sorted(ds) for p, ds in sorted(e["players"].items())}
            e["constraints"] = [{k: v for k, v in j.items() if not k.startswith("_")}
                                for j in judged if label in j["_labels"]]
            e["resolved"] = self._resolved_role(label, judged, accounts, pid)
        public = [{"description": x["description"], "type": x["type"], "attesters": x["attesters"],
                   "describes": x["describes"], "describes_by": x["describes_by"], "account": x["account"],
                   "depth": x["depth"],
                   "roles": {lab: {"name": lab.split(":")[-1], "core_role": c, "players": ids}
                             for lab, (c, ids) in sorted(x["_roles"].items())}}
                  for x in accounts]
        return public, dict(sorted(roles.items()))

    @staticmethod
    def _resolved_role(label, judged, accounts, pid):
        """The resolved role-player set of one stored role label (LABS-1.052, R1 of
        docs/stage-e/e1-reconciliation-design.md): MP-2's players, from the compared accounts only (accepted, describes
        link established, nearest world), beside ER-5's complete listing in `players`. `judgement`: `established` (an
        applying constraint holds), `disputed` (an applying constraint is violated: no player is resolved; the rival
        candidates stay in `constraints`), `union` (no constraint applies: the compared accounts' players, grouped
        under the perspective's identity; nothing is concluded beyond what those accounts state) or `none` (no
        compared account names the role). Never resolved: a player named only by an account that is not compared, or
        only by a farther world's account. Resolving says nothing about whether the occurrence happened
        (occurrence_status) or whether an account's other claims hold."""
        naming = [x for x in accounts if label in x["_roles"]]
        compared = [x for x in naming if x["_compared"]]
        depth = min((x["depth"] for x in compared), default=None)
        near = [x for x in compared if x["depth"] == depth]
        out = {"judgement": "none", "players": [], "compared": sorted(x["description"] for x in near),
               "overridden": sorted(x["description"] for x in compared if x["depth"] != depth),
               "not_compared": [{"description": x["description"],
                                 "why": (f"account {x['account']}" if x["account"] != "accepted"
                                         else f"describes {x['describes']}")}
                                for x in sorted(naming, key=lambda x: x["description"]) if not x["_compared"]],
               "constraint": None, "support": []}
        applying = [j for j in judged if j["applies"] and label in j["_labels"] and j["judgement"] is not None]
        if applying:
            j = next((j for j in applying if j["judgement"] == "disputed"), applying[0])
            out["constraint"] = {k: j[k] for k in ("event_type", "role", "kind", "multiplicity")}
            if j["judgement"] == "disputed":
                out["judgement"] = "disputed"
            else:
                out.update(judgement="established", players=j["players"], support=list(j["support"]))
            return out
        if not near:
            return out
        groups = {}
        for x in near:
            for p in x["_roles"][label][1]:
                g = groups.setdefault(pid.canonical(p), {"names": set(), "accounts": set(), "recs": {}})
                g["names"].add(p)
                g["accounts"].add((x["description"], tuple(sorted({a.attester for a in x["_use"]}))))
                g["recs"].update({a.id: a for a in x["_use"]})
        out.update(judgement="union",
                   players=[{"names": sorted(g["names"]),
                             "accounts": [{"description": d, "attesters": list(w)} for d, w in sorted(g["accounts"])],
                             "status": answer_status(g["recs"].values())} for _, g in sorted(groups.items())],
                   support=sorted({i for g in groups.values() for i in g["recs"]}))
        return out

    def causes_of(self, world, effect, t, as_of=None, perspective=SYSTEM, _memo=None):
        """Every causal claim about what caused `effect` (an occurrence or an event description), judged for the
        perspective. Claims stated about the effect itself are direct; claims stated about another description of the
        same happening (or about the occurrence a description describes) are lifted, but only through describes links
        the perspective accepts, and they keep their own provenance (plan 9.3). Each claim is reported with its level
        (description / occurrence / mixed), the occurrences its cause is accepted as, its judgement (accepted,
        disputed, denied, unreviewed, rejected) and its sources. Nothing is inferred from order or chained.

        Occurrence check (LABS-1.011): each claim also reports the status (occurrence_status) of every occurrence it
        involves, and `applies`: False when one of them is denied, None when one is disputed, True otherwise. A claim
        about a denied occurrence stays visible as its source's account (its own judgement is unchanged), but it does
        not answer what caused the happening, and a lifted claim never makes a denied occurrence accepted."""
        # DI-28 (LABS-1.074; kept out of the docstring, which renders the frozen E2 reader docs):
        # - a describes link counts only when its canonical judgement at t is ESTABLISHED (D-CO-3); a missing, denied,
        #   disputed, unreviewed, unaccepted or not-in-effect link lifts nothing, and its absence implies nothing about
        #   causation;
        # - a lifted entry needs an established link for the bridge between the queried id and the claim's effect, and,
        #   when the claim's cause is a description, an established link for the cause too (D-CO-1). Otherwise the claim
        #   gives no entry here; it stays, unchanged, in the answer about its own effect description;
        # - `lifted_via` cites every link used: [{side, description, occurrence, state, judgement, status, support,
        #   attestations}], the effect side first (D-CO-2). A link's attestations are never the claim's;
        # - `cause_occurrences` and `occurrences` use established links only, so `applies` never rests on an
        #   unestablished link.
        occurrence = self.is_a(self._kind_of_id(effect), "occurrence")
        memo = _memo or _Memo(self, world, as_of, perspective)
        kinds = {}

        def is_occ(i):
            if i not in kinds:
                kinds[i] = self.is_a(self._kind_of_id(i), "occurrence")
            return kinds[i]

        bridges = {}          # target the claim is stated about -> the established effect-side link report
        if occurrence:
            for d, o, rec in self._links(world, effect, "occurrence", t, as_of, perspective, memo):
                if rec.judgement is Judgement.ESTABLISHED and d not in bridges:
                    bridges[d] = link_report(d, o, rec, side="effect")
        else:
            for d, o, rec in self._links(world, effect, "description", t, as_of, perspective, memo):
                if rec.judgement is Judgement.ESTABLISHED and o not in bridges:
                    bridges[o] = link_report(d, o, rec, side="effect")
        out, seen = [], set()
        for target in [effect, *sorted(t_ for t_ in bridges if t_ != effect)]:
            # DI-35 35-A (SD-CAU-7): the claim itself is judged timelessly; links and occurrences stay judged at t
            for entry in self._contents(world, target, ("causes",), TIMELESS, as_of, perspective):
                if not entry.about("effect"):
                    continue
                cause = entry.stated_roles["cause"][0]
                if (cause, target) in seen:
                    continue
                cause_is_occ, effect_is_occ = is_occ(cause), is_occ(target)
                cause_links = ({} if cause_is_occ else
                               self._established_occurrences(world, cause, t, as_of, perspective, memo))
                lifted = target != effect
                if lifted and not cause_is_occ and not cause_links:
                    continue                   # D-CO-1: a description cause with no established link does not lift
                seen.add((cause, target))
                level = ("occurrence" if cause_is_occ and effect_is_occ else
                         "description" if not cause_is_occ and not effect_is_occ else "mixed")
                cause_occs = [cause] if cause_is_occ else sorted(cause_links)
                effect_occs = [target] if effect_is_occ else sorted(
                    self._established_occurrences(world, target, t, as_of, perspective, memo))
                involved, applies = self._applicability(world, set(cause_occs) | set(effect_occs), t, as_of,
                                                        perspective, memo)
                via = None
                if lifted:
                    via = [bridges[target]] + [link_report(cause, o, rec, side="cause")
                                               for o, rec in sorted(cause_links.items())]
                # DI-29 29-G (additive): every describes link judged for this entry: of the queried effect when the
                # claim is lifted (the bridge side), of the claim's effect and of its cause when they are descriptions
                considered = ([("effect", effect, "occurrence" if occurrence else "description")] if lifted else []) + \
                    ([] if effect_is_occ else [("effect", target, "description")]) + \
                    ([] if cause_is_occ else [("cause", cause, "description")])
                out.append({"cause": cause, "effect": target, "level": level, "lifted": lifted,
                            "occurrences": involved, "applies": applies, "lifted_via": via,
                            "links_considered": self._links_considered(world, considered, t, as_of, perspective,
                                                                       memo),
                            "cause_occurrences": cause_occs,
                            "judgement": claim_label(entry), "status": entry.status,
                            "claimed_by": sorted({x["attester"] for x in entry.claims()}),
                            "attestations": entry.claims()})
        order = {"accepted": 0, "disputed": 1, "denied": 2, "unreviewed": 3, "rejected": 4, "retracted": 5}
        return sorted(out, key=lambda c: (order.get(c["judgement"], 9), c["cause"], c["effect"]))

    def explain(self, world, type, roles, t, as_of=None, perspective=SYSTEM):
        """Why does a content hold at t? The judged answer; the events claimed to have initiated it that ended by t,
        with each claim's judgement; and for each such event, the causal claims about it (causes_of, on its
        description and on the occurrences it is accepted as describing). An explanation is only what was asserted
        and accepted: earlier events without causal claims are not causes."""
        # DI-35 35-C (SD-CAU-2 (c), LABS-1.075 items 45-55; kept out of the docstring above, which renders the frozen E2
        # reader docs): `initiated_by` lists only ACCEPTED initiates claims, under B-time: an event is excluded only if
        # its accepted occurrence certainly starts after t (start.earliest > t). Each listed event carries `timing`:
        # "consistent" if its accepted occurrence certainly started by t, else "unresolved" (an uncertain start, or no
        # usable account: an unreviewed or rejected account's times are never used, and its event is kept as
        # unresolved, not dropped). An unreviewed CLAIM is not an explanation; an accepted claim whose ACCOUNT is
        # unreviewed is one, with `timing: unresolved`. B-time is inclusion only, not strict precedence (SD-CAU-5).
        # Item 55's transitional representative start is replaced by DI-36 36-B: timing holds across every admissible
        # account (b_time_across); `start` / `end` stay the representative's, a compatibility presentation.
        # DI-35 35-C, alternatives (SD-CAU-2 (c); OD-4: lands with 35-C, separately attributable): initiates claims that
        # are NOT accepted (unreviewed, disputed, denied, rejected, retracted) are reported in the additive
        # `alternatives` list, each with its actual judgement (`claim`) and status, under the same B-time rule and
        # `timing`, and only within the reader's context (world, knowledge time, perspective: the claims
        # _events_claiming sees). They are never explanations and never enter `initiated_by`; no causal claims are
        # gathered for them. DI-29 (provenance completeness) builds on this list.
        from .keys import proposition_key
        answer = self.holds(world, type, roles, t, as_of, perspective)
        pid = self.proposition_id(proposition_key(type, roles))
        memo = _Memo(self, world, as_of, perspective)            # events and describes loaded once (LABS-1.012)
        initiators, alternatives = [], []
        for ev in (self._events_claiming(world, pid, "initiates", t, as_of, perspective, memo) if pid else []):
            timing = b_time_across(ev.pop("_starts"), t, t)      # DI-36 36-B: B-time at t, across every account
            # DI-29 29-A (DX-11, SD-CAU-2; additive): `attestations`, every attestation of the initiates claim with its
            # acceptance, on both lists; `claim_support`, the attestations the accepted claim rests on, on
            # `initiated_by` only. An alternative's attestations are reported, never as support for anything
            attestations, claim_support = ev.pop("_attestations"), ev.pop("_claim_support")
            considered = ev.pop("_links_considered")     # DI-29 29-G: on initiated_by entries
            if timing is None:
                continue                                         # certainly starts after t (under every account)
            if ev["claim"] != "accepted":
                alternatives.append({**ev, "timing": timing, "attestations": attestations})
                continue
            causes, seen = [], set()
            for subject in [ev["event"], *ev["occurrences"]]:
                for c in self.causes_of(world, subject, t, as_of, perspective, _memo=memo):
                    if (c["cause"], c["effect"]) not in seen:
                        seen.add((c["cause"], c["effect"]))
                        causes.append(c)
            initiators.append({**ev, "timing": timing, "causes": causes, "attestations": attestations,
                               "claim_support": claim_support, "links_considered": considered})
        return {"content": {"type": type, "roles": roles}, "holds": answer, "initiated_by": initiators,
                "alternatives": alternatives}

    def process_steps(self, world, process, t, as_of=None, perspective=SYSTEM):
        """The occurrences accepted as part of a process occurrence at t, ordered by their descriptions' intervals,
        each with its descriptions, interval, kinds and actors (from the perspective's accepted descriptions), and the
        judgement and status of its part-of content: established, or disputed (DI-1: listed, never dropped)."""
        kinds = {e["event"]: e for e in self.events(world, as_of=as_of, perspective=perspective)}
        memo = _Memo(self, world, as_of, perspective)
        steps = []
        for f in self.facts_about(world, process, t, as_of, perspective):
            if not self.is_a(f["type"], "part-of") or process not in f["roles"].get("whole", []):
                continue
            for occ in f["roles"]["part"]:
                descs = self.descriptions(world, occ, as_of, perspective)
                accounts = {d: self._admissible_accounts(world, d, as_of, perspective) for d in descs}
                spans = [_representative(accounts[d]) for d in descs]
                span = min((s for s in spans if s and s[0]), key=lambda s: s[0].earliest, default=None)
                # DI-36 36-B (SD-CAU-10): `start` / `end` and the listing order stay the representative's (a
                # compatibility presentation and a sort key, never a certainty claim); `usable_accounts` lists every
                # admissible account of each of the occurrence's descriptions
                steps.append({"occurrence": occ, "descriptions": descs, "start": span[0] if span else None,
                              "end": span[1] if span else None,
                              "usable_accounts": [{"description": d, **_account_view(a)} for d in descs
                                                  for a in accounts[d]],
                              "kinds": sorted({k for d in descs if d in kinds for k in kinds[d]["kinds"]}),
                              "actors": sorted({x for d in descs if d in kinds for x in kinds[d]["roles"].get("actor", [])}),
                              "support": f["support"], "judgement": f["judgement"], "status": f["status"],
                              # DI-39 39-A (additive): every describes link naming the occurrence (or its identity
                              # class) visible in the context, judged canonically at t (DI-28)
                              "description_links": [link_report(d, o, rec) for d, o, rec in sorted(
                                  self._links(world, occ, "occurrence", t, as_of, perspective, memo),
                                  key=lambda x: (x[0], x[1]))]})
        far = max((s["start"].earliest for s in steps if s["start"]), default=None)
        return sorted(steps, key=lambda s: (s["start"].earliest if s["start"] else far, s["occurrence"]))

    def actions_of(self, world, agent, as_of=None, perspective=SYSTEM):
        """Event descriptions in which `agent` is the actor and that are classified as actions, for the perspective.
        (v0.2 also requires the actor's agent capacity; capacities are Stage C, so this lists the classification.)"""
        # DI-39 39-A (additive): `occurrence_links`, every describes link of the description visible in the context,
        # judged canonically (DI-28) at this account's own start (each entry is one account); None without a start
        memo = _Memo(self, world, as_of, perspective)
        return [{"event": e["event"], "kinds": e["kinds"], "start": e["start"], "end": e["end"],
                 "occurrences": self.occurrences_of(world, e["event"], as_of, perspective), "attester": e["attester"],
                 "occurrence_links": self._description_links(world, e["event"],
                                                             e["start"].earliest if e["start"] else None, as_of,
                                                             perspective, memo)}
                for e in self.events(world, participant=agent, as_of=as_of, perspective=perspective)
                if "action" in e["kinds"] and agent in e["roles"].get("actor", [])]


def admissible_starts(accounts):
    """DI-39 39-B (SD-CAU-10): the distinct start instants (earliest bound) of a description's admissible accounts,
    ordered by time. A profile reader judges "at the act's start" at each of them; the set does not depend on account
    identifiers or their order."""
    return sorted({a.start.earliest for a in accounts if a.start is not None})


def judgement_key(v):
    """What must agree across accounts for a judgement to be certain (DI-39 39-B): holds, judgement and status of an
    answer dict; a label itself."""
    if isinstance(v, dict):
        return (v.get("holds"), v.get("judgement"), str(v.get("status")))
    return v


def judgement_label(v):
    """A judgement's label for `by_start` (DI-39 39-B): an answer dict's `judgement`, a label itself."""
    return v.get("judgement") if isinstance(v, dict) else v


def agreed(values):
    """DI-39 39-B (SD-CAU-10): the judgement when it is the same (judgement_key) at every admissible account's start,
    presented as judged at the earliest start (values ordered by time); None when the accounts disagree: nothing is
    concluded, and uncertainty is preserved."""
    if not values:
        return None
    return values[0] if len({repr(judgement_key(v)) for v in values}) == 1 else None


def _representative(accounts):
    """`interval()`'s compatibility presentation: (start, end, record) of the lowest-id admissible account, or None.
    It establishes no temporal certainty (DI-36 36-B, LABS-1.075-A A4)."""
    return (accounts[0].start, accounts[0].end, accounts[0]) if accounts else None


def _account_view(a):
    """One admissible temporal account as the `usable_accounts` field reports it (SD-CAU-10, LABS-1.075-A A2)."""
    return {"attestation": a.id, "attester": a.attester, "start": a.start, "end": a.end, "end_basis": a.end_basis}


def _entry_attribution(transitions):
    """DI-35 35-B: the effects_of entry's `attribution` (SD-CAU-1) from its transitions' attributions."""
    seen = {tr["attribution"] for tr in transitions} - {None}
    return "ambiguous" if "ambiguous" in seen else "unique" if seen else None
