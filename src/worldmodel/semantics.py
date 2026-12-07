"""Application-level semantics of World Ontology v0.2 (pure Python, no database).

Everything here is a decision of the ontology's semantics that TypeDB does not enforce: whether an attestation is
usable for a perspective at a knowledge time, what it says about valid time t, identity closure, and answer statuses.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Status(str, Enum):
    """Answer classification (v0.2 §5.6, layer 3). OBSERVED and PRESUMED need observations and persistence policies,
    which Core 0.3 does not implement yet (attestations with basis observation are reported as ASSERTED, with the basis
    visible in the evidence)."""
    OBSERVED = "OBSERVED"
    ASSERTED = "ASSERTED"
    STIPULATED = "STIPULATED"
    INFERRED = "INFERRED"
    PRESUMED = "PRESUMED"
    DISPUTED = "DISPUTED"
    UNKNOWN = "UNKNOWN"
    NOT_YET_KNOWN = "NOT_YET_KNOWN"


SUPPORTING_STANCES = ("asserts", "believes", "stipulates")   # `doubts` and `hypothesises` never support an answer


@dataclass(frozen=True)
class Window:
    """A time known to lie in [earliest, latest]. `latest=None` means unbounded above; equal bounds mean exact."""
    earliest: datetime
    latest: datetime | None

    @staticmethod
    def at(t):
        return Window(t, t)


@dataclass
class Replacement:
    """A visible supersession of an attestation: the replacing attestation's id, when the supersession was recorded,
    and what a perspective needs to judge it (its attester, stance and the perspective's acceptances of it)."""
    id: str
    recorded_at: datetime
    attester: str
    stance: str
    acceptances: list = field(default_factory=list)   # [(holder, verdict, recorded_at)]


@dataclass
class AttestationRecord:
    id: str
    content: str                       # proposition key, or event-description id
    ctype: str                         # content type label, as stored (a profile subtype stays itself)
    roles: dict                        # core role name -> sorted ids (a specialised role maps to the role it specialises)
    params: dict
    attester: str
    world: str
    stance: str
    polarity: bool
    basis: str
    start: Window | None               # None: from the start of the world
    end: Window | None                 # stated end window
    end_basis: str                     # "stated", "unknown", "until-superseded", "instant" (DI-33)
    recorded_at: datetime
    credence: float | None = None
    depth: int = 0                     # 0: the asked world; n: inherited from the n-th base world
    acceptances: list = field(default_factory=list)   # [(holder, verdict, recorded_at)]
    superseded_by: list = field(default_factory=list)  # [Replacement] visible in this context
    base: str | None = None            # nearest core type of ctype (A0.2); None: ctype is a core type
    concrete_roles: dict | None = None  # role name as stored -> sorted ids, when any differs from `roles` (A0.2)

    @property
    def kind(self):
        """The core type this content is an instance of (its foundational type), whatever profile subtype it has."""
        return self.base or self.ctype

    def evidence(self):
        return {"attestation": self.id, "attester": self.attester, "stance": self.stance, "basis": self.basis,
                "polarity": self.polarity, "world": self.world, "start": self.start, "end": self.end,
                "recorded_at": self.recorded_at,
                "superseded_by_source": sorted(r.id for r in self.superseded_by)}


def acceptance_state(a, perspective, as_of):
    """'accepted', 'rejected', 'retracted' or 'unreviewed' for `perspective` at knowledge time `as_of`.

    Stipulations are constitutive of their world: accepted for everyone (E7). Otherwise the perspective's latest
    decision by `as_of` wins, a rejection or retraction winning ties; without one, the perspective's own attestations
    are accepted (they are part of its view) and others' are unreviewed.
    """
    if a.stance == "stipulates":
        return "accepted"
    mine = [(rec, v) for h, v, rec in a.acceptances if h == perspective and (as_of is None or rec <= as_of)]
    if mine:
        latest = max(rec for rec, _ in mine)
        verdicts = {v for rec, v in mine if rec == latest}
        for v in ("retracted", "rejected"):
            if v in verdicts:
                return v
        return "accepted"
    return "accepted" if a.attester == perspective else "unreviewed"


def superseded(a, perspective, as_of):
    """Superseded *for this perspective*: its source has replaced it (a supersession recorded by `as_of`) **and** the
    replacement is part of the perspective's view (its own, accepted by it, or a stipulation). A source's revision is
    not another perspective's acceptance: until a perspective accepts the replacement it keeps the original, and if it
    rejects the replacement it keeps the original for good."""
    return any((as_of is None or r.recorded_at <= as_of) and acceptance_state(r, perspective, as_of) == "accepted"
               for r in a.superseded_by)


def usable(a, perspective, as_of):
    """Supports answers for the perspective: accepted, not superseded for it, and a supporting stance."""
    return (a.stance in SUPPORTING_STANCES and not superseded(a, perspective, as_of)
            and acceptance_state(a, perspective, as_of) == "accepted")


def in_interval(a, t):
    """True: t is certainly inside the attested interval; False: certainly after its end (or, for existence, before
    creation); None: the attestation does not decide t. Half-open [start, end). A missing start means "from the start
    of the world"; end basis "until-superseded" holds until a supersession is recorded; "unknown" decides nothing after
    the start (no invented continuity). Before its start an attestation is silent, except that an existence start is
    a creation.

    An instant (end basis "instant", DI-33) is at exactly its start and has no extent: a certain instant (an exact
    start) is inside at that time only, and silent at every other time (never "no": an instant says nothing about any
    other time); an uncertain instant (a start window) is never certainly inside (it is only possibly inside its
    window: `applicability`), so it never implies validity throughout its window. An explicitly empty interval
    [s, s) (end basis "stated") is inside at no time, as before."""
    if a.start is not None and t < a.start.latest:
        if a.kind == "existence" and a.polarity and t < a.start.earliest:
            return False
        return None
    if a.end_basis == "instant":
        return True if a.start is not None and a.start.earliest == a.start.latest == t else None
    if a.end is not None:
        if t < a.end.earliest:
            return True
        if a.end.latest is not None and t >= a.end.latest:
            return False
        return None
    return True if a.end_basis == "until-superseded" else None


def occupied_end(a):
    """Where the attested interval ends, for readers that ask whether something has finished by t: the stated end
    window, or, for an instant (DI-33), its start (an instant ends where it starts, as its pre-DI-33 form [s, s) did);
    None when the end is not known (unknown, until-superseded)."""
    if a.end is not None:
        return a.end
    return a.start if a.end_basis == "instant" else None


TEMPORAL_KINDS = ("certain-instant", "uncertain-instant", "empty-interval", "bounded-interval", "open-unknown",
                  "open-until-superseded")


def temporal_kind(a):
    """Which case of the DI-33 temporal matrix an attestation's stored representation is (docs/stage-e/di33-instant):
    a certain instant, an uncertain instant window, an explicitly empty interval [s, s) (a stated end equal to an exact
    start), a bounded interval, or an open interval with an unknown or until-superseded end."""
    if a.end_basis == "instant":
        return "certain-instant" if a.start.earliest == a.start.latest else "uncertain-instant"
    if a.end_basis == "stated":
        s, e = a.start, a.end
        if s is not None and e is not None and s.earliest == s.latest == e.earliest == e.latest:
            return "empty-interval"
        return "bounded-interval"
    return "open-unknown" if a.end_basis == "unknown" else "open-until-superseded"


def applicability(a, t):
    """Whether the attested interval (or instant) applies at t, distinguishing what is established from what is merely
    possible: "established" (t is certainly inside: `in_interval` is True), "possible" (t may be inside, given the
    uncertainty of the start or end windows or of an uncertain instant's window, closed [earliest, latest]),
    "excluded" (t is certainly outside: `in_interval` is False), or None (nothing is said about t). An uncertain
    instant is possible throughout its window and established nowhere; an explicitly empty interval applies nowhere."""
    inside = in_interval(a, t)
    if inside is True:
        return "established"
    if inside is False:
        return "excluded"
    if a.end_basis == "instant":
        return "possible" if a.start.earliest <= t <= a.start.latest else None
    if a.start is not None and t < a.start.earliest:
        return None
    if a.end_basis == "stated":
        e = a.end
        return "possible" if e is None or e.latest is None or t < e.latest else None
    if a.end_basis == "until-superseded":
        return "possible"                         # inside its start window
    return "possible" if a.start is not None and t < a.start.latest else None


class _Timeless:
    """The marker for a timeless judgement (SD-CAU-7, DI-35 part 35-A). It is not a time: passed where a reader would
    pass its valid time t, it makes `verdict` skip valid-time selection entirely (no interval is consulted, so no
    timestamp can fall inside or outside one). Everything else still applies: world precedence, acceptance,
    supersession, knowledge time (`as_of`) and perspective. Any comparison with a time raises TypeError, so a code path
    that would still filter by valid time fails loudly instead of silently picking an instant."""
    __slots__ = ()

    def __repr__(self):
        return "TIMELESS"

    def __reduce__(self):
        return "TIMELESS"


TIMELESS = _Timeless()


def verdict(a, t):
    """What the attestation says about its content at t: True (holds), False (does not hold), None (nothing).

    A positive attestation says the content holds inside its interval and, with a stated end, no longer holds after it.
    A denial says the content does not hold inside its interval and nothing outside it.

    Identity is timeless (ID-3, LABS-1.048): a same-as attestation says its polarity at every t; any interval stated
    on it (written before the increment) is ignored. Asked with t = TIMELESS (causal claims, SD-CAU-7), every
    attestation says its polarity: the stated interval is ignored in the same way."""
    if a.kind == "same-as" or t is TIMELESS:
        return a.polarity
    inside = in_interval(a, t)
    if a.polarity:
        return inside
    return False if inside is True else None


def endpoint_before(end, start):
    """Endpoint comparison, not occurrence ordering: every possible value of the `end` window is no later than every
    possible value of the `start` window (end.latest <= start.earliest). False when either is missing: a missing end is
    never replaced by anything (DI-36, item 60)."""
    return (end is not None and end.latest is not None and start is not None
            and end.latest <= start.earliest)


def occurrence_precedes(a, b):
    """Strict occurrence precedence (SD-CAU-5; DI-36 part 36-A): a's occurrence certainly ends before b's begins, judged
    by a's temporal kind, never by substituting one endpoint for another.
    - a bounded interval [s, e) excludes its end: it precedes b if every possible end is no later than every possible
      start of b ("meets" is before);
    - an instant (certain, or uncertain within its window) occupies one instant: it precedes b only if that instant is
      certainly earlier than every possible start of b (a shared possible instant is never discarded);
    - an interval with no known end (unknown, or until superseded) never certainly ends, so it precedes nothing;
    - nothing precedes a description with no start (from the start of the world).
    An explicitly empty interval [s, s) holds at no instant, so it establishes no occurrence ordering on either side
    (D-33-D, DI-36 part 36-C); its endpoints are compared only by `endpoint_before`, where a contract asks about
    boundaries.
    Certainty across several accounts is 36-B's; this compares one account of each."""
    if b.start is None or temporal_kind(a) == "empty-interval" or temporal_kind(b) == "empty-interval":
        return False
    if a.end_basis == "instant":
        return a.start is not None and a.start.latest < b.start.earliest
    if a.end_basis != "stated":                 # unknown, until-superseded: no end, so never certainly before
        return False
    return endpoint_before(a.end, b.start)


def occurrence_start(a):
    """The start window an account gives its occurrence, for B-time (DI-36 part 36-C, D-33-D): an explicitly empty
    interval [s, s) holds at no instant, so it gives no occurrence time (None: B-time "unresolved", never consistent and
    never excluded); every other account gives its stored start."""
    return None if temporal_kind(a) == "empty-interval" else a.start


def b_time(start, early, late):
    """B-time timing (SD-CAU-5, SD-CAU-2; LABS-1.016): whether an event that starts in the window `start` can explain a
    change in the transition window [early, late]. Not precedence: a simultaneous change is consistent.
    None: excluded (the change is certainly before the start); "consistent": the start is certainly not later than
    the change's earliest possible instant; "unresolved": the start may be after the change, or is unknown (no usable
    account; an unaccepted account's times are never used)."""
    if start is None:
        return "unresolved"
    if late < start.earliest:
        return None
    return "consistent" if start.latest <= early else "unresolved"


def precedes_across(accounts_a, accounts_b):
    """DI-36 part 36-B (SD-CAU-10): strict occurrence precedence across every admissible account of two descriptions.
    True iff every pair (a_i, b_j) is certainly ordered a first; False iff every pair is certainly ordered b first;
    None otherwise, and None when either description has no admissible account (no accounts establish nothing).
    No account is privileged: the answer does not depend on account identifiers or their order."""
    if not accounts_a or not accounts_b:
        return None
    if all(occurrence_precedes(a, b) for a in accounts_a for b in accounts_b):
        return True
    if all(occurrence_precedes(b, a) for a in accounts_a for b in accounts_b):
        return False
    return None


def b_time_across(starts, early, late):
    """DI-36 part 36-B (SD-CAU-10): B-time timing across every admissible account's start window. None (excluded) only
    if every account certainly starts after the change; "consistent" only if every account certainly starts by it;
    otherwise "unresolved". No admissible account: "unresolved" (never certain). An account without a start is
    "unresolved" (`b_time`)."""
    if not starts:
        return "unresolved"
    found = {b_time(s, early, late) for s in starts}
    if found == {None}:
        return None
    return "consistent" if found == {"consistent"} else "unresolved"


def certainly_before(a, b):
    """Retired (DI-36 part 36-A): it compared endpoints and took an open interval's start as its end. Kept only so that
    a caller outside the library fails loudly rather than silently ordering; every library caller uses
    `occurrence_precedes` (occurrence ordering) or `endpoint_before` (endpoint comparison)."""
    raise NotImplementedError("certainly_before is retired (DI-36): use occurrence_precedes or endpoint_before")


def answer_status(support):
    """Status for a set of supporting attestations: STIPULATED > ASSERTED > INFERRED by basis (v0.2 gives no order
    between supported kinds; Core 0.3 reports the most direct basis and lists all evidence)."""
    bases = {a.basis for a in support}
    if "stipulation" in bases:
        return Status.STIPULATED
    if bases & {"testimony", "observation"}:
        return Status.ASSERTED
    return Status.INFERRED


def decide(items, t):
    """The polarity layer for one content class (increment B's first layer, shared by `_judge` and identity links):
    `items` are (usable attestation, its verdict at t) pairs with a verdict. Returns (True / False / "disputed", the
    deciding attestations, their world depth), or None when nothing decides.

    The nearest world's deciding attestations win; an assertion and a denial at that depth are a dispute. A stated end
    says the content stopped holding, but only until the content is attested to start again: an ended attestation's
    "does not hold" is dropped when a usable positive attestation of the same content started after that end and by t.
    Genuine conflicts (an account begun before the end) still dispute."""
    restarts = [a.start for a, v in items if a.polarity and a.start is not None]
    items = [(a, v) for a, v in items if not (
        v is False and a.polarity and a.end is not None and a.end.latest is not None
        and any(st.earliest >= a.end.latest and st.latest <= t for st in restarts))]
    if not items:
        return None
    depth = min(a.depth for a, _ in items)
    near = [(a, v) for a, v in items if a.depth == depth]
    vals = {v for _, v in near}
    return ("disputed" if len(vals) > 1 else vals.pop(), [a for a, _ in near], depth)


class Identity:
    """Identity classes for one context (world, knowledge time, perspective), from the visible `same-as` attestations
    (LABS-1.048, decisions ID-1 to ID-7 of docs/core-0.4/pre-e-identity-design.md):
    - ID-1: each identity link (one unordered pair of stated names) is judged by its stated names with the polarity
      layer (`decide`), never through identity: world precedence, acceptance, supersession and polarity;
    - ID-3: timelessly (valid time does not enter; see `verdict`);
    - ID-2, ID-4: two names are one thing only through links judged ESTABLISHED: the classes are the connected
      components of the established links; disputed, denied, pending and unknown links join nothing;
    - ID-5: a component containing two names whose own link is DISPUTED or NOT_HOLDING is not merged at all (each name
      is its own class) and is reported in `conflicts`;
    - ID-6, ID-7: the nearest world decides each link; the perspective's acceptances at `as_of` apply (via `usable`).

    `links`: every established link, with its support, the world depth that decided it and whether it merges (False
    inside a conflict). `conflicts`: one entry per component in conflict. `proposed`: unreviewed links (unchanged)."""

    def __init__(self, same_as, perspective, as_of):
        self.parent, self.proposed = {}, []
        by_pair = {}
        for a in same_as:
            if a.kind != "same-as":
                continue
            names = a.roles.get("same", [])[:2]
            if len(names) < 2:
                continue
            x, y = names
            by_pair.setdefault(tuple(sorted((x, y))), []).append(a)
            if a.polarity and acceptance_state(a, perspective, as_of) == "unreviewed" \
                    and not superseded(a, perspective, as_of):
                self.proposed.append((a.id, x, y))
        self.judged = {}                  # pair -> ("established" | "disputed" | "denied", support ids, depth)
        for pair, its in sorted(by_pair.items()):
            d = decide([(a, a.polarity) for a in its if usable(a, perspective, as_of)], None)
            if d is None:
                continue                  # pending or unknown: joins nothing, not conflict evidence
            val, support, depth = d
            label = {True: "established", False: "denied", "disputed": "disputed"}[val]
            self.judged[pair] = (label, tuple(sorted(a.id for a in support)), depth)
        reach = {}
        for (x, y), (label, _, _) in self.judged.items():
            if label == "established":
                self._union(reach, x, y)
        self._reach = reach
        comps = {}
        for x in list(reach):
            comps.setdefault(self._root(reach, x), set()).add(x)
        self.conflicts = []
        blocked = set()
        for root, comp in sorted(comps.items()):
            against = [(p, j) for p, j in self.judged.items() if j[0] != "established" and set(p) <= comp]
            if not against:
                continue
            blocked |= comp
            self.conflicts.append({
                "names": sorted(comp),
                "links": [self._link(p, j) for p, j in sorted(self.judged.items())
                          if j[0] == "established" and set(p) <= comp],
                "against": [self._link(p, j) for p, j in sorted(against)]})
        for (x, y), (label, _, _) in sorted(self.judged.items()):
            if label == "established" and x not in blocked:
                self._union(self.parent, x, y)
        self.links = [{**self._link(p, j), "merges": p[0] not in blocked}
                      for p, j in sorted(self.judged.items()) if j[0] == "established"]

    @staticmethod
    def _link(pair, judged):
        label, support, depth = judged
        return {"same": list(pair), "judgement": label, "support": list(support), "depth": depth}

    @staticmethod
    def _root(parent, x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(self, parent, a, b):
        ra, rb = self._root(parent, a), self._root(parent, b)
        if ra != rb:
            keep, drop = sorted((ra, rb))
            parent[drop] = keep

    def _find(self, x):
        return self._root(self.parent, x)

    def canonical(self, x):
        return self._find(x)

    def members(self, x):
        root = self._find(x)
        return sorted({y for y in list(self.parent) if self._find(y) == root} | {x})

    def reach(self, x):
        """Every name connected to x by established links, whether or not the component merges (a conflict does not
        stop the selective path from loading the component's links: TI-4)."""
        root = self._root(self._reach, x)
        return sorted({y for y in list(self._reach) if self._root(self._reach, y) == root} | {x})

    def report(self, x):
        """The identity of x for a reader (ID-6, ID-9): the established links among the names connected to it, each
        with its support and world depth, and the conflict that keeps them apart, if any."""
        names = set(self.reach(x))
        conflict = next((c for c in self.conflicts if x in c["names"]), None)
        return {"links": [link for link in self.links if set(link["same"]) <= names], "conflict": conflict}


@dataclass(frozen=True)
class Answer:
    status: Status
    holds: bool | None = None                 # holds(): True / False / None
    values: tuple = ()                        # value_at(): canonical ids
    support: tuple = ()                       # attestation ids the answer rests on
    alternatives: tuple = ()                  # unreviewed attestations bearing on the question
    evidence: tuple = ()                      # one dict per supporting attestation (attester, stance, basis, ...)
    conflicts: tuple = ()                     # holds(), functional dispute: attestation ids of the conflicting
                                              # contents (their evidence is in `evidence` too) (LABS-1.005)
    constraint_support: tuple = ()            # DI-19 (LABS-1.060): one dict per applied ATTESTED constraint of the
                                              # judgement the answer projects: its type, key players, constrained value
                                              # role, and the ids and evidence of the attestations deciding the
                                              # constraint's own judgement. A declared functional slot is schema data,
                                              # so it never adds an entry. Additive: no other field changes
    value_sides: tuple = ()                   # DI-27 27-B (LABS-1.076, D-VA-1): value_at / value_of only, one dict per
                                              # listed value: {value, judgement ("holds" or "disputed"), for, against}:
                                              # the ids of the deciding attestations of the contents with that value
                                              # that say they hold at t, and of those that say they do not (a denial,
                                              # or a stated end). The sides of a dispute apart from `support`, which
                                              # keeps every side. Empty for every other reader. Additive
