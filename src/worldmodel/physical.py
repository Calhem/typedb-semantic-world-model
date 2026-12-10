"""Core 0.4 Stage A1 (LABS-1.006): physical structure on top of the v0.2 core. Mixed into WorldModel.

Writing goes through the ordinary attestation path (every fact is an attested proposition with a world, an attester,
a stance and an interval); reading goes through facts_about / value_at, so perspective, knowledge-time, world and
identity semantics are the core's. Nothing here stores answers.

Conventions (Core 0.4 plan 9.6): right-handed frames, metres, radians; unit quaternions (w, x, y, z), Hamilton,
active; a norm more than 1e-9 from 1 is rejected. frame-transform(parent P, child C) gives C's pose in P:
p_P = R(q)·p_C + t. A2 (LABS-1.007) composes transforms (spatial.py): derived positions are INFERRED and cite the
position and every transform used (rule frame-transform/v1); several chains must agree within 1e-9 m and 1e-9 rad
(the reported `chain_tolerance`, SD-SPA-1). A derivation never rests on a disputed premise or edge (DI-25): such a
derived position is DISPUTED and presents no derivation. A frame mapped into itself is the identity by a declared
convention (SD-SPA-2, DI-32/DI-38): INFERRED, with its `basis` named, no derivation and no evidence, and only for a
frame with a visible record; otherwise NOT_YET_KNOWN.
"""

import math

from .keys import as_ids
from .semantics import Identity, Status
from .spatial import AXES as _AXES, ANGLE_TOLERANCE, Transform, angular_separation, boxes_overlap, map_box, qmul

AXES = _AXES
QUAT_TOLERANCE = 1e-9
SYSTEM = "system"
MAX_EDGE_VISITS = 100_000    # resource limit of one frame-graph search (edge examinations); reaching it is reported
RULE = "frame-transform/v1"
CHAIN_TOLERANCE = 1e-9       # rad: frame-chain agreement, fixed and reported (SD-SPA-1); never the question's tolerance
IDENTITY_BASIS = {"convention": "frame-identity"}     # SD-SPA-2: the identity of a frame with itself is a convention


def _range(axis, value):
    """A number (exact) or a (lower, upper) pair, as finite floats with lower <= upper."""
    lo, hi = (value, value) if isinstance(value, (int, float)) else value
    lo, hi = float(lo), float(hi)
    if not (math.isfinite(lo) and math.isfinite(hi)) or lo > hi:
        raise ValueError(f"{axis}: need finite lower <= upper, got {value!r}")
    return lo, hi


def _quaternion(q):
    """A unit quaternion (w, x, y, z); a norm more than 1e-9 from 1 is rejected (plan 9.6)."""
    if len(q) != 4:
        raise ValueError(f"a rotation is a quaternion (w, x, y, z), got {q!r}")
    w, x, y, z = (float(c) for c in q)
    norm = math.sqrt(w * w + x * x + y * y + z * z)
    if not all(math.isfinite(c) for c in (w, x, y, z)) or abs(norm - 1.0) > QUAT_TOLERANCE:
        raise ValueError(f"not a unit quaternion (norm {norm!r}): {q!r}")
    return w, x, y, z


def yaw(radians):
    """The unit quaternion for a rotation by `radians` about +z (a convenience for level frames)."""
    return (math.cos(radians / 2), 0.0, 0.0, math.sin(radians / 2))


def _disputed(f):
    """What a report says about a facts_about entry it does not follow."""
    return {"judgement": f["judgement"], "status": f["status"], "support": f["support"],
            "assertions": f["assertions"], "denials": f["denials"], "conflicts": f["conflicts"]}


class PhysicalMixin:
    # ---- writing ---------------------------------------------------------------------------------------------------
    def position(self, world, thing, frame, x, y, z, orientation=None, **attest):
        """Attest that `thing` is positioned in `frame`: each axis an exact value or a (lower, upper) range in metres,
        optionally with an orientation (unit quaternion). Returns the attestation id."""
        params = {}
        for axis, value in zip(AXES, (x, y, z)):
            params[f"{axis}-min"], params[f"{axis}-max"] = _range(axis, value)
        if orientation is not None:
            params.update(zip(("qw", "qx", "qy", "qz"), _quaternion(orientation)))
        return self.attest(world, "positioned-in", {"positioned": thing, "frame": frame}, params=params, **attest)

    def relate_frames(self, world, parent, child, translation, rotation=(1.0, 0.0, 0.0, 0.0), **attest):
        """Attest frame-transform(parent, child): the child's origin is at `translation` (metres) in the parent and its
        axes are rotated by `rotation` (unit quaternion). Returns the attestation id."""
        if parent == child:
            raise ValueError("a frame-transform relates two different frames")
        tx, ty, tz = (float(c) for c in translation)
        if not all(math.isfinite(c) for c in (tx, ty, tz)):
            raise ValueError(f"translation must be finite, got {translation!r}")
        qw, qx, qy, qz = _quaternion(rotation)
        return self.attest(world, "frame-transform", {"parent": parent, "child": child},
                           params={"tx": tx, "ty": ty, "tz": tz, "qw": qw, "qx": qx, "qy": qy, "qz": qz}, **attest)

    def anchor_frame(self, world, frame, anchor, **attest):
        """Attest that `frame` is attached to the particular `anchor` (one anchor at a time: a functional constraint)."""
        return self.attest(world, "anchored-to", {"frame": frame, "anchor": anchor}, **attest)

    # ---- reading ---------------------------------------------------------------------------------------------------
    def _facts(self, world, subject, t, type, as_of, perspective, established=False):
        """facts_about entries of `type` (established and disputed; established True: established only)."""
        return [f for f in self.facts_about(world, subject, t, as_of, perspective) if self.is_a(f["type"], type)
                and (not established or f["judgement"] == "established")]

    def poses(self, world, thing, t, as_of=None, perspective=SYSTEM):
        """The thing's positions that hold at t, one per frame statement: frame, per-axis (lower, upper), orientation,
        status and supporting attestations. Several positions in one frame are all listed, each with its own status:
        a position in conflict with another (the positioned-in slot, A2) or disputed by an accepted denial (DI-1) is
        DISPUTED, with its rivals in `conflicts`."""
        # DI-24 (ID-8; CC-21): the thing is selected with its identity class under the perspective: a position stated
        # under any established name of it is its position. ID-5 pairs (a disputed same-as) are not merged.
        out = []
        me = set(self.identity(world, as_of, perspective, ids=[thing]).members(thing))
        for f in self._facts(world, thing, t, "positioned-in", as_of, perspective):
            if not me & set(f["roles"].get("positioned", [])):
                continue
            p = f["params"]
            out.append({"frame": f["roles"]["frame"][0],
                        **{axis: (p[f"{axis}-min"], p[f"{axis}-max"]) for axis in AXES},
                        "orientation": tuple(p[k] for k in ("qw", "qx", "qy", "qz")) if "qw" in p else None,
                        "status": f["status"], "support": f["support"], "conflicts": f["conflicts"],
                        "support_status": f["support_status"],
                        # DI-29 29-D (D-PO-2; additive): the deciding accepted attestations on each side, as
                        # facts_about's `assertions` and `denials` (DI-1), in the {for, against} form of DI-27
                        "sides": {"for": f["assertions"], "against": f["denials"]}})
        return sorted(out, key=lambda e: e["frame"])

    def frame_info(self, world, frame, t, as_of=None, perspective=SYSTEM):
        """What is known about a spatial frame at t: its name, what it is attached to, its transforms to parent and
        child frames (as stored: translation and rotation), and the things positioned in it."""
        facts = self.facts_about(world, frame, t, as_of, perspective)
        info = {"frame": frame, "name": self.names([frame]).get(frame), "anchored_to": [], "parents": [],
                "children": [], "positioned": []}
        for f in facts:
            roles, p = f["roles"], f["params"]
            # DI-29 29-D (D-FI-1; additive): each anchor, transform and positioned thing cites its support and its
            # dispute sides ({for, against}: facts_about's assertions and denials)
            sides = {"for": f["assertions"], "against": f["denials"]}
            if self.is_a(f["type"], "anchored-to"):
                info["anchored_to"] += [{"anchor": a, "status": f["status"], "support": f["support"], "sides": sides}
                                        for a in roles["anchor"]]
            elif self.is_a(f["type"], "frame-transform"):
                link = {"translation": (p["tx"], p["ty"], p["tz"]), "rotation": (p["qw"], p["qx"], p["qy"], p["qz"]),
                        "status": f["status"], "support": f["support"], "sides": sides}
                if frame in roles["child"]:
                    info["parents"].append({"parent": roles["parent"][0], **link})
                else:
                    info["children"].append({"child": roles["child"][0], **link})
            elif self.is_a(f["type"], "positioned-in"):
                info["positioned"] += roles["positioned"]
                info.setdefault("positions", []).extend(
                    {"thing": x, "status": f["status"], "support": f["support"], "sides": sides}
                    for x in roles["positioned"])
        info["positioned"] = sorted(set(info["positioned"]))
        info["positions"] = sorted(info.get("positions", []), key=lambda e: (e["thing"], e["support"]))
        return info

    def composition(self, world, whole, t, as_of=None, perspective=SYSTEM):
        """The part-of tree under `whole` at t: {"id", "parts": [subtrees], "not_traversed"} from the direct parts
        established at t. `not_traversed`: direct parts whose part-of content is disputed at t, each with its status,
        support, assertions, denials and conflicts; they are not expanded (choice B, LABS-1.038)."""
        def tree(node, seen):
            facts = [f for f in self._facts(world, node, t, "part-of", as_of, perspective)
                     if node in f["roles"].get("whole", [])]
            direct = sorted(x for f in facts if f["judgement"] == "established" for x in f["roles"]["part"])
            held = [{"id": x, **_disputed(f)} for f in facts if f["judgement"] != "established" for x in f["roles"]["part"]]
            return {"id": node, "parts": [tree(p, seen | {p}) for p in direct if p not in seen],
                    "not_traversed": sorted(held, key=lambda h: h["id"])}
        return tree(whole, {whole})

    def contents(self, world, place, t, as_of=None, perspective=SYSTEM):
        """What a place contains at t: things located at it, and places that are part of it (with their contents)."""
        located = self.value_at(world, "located-at", place, t, as_of, perspective, key_role="place",
                                value_role="located")
        facts = [f for f in self._facts(world, place, t, "part-of", as_of, perspective)
                 if place in f["roles"].get("whole", [])]
        subplaces = sorted(x for f in facts if f["judgement"] == "established" for x in f["roles"]["part"])
        held = [{"id": x, **_disputed(f)} for f in facts if f["judgement"] != "established" for x in f["roles"]["part"]]
        return {"place": place, "located": list(located.values), "status": located.status.value,
                "places": [self.contents(world, p, t, as_of, perspective) for p in subplaces],
                "not_traversed": sorted(held, key=lambda h: h["id"])}

    def materials(self, world, thing, t, as_of=None, perspective=SYSTEM, material="material", report=False):
        """The material categories the thing is classified under at t: classes that are themselves classified as
        `material` (decision D-A1-1), both classifications established. Materials are categories, not types.
        report True: {"materials": the same ids, "disputed": classes reached through a disputed classification,
        each with the classification that is disputed}."""
        facts = [f for f in self._facts(world, thing, t, "classified-as", as_of, perspective)
                 if thing in f["roles"].get("classified", [])]
        out, disputed = [], []
        for c in sorted({c for f in facts for c in f["roles"]["class"]}):
            own = [f for f in facts if c in f["roles"]["class"]]
            marks = [f for f in self._facts(world, c, t, "classified-as", as_of, perspective)
                     if c in f["roles"].get("classified", []) and material in f["roles"]["class"]]
            if not marks:
                continue
            if any(f["judgement"] == "established" for f in own) and any(f["judgement"] == "established" for f in marks):
                out.append(c)
            else:
                bad = [f for f in own + marks if f["judgement"] != "established"]
                disputed.append({"material": c, "disputed": [{"type": f["type"], "roles": f["roles"], **_disputed(f)}
                                                             for f in bad]})
        return {"materials": out, "disputed": disputed} if report else out

    def names(self, ids):
        """{id: name} for identified things (a convenience for readable output)."""
        from . import typeql as q
        from .model import READ
        out = {}
        with self._reading() as tx:
            for i in sorted(set(as_ids(ids))):
                rows = q.rows(tx, "match $x has wm-id == $id, has name $n;", {"id": i})
                if rows:
                    out[i] = q.opt(rows[0], "n")
        return out

    # ---- A2: frame chains and derived positions ------------------------------------------------------------------
    def _frame_edges(self, world, t, as_of, perspective, with_attestations=False):
        """The frame-transform contents judged for the perspective at t, as graph edges. Holding contents are usable;
        polarity-disputed ones are kept and marked, so any chain through them is DISPUTED."""
        if self.selective:
            atts = self._load(world, as_of, types=["frame-transform"], at=t, perspective=perspective)
        else:
            atts = {k: a for k, a in self.visible(world, as_of, perspective).items() if self.is_a(a.ctype, "frame-transform")}
        from .judgement import Judgement
        edges = []
        # The canonical judgement, with the frame-transform slot applied (Q5): two accepted different transforms
        # for one frame pair are disputed edges. No same-as identity, by design: same-as relates particulars only, so
        # frames cannot be declared the same (increment B point 6; identity design: frame chains unchanged).
        for cls, r in self._records(list(atts.values()), Identity([], perspective, as_of), t, perspective, as_of,
                                    world=world).items():
            if r.judgement not in (Judgement.ESTABLISHED, Judgement.DISPUTED):
                continue
            roles, p = dict(cls[1]), dict(cls[2])
            edges.append({"parent": roles["parent"][0], "child": roles["child"][0],
                          "transform": Transform((p["qw"], p["qx"], p["qy"], p["qz"]), (p["tx"], p["ty"], p["tz"])),
                          "support": r.support_ids, "disputed": r.judgement is Judgement.DISPUTED,
                          # DI-29 29-D (additive): the deciding accepted attestations on each side of the transform
                          "sides": {"for": r.assertion_ids, "against": r.denial_ids}})
        edges = sorted(edges, key=lambda e: (e["parent"], e["child"], e["support"]))
        return (edges, list(atts.values())) if with_attestations else edges

    @staticmethod
    def _search(edges, source, target, limit):
        """Breadth-first search of the frame graph from `source` (each edge usable forward, child -> parent, or
        inverse). No hop limit; each frame is reached once, so cycles terminate. Returns the composed transform from
        `source` to every reached frame (along shortest chains), the predecessor of each, and the search metadata.
        `limit` bounds the number of edge examinations; reaching it marks the search truncated."""
        adj = {}
        for i, e in enumerate(edges):
            adj.setdefault(e["child"], []).append((i, e["parent"], "forward"))
            adj.setdefault(e["parent"], []).append((i, e["child"], "inverse"))
        pot, pred, queue, examined, truncated = {source: Transform()}, {source: None}, [source], 0, False
        while queue and not truncated:
            frame = queue.pop(0)
            for i, nxt, direction in adj.get(frame, ()):
                examined += 1
                if examined > limit:
                    truncated = True
                    break
                if nxt in pot:
                    continue
                step = edges[i]["transform"] if direction == "forward" else edges[i]["transform"].inverse()
                pot[nxt], pred[nxt] = step.then(pot[frame]), (frame, i, direction)
                queue.append(nxt)
        return pot, pred, adj, {"complete": not truncated, "truncated": truncated, "limit": limit,
                                "edges_examined": min(examined, limit), "frames_reached": len(pot),
                                "edges_in_graph": len(edges)}

    @staticmethod
    def _blocks(nodes, adj):
        """Biconnected components (as sets of edge ids) of the multigraph restricted to `nodes`, by an iterative
        Tarjan search. Parallel edges between two frames form one block (a cycle of length 2)."""
        index, low, blocks, estack, counter = {}, {}, [], [], 0
        for root in sorted(nodes):
            if root in index:
                continue
            index[root] = low[root] = counter
            counter += 1
            stack = [(root, None, iter(adj.get(root, ())))]
            while stack:
                v, via, it = stack[-1]
                for eid, w, _ in it:
                    if eid == via or w not in nodes:
                        continue
                    if w not in index:
                        estack.append(eid)
                        index[w] = low[w] = counter
                        counter += 1
                        stack.append((w, eid, iter(adj.get(w, ()))))
                        break
                    if index[w] < index[v]:                      # a back edge (or a parallel edge), once
                        estack.append(eid)
                        low[v] = min(low[v], index[w])
                else:
                    stack.pop()
                    if stack:
                        u = stack[-1][0]
                        low[u] = min(low[u], low[v])
                        if low[v] >= index[u]:
                            block = set()
                            while True:
                                e = estack.pop()
                                block.add(e)
                                if e == via:
                                    break
                            blocks.append(block)
        return blocks

    @staticmethod
    def _relevant_edges(edges, blocks, source, target):
        """The edges that lie on at least one simple chain from source to target: the blocks on the path between
        them in the block-cut tree (a standard property of biconnected components)."""
        members = [{edges[e]["parent"] for e in b} | {edges[e]["child"] for e in b} for b in blocks]
        tree = {}
        for i, vs in enumerate(members):
            for v in vs:
                tree.setdefault(("v", v), []).append(("b", i))
                tree.setdefault(("b", i), []).append(("v", v))
        start, goal = ("v", source), ("v", target)
        back, queue = {start: None}, [start]
        while queue:
            n = queue.pop(0)
            if n == goal:
                break
            for m in tree.get(n, ()):
                if m not in back:
                    back[m] = n
                    queue.append(m)
        relevant, n = set(), goal
        while n is not None and n in back:
            if n[0] == "b":
                relevant |= blocks[n[1]]
            n = back[n]
        return relevant

    @staticmethod
    def _describe(edges, steps):
        out = []
        for frame, i, direction in steps:
            e = edges[i]
            out.append({"parent": e["parent"], "child": e["child"], "direction": direction,
                        "translation": e["transform"].t, "rotation": e["transform"].q, "support": e["support"],
                        "disputed": e["disputed"],
                        # .get: callers may pass edges without sides (the resolver's pre-DI-29 input)
                        "sides": e.get("sides")})
        return out

    def _resolve(self, edges, source, target, limit=None):
        """Resolve how `source` coordinates map into `target` (plan 9.6, corrected in LABS-1.008).

        Completed search, no chain: UNKNOWN, search complete. Search truncated before reaching the target: UNKNOWN,
        search truncated (never a silent "no chain"). Target reached: the shortest chain gives the transform, and
        every edge on any simple source-target chain is checked against the composed transforms: all simple chains
        agree exactly when every such edge is consistent (within 1e-9 m and the angular tolerance). An inconsistent
        edge makes the answer DISPUTED with no transform chosen; a disputed transform on any such chain likewise.
        A truncated search that reached the target returns the shortest chain's transform as an unverified
        candidate: status UNKNOWN, `verified: False` (LABS-1.009), unless that chain contains a disputed transform:
        then DISPUTED with no transform, still `verified: False` (DI-25, SD-SPA-3)."""
        limit = MAX_EDGE_VISITS if limit is None else limit
        if source == target:
            return {"transform": Transform(), "status": None, "chain": [], "frames": [source], "reason": None,
                    "search": {"complete": True, "truncated": False, "limit": limit, "edges_examined": 0,
                               "frames_reached": 1, "edges_in_graph": len(edges), "hops": 0, "cycle": False,
                               "relevant_edges": 0, "verified": True, "inconsistent": [], "disputed": []}}
        pot, pred, adj, search = self._search(edges, source, target, limit)
        if target not in pot:
            reason = (f"search truncated after {search['edges_examined']} edge examinations (limit {limit}) without "
                      f"reaching {target}" if search["truncated"] else f"no frame chain from {source} to {target}")
            return {"transform": None, "status": Status.UNKNOWN, "chain": [], "frames": [], "reason": reason,
                    "search": {**search, "hops": None, "cycle": None, "relevant_edges": None, "verified": False,
                               "inconsistent": [], "disputed": []}}
        steps, n = [], target
        while pred[n] is not None:
            prev, i, direction = pred[n]
            steps.append((prev, i, direction))
            n = prev
        steps.reverse()
        frames = [source] + [edges[i]["parent"] if d == "forward" else edges[i]["child"] for _, i, d in steps]
        chain = self._describe(edges, steps)
        info = {**search, "hops": len(steps), "cycle": None, "relevant_edges": None, "verified": False,
                "inconsistent": [], "disputed": []}
        if search["truncated"]:      # a candidate only: not authoritative until every route is checked (LABS-1.009)
            # DI-29 29-F: only the reached chain was checked, so only its disputed transforms are listed
            info["disputed"] = [{"parent": edges[i]["parent"], "child": edges[i]["child"],
                                 "support": edges[i]["support"], "sides": edges[i].get("sides"), "on_chain": True}
                                for _, i, _ in steps if edges[i]["disputed"]]
            if any(edges[i]["disputed"] for _, i, _ in steps):
                # DI-25 C2 (SD-SPA-3): a disputed transform on the reached chain is an established dispute whatever
                # the unchecked routes say, so truncation must not turn it into a usable (if unverified) transform
                return {"transform": None, "status": Status.DISPUTED, "chain": chain, "frames": frames,
                        "reason": "a transform on a chain is disputed", "search": info}
            return {"transform": pot[target], "status": Status.UNKNOWN, "chain": chain, "frames": frames,
                    "reason": "verification incomplete: search truncated, other chains were not checked for agreement",
                    "search": info}
        relevant = self._relevant_edges(edges, self._blocks(set(pot), adj), source, target)
        bad = []
        for i in sorted(relevant):
            e = edges[i]
            expected = e["transform"].then(pot[e["child"]])            # source -> child -> parent
            if not expected.close_to(pot[e["parent"]], angle_tol=CHAIN_TOLERANCE):
                dt, da = expected.gap(pot[e["parent"]])
                bad.append({"parent": e["parent"], "child": e["child"], "support": e["support"],
                            "translation_gap_m": dt, "angle_gap_rad": da})
        info.update({"cycle": len(relevant) > len(steps), "relevant_edges": len(relevant), "verified": True,
                     "inconsistent": bad,
                     # DI-29 29-F (D-TB-3; additive): every disputed transform on any simple source-target chain,
                     # on the shortest chain or off it, with its support and dispute sides
                     "disputed": [{"parent": edges[i]["parent"], "child": edges[i]["child"],
                                   "support": edges[i]["support"], "sides": edges[i].get("sides"),
                                   "on_chain": any(i == j for _, j, _ in steps)}
                                  for i in sorted(relevant) if edges[i]["disputed"]]})
        if bad:
            return {"transform": None, "status": Status.DISPUTED, "chain": chain, "frames": frames,
                    "reason": "chains disagree (ambiguous frame relationships)", "search": info}
        if any(edges[i]["disputed"] for i in relevant):
            return {"transform": None, "status": Status.DISPUTED, "chain": chain, "frames": frames,
                    "reason": "a transform on a chain is disputed", "search": info}
        return {"transform": pot[target], "status": Status.INFERRED, "chain": chain, "frames": frames, "reason": None,
                "search": info}

    def _with_visible_records(self, world, frames, as_of, perspective, type=None):
        """The ids among `frames` that play a role in some attestation (of `type`, if given) visible in `world` at
        `as_of`, whatever its valid time or acceptance (contracts 0.2, 0.3: NOT_YET_KNOWN means nothing relevant is
        recorded or visible). Visibility follows the world lineage and knowledge time; the perspective decides
        acceptance, not visibility."""
        if self.selective:
            atts = self._load(world, as_of, types=[type] if type else None, subjects=sorted(set(frames)),
                              perspective=perspective)
        else:
            atts = self.visible(world, as_of, perspective)
        return {f for a in atts.values() if type is None or self.is_a(a.ctype, type)
                for ids in a.roles.values() for f in ids if f in frames}

    def transform_between(self, world, source, target, t, as_of=None, perspective=SYSTEM, limit=None):
        """How `source` frame coordinates map into `target` at t: {"status", "transform" (q, t) or None, "chain" (the
        shortest chain, each step with its direction and supporting attestations), "frames", "reason", "search",
        "rule", "basis", "chain_tolerance"}.
        INFERRED from the transforms that hold for the perspective; DISPUTED when chains disagree or use a disputed
        transform (no transform is chosen); UNKNOWN when no chain exists although a frame-transform involving either
        frame is visible, or when the search was truncated (see `search`; a truncated search that reached the target
        returns its transform as an unverified candidate, or DISPUTED with no transform when the chain it reached has
        a disputed transform: DI-25, SD-SPA-3); NOT_YET_KNOWN when a completed search found no chain and no
        frame-transform involving either frame is visible at `as_of` (SD-SPA-2, K4).
        A frame mapped into itself (DI-32/DI-38, SD-SPA-2): when the id names a frame with a record visible in the
        world at `as_of`, the identity transform by a declared mathematical convention, INFERRED, `basis`
        {"convention": "frame-identity"}, no rule, no chain and no supporting attestation; otherwise NOT_YET_KNOWN with
        no transform (the frame-transform rule never applies to a frame and itself, so `rule` is None in both cases).
        An id naming a stored thing that is not a frame is refused (a P-5 precondition).
        `chain_tolerance` is the fixed angular tolerance (rad) at which chains must agree (SD-SPA-1)."""
        edges, atts = self._frame_edges(world, t, as_of, perspective, with_attestations=True)
        r = self._resolve(edges, source, target, limit)
        # DI-29 29-F (D-TB-7, v0.2 6.2; additive): unreviewed frame-transform attestations by others that bear on the
        # answer (relating the source, the target or any frame the search reached), as alternatives: never edges,
        # never support
        reached = set(r["frames"]) | {source, target} | set(self._search(edges, source, target, r["search"]["limit"])[0])
        bearing = [a for a in atts if self.is_a(a.ctype, "frame-transform")
                   and reached & {x for role in ("parent", "child") for x in a.roles.get(role, [])}]
        out = {"source": source, "target": target, "rule": RULE, **r, "basis": None,
               "chain_tolerance": CHAIN_TOLERANCE, "alternatives": list(self._alternatives(bearing, t, perspective,
                                                                                           as_of))}
        if source == target:
            with self._reading() as tx:
                try:
                    kind = self._kinds_of(tx, [source]).get(source)
                except ValueError:                          # no stored thing has this id: an absent frame
                    kind = None
            if kind is not None and not self.is_a(kind, "spatial-frame"):
                raise ValueError(f"{source!r} is not a spatial frame (a P-5 precondition of transform_between)")
            if kind is not None and self._with_visible_records(world, [source], as_of, perspective):
                # K1-K2, K6: a declared convention, not an evidence-derived inference: no derivation, no premises
                return {**out, "status": Status.INFERRED, "rule": None, "basis": dict(IDENTITY_BASIS)}
            # K3: an absent frame, or one with no visible record, has no identity transform
            return {**out, "status": Status.NOT_YET_KNOWN, "transform": None, "frames": [], "rule": None,
                    "reason": f"no record involving {source} is visible"}
        if r["transform"] is None and r["status"] == Status.UNKNOWN and not r["chain"] and r["search"]["complete"] \
                and not self._with_visible_records(world, [source, target], as_of, perspective, "frame-transform"):
            # K4: a completed search, no chain, and nothing relevant recorded; never applied to a truncated search
            return {**out, "status": Status.NOT_YET_KNOWN,
                    "reason": f"no frame-transform involving {source} or {target} is visible"}
        return out

    def where(self, world, thing, frame, t, as_of=None, perspective=SYSTEM, angle_tolerance=ANGLE_TOLERANCE,
              limit=None):
        """The thing's position in `frame` at t, judged (A2, LABS-1.008). Every position statement that holds for the
        perspective is a candidate: stated in `frame` (direct), or mapped into it through the shortest frame chain
        (derived, INFERRED, citing the position and every transform). Candidates are compared, never merged:
        overlapping ranges can both be true (compatible), disjoint ranges conflict, and orientations conflict when
        their angular separation exceeds `angle_tolerance` (policy, default 1e-9 rad). A statement whose frame cannot
        be related to `frame` is listed as incomparable, with the search metadata saying whether the search completed
        or was truncated. Where chains disagree, the candidate has no position (none is chosen) and is DISPUTED.
        A derived candidate from a position disputed by an accepted denial is DISPUTED whatever its chain, keeps its
        mapped coordinates as a conditional computation and presents no derivation (`rule` None); such a candidate,
        or a truncated search through a disputed transform, makes the answer DISPUTED (DI-25, D-25-1).
        The `judgement` label describes geometry only (SD-SPA-4, K7): `conflicting` on a verified conflict;
        `compatible` only when every candidate has a position and a verified search, no statement is incomparable and
        every pair was compared and agrees; otherwise None; `single` and None are the conventions for one or no
        candidate. A premise-disputed candidate with mapped coordinates takes part in the comparison (D-32-2), but no
        label changes any status: geometric agreement never makes a disputed candidate or answer established.
        `chain_tolerance` is the fixed angular tolerance (rad) at which frame chains must agree (SD-SPA-1)."""
        # DI-24 (ID-8; CC-21): the thing is selected with its identity class under the perspective, as in `poses`.
        atts, ident = self._view(world, as_of, perspective, "positioned-in", [thing])
        me = set(ident.members(thing))
        about = [a for a in atts.values() if self.is_a(a.ctype, "positioned-in")
                 and me & set(a.roles.get("positioned", []))]
        alternatives = self._alternatives(about, t, perspective, as_of)
        poses = self.poses(world, thing, t, as_of, perspective)
        edges = self._frame_edges(world, t, as_of, perspective) if any(p["frame"] != frame for p in poses) else []
        candidates, incomparable = [], []
        for p in poses:
            box = {a: p[a] for a in AXES}
            r = self._resolve(edges, p["frame"], frame, limit)
            if r["transform"] is None and r["status"] == Status.UNKNOWN:
                incomparable.append({"frame": p["frame"], "support": p["support"], "reason": r["reason"],
                                     "search": r["search"]})
                continue
            direct, total = p["frame"] == frame, r["transform"]
            # DI-25 C1 (v0.2 E6; contracts 0.7, WH-22; D-25-1 option A): a position disputed by an accepted denial is
            # an inadmissible premise. Mapped through a chain it stays a conditional computation: DISPUTED whatever
            # the chain's status, its coordinates kept, and no frame-transform/v1 derivation presented. As for direct
            # candidates, the position's own support status decides (rival positions are compared below, D-A2-7).
            premise_disputed = not direct and p["support_status"] == Status.DISPUTED
            mapped = map_box(total, box) if total is not None else {a: None for a in AXES}
            candidates.append({
                **mapped,
                "orientation": qmul(total.q, p["orientation"]) if p["orientation"] and total is not None else
                (p["orientation"] if direct else None),
                # where() judges conflicts between candidates itself, under the question's angle tolerance (D-A2-7),
                # so a direct candidate carries its own support's status, not the default-tolerance conflict status
                "status": p["support_status"] if direct else Status.DISPUTED if premise_disputed else r["status"],
                "stated_in": p["frame"], "stated": box,
                "orientation_stated": p["orientation"], "position_support": p["support"], "direct": direct,
                # DI-29 29-D (DX-13 for space, D-25-3; additive): the position's dispute sides; each chain step
                # carries its transform's sides (`chain[*].sides`)
                "position_sides": p["sides"],
                "rule": None if direct or premise_disputed else RULE, "chain": r["chain"],
                "reason": r["reason"] or ("the position premise is disputed" if premise_disputed else None),
                "search": r["search"],
                "verified": r["search"]["verified"]})
        details = []
        for i, a in enumerate(candidates):
            for j, b in enumerate(candidates):
                if i >= j or a["x"] is None or b["x"] is None:
                    continue
                unverified = not (a["verified"] and b["verified"])
                if not boxes_overlap(a, b):
                    details.append({"pair": (i, j), "kind": "disjoint ranges", "unverified": unverified})
                elif a["orientation"] and b["orientation"]:
                    sep = angular_separation(a["orientation"], b["orientation"])
                    if sep > angle_tolerance:
                        details.append({"pair": (i, j), "kind": "orientations differ", "separation_rad": sep,
                                        "tolerance_rad": angle_tolerance, "unverified": unverified})
        # Only verified candidates decide (LABS-1.009): an unverified one (truncated search) can neither create a
        # conflict nor support an authoritative answer; it keeps the whole answer UNKNOWN unless a verified conflict.
        # A DISPUTED candidate is an established dispute even when its search was truncated (DI-25: a disputed
        # position premise, or a disputed transform on the reached chain, SD-SPA-3), so truncation never hides it.
        conflicts = [d["pair"] for d in details if not d["unverified"]]
        verified = all(c["verified"] for c in candidates) and not any(i["search"]["truncated"] for i in incomparable)
        reason = None if verified else "verification incomplete: a frame search was truncated by its resource limit"
        if conflicts or any(c["status"] == Status.DISPUTED for c in candidates):
            status = Status.DISPUTED
        elif not verified:
            status = Status.UNKNOWN
        elif candidates:
            direct = {c["status"] for c in candidates if c["direct"]}
            status = next((s for s in (Status.STIPULATED, Status.ASSERTED, Status.INFERRED) if s in direct),
                          Status.INFERRED)
        else:
            status = Status.UNKNOWN if about else Status.NOT_YET_KNOWN
        # K7 (SD-SPA-4): a label from compared pairs only; an unverified, position-less or incomparable statement
        # leaves the pairs not all compared, so it can never yield `compatible`
        compared = all(c["x"] is not None and c["verified"] for c in candidates) and not incomparable
        judgement = ("conflicting" if conflicts else None if not candidates else "single" if len(candidates) == 1 else
                     "compatible" if compared and not details else None)
        return {"thing": thing, "frame": frame, "status": status, "candidates": candidates, "conflicts": conflicts,
                "conflict_details": details, "angle_tolerance": angle_tolerance, "verified": verified, "reason": reason,
                "judgement": judgement, "incomparable": incomparable, "alternatives": alternatives,
                "chain_tolerance": CHAIN_TOLERANCE}

    def frames_linked_in_database(self, world, frame):
        """Frames connected to `frame` by frame-transform records attested in `world`, by the TypeDB function
        frames_linked (records only: time, acceptance and perspective ignored; inspection, like parts_in)."""
        from . import typeql as q
        from .model import READ
        with self._reading() as tx:
            return sorted({q.opt(r, "id") for r in q.rows(tx, """match $f isa spatial-frame, has wm-id == $frame;
                $w isa world, has wm-id == $world; let $g in frames_linked($f, $w); $g has wm-id $id;""",
                {"frame": frame, "world": world})} - {frame})

