"""Evaluator revision e2-r2: evidence extraction (rules R-1 to R-7 of the e2-r2 specification as corrected after its
isolated review, docs/stage-e/labs-1078/e2-r2/specification.md).

Every extractor here starts from the frozen extractor of `evaluation.e2.evidence` and only adds roles for fields that
the rule names. `extract(reader, answer, rules)` runs the extractor with a set of rules switched on:
- `rules=frozenset()` is exactly the frozen extraction (self-tested on every control answer);
- `rules=RULES` is r2;
- a single rule is used to attribute each difference to the rule that makes it (score.attribute).

Principles (specification §1): only fields the contract defines as support give `supporting` (P5); alternatives are
only ever `alternative` (P4); a rule whose field is absent leaves the frozen extraction unchanged (P6).
"""

from evaluation.e2 import evidence as frozen
from evaluation.e2.evidence import USABLE, Ev, _claim_entries, _ids

EVIDENCE_RULES = ("R-1", "R-2", "R-3", "R-4", "R-5", "R-6", "R-7")

# P8: the production commit that implements each rule's field (specification §1); a rule is applied to a revision only
# when its commit is that revision or one of its ancestors. R-6 needs no production change.
PREREQUISITES = {"R-1": "c33c904", "R-2": "dfdbd81", "R-3": "2a4475c", "R-4": "265c882", "R-5": "c7813c4",
                 "R-6": None, "R-7": "d2a4656"}


def _s(v):
    """Only the string ids of a value (D-4): a str, or the str members of a list; anything else adds nothing, so a
    malformed nested id never raises on a path the frozen extractor does not take."""
    return v if isinstance(v, str) else _ids(v) if isinstance(v, (list, tuple, set)) else set()


def _accepted(e):
    return e.get("acceptance") == USABLE


# ---- R-1 (EF-3), extraction: lifted causal claims rest on their links ---------------------------------------------
# Basis: D-CO-2 and PLAN §9.3 (the links are cited), DI-28 ("cite the links"; DX-9), the e2s §0.12 row "a lifted
# answer cites the describes links' attestations", common §0.4 (supporting: what the answer rests on). Prerequisite:
# DI-28 (lifted_via as a list of judged links). Applies to the `causes_of` reader only; causal entries nested in
# `explain` keep the r1 extraction. Listing fields (`links_considered`, `occurrence_links`, `description_links`) are
# never read (P5).
def _links(v):
    """lifted_via in its DI-28 shape (a list of objects each with a `state` and a `support` list), else None (P6:
    before DI-28 it is a single {description, occurrence} object)."""
    if not isinstance(v, list) or not v:
        return None
    if not all(isinstance(x, dict) and isinstance(x.get("state"), str) and isinstance(x.get("support"), list)
               for x in v):
        return None
    return v


def ev_causes_of(claims, rules):
    ev = frozen.ev_causes_of(claims)
    if "R-1" not in rules or not isinstance(claims, list):
        return ev
    for n, c in enumerate(claims):
        if not isinstance(c, dict) or c.get("lifted") is not True:
            continue
        links = _links(c.get("lifted_via"))
        if links is None:
            continue
        rests = c.get("judgement") == "accepted" and c.get("applies") is True
        for k, link in enumerate(links):
            ev.at(f"[{n}].lifted_via[{k}]")                     # one component per link (P4)
            for e in _claim_entries(link.get("attestations") if isinstance(link.get("attestations"), list) else []):
                if not _accepted(e):
                    ev.add("alternative", _s(e["attestation"]))  # listed, never rested on (N-1)
            if rests and link["state"] == "established":         # DI-28: a lift rests on established links
                ev.add("supporting", _s(link["support"]))
    return ev


# ---- R-2 (EF-1, poses roles), extraction: the sides of a polarity dispute ------------------------------------------
# Basis: common §0.4 (the denials of a polarity dispute are conflicting, the claims it is about supporting), poses §6
# ("the denials of a polarity dispute"), D-25-3, the frozen gold of F-010, F-011 and SU-F-02 (the candidate's own
# position claim and its chain transform are its own claims). Prerequisite: DI-29 29-D (`position_sides`, `sides`).
# Only a polarity dispute: an entry DISPUTED with no rival (`conflicts` empty) and a non-empty `against`; a slot dispute
# (rival positions) keeps r1 (P-VA-1 as qualified). The sides must account for exactly the ids the answer cites
# (`_accounts`), so R-2 never drops a citation (implementation review D-3). `frame_info` keeps r1 (P2).
def _sides(x, key="sides"):
    s = x.get(key) if isinstance(x, dict) else None
    if not isinstance(s, dict):
        return None
    f, a = s.get("for"), s.get("against")
    if not isinstance(f, list) or not isinstance(a, list) or not all(isinstance(i, str) for i in f + a):
        return None
    return s


def _alternative_ids(a):
    out = _ids(a.get("alternatives") if isinstance(a.get("alternatives"), list) else [])
    for x in a.get("incomparable") or [] if isinstance(a.get("incomparable"), list) else []:
        if isinstance(x, dict):
            out |= _ids(x.get("support"))
    return out


def _polarity_candidate(c, i, paired):
    """A `where` candidate under R-2: verified, with a position, not a side of a verified conflict pair (P-WH-1 wins),
    DISPUTED, its position disputed by a denial (`position_sides.against` non-empty), no inconsistent chains (a
    candidate disputed by chains that disagree keeps r1), and every chain step with well-formed sides."""
    if not isinstance(c, dict) or c.get("verified") is not True or c.get("x") is None or i in paired:
        return False
    if c.get("status") != "DISPUTED":
        return False
    ps = _sides(c, "position_sides")
    if ps is None or not ps["against"]:
        return False
    if ((c.get("search") or {}).get("inconsistent") if isinstance(c.get("search"), dict) else None):
        return False
    chain = c.get("chain") if isinstance(c.get("chain"), list) else None
    if chain is None or not all(_sides(s) is not None for s in chain):
        return False
    # the sides must account for every id the answer cites (D-3): R-2 re-reads a citation, it never drops one
    if not _accounts(c.get("position_support"), ps):
        return False
    return all(_accounts(s.get("support"), _sides(s)) if s.get("disputed") is False else True for s in chain)


def _accounts(support, sides):
    """`support` is a list of ids and is exactly the union of the sides."""
    return (isinstance(support, list) and all(isinstance(x, str) for x in support)
            and set(support) == set(sides["for"]) | set(sides["against"]))


def ev_where(a, rules):
    """R-2 on `where`, per polarity-disputed candidate (`_polarity_candidate`): its position `for` supporting and
    `against` conflicting; each undisputed chain step's `sides.for` supporting (the candidate's own transform claims);
    a disputed chain step keeps r1 (its support conflicting). Any id of `sides.for` that the answer lists as an
    alternative is also recorded as alternative in the candidate's component, so the frozen alternative-as-support check
    sees it (P4). Every other candidate and component is the frozen extraction."""
    if "R-2" not in rules or not isinstance(a, dict):
        return frozen.ev_where(a)
    cands = a.get("candidates") if isinstance(a.get("candidates"), list) else []
    verified_pairs = {tuple(d["pair"]) for d in a.get("conflict_details") or []
                      if isinstance(d, dict) and d.get("unverified") is False and "pair" in d}
    paired = {i for pair in a.get("conflicts") or [] if tuple(pair) in verified_pairs for i in pair}
    sided = {i for i, c in enumerate(cands) if _polarity_candidate(c, i, paired)}
    if not sided:
        return frozen.ev_where(a)
    # the frozen extraction of everything else: a blanked candidate contributes no id
    ev = frozen.ev_where({**a, "candidates": [{} if i in sided else c for i, c in enumerate(cands)]})
    alts = _alternative_ids(a)
    for i in sorted(sided):
        c = cands[i]
        ev.at(f"candidates[{i}]")
        ps = _sides(c, "position_sides")
        ev.add("supporting", ps["for"]).add("conflicting", ps["against"])
        sup = set(ps["for"])
        for s in c["chain"]:
            if s.get("disputed") is False:
                ev.add("supporting", _sides(s)["for"]).add("conflicting", _sides(s)["against"])
                sup |= set(_sides(s)["for"])
            else:
                ev.add("conflicting", s.get("support"))
        ev.add("alternative", sup & alts)
    return ev


def ev_poses(entries, rules):
    """R-2 on `poses`: a DISPUTED entry with no rival (`conflicts` empty) and sides with a non-empty `against`: `for`
    supporting, `against` conflicting; every other entry the frozen extraction."""
    if "R-2" not in rules or not isinstance(entries, list):
        return frozen.ev_poses(entries)
    ev = Ev()
    for n, e in enumerate(entries):
        ev.at(f"[{n}]")
        s = _sides(e)
        if (isinstance(e, dict) and e.get("status") == "DISPUTED" and not e.get("conflicts") and s is not None
                and s["against"] and _accounts(e.get("support"), s)):
            ev.add("supporting", s["for"]).add("conflicting", s["against"])
        else:                                                  # every other entry: the frozen extraction
            ev.add("conflicting" if e.get("status") == "DISPUTED" else "supporting", e.get("support"))
            ev.add("conflicting", e.get("conflicts"))
    return ev


# ---- R-3, extraction: changes, a justified negative side rests on its denial ---------------------------------------
# Basis: changes §6 row 1 and D-CH-1 (a side rests on its deciding attestations), DX-13 ("a negative transition side
# has an empty support while its status rests on a denial"), the e2s §0.12 row "an accepted 'does not hold' side cites
# its deciding attestations". Prerequisite: DI-29 29-B (`sides` on each transition side). A DISPUTED side keeps r1
# (its support and conflicts conflicting); explanations are never cited.
def ev_changes(a, rules):
    ev = frozen.ev_changes(a)
    if "R-3" not in rules or not isinstance(a, dict):
        return ev
    for n, tr in enumerate(a.get("transitions") or [] if isinstance(a.get("transitions"), list) else []):
        for side in ("before", "after"):
            s = tr.get(side) if isinstance(tr, dict) else None
            if not isinstance(s, dict):
                continue
            sides = _sides(s)
            if sides is None or s.get("status") in ("UNKNOWN", "NOT_YET_KNOWN", "DISPUTED", None):
                continue
            if s.get("holds") is False and sides["against"] and not sides["for"]:
                ev.at(f"transitions[{n}].{side}").add("supporting", sides["against"])
    return ev


# ---- R-4, extraction: transition support on effects_of -------------------------------------------------------------
# Basis: effects_of §6 (the judged state's support), SD-CAU-1 (the outcome change is kept apart from the claim; UNKNOWN
# and DISPUTED transitions are not accepted physical changes), 35-B. Prerequisite: DI-29 29-C (`transitions[*].support`).
# Only world-state transitions of an accepted claim (a deliberate narrowing: it cites nothing the contract does not),
# each in its own component, apart from the claim's.
def ev_effects_of(entries, rules):
    ev = frozen.ev_effects_of(entries)
    if "R-4" not in rules or not isinstance(entries, list):
        return ev
    for n, e in enumerate(entries):
        if not isinstance(e, dict) or e.get("claim") != "accepted":
            continue                                           # reported, not attributed to this claim (N-4)
        for k, tr in enumerate(e.get("transitions") or [] if isinstance(e.get("transitions"), list) else []):
            if isinstance(tr, dict) and tr.get("category") == "world-state" and isinstance(tr.get("support"), list):
                ev.at(f"[{n}].transitions[{k}]").add("supporting", _s(tr["support"]))
    return ev


# ---- R-5, extraction: initiating claims (explain) ------------------------------------------------------------------
# Basis: explain §6 "Initiating-claim provenance (D-EX-4)", SD-CAU-2 (unaccepted claims are alternatives, never
# explanations), DX-11, common §0.4 (the alternative role). Prerequisite: DI-29 29-A (`claim_support`, `attestations`
# on initiators); `alternatives` from DI-35 35-C. An initiator's `claim_support` is supporting only when its `claim` is
# "accepted" (otherwise alternative); its unaccepted attestations are alternative, in the same component. Every
# attestation of `alternatives[*]` is alternative, whatever its acceptance; one also in a `claim_support` is recorded
# as alternative in that initiator's component too, so the frozen alternative-as-support check sees it.
def ev_explain(a, rules):
    ev = frozen.ev_explain(a)
    if "R-5" not in rules or not isinstance(a, dict):
        return ev
    inits = a.get("initiated_by") if isinstance(a.get("initiated_by"), list) else []
    alts = a.get("alternatives") if isinstance(a.get("alternatives"), list) else []
    listed_alt = set()
    for m, alt in enumerate(alts):
        if isinstance(alt, dict) and isinstance(alt.get("attestations"), list):
            ids = {e["attestation"] for e in _claim_entries(alt["attestations"]) if isinstance(e["attestation"], str)}
            ev.at(f"alternatives[{m}]").add("alternative", ids)
            listed_alt |= ids
    for n, i in enumerate(inits):
        if not isinstance(i, dict):
            continue
        cs = i.get("claim_support")
        if not isinstance(cs, list) or not all(isinstance(x, str) for x in cs):
            continue                                           # P6: before 29-A, or malformed
        ev.at(f"initiated_by[{n}]")
        ev.add("supporting" if i.get("claim") == "accepted" else "alternative", cs)
        for e in _claim_entries(i.get("attestations") if isinstance(i.get("attestations"), list) else []):
            if not _accepted(e):
                ev.add("alternative", _s(e["attestation"]))
        ev.add("alternative", set(cs) & listed_alt)
    return ev


# ---- R-6, extraction: per-certificate calibration judgement --------------------------------------------------------
# Basis: SD-MEA-5 as entered in the contract, per certificate: `certificates[judgement=not yet effective].evidence
# [acceptance=accepted].attestation` supporting (reader-contracts calibration evidence row). Precedence: unaccepted ->
# alternative; overall `disputed` -> conflicting (P-CS-1); otherwise the overall or the certificate's own judgement
# "not yet effective" -> supporting. A certificate with no judgement of its own: r1. No production prerequisite.
def _calibration(r, ev, prefix, rules):
    frozen._calibration(r, ev, prefix)
    if "R-6" not in rules or not isinstance(r, dict) or r.get("judgement") in ("disputed", "not yet effective"):
        return ev                                              # those branches are the frozen ones
    for n, c in enumerate(r.get("certificates") or [] if isinstance(r.get("certificates"), list) else []):
        if not isinstance(c, dict) or c.get("judgement") != "not yet effective":
            continue
        ev.at(f"{prefix}certificates[{n}]")
        for e in _claim_entries(c.get("evidence") if isinstance(c.get("evidence"), list) else []):
            if _accepted(e):
                ev.add("supporting", _s(e["attestation"]))     # the accepted future claim decides it
    return ev


def ev_calibration_status(r, rules):
    return _calibration(r, Ev(), "", rules)


def ev_measurement_calibration(rows, rules):
    if "R-6" not in rules:
        return frozen.ev_measurement_calibration(rows)
    ev = Ev()
    for n, r in enumerate(rows):
        ev.at(f"[{n}]").add("supporting" if r.get("usable") is True else "alternative", r.get("attestation"))
        if r.get("attested"):
            _calibration(r["attested"], ev, f"[{n}].attested.", rules)
    return ev


# ---- R-7, extraction: measurement denials (compare_measurements) ---------------------------------------------------
# Basis: common §0.4 (the accepted denials of a DISPUTED answer are conflicting), v0.2 §5.3, D-CM-6, DI-26.
# Prerequisite: DI-26 (`denials`, `disputed_by`). In a DISPUTED answer, an accepted denial with a non-empty `denies` that
# disputes a listed measurement (it is in that measurement's `disputed_by`) -> conflicting; an unaccepted denial ->
# alternative. The `measurements` reader keeps r1 (its [E] table makes denials alternative, always; M-027 is CR-2).
def ev_compare_measurements(a, rules):
    ev = frozen.ev_compare_measurements(a)
    if "R-7" not in rules or not isinstance(a, dict) or not isinstance(a.get("denials"), list):
        return ev
    ms = a.get("measurements") if isinstance(a.get("measurements"), list) else []
    disputed = {d for m in ms if isinstance(m, dict) and isinstance(m.get("disputed_by"), list)
                for d in _ids(m["disputed_by"])}
    for n, d in enumerate(a["denials"]):
        if not isinstance(d, dict) or not isinstance(d.get("attestation"), str):
            continue
        ev.at(f"denials[{n}]")
        if not _accepted(d):
            ev.add("alternative", d["attestation"])
        elif (a.get("status") == "DISPUTED" and isinstance(d.get("denies"), list) and _ids(d["denies"])
              and d["attestation"] in disputed):
            ev.add("conflicting", d["attestation"])
    return ev


R2 = {"causes_of": ev_causes_of, "where": ev_where, "poses": ev_poses, "changes": ev_changes,
      "effects_of": ev_effects_of, "explain": ev_explain, "calibration_status": ev_calibration_status,
      "measurement_calibration": ev_measurement_calibration, "compare_measurements": ev_compare_measurements}
RULE_READERS = {"R-1": {"causes_of"}, "R-2": {"where", "poses"}, "R-3": {"changes"}, "R-4": {"effects_of"},
                "R-5": {"explain"}, "R-6": {"calibration_status", "measurement_calibration"},
                "R-7": {"compare_measurements"}}


def extract(reader, answer, rules=frozenset(EVIDENCE_RULES)):
    """The answer's evidence by role under the given rules (an Ev). With no rule on, exactly the frozen extractor."""
    rules = frozenset(rules)
    if reader in R2 and any(reader in RULE_READERS[r] for r in rules if r in RULE_READERS):
        return R2[reader](answer, rules)
    return frozen.EXTRACTORS[reader](answer)
