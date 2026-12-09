#!/usr/bin/env python3
"""search.py · the adaptive search loop (trilha-stage3, 2026-11-04).

Edson's direction (11-04): three variables searched together, an adaptive loop (try, read the result,
choose the next), and a live view of it on the page.

  1. PLACEMENT: whole components (pins + 3D body) moved and turned. Anchors never move (placement.json
     `fixed` + envelope.json `fixed` anchors), and neither do the `still` parts (default: the hub parts
     that carry the bridges, i.e. the motor-cable entries). Bodies never overlap and keep 0.5 mm: every
     proposal goes through envelope.py (layout_problems, the same gate as /place) BEFORE it is routed.
  2. PIN SWAPS on a part whose card says which pins are interchangeable (card.json
     "interchangeable": {"groups": [{"pins": [...]}]}, the XIAO's D0..D10). The board may narrow or forbid
     it (search.json "swap": false, or {"U1": [[pins]]}).
  3. BRIDGES: the wire links between two hub parts (search.json "links": [{"parts": [A, B], "slots":
     [I1..I8]}]): slot k on A is wired to slot k on B. A slot permutation moves a signal's link to another
     slot on both hubs at once; "unbridge" drops a link and asks the copper to join the two halves
     instead (fewer bridges, ideally zero).

  4. (2026-11-05) the gate also keeps pad rings 0.5 mm from the board edge (verify.check_board) and honours search.json
     "regions": {"CAP_L": {"x": [-70, -3]}} (a part's pivot must stay inside the box). Cable outputs (library/cable-output)
     are ordinary components here: their cap size comes from the footprint, so they move, turn and clear bodies like any part.

Netlist edits never touch the .tsx or circuit.json: they patch an IN-MEMORY copy of circuit.json (the
source_traces are rewritten, the way scratchpad/fasteval/fast.py did it) and netmap's union-find derives
the nets from that. Moves stay trilha moves {name: [dx, dy, rot]}, applied by netmap.apply_moves inside
fastghost (the one geometry), so a winner drops straight into board.handroute.

The loop: N worker processes (cores - 2, niced), each a climber. A worker routes its state with fastroute
(multi-start, one thread), reads the UNROUTED pairs (which nets, which islands of pads) and biases its next
proposal toward them: swap a swappable pin of that net, move its slot, move the part that owns an island
toward the other island, or push aside a body that lies between the two islands. Restarts after a stale
run; a new best is re-routed with the tool's own settings (all threads) before it counts. It stops at 0
jumpers or at the time budget. Objective: fewest jumpers, then least copper (a 2 % band is a tie), then
fewest bridges.

    python3 search.py run job.json          # what server.py starts (status.json beside job.json)
    python3 search.py once job.json         # one evaluation of the job's start, printed

job.json = {"circuit", "drawing": {moves, board, faces}, "glb", "envelope", "faces", "placement": {...},
            "conf": {... search.json ...}, "minutes", "workers", "start": "drawing"|"random", "seed"}
"""
import copy
import json
import math
import os
import random
import re
import signal
import sys
import tempfile
import time
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netmap      # noqa: E402
import fastghost   # noqa: E402

R4 = (0, 90, 180, 270)
GRID = 0.5                 # every move lands on a 0.5 mm grid
TIE = 0.02                 # copper within 2 % = a tie (then the bridges decide)
# search.json "objective" (stage5, 2026-11-04): the order better() ranks by.
#   "jumpers-copper-bridges" (default, the old order) or "jumpers-bridges-copper" (fewest bridge wires first)
OBJECTIVES = ("jumpers-copper-bridges", "jumpers-bridges-copper")
OBJECTIVE = OBJECTIVES[0]


def set_objective(conf):
    global OBJECTIVE
    ob = (conf or {}).get("objective") or OBJECTIVES[0]
    if ob not in OBJECTIVES:
        raise ValueError("search.json objective: %r (one of %s)" % (ob, ", ".join(OBJECTIVES)))
    OBJECTIVE = ob
    return ob


# ------------------------------------------------------------------ configuration

def read_conf(cj_path, proj_dir=None):
    """search.json beside circuit.json, else in the project folder; {} without one"""
    for d in (os.path.dirname(cj_path), proj_dir):
        if d:
            f = os.path.join(d, "search.json")
            if os.path.exists(f):
                return json.load(open(f))
    return {}


# ------------------------------------------------------------------ the netlist, as edits on a copy

class Netlist:
    """the circuit's ports and traces, and the rewrite that gives a pin permutation or a dropped bridge.
    A port is named "COMP.label" by its source_port name (U1.D10, HL.I3)."""

    def __init__(self, cj):
        by = lambda t: [e for e in cj if e.get("type") == t]
        self.comp = {c["source_component_id"]: c.get("name", "?") for c in by("source_component")}
        self.port = {}                  # spid -> "COMP.name"
        self.spid = {}                  # "COMP.name" and "COMP.hint" -> spid
        for p in by("source_port"):
            cn = self.comp.get(p["source_component_id"], "?")
            key = "%s.%s" % (cn, p["name"])
            self.port[p["source_port_id"]] = key
            self.spid[key] = p["source_port_id"]
        for p in by("source_port"):     # hints second: a name always wins over another port's hint
            cn = self.comp.get(p["source_component_id"], "?")
            for h in p.get("port_hints") or []:
                self.spid.setdefault("%s.%s" % (cn, h), p["source_port_id"])
        self.net_name = {n["source_net_id"]: n.get("name") for n in by("source_net")}
        self.traces = by("source_trace")
        # base nets (role ports): union-find over the traces, labelled by the named net or the first port
        par = {}

        def f(a):
            par.setdefault(a, a)
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for t in self.traces:
            ids = [("p", i) for i in t.get("connected_source_port_ids") or []] + \
                  [("n", i) for i in t.get("connected_source_net_ids") or []]
            for a in ids[1:]:
                par[f(ids[0])] = f(a)
            if ids:
                f(ids[0])
        groups = {}
        for k in list(par):
            groups.setdefault(f(k), []).append(k)
        self.net_of = {}                # spid -> label (only connected ports)
        self.members = {}               # label -> [spid] (role ports)
        self.net_id = {}                # label -> source_net_id if named
        for root, ks in groups.items():
            named = sorted(self.net_name.get(i) or i for t, i in ks if t == "n")
            ports = sorted(self.port.get(i, i) for t, i in ks if t == "p")
            lab = named[0] if named else (ports[0] if ports else "?")
            nid = next((i for t, i in ks if t == "n"), None)
            if nid:
                self.net_id[lab] = nid
            self.members[lab] = [self.spid[p] for p in ports if p in self.spid]
            for t, i in ks:
                if t == "p":
                    self.net_of[i] = lab

    def key(self, comp, label):
        return self.spid.get("%s.%s" % (comp, label))

    def name(self, spid):
        return self.port.get(spid, spid)

    def patched(self, cj, pins=None, dropped=()):
        """-> a new circuit.json list: every source_trace rewritten for the permutation `pins` ({physical
        "COMP.pin": role "COMP.pin"}, the role's connections now land on the physical pin) and the dropped
        bridges (a list of (spidA, spidB): their traces go, and one trace joins the two nets instead)."""
        pins = pins or {}
        phys_of_role = {}
        for ph, ro in pins.items():
            a, b = self.spid.get(ph), self.spid.get(ro)
            if a is None or b is None:
                raise ValueError("unknown pin in permutation: %s <- %s" % (ph, ro))
            phys_of_role[b] = a
        gone = {s for pair in dropped for s in pair}
        out = [e for e in cj if e.get("type") != "source_trace"]
        n = 0
        for t in self.traces:
            ps = [p for p in t.get("connected_source_port_ids") or []]
            ns = list(t.get("connected_source_net_ids") or [])
            if any(p in gone for p in ps):
                continue                # this end of the link is cut: the trace goes with it
            ps = [phys_of_role.get(p, p) for p in ps]
            if len(ps) + len(ns) < 2:
                continue
            e = copy.deepcopy(t)
            e["connected_source_port_ids"], e["connected_source_net_ids"] = ps, ns
            e["source_trace_id"] = "source_trace_%d" % n
            n += 1
            out.append(e)
        for a, b in dropped:            # the two halves of the link joined in copper instead
            ends = []
            for s in (a, b):
                lab = self.net_of.get(s)
                if lab is None:
                    continue
                if lab in self.net_id:
                    ends.append(("n", self.net_id[lab]))
                else:
                    rest = [p for p in self.members.get(lab, []) if p not in gone]
                    if rest:
                        ends.append(("p", phys_of_role.get(rest[0], rest[0])))
            if len(ends) == 2:
                out.append({"type": "source_trace", "source_trace_id": "source_trace_%d" % n,
                            "connected_source_port_ids": [i for t_, i in ends if t_ == "p"],
                            "connected_source_net_ids": [i for t_, i in ends if t_ == "n"],
                            "display_name": "unbridged %s" % "/".join(self.name(s) for s in (a, b))})
                n += 1
        return out


# ------------------------------------------------------------------ the problem

class Problem:
    """one board, its variables and its gate. Built from a job dict (server.py writes it)."""

    def __init__(self, job):
        import envelope            # shapely: the venv
        self.job = job
        self.cj_path = job["circuit"]
        self.cj = json.load(open(self.cj_path))
        self.drawing = job.get("drawing") or {}
        self.board_draw = self.drawing.get("board") or {}
        self.conf = job.get("conf") or {}
        self.env_mod = envelope
        self.env = envelope.load_board(self.cj_path, glb=job.get("glb"), envelope=job.get("envelope"),
                                       faces=job.get("faces") or self.drawing.get("faces") or {})
        self.net = Netlist(self.cj)
        placement = job.get("placement") or {}
        anchors = [a.get("part") for a in self.env.anchors if a.get("kind") == "fixed" and a.get("part")]
        self.fixed = list(dict.fromkeys((placement.get("fixed") or []) + anchors + (self.conf.get("fixed") or [])))
        # bridges: pairs of hub parts whose slot k is wired to slot k
        self.links = []
        for L in self.conf.get("links") or []:
            A, Bp = L["parts"]
            pairs = []
            for s in L["slots"]:
                a, b = self.net.key(A, s), self.net.key(Bp, s)
                if a and b:
                    pairs.append((s, a, b))
            self.links.append({"parts": [A, Bp], "slots": [p[0] for p in pairs], "pairs": pairs})
        still = self.conf.get("still")
        if still is None:               # default: the bridge hubs stay (they are the cable entries)
            still = [p for L in self.links for p in L["parts"]]
        self.still = list(still)
        self.hold = list(dict.fromkeys(self.fixed + self.still))     # what the gate treats as fixed
        comps = [n for n in self.env.components if n in set(self.net.comp.values())]
        self.movable = [n for n in comps if n not in self.hold and n not in (self.conf.get("frozen") or [])]
        if self.conf.get("movable"):
            self.movable = [n for n in self.movable if n in self.conf["movable"]]
        # pin-swap groups: the card says what is possible, the board what is allowed
        self.groups = []                # [{"part", "pins": [labels]}]
        sw = self.conf.get("swap", True)
        cards = envelope.load_cards(job.get("lib") or os.path.join(HERE, "library")) if sw else {}   # trilha's own cards
        for n in comps:
            c = self.env.components[n]
            if sw is False:
                break
            if isinstance(sw, dict) and n in sw:
                gl = sw[n] or []
                gl = [{"pins": g} if isinstance(g, list) else g for g in gl]
            elif isinstance(sw, dict) and sw.get("*") is False:
                gl = []
            else:
                card = cards.get(c.card) if c.card else None
                gl = ((card or {}).get("interchangeable") or {}).get("groups") or []
            for g in gl:
                pins = [p for p in g.get("pins") or [] if self.net.key(n, p)]
                if len(pins) > 1:
                    self.groups.append({"part": n, "pins": pins, "why": g.get("why", "")})
        self.group_of = {}
        for gi, g in enumerate(self.groups):
            for p in g["pins"]:
                self.group_of["%s.%s" % (g["part"], p)] = gi
        self.slot_of = {}               # "HL.I3" -> (link idx, slot label)
        for li, L in enumerate(self.links):
            for s, a, b in L["pairs"]:
                self.slot_of[self.net.name(a)] = (li, s)
                self.slot_of[self.net.name(b)] = (li, s)
        self.allow_unbridge = bool(self.conf.get("unbridge", True)) and bool(self.links)
        # stage5: links that must stay wires (role slots, e.g. ["I2", "I3"] = VMOT and GND), the drop set a run
        # starts from (role slots, link 0 unless "li:slot"), the re-route's threads, the bridge floor that ends a run
        self.keep = set(self.conf.get("keep_bridges") or [])
        self.start_dropped = []
        for d in self.conf.get("dropped") or []:
            self.start_dropped.append(d if ":" in d else "0:%s" % d)
        self.reroute_threads = int(self.conf.get("reroute_threads", 0))
        self.min_bridges = int(self.conf.get("min_bridges", 0))
        self.tunnel = float(self.conf.get("tunnel", 0.0))
        self.until_budget = bool(self.conf.get("until_budget", False))    # keep polishing copper after 0 jumpers
        set_objective(self.conf)
        self.multi_start = int(self.conf.get("multi_start", 4))
        self.max_time = float(self.conf.get("max_time", 10))
        ob = self.env.outline.bounds
        self.bounds = (ob[0], ob[1], ob[2], ob[3])

    # ---------------------------------------------------------------- states
    def initial(self):
        mv = {n: list(m) + [0] * (3 - len(m)) for n, m in (self.drawing.get("moves") or {}).items()
              if n in self.env.components}
        return {"moves": mv, "pins": dict(self.conf.get("start_pins") or {}), "dropped": list(self.start_dropped)}

    def bridges(self, st):
        return sum(len(L["pairs"]) for L in self.links) - len(st["dropped"])

    def dropped_pairs(self, st):
        out = []
        for d in st["dropped"]:
            li, s = d.split(":", 1)
            L = self.links[int(li)]
            for s2, a, b in L["pairs"]:
                if s2 == s:
                    out.append((a, b))
        return out

    def slot_role(self, st, li, s):
        """the ROLE slot that physical slot s of link li carries now (its own if not permuted)"""
        A = self.links[li]["parts"][0]
        return st["pins"].get("%s.%s" % (A, s), "%s.%s" % (A, s)).split(".", 1)[1]

    # ---------------------------------------------------------------- the gate
    def poses(self, moves):
        return self.env_mod.moves_to_poses(self.env, moves)

    def body_problems(self, moves, only=None):
        only = list(only) if only else list(self.movable)
        if not only:
            return []
        poses = self.poses(moves)
        out = [p.to_json() for p in self.env.problems(poses, fixed=self.hold, only=only)]
        return out + self.edge_problems(poses, only) + self.region_problems(poses, only)

    def region_problems(self, poses, only):
        """search.json "regions": {"CAP_L": {"x": [-70, -5]}, ...}: the part's pivot (pads centre) must stay inside the box.
        For what a body envelope cannot know, e.g. a cable cap belongs on its motor's side (cables are short)."""
        out = []
        for n in only:
            rg = (self.conf.get("regions") or {}).get(n)
            c = self.env.components.get(n)
            if not rg or c is None:
                continue
            x, y = (poses.get(n) or c.design)[:2]
            for ax, v in (("x", x), ("y", y)):
                lo_hi = rg.get(ax)
                if lo_hi and not (lo_hi[0] <= v <= lo_hi[1]):
                    out.append({"kind": "region", "a": n, "b": "region", "value": round(v, 2), "dist_mm": 0.0,
                                "note": "%s %s=%.1f is outside its region %s" % (n, ax, v, lo_hi)})
                    break
        return out

    PAD_R = 1.2          # a through-hole ring is at most this radius here (cable caps 1.0, modules up to 1.2)
    PAD_EDGE = 0.5       # verify.check_board: copper keeps 0.5 mm from the board edge (the laser cuts the outline)

    def edge_problems(self, poses, only):
        """pad rings of the parts in `only` must keep verify.check_board's 0.5 mm from the outline (found 2026-11-05: the
        search had put the diode's pad 0.19 mm from the curved end, which the body envelope alone does not see)"""
        from shapely.geometry import Point
        outline = self.env.outline
        edge = outline.boundary
        out = []
        for n in only:
            c = self.env.components.get(n)
            pose = poses.get(n) or (c.design if c is not None else None)
            if c is None or pose is None or not c.pads:
                continue
            x, y, rot = pose[0], pose[1], pose[2]
            f = self.env_mod.R(rot)
            for i, (lx, ly) in enumerate(c.pads):
                dx, dy = f(lx, ly)
                pt = Point(x + dx, y + dy)
                d = (edge.distance(pt) if outline.contains(pt) else -edge.distance(pt)) - self.PAD_R
                if d < self.PAD_EDGE:
                    out.append({"kind": "edge", "a": n, "b": "outline", "value": round(d, 3), "dist_mm": round(d, 3),
                                "note": "%s pad %d is %.2f mm from the board edge (need %.1f)" % (n, i + 1, d, self.PAD_EDGE)})
                    break
        return out

    def silhouette(self, name, moves):
        c = self.env.components[name]
        x, y, r = c.design
        m = moves.get(name)
        if m:
            x, y, r = x + m[0], y + m[1], (r + (m[2] if len(m) > 2 else 0)) % 360
        return c.placed(x, y, r)

    def random_pose(self, name, rnd):
        """a random move for one part: its body centre uniform in the outline's box, a random quarter turn"""
        c = self.env.components[name]
        x0, y0, x1, y1 = self.bounds
        rot = rnd.choice(R4)
        bx, by = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        dr = (rot - c.design[2]) % 360
        px, py = c.pivot_of(bx, by, rot, at="body")
        return [snap(px - c.design[0]), snap(py - c.design[1]), dr]

    def random_start(self, rnd, base=None, parts=None, tries=4000):
        """every movable part (or `parts`) placed at random, one by one, each clear of what is placed so far
        (envelope.py, only= that part). -> state, or None"""
        st = copy.deepcopy(base) if base else self.initial()
        parts = list(parts if parts is not None else self.movable)
        for _round in range(30):
            rnd.shuffle(parts)
            ok = True
            for n in parts:
                for _ in range(tries // max(1, len(parts))):
                    st["moves"][n] = self.random_pose(n, rnd)
                    if not self.body_problems(st["moves"], only=[n]):
                        break
                else:
                    ok = False
                    break
            if ok and not self.body_problems(st["moves"]):
                return st
        return None

    def repair(self, st, max_r=15.0):
        """the drawing's clashes cleared by the SMALLEST moves: for each problem, its smaller movable part goes to
        the nearest clear spot (rings of 0.5 mm, 16 directions, then the same with a quarter turn). -> state or None"""
        st = copy.deepcopy(st)
        for _ in range(4 * max(1, len(self.movable))):
            pr = self.body_problems(st["moves"])
            if not pr:
                return st
            p = pr[0]
            cands = [n for n in (p["a"], p.get("b")) if n in self.movable]
            if not cands:
                return None
            cands.sort(key=lambda n: self.env.components[n].local.area)
            done = False
            for n in cands:
                m0 = list(st["moves"].get(n) or [0, 0, 0]) + [0, 0, 0]
                for dr in (0, 90, 270, 180):
                    r = GRID
                    while r <= max_r and not done:
                        for k in range(16):
                            a = 2 * math.pi * k / 16
                            m = [snap(m0[0] + r * math.cos(a)), snap(m0[1] + r * math.sin(a)), (m0[2] + dr) % 360]
                            trial = dict(st["moves"], **{n: m})
                            if not self.body_problems(trial, only=[n]):
                                st["moves"][n], done = m, True
                                break
                        r += GRID
                    if done:
                        break
                if done:
                    break
            if not done:
                return None
        return st if not self.body_problems(st["moves"]) else None

    # ---------------------------------------------------------------- evaluation
    def evaluate(self, st, threads=1, keep=None, want=False):
        """fastroute on the board with this state -> result dict. want: traces + jumper lines for the page."""
        t0 = time.time()
        cj = self.net.patched(self.cj, st["pins"], self.dropped_pairs(st))
        tmpd = tempfile.mkdtemp(prefix="trilha-search-")
        try:
            cp = os.path.join(tmpd, "circuit.json")
            json.dump(cj, open(cp, "w"))
            drawing = {"moves": st["moves"], "board": self.board_draw}
            g, m, ses = fastghost.route(cp, drawing, "fastroute", 1, 0.3, 0.3, max_time=self.max_time,
                                        multi_start=self.multi_start, threads=threads,
                                        keep=os.path.join(tmpd, "run"))
            isl = fastghost.islands(m, ses["wires"], ses["vias"])
        finally:
            shutil.rmtree(tmpd, ignore_errors=True)
        pads = {p["name"]: (p["x"], p["y"]) for p in m["pads"]}
        un = []
        for lab, groups in isl.items():
            if len(groups) > 1:
                un.append({"net": lab, "islands": [[m["pads"][i]["name"] for i in grp] for grp in groups]})
        mm = 0.0
        for w in ses["wires"]:
            if w["layer"] == fastghost.CU:
                mm += sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(w["pts"], w["pts"][1:]))
        r = {"jumpers": len(g["jumpers"]), "routed": g["routed"], "pairs": g["pairs"], "mm": round(mm, 1),
             "bridges": self.bridges(st), "unrouted": un, "secs": round(time.time() - t0, 2), "threads": threads}
        r["_pads"] = pads
        if want:
            r["traces"] = [t["pts"] for t in g["traces"]]
            r["jumper_lines"] = [[j["a"], j["b"], j["from"], j["to"]] for j in g["jumpers"]]
            r["ghost"] = g
        return r

    # ---------------------------------------------------------------- proposals
    def propose(self, st, res, rnd, bias=0.75):
        """-> (new state, desc) or (None, desc). desc = {"kind", "text", "aim"} saying what and why."""
        aim = None
        if res and res.get("unrouted") and rnd.random() < bias:
            u = rnd.choice(res["unrouted"])
            aim = u["net"]
            out = self._aimed(st, res, u, rnd)
            if out[0] is not None:
                out[1]["aim"] = aim
                return out
        return self._random(st, rnd)

    def _kinds(self):
        k = []
        if self.movable:
            k += ["move"] * 5 + ["turn"] * 2 + ["jump"]
        if self.groups:
            k += ["pin"] * 3
        if self.links:
            k += ["slot"] * 3
            if self.allow_unbridge:
                k += ["unbridge"] * int(self.conf.get("unbridge_weight", 1))
        return k

    def _random(self, st, rnd):
        kinds = self._kinds()
        if not kinds:
            return None, {"kind": "none", "text": "nothing to search"}
        kind = rnd.choice(kinds)
        if kind == "move":
            n = rnd.choice(self.movable)
            dx, dy = rnd.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)])
            s = rnd.choice([1, 2, 3])
            return self._move(st, n, dx * s, dy * s, 0, "nudge")
        if kind == "turn":
            n = rnd.choice(self.movable)
            return self._move(st, n, 0, 0, rnd.choice([90, 180, 270]), "turn")
        if kind == "jump":
            n = rnd.choice(self.movable)
            new = copy.deepcopy(st)
            new["moves"][n] = self.random_pose(n, rnd)
            return new, {"kind": "jump", "part": n, "text": "jump %s to a random spot" % n}
        if kind == "pin":
            g = rnd.choice(self.groups)
            a, b = rnd.sample(g["pins"], 2)
            return self._pin(st, g["part"], a, b)
        if kind == "slot":
            li = rnd.randrange(len(self.links))
            a, b = rnd.sample(self.links[li]["slots"], 2)
            return self._slot(st, li, a, b)
        # unbridge / rebridge
        li = rnd.randrange(len(self.links))
        s = rnd.choice(self.links[li]["slots"])
        return self._unbridge(st, li, s)

    def _aimed(self, st, res, u, rnd):
        pads = res["_pads"]
        isl = [[p for p in grp if p in pads] for grp in u["islands"]]
        isl = [g for g in isl if g]
        if len(isl) < 2:
            return None, {}
        # the nearest two pads of two islands: the gap the router could not close
        best = None
        for i in range(len(isl)):
            for j in range(i + 1, len(isl)):
                for a in isl[i]:
                    for b in isl[j]:
                        d = math.dist(pads[a], pads[b])
                        if best is None or d < best[0]:
                            best = (d, a, b)
        _, a, b = best
        opts = []
        for p in (x for g in isl for x in g):
            if p in self.group_of:
                opts.append(("pin", p))
            if p in self.slot_of:
                opts.append(("slot", p))
        for p, q in ((a, b), (b, a)):
            comp = p.split(".", 1)[0]
            if comp in self.movable:
                opts.append(("toward", comp, pads[q]))
        try:
            from shapely.geometry import LineString
            seg = LineString([pads[a], pads[b]])
            owners = {a.split(".", 1)[0], b.split(".", 1)[0]}
            for n in self.movable:
                if n not in owners and self.silhouette(n, st["moves"]).intersects(seg):
                    opts.append(("aside", n, (pads[a], pads[b])))
        except Exception:
            pass
        if not opts:
            return None, {}
        # one kind first, then one option of it: pins, slots and moves get an even chance
        kinds = sorted({o[0] for o in opts})
        k = rnd.choice(kinds)
        o = rnd.choice([o for o in opts if o[0] == k])
        if k == "pin":
            comp, lab = o[1].split(".", 1)
            g = self.groups[self.group_of[o[1]]]
            target = pads[b] if o[1] != b else pads[a]
            others = [p for p in g["pins"] if p != lab]
            near = [p for p in others if "%s.%s" % (comp, p) in pads]
            if near and rnd.random() < 0.6:
                near.sort(key=lambda p: math.dist(pads["%s.%s" % (comp, p)], target))
                other = rnd.choice(near[:3])
            else:
                other = rnd.choice(others)
            return self._pin(st, comp, lab, other, why="%s is unrouted" % u["net"])
        if k == "slot":
            li, s = self.slot_of[o[1]]
            L = self.links[li]
            if self.allow_unbridge and rnd.random() < 0.15:
                return self._unbridge(st, li, s, why="%s is unrouted" % u["net"])
            target = pads[b] if o[1] != b else pads[a]
            side = o[1].split(".", 1)[0]
            others = [x for x in L["slots"] if x != s]
            if rnd.random() < 0.6:
                others.sort(key=lambda x: math.dist(pads.get("%s.%s" % (side, x), target), target))
                other = rnd.choice(others[:3])
            else:
                other = rnd.choice(others)
            return self._slot(st, li, s, other, why="%s is unrouted" % u["net"])
        if k == "toward":
            n, tgt = o[1], o[2]
            c = self.silhouette(n, st["moves"]).centroid
            vx, vy = tgt[0] - c.x, tgt[1] - c.y
            L_ = math.hypot(vx, vy) or 1
            s = rnd.choice([1, 2, 3, 4])
            if rnd.random() < 0.2:
                return self._move(st, n, 0, 0, rnd.choice([90, 180, 270]), "turn", why="%s is unrouted" % u["net"])
            return self._move(st, n, vx / L_ * s, vy / L_ * s, 0, "toward", why="%s is unrouted" % u["net"])
        # aside: push the body off the line between the two islands
        n, (pa, pb) = o[1], o[2]
        c = self.silhouette(n, st["moves"]).centroid
        vx, vy = pb[0] - pa[0], pb[1] - pa[1]
        L_ = math.hypot(vx, vy) or 1
        nx, ny = -vy / L_, vx / L_
        side = (c.x - pa[0]) * nx + (c.y - pa[1]) * ny
        sg = 1 if side >= 0 else -1
        s = rnd.choice([1, 2, 3, 4])
        return self._move(st, n, nx * s * sg, ny * s * sg, 0, "aside", why="%s blocks %s" % (n, u["net"]))

    def _move(self, st, n, dx, dy, dr, how, why=""):
        new = copy.deepcopy(st)
        m = list(new["moves"].get(n) or [0, 0, 0]) + [0, 0, 0]
        m = [snap(m[0] + dx), snap(m[1] + dy), (m[2] + dr) % 360]
        if not dr and abs(m[0] - snap((new["moves"].get(n) or [0])[0])) < 1e-9 and \
                abs(m[1] - snap((new["moves"].get(n) or [0, 0])[1])) < 1e-9:
            return None, {"kind": "move", "text": "a step under the grid"}
        new["moves"][n] = m
        if dr:
            text = "turn %s %d°" % (n, dr)
        else:
            text = "%s %s %+.1f,%+.1f" % (how, n, snap(dx), snap(dy))
        return new, {"kind": "turn" if dr else "move", "part": n, "text": text + (" · " + why if why else "")}

    def _pin(self, st, part, a, b, why=""):
        """physical pins a and b of part trade what they carry"""
        new = copy.deepcopy(st)
        swap_perm(new["pins"], "%s.%s" % (part, a), "%s.%s" % (part, b))
        ra = role_label(new["pins"], "%s.%s" % (part, a))
        rb = role_label(new["pins"], "%s.%s" % (part, b))
        na = self.net.net_of.get(self.net.key(*ra.split(".", 1)), "free")
        nb = self.net.net_of.get(self.net.key(*rb.split(".", 1)), "free")
        return new, {"kind": "pin", "part": part,
                     "text": "pins %s.%s↔%s (%s, %s)" % (part, a, b, nb, na) + (" · " + why if why else "")}

    def _slot(self, st, li, a, b, why=""):
        new = copy.deepcopy(st)
        for P in self.links[li]["parts"]:
            swap_perm(new["pins"], "%s.%s" % (P, a), "%s.%s" % (P, b))
        A = self.links[li]["parts"][0]
        return new, {"kind": "slot", "text": "slots %s↔%s on %s" % (a, b, "+".join(self.links[li]["parts"])) +
                     (" · " + why if why else ""), "part": A}

    def _unbridge(self, st, li, s, why=""):
        """drop (or give back) the link carried by ROLE slot of physical slot s"""
        new = copy.deepcopy(st)
        role = self.slot_role(st, li, s)
        key = "%d:%s" % (li, role)
        if role in self.keep:
            return None, {"kind": "unbridge", "text": "%s must stay a bridge" % role}
        if key in new["dropped"]:
            new["dropped"].remove(key)
            text = "bridge back %s" % role
        else:
            new["dropped"].append(key)
            A = self.links[li]["parts"][0]
            text = "unbridge %s (%s)" % (role, self.net.net_of.get(self.net.key(A, role), "?"))
        return new, {"kind": "unbridge", "text": text + (" · " + why if why else "")}

    def gate(self, st, desc):
        """the envelope gate for a proposal: [] = Edson's rule holds for the parts this move touched"""
        part = desc.get("part")
        if desc.get("kind") in ("move", "turn", "jump") and part:
            return self.body_problems(st["moves"], only=[part])
        return []

    # ---------------------------------------------------------------- the patch for the source
    def patch(self, st):
        """netlist edits as a list for the source file (never applied here)"""
        out = []
        for ph, ro in sorted(st["pins"].items()):
            if ph == ro:
                continue
            comp, plab = ph.split(".", 1)
            rlab = ro.split(".", 1)[1]
            net = self.net.net_of.get(self.net.key(comp, rlab))
            if net is None:
                continue                # a free pin moving to where a net went: the net's own line says it
            kind = "slot" if ph in self.slot_of else "pin"
            if kind == "slot" and "%d:%s" % (self.slot_of[ph][0], rlab) in st["dropped"]:
                continue                # stage5: the link is dropped, where its slot would go is moot
            out.append({"kind": kind, "part": comp, "from": rlab, "to": plab, "net": net,
                        "text": "%s: .%s > .%s → .%s > .%s (%s)" % (kind, comp, rlab, comp, plab, net)})
        for d in st["dropped"]:
            li, s = d.split(":", 1)
            A, Bp = self.links[int(li)]["parts"]
            na = self.net.net_of.get(self.net.key(A, s), "?")
            nb = self.net.net_of.get(self.net.key(Bp, s), "?")
            out.append({"kind": "unbridge", "part": "%s+%s" % (A, Bp), "from": s, "to": None, "net": "%s+%s" % (na, nb),
                        "text": "unbridge: drop the %s link (.%s > .%s and .%s > .%s), join %s and %s in copper" % (
                            s, A, s, Bp, s, na, nb)})
        return out

    def tsx_preview(self, st, tsx_text):
        """the patched source text (for the page to show as a diff; never written)"""
        perm = {}
        for ph, ro in st["pins"].items():
            if ph != ro:
                perm[ro] = ph
        def sub(mo):
            k = "%s.%s" % (mo.group(1), mo.group(2))
            v = perm.get(k, k)
            c, p = v.split(".", 1)
            return ".%s > .%s%s" % (c, p, mo.group(3))
        txt = re.sub(r"\.([A-Za-z_][\w]*) > \.([\w]+)(\W)", sub, tsx_text) if perm else tsx_text
        lines = txt.split("\n")
        for d in st["dropped"]:
            li, s = d.split(":", 1)
            A, Bp = self.links[int(li)]["parts"]
            pat = re.compile(r'<trace[^>]*"\.(%s|%s) > \.%s"' % (re.escape(A), re.escape(Bp), re.escape(s)))
            lines = [l for l in lines if not pat.search(l)]
            na = self.net.net_of.get(self.net.key(A, s))
            nb = self.net.net_of.get(self.net.key(Bp, s))
            ends = []
            for lab in (na, nb):
                if lab in self.net.net_id:
                    ends.append("net.%s" % lab)
                else:
                    rest = [self.net.name(p) for p in self.net.members.get(lab, []) if self.net.name(p) not in
                            ("%s.%s" % (A, s), "%s.%s" % (Bp, s))]
                    if rest:
                        ends.append(".%s > .%s" % tuple(rest[0].split(".", 1)))
            if len(ends) == 2:
                i = max(k for k, l in enumerate(lines) if "</board>" in l) if any("</board>" in l for l in lines) else len(lines)
                lines.insert(i, '    <trace from="%s" to="%s" />' % tuple(ends))
        return "\n".join(lines)


def snap(v):
    return round(round(v / GRID) * GRID, 3)


def role_label(pins, phys):
    return pins.get(phys, phys)


def swap_perm(pins, a, b):
    """physical a and b trade roles; identity entries are dropped"""
    ra, rb = pins.get(a, a), pins.get(b, b)
    pins[a], pins[b] = rb, ra
    for k in (a, b):
        if pins[k] == k:
            del pins[k]


def better(a, b):
    """objective (search.json "objective"): fewest jumpers, then least copper (2 % band = a tie), then fewest
    bridges; or with "jumpers-bridges-copper": fewest jumpers, then fewest bridges, then least copper"""
    if b is None:
        return True
    if a["jumpers"] != b["jumpers"]:
        return a["jumpers"] < b["jumpers"]
    if OBJECTIVE == "jumpers-bridges-copper":
        if a["bridges"] != b["bridges"]:
            return a["bridges"] < b["bridges"]
        return a["mm"] < b["mm"]
    if a["mm"] < b["mm"] * (1 - TIE):
        return True
    if a["mm"] > b["mm"] * (1 + TIE):
        return False
    if a["bridges"] != b["bridges"]:
        return a["bridges"] < b["bridges"]
    return a["mm"] < b["mm"]


def score_line(r):
    return "%d jumpers · %d/%d · %.0f mm · %d bridges" % (r["jumpers"], r["routed"], r["pairs"], r["mm"], r["bridges"])


def public(r):
    return {k: v for k, v in r.items() if not k.startswith("_") and k != "ghost"}


# ------------------------------------------------------------------ the workers and the supervisor

def finished(P, bj, bb):
    """the run is over: 0 jumpers (and, bridges first, the bridge floor reached)"""
    if bj > 0 or P.until_budget:
        return False
    return OBJECTIVE != "jumpers-bridges-copper" or bb <= P.min_bridges


def worker(k, job, q, stop, best_j, best_mm, best_path, ppid, best_b=None):
    try:
        os.nice(int(job.get("nice", 0)))
    except (OSError, AttributeError):
        pass
    rnd = random.Random(int(job.get("seed", 1)) * 1000 + k)
    P = Problem(job)
    n = 0
    logf = None
    if job.get("log_dir"):
        logf = open(os.path.join(job["log_dir"], "w%02d.jsonl" % k), "a")
    bb = (lambda: best_b.value) if best_b is not None else (lambda: 1 << 30)
    stale_max = int(P.conf.get("stale", 30))

    def alive():
        return not stop.is_set() and os.getppid() == ppid

    def post(kind, **kw):
        q.put(dict(kw, kind=kind, w=k, t=time.time()))

    def ev(st, desc, threads=1):
        nonlocal n
        r = P.evaluate(st, threads=threads)
        n += 1
        if logf:
            logf.write(json.dumps({"t": round(time.time(), 2), "j": r["jumpers"], "b": r["bridges"], "mm": r["mm"],
                                   "routed": r["routed"], "pairs": r["pairs"], "un": [u["net"] for u in r["unrouted"]],
                                   "what": desc.get("text", ""), "state": st}) + "\n")
            logf.flush()
        return r

    def maybe_best(st, r, desc):
        if not better(r, {"jumpers": best_j.value, "mm": best_mm.value, "bridges": bb()}):
            return
        # re-route with the tool's own settings (all threads, as /ghost will) before it counts
        r2 = P.evaluate(st, threads=P.reroute_threads, want=True)
        if logf:
            logf.write(json.dumps({"t": round(time.time(), 2), "j": r2["jumpers"], "b": r2["bridges"], "mm": r2["mm"],
                                   "routed": r2["routed"], "pairs": r2["pairs"], "reroute": True,
                                   "un": [u["net"] for u in r2["unrouted"]], "state": st}) + "\n")
            logf.flush()
        if not better(r2, {"jumpers": best_j.value, "mm": best_mm.value, "bridges": bb()}):
            post("note", text="%s: %d jumpers single-threaded, %d on the re-route: not a new best" % (desc.get("text", "?"), r["jumpers"], r2["jumpers"]))
            return
        g = r2.pop("ghost")
        probs = P.body_problems(st["moves"])
        post("best", state=st, res=public(r2), ghost=g, desc=desc.get("text", ""), env_problems=probs,
             patch=P.patch(st))

    start_mode = job.get("start", "drawing")
    if start_mode == "mixed":           # stage5: even workers from the drawing, odd ones from random layouts
        start_mode = "drawing" if k % 2 == 0 else "random"
    first = True
    while alive():
        # a start: the drawing (its clashing parts re-placed), a random valid layout ("random"), the worst of six
        # random valid layouts ("bad": a deliberately bad start), or later the best so far + a kick
        st, how = None, ""
        if first and start_mode == "drawing":
            st = P.initial()
            pr = P.body_problems(st["moves"])
            bad = sorted({p["a"] for p in pr if p["a"] in P.movable} | {p.get("b") for p in pr if p.get("b") in P.movable})
            if bad:
                fixed_st = P.repair(st) if k % 2 == 0 else None      # half the workers: the smallest moves
                how_fix = "moved the least that clears them"
                if fixed_st is None:                                     # the other half (or no repair): re-placed
                    fixed_st, how_fix = P.random_start(rnd, base=st, parts=bad), "re-placed at random"
                st = fixed_st or st
                post("note", text="start: the drawing's bodies clash (%s); %s" % (", ".join(bad), how_fix))
            how = "the drawing"
        elif first and start_mode == "bad":
            pool = [x for x in (P.random_start(rnd) for _ in range(6)) if x]
            scored = [(P.evaluate(x), x) for x in pool]
            if scored:
                r_, st = max(scored, key=lambda t: (t[0]["jumpers"], t[0]["mm"]))
                how = "the worst of %d random valid layouts (%d jumpers)" % (len(scored), r_["jumpers"])
        elif (first or rnd.random() < 0.5 or not os.path.exists(best_path)) and start_mode in ("random", "bad"):
            st = P.random_start(rnd)
            how = "a random valid layout"
        elif not os.path.exists(best_path):
            st, how = (P.repair(P.initial()) or P.random_start(rnd, base=P.initial())), "the drawing (cleared)"
        else:
            try:
                st = json.load(open(best_path))["state"]
            except (OSError, ValueError, KeyError):
                st = P.initial()
            for _ in range(rnd.choice([2, 3])):
                s2, d2 = P._random(st, rnd)
                if s2 is not None and not P.gate(s2, d2):
                    st = s2
            how = "the best + a kick"
        if st is None:
            post("note", text="no random valid layout found")
            time.sleep(1)
            continue
        first = False
        if P.body_problems(st["moves"]):
            post("note", text="start rejected: bodies clash")
            time.sleep(1)
            continue
        cur = ev(st, {"text": "start"})
        post("eval", text="start from %s" % how, accepted=True, why="start", res=public(cur), n=n)
        maybe_best(st, cur, {"text": "start from %s" % how})
        stale = 0
        while alive() and stale < stale_max and not finished(P, best_j.value, bb()):
            cand, desc = None, None
            for _ in range(60):
                cand, desc = P.propose(st, cur, rnd)
                if cand is None:
                    continue
                pr = P.gate(cand, desc)
                if not pr:
                    break
                p0 = pr[0]
                post("reject", text=desc["text"], why="body: %s %s %s %s" % (p0["a"], p0["kind"], p0.get("b", ""),
                                                                              p0.get("value", "")))
                cand = None
            if cand is None:
                stale += 1
                continue
            r = ev(cand, desc)
            if better(r, cur):
                gain = r["jumpers"] < cur["jumpers"] or r["mm"] < cur["mm"] * (1 - TIE) or r["bridges"] < cur["bridges"]
                why = "better: %d → %d jumpers, %.0f → %.0f mm" % (cur["jumpers"], r["jumpers"], cur["mm"], r["mm"])
                st, cur = cand, r
                stale = 0 if gain else stale + 1
                post("eval", text=desc["text"], accepted=True, why=why, res=public(r), n=n, aim=desc.get("aim"))
                maybe_best(st, cur, desc)
            elif r["jumpers"] == cur["jumpers"] and r["mm"] <= cur["mm"] * 1.03 and r["bridges"] <= cur["bridges"]:
                st, cur = cand, r
                stale += 1
                post("eval", text=desc["text"], accepted=True, why="sideways: %d jumpers, %.0f mm" % (r["jumpers"], r["mm"]),
                     res=public(r), n=n, aim=desc.get("aim"))
            elif (P.tunnel and r["bridges"] < cur["bridges"] and r["jumpers"] <= cur["jumpers"] + 1
                  and rnd.random() < P.tunnel):
                # stage5 tunnel: a dropped link that costs one jumper is kept for a while; the aimed moves then
                # try to close it (fewer bridges is the goal, the jumper the price of the step)
                st, cur = cand, r
                stale += 1
                post("eval", text=desc["text"], accepted=True, why="sideways: %d jumpers, %.0f mm" % (r["jumpers"], r["mm"]),
                     res=public(r), n=n, aim=desc.get("aim"))
            else:
                stale += 1
                post("eval", text=desc["text"], accepted=False,
                     why="worse: %d → %d jumpers, %.0f → %.0f mm" % (cur["jumpers"], r["jumpers"], cur["mm"], r["mm"]),
                     res=public(r), n=n, aim=desc.get("aim"))
        if finished(P, best_j.value, bb()):
            break
        post("note", text="restart after %d stale tries" % stale)


def atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f)
    os.replace(tmp, path)


def supervise(job_path):
    import multiprocessing as mp
    job = json.load(open(job_path))
    set_objective(job.get("conf"))
    d = os.path.dirname(os.path.abspath(job_path))
    status_path = os.path.join(d, "status.json")
    best_path = os.path.join(d, "best.json")
    stop_path = os.path.join(d, "stop")
    nw = int(job.get("workers") or max(1, (os.cpu_count() or 4) - 2))
    budget = float(job.get("minutes", 5)) * 60
    parent = int(job.get("parent_pid") or 0)
    t0 = time.time()
    status = {"state": "starting", "board": job["circuit"], "t0": t0, "elapsed": 0, "budget_s": budget,
              "workers": nw, "evals": 0, "rejected": 0, "rate": 0, "version": 0, "start": None, "best": None,
              "history": [], "moves": [], "notes": [], "start_mode": job.get("start", "drawing"), "pid": os.getpid()}
    atomic_json(status_path, status)
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    stop = ctx.Event()
    best_j = ctx.Value("i", 1 << 30)
    best_mm = ctx.Value("d", 1e18)
    best_b = ctx.Value("i", 1 << 30)
    # one Problem here too: the start's score, the variables for the page
    P = Problem(job)
    status["variables"] = {"movable": P.movable, "fixed": P.fixed, "still": P.still,
                           "swap_groups": P.groups, "links": [{"parts": L["parts"], "slots": L["slots"]} for L in P.links],
                           "unbridge": P.allow_unbridge, "multi_start": P.multi_start, "max_time": P.max_time}
    st0 = P.initial()
    r0 = P.evaluate(st0, threads=P.reroute_threads)
    status["start"] = dict(public(r0), body_problems=len(P.body_problems(st0["moves"])), what="the drawing as saved")
    if status["start"]["body_problems"]:
        stR = P.repair(st0)
        if stR is not None:
            rR = P.evaluate(stR, threads=P.reroute_threads)
            status["start_valid"] = dict(public(rR), moved={n: stR["moves"][n] for n in stR["moves"]
                                                            if stR["moves"][n] != st0["moves"].get(n)},
                                         what="the drawing with its clashes cleared by the smallest moves")
    atomic_json(status_path, status)

    halt = {"why": None}

    def on_term(sig, frm):
        halt["why"] = halt["why"] or "stopped"
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)

    ps = [ctx.Process(target=worker, args=(k, job, q, stop, best_j, best_mm, best_path, os.getpid(), best_b), daemon=True)
          for k in range(nw)]
    for p in ps:
        p.start()
    status["state"] = "running"
    evals_t = []
    last_write = 0
    while True:
        now = time.time()
        if halt["why"] is None:
            if os.path.exists(stop_path):
                halt["why"] = "stopped"
            elif now - t0 > budget:
                halt["why"] = "time budget"
            elif parent and not _pid_alive(parent):
                halt["why"] = "server gone"
            elif not any(p.is_alive() for p in ps):
                halt["why"] = "workers ended"
        if halt["why"]:
            stop.set()
        try:
            e = q.get(timeout=0.25)
        except Exception:
            e = None
        while e is not None:
            kind = e.pop("kind")
            if kind == "eval":
                status["evals"] += 1
                if e["why"] == "start" and len(status.setdefault("starts", [])) < 24:
                    status["starts"].append({"w": e["w"], "text": e["text"], "j": e["res"]["jumpers"], "mm": e["res"]["mm"]})
                evals_t.append(e["t"])
                status["moves"].append({"t": round(e["t"] - t0, 1), "w": e["w"], "text": e["text"],
                                        "ok": e["accepted"], "why": e["why"], "j": e["res"]["jumpers"],
                                        "mm": e["res"]["mm"], "aim": e.get("aim")})
            elif kind == "reject":
                status["rejected"] += 1
                if status["rejected"] % 10 == 1:        # a sample of them, not a flood
                    status["moves"].append({"t": round(e["t"] - t0, 1), "w": e["w"], "text": e["text"], "ok": False,
                                            "why": e["why"], "j": None, "mm": None})
            elif kind == "note":
                status["notes"] = (status["notes"] + ["%.0fs w%d %s" % (e["t"] - t0, e["w"], e["text"])])[-12:]
            elif kind == "best":
                r = e["res"]
                cur = status["best"]
                if cur is None or better(r, cur["res"]):
                    best_j.value, best_mm.value, best_b.value = r["jumpers"], r["mm"], r["bridges"]
                    status["version"] += 1
                    status["best"] = {"res": r, "state": e["state"], "found_s": round(e["t"] - t0, 1), "w": e["w"],
                                      "desc": e["desc"], "env_problems": e["env_problems"], "patch": e["patch"],
                                      "score": score_line(r)}
                    g = e["ghost"]
                    status["best"]["traces"] = [t["pts"] for t in g.get("traces") or []]
                    status["best"]["jumper_lines"] = [[j["a"], j["b"]] for j in g.get("jumpers") or []]
                    if job.get("tsx") and e["patch"]:
                        try:
                            import difflib
                            old_t = open(job["tsx"]).read()
                            new_t = P.tsx_preview(e["state"], old_t)
                            status["best"]["tsx_diff"] = "".join(difflib.unified_diff(
                                old_t.splitlines(True), new_t.splitlines(True), "index.circuit.tsx", "index.circuit.tsx (search)", n=0))
                        except OSError:
                            pass
                    g["made"] = time.time()
                    g["source_mtime"] = os.path.getmtime(job["circuit"])
                    g["moves_hash"] = netmap.moves_hash(e["state"]["moves"])
                    g["search"] = {"patch": e["patch"], "found_s": round(e["t"] - t0, 1)}
                    atomic_json(os.path.join(d, "best-ghost.json"), g)
                    atomic_json(best_path, {"state": e["state"], "res": r})
                    status["history"].append([round(e["t"] - t0, 1), r["jumpers"], r["mm"]])
                    if finished(P, r["jumpers"], r["bridges"]) and halt["why"] is None:
                        halt["why"] = "0 jumpers"
                        stop.set()
            try:
                e = q.get_nowait()
            except Exception:
                e = None
        status["moves"] = status["moves"][-60:]
        now = time.time()
        if now - last_write > 0.4 or halt["why"]:
            status["elapsed"] = round(now - t0, 1)
            evals_t = [t for t in evals_t if now - t < 15]
            status["rate"] = round(len(evals_t) / min(15.0, max(1e-3, now - t0)), 2)
            if halt["why"]:
                status["state"], status["why"] = "stopping", halt["why"]
            atomic_json(status_path, status)
            last_write = now
        if halt["why"] and not any(p.is_alive() for p in ps):
            break
        if halt["why"] and now - t0 > budget + 60:
            break
        if halt["why"] and not hasattr(supervise, "_hs"):
            supervise._hs = now
        if halt["why"] and now - getattr(supervise, "_hs", now) > 15:   # a worker stuck in fastroute
            for p in ps:
                if p.is_alive():
                    p.terminate()
    for p in ps:
        p.join(2)
    status["state"] = "done" if halt["why"] in ("0 jumpers", "time budget", "workers ended") else "stopped"
    status["why"] = halt["why"]
    status["elapsed"] = round(time.time() - t0, 1)
    atomic_json(status_path, status)
    return 0


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main(argv):
    if len(argv) >= 2 and argv[0] == "run":
        return supervise(argv[1])
    if len(argv) >= 2 and argv[0] == "once":
        job = json.load(open(argv[1]))
        P = Problem(job)
        st = P.initial()
        r = P.evaluate(st)
        print(json.dumps({"variables": {"movable": P.movable, "hold": P.hold, "groups": P.groups,
                                        "links": [L["slots"] for L in P.links]},
                          "body_problems": P.body_problems(st["moves"]), "res": public(r)}, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
