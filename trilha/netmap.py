"""
netmap.py — extract the netlist and pad positions from a tscircuit circuit.json.

The drawing UI needs to know, for every pad on the board: where it is, what net it
belongs to, and what to call it ("PA.pin3"). circuit.json stores that across five
element types, joined by ids:

    source_component --- source_port --- pcb_port --- pcb_smtpad / pcb_plated_hole
                              \
                          source_trace --- source_net

Connectivity is a union-find over source ports and nets, using each source_trace's
connected id lists. The same extraction is used by the CONVERTER to independently
verify a hand-routed board, so the UI and the checker share one source of truth.
"""

import json
import math
import os


class Find:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def moves_hash(moves):
    """A short stamp of a moves dict, so a ghost can say which placement it was made for."""
    import hashlib
    return hashlib.sha1(json.dumps(moves or {}, sort_keys=True).encode()).hexdigest()[:12]


def _rot(dx, dy, deg):
    if not deg:
        return dx, dy
    t = math.radians(deg)
    c, s_ = math.cos(t), math.sin(t)
    return dx * c - dy * s_, dx * s_ + dy * c


def split_turn(rot):
    """A turn in degrees -> (quarter, resid, full): the nearest multiple of 90 (what swaps a rect's width
    and height, exactly as before), the residual in [-45, 45) that tilts it, and the turn mod 360.
    Free angles (2026-11-05): a part may turn by any angle; at multiples of 90 resid is 0 and nothing
    differs from the quarter-turn behaviour. floor(x + 0.5), not round(): the page rounds halves up."""
    k = math.floor(float(rot) / 90.0 + 0.5)
    return (k * 90) % 360, float(rot) - k * 90, float(rot) % 360


def tilted_box(w, h, resid):
    """the bounding box (w', h') of a w x h rect tilted by resid degrees (conservative size for checks)"""
    if not resid:
        return w, h
    t = math.radians(resid)
    c, s_ = abs(math.cos(t)), abs(math.sin(t))
    return w * c + h * s_, w * s_ + h * c


def apply_moves(cj, moves):
    """Translate (and since 2026-10-22 rotate) components by what the trilha UI or
    the placer saved: {name: [dx, dy]} or {name: [dx, dy, rot_deg]} in mm. The
    rotation is about the component's design centre, in 90 degree steps; a rect
    pad turned 90 swaps its width and height, because every check downstream
    models pads axis-aligned. Moves the pcb_component centre and every pad/port
    that belongs to it.
    Mutates cj in place, returns how many elements moved. UI, converter and
    verifier all apply the SAME offsets, so there is exactly one geometry.

    A move naming a component that does not exist refuses loudly: silently
    ignoring it would leave pads at the design position while the strokes were
    drawn against the moved one."""
    if not moves:
        return 0
    by = lambda t: [e for e in cj if e.get("type") == t]
    src_name = {c["source_component_id"]: c.get("name", "?")
                for c in by("source_component")}
    unknown = set(moves) - set(src_name.values())
    if unknown:
        raise ValueError("moves reference unknown component(s): %s"
                         % ", ".join(sorted(unknown)))
    moved_pcb_ids = {}
    centre = {}
    orig_wh = {}
    n = 0
    for e in by("pcb_component"):
        nm = src_name.get(e.get("source_component_id"))
        if nm in moves:
            moved_pcb_ids[e.get("pcb_component_id")] = nm
            m = list(moves[nm]) + [0]
            # floor(x + 0.5), not round(): Python rounds halves to even, the page's
            # Math.round rounds them up, and a 45 must turn the same part the same way
            dx, dy = m[0], m[1]
            quarter, resid, rot = split_turn(m[2])
            c = e.get("center") or {}
            centre[nm] = (c.get("x", 0), c.get("y", 0), rot)
            orig_wh[nm] = (e.get("width") or 0, e.get("height") or 0)
            if "x" in c:
                c["x"] += dx
                c["y"] += dy
                if rot:
                    e["rotation"] = ((e.get("rotation") or 0) + rot) % 360
                    if e.get("width") and e.get("height"):
                        w_, h_ = (e["height"], e["width"]) if quarter in (90, 270) else (e["width"], e["height"])
                        e["width"], e["height"] = tilted_box(w_, h_, resid)
                n += 1
    # a keep-out (tscircuit's are board-level, no component id) belongs to the part whose
    # design footprint holds its centre: it moves and turns with it (the XIAO's underside).
    # Every part is a candidate, moved or not, in extract()'s order: otherwise a moved part
    # whose footprint overlaps a still part's keep-out would carry it off.
    design = []
    for e in by("pcb_component"):
        nm = src_name.get(e.get("source_component_id"))
        c = e.get("center") or {}
        w, h = e.get("width") or 0, e.get("height") or 0
        if nm in centre:
            cx, cy, rot = centre[nm]
            w, h = orig_wh[nm]            # turned above: back to its design size
        else:
            cx, cy = c.get("x", 0), c.get("y", 0)
        design.append((nm, cx, cy, w, h))
    for e in by("pcb_keepout"):
        c = e.get("center") or {}
        kx, ky = c.get("x", 0), c.get("y", 0)
        own = next((nm for nm, cx, cy, w, h in design
                    if abs(kx - cx) <= w / 2 + 0.01 and abs(ky - cy) <= h / 2 + 0.01), None)
        e["owner"] = own                  # extract() takes this, not its own guess
        if own in moves:
            m = list(moves[own]) + [0]
            cx, cy, rot = centre[own]
            quarter, resid, _full = split_turn(m[2])
            ox, oy = _rot(kx - cx, ky - cy, rot)
            c["x"], c["y"] = cx + ox + m[0], cy + oy + m[1]
            if quarter in (90, 270) and e.get("width") and e.get("height"):
                e["width"], e["height"] = e["height"], e["width"]
            if resid:
                e["trilha_rot"] = round((e.get("trilha_rot") or 0) + resid, 6)   # extract() turns the rect into a polygon
            n += 1
    for t in ("pcb_smtpad", "pcb_plated_hole", "pcb_hole", "pcb_port", "pcb_silkscreen_text"):   # pcb_hole = a part's unplated peg holes (2026-11-05: they stayed behind when the cap moved)
        for e in by(t):
            nm = moved_pcb_ids.get(e.get("pcb_component_id"))
            if nm and "x" in e and "y" in e:
                m = list(moves[nm]) + [0]
                cx, cy, rot = centre[nm]
                quarter, resid, _full = split_turn(m[2])
                ox, oy = _rot(e["x"] - cx, e["y"] - cy, rot)
                e["x"] = cx + ox + m[0]
                e["y"] = cy + oy + m[1]
                if quarter in (90, 270):
                    for a, b_ in (("width", "height"), ("rect_pad_width", "rect_pad_height"),
                                  ("outer_width", "outer_height"), ("hole_width", "hole_height")):
                        if e.get(a) and e.get(b_):
                            e[a], e[b_] = e[b_], e[a]
                if resid and t in ("pcb_smtpad", "pcb_plated_hole"):
                    # a rect / pill pad tilts with its part: it keeps its own w x h and carries the angle
                    # (extract(), verify, the converter and the router read trilha_rot; round pads need none)
                    if (e.get("rect_pad_width") or e.get("shape") in ("rect", "rotated_rect", "pill")
                            or ((e.get("outer_width") or 0) != (e.get("outer_height") or 0) and e.get("outer_width"))):
                        e["trilha_rot"] = round((e.get("trilha_rot") or 0) + resid, 6)
                n += 1
    return n


def apply_board(cj, board):
    """Replace the board outline and the free (non-component) holes with the ones
    drawn in the trilha UI: {"outline": [[x,y]...], "holes": [{x,y,d}]}.

    The authored board WINS over circuit.json. tscircuit is the source of the
    circuit — components, nets, pads; trilha is the source of the board —
    outline and free holes. Component holes (pcb_plated_hole) are never touched:
    those belong to footprints and moving them would break the parts.

    Mutates cj in place; returns (outline_replaced, n_holes)."""
    board = board or {}
    outline = board.get("outline")
    holes = board.get("holes")
    if not outline and holes is None:
        return (False, 0)

    did_outline = False
    if outline:
        if len(outline) < 3:
            raise ValueError("board outline needs at least 3 points, got %d"
                             % len(outline))
        for e in cj:
            if e.get("type") == "pcb_board":
                e["outline"] = [{"x": float(p[0]), "y": float(p[1])} for p in outline]
                xs = [p[0] for p in outline]
                ys = [p[1] for p in outline]
                e["width"] = round(max(xs) - min(xs), 4)
                e["height"] = round(max(ys) - min(ys), 4)
                e["center"] = {"x": round((max(xs) + min(xs)) / 2.0, 4),
                               "y": round((max(ys) + min(ys)) / 2.0, 4)}
                did_outline = True

    n_holes = 0
    if holes is not None:
        # free holes are wholly ours: drop circuit.json's and write the drawn set
        cj[:] = [e for e in cj if e.get("type") != "pcb_hole"]
        for i, h in enumerate(holes):
            d = float(h.get("d", 0))
            if d <= 0:
                raise ValueError("board hole %d has no diameter" % i)
            cj.append({"type": "pcb_hole",
                       "pcb_hole_id": "handroute_hole_%d" % i,
                       "x": float(h["x"]), "y": float(h["y"]),
                       "hole_diameter": d,
                       "hole_shape": "circle"})
            n_holes += 1
    return (did_outline, n_holes)


def extract(circuit_json_path, moves=None, board=None, faces=None):
    """-> dict with pads, nets, outline, holes, and the autoroute for background.

    pads: [{x, y, d, name, net}]          d = drill or pad size, mm
    nets: {net_name: [pad_index, ...]}     only pads that belong to a named net
    moves: optional {component: [dx, dy]} from the trilha UI, applied first.
    board: optional {"outline": [...], "holes": [...]} drawn in the UI; overrides
           circuit.json's board outline and free holes.
    faces: optional {component: "copper"|"bare"}, overriding the face a part is
           given from its pads (smd -> copper, holes -> bare).
    """
    cj = json.load(open(circuit_json_path))
    apply_moves(cj, moves or {})
    apply_board(cj, board)
    by = lambda t: [e for e in cj if e.get("type") == t]

    comp_name = {c["source_component_id"]: c.get("name", "?")
                 for c in by("source_component")}
    comp_ftype = {c["source_component_id"]: c.get("ftype") or ""
                  for c in by("source_component")}
    port = {p["source_port_id"]: p for p in by("source_port")}
    net_name = {n["source_net_id"]: n.get("name", n["source_net_id"])
                for n in by("source_net")}

    uf = Find()
    for t in by("source_trace"):
        ids = ([("p", i) for i in t.get("connected_source_port_ids", [])] +
               [("n", i) for i in t.get("connected_source_net_ids", [])])
        for a in ids[1:]:
            uf.union(ids[0], a)

    # name each connected component: a real net name if one is in the group,
    # otherwise a synthetic NET_<n>
    root_label = {}
    for nid, nm in net_name.items():
        root_label[uf.find(("n", nid))] = nm
    anon = [0]

    def label_of(pid):
        r = uf.find(("p", pid))
        if r not in root_label:
            anon[0] += 1
            root_label[r] = "NET_%d" % anon[0]
        return root_label[r]

    pcb_port = {p["pcb_port_id"]: p.get("source_port_id")
                for p in by("pcb_port")}

    pads, nets = [], {}
    for e in by("pcb_plated_hole") + by("pcb_smtpad"):
        x, y = e["x"], e["y"]
        # d is the COPPER outer size, because every clearance and contact check
        # runs against copper, not against the drill. Hole-diameter-first sized
        # round pads 0.25 mm too small and hid a weld from every vector check
        # while the raster (which uses true pad copper) kept failing the build.
        # A pill hole (a USB-C shell's leg) carries outer_width/height and a round SMD
        # pad only a radius; both used to fall to the 1.1 mm guess at the end.
        d = (max(e.get("rect_pad_width", 0) or 0, e.get("rect_pad_height", 0) or 0)
             or e.get("outer_diameter")
             or max(e.get("width", 0) or 0, e.get("height", 0) or 0)
             or max(e.get("outer_width", 0) or 0, e.get("outer_height", 0) or 0)
             or 2 * (e.get("radius") or 0)
             or ((e.get("hole_diameter") or 0.6) + 0.5))
        spid = pcb_port.get(e.get("pcb_port_id"))
        if spid and spid in port:
            p = port[spid]
            nm = "%s.%s" % (comp_name.get(p.get("source_component_id"), "?"),
                            p.get("name", "?"))
            net = label_of(spid)
        else:
            nm, net = "npth", None
        idx = len(pads)
        shape = "rect" if (e.get("rect_pad_width") or
                           e.get("shape") in ("rect", "rotated_rect", "pill")) else "circle"
        pw0 = e.get("rect_pad_width") or e.get("width") or e.get("outer_width") or d
        ph0 = e.get("rect_pad_height") or e.get("height") or e.get("outer_height") or d
        prot = e.get("trilha_rot") or 0
        pads.append({"x": round(x, 3), "y": round(y, 3), "d": round(d, 2),
                     "shape": shape,
                     "name": nm, "net": net,
                     # smd: a pad with no hole. It carries its part on the copper
                     # face; a holed pad takes its lead from the bare face.
                     "smd": e.get("type") == "pcb_smtpad",
                     "comp": nm.split(".")[0] if spid else None,
                     # a tilted rect (free angle): pad_w x pad_h is its bounding box (every check stays
                     # conservative), rot the tilt in degrees, pad_w0 x pad_h0 its true size
                     "pad_w": round(tilted_box(pw0, ph0, prot)[0], 2),
                     "pad_h": round(tilted_box(pw0, ph0, prot)[1], 2),
                     **({"rot": prot, "pad_w0": round(pw0, 2), "pad_h0": round(ph0, 2)} if prot else {})})
        if net:
            nets.setdefault(net, []).append(idx)

    # nets with a single pad need no trace (they exist only through the pour or
    # are simply unconnected); drop them from the to-draw list
    nets = {k: v for k, v in nets.items() if len(v) > 1}

    boards = by("pcb_board")
    outline = None
    if boards:
        b = boards[0]
        if b.get("outline"):
            outline = [[p["x"], p["y"]] for p in b["outline"]]
        else:
            cx = b.get("center", {}).get("x", 0)
            cy = b.get("center", {}).get("y", 0)
            w, h = b["width"], b["height"]
            outline = [[cx - w/2, cy - h/2], [cx + w/2, cy - h/2],
                       [cx + w/2, cy + h/2], [cx - w/2, cy + h/2]]

    # autoroute background, tagged with its net so the UI can colour it as a guide
    st_net = {}
    for t in by("source_trace"):
        pids = t.get("connected_source_port_ids", [])
        if pids:
            st_net[t.get("source_trace_id")] = label_of(pids[0])
    def _label_st(stid):
        if stid in net_name:                 # a named net (GND): the ghost names the net itself
            return root_label.get(uf.find(("n", stid)), net_name[stid])
        t = st_by_id.get(stid)
        pids = t.get("connected_source_port_ids", []) if t else []
        return label_of(pids[0]) if pids else None
    st_by_id = {t.get("source_trace_id"): t for t in by("source_trace")}
    auto = []
    for e in by("pcb_trace"):
        pts = [[round(s["x"], 3), round(s["y"], 3)]
               for s in e.get("route", []) if s.get("route_type") == "wire"]
        if len(pts) > 1:
            auto.append({"pts": pts,
                         "net": st_net.get(e.get("source_trace_id"))})

    # The ghost made here (ghost.mjs → ghost.json beside circuit.json) replaces
    # tscircuit's autoroute when it is fresh, i.e. made from this circuit.json. Its
    # unroutable pairs are the jumper map: where the drawing will need the other side.
    ghost = {"state": "none", "jumpers": []}
    gpath = os.path.join(os.path.dirname(circuit_json_path), "ghost.json")
    if os.path.exists(gpath):
        try:
            g = json.load(open(gpath))
            # fresh = made from this circuit.json. Whether it was made for the drawing's
            # current moves is the server's call (it holds the drawing): moves_hash is passed on.
            fresh = abs(g.get("source_mtime", 0) - os.path.getmtime(circuit_json_path)) < 1.0
            ghost = {"state": "fresh" if fresh else "stale", "routed": g.get("routed"),
                     "pairs": g.get("pairs"), "secs": g.get("secs"), "width": g.get("width"),
                     "clearance": g.get("clearance"), "made": g.get("made"), "jumpers": [],
                     "moves_hash": g.get("moves_hash") or moves_hash({}), "plane": g.get("plane"),
                     "engine": g.get("engine") or "krt", "layers": g.get("layers") or 1}
            if fresh:
                auto = [{"pts": t["pts"], "net": _label_st(t.get("source_trace_id"))}
                        for t in g.get("traces", []) if len(t.get("pts", [])) > 1]
                ghost["jumpers"] = [{"net": _label_st(j.get("source_trace_id")), "from": j["from"],
                                     "to": j["to"], "a": j.get("a"), "b": j.get("b"), "len": j.get("len")}
                                    for j in g.get("jumpers", [])]
        except (OSError, ValueError, KeyError) as e:
            ghost = {"state": "broken", "error": str(e), "jumpers": []}

    # a hole inside a part's footprint (a cap's peg holes) belongs to that part: "owner" names it, so the page moves
    # and turns it with the part (like a keep-out); a free hole (mounting holes, drawn ones) has owner None
    pcb_owner = {c.get("pcb_component_id"): comp_name.get(c.get("source_component_id"))
                 for c in by("pcb_component")}
    holes = [dict({"x": e["x"], "y": e["y"], "d": e.get("hole_diameter", 1)},
                  **({"owner": pcb_owner[e["pcb_component_id"]]} if pcb_owner.get(e.get("pcb_component_id")) else {}))
             for e in by("pcb_hole")]

    comps = []
    for e in by("pcb_component"):
        c = e.get("center") or {}
        comps.append({"name": comp_name.get(e.get("source_component_id"), "?"),
                      "ftype": comp_ftype.get(e.get("source_component_id"), ""),
                      "x": round(c.get("x", 0), 2), "y": round(c.get("y", 0), 2),
                      "w": round(e.get("width") or 2, 2),
                      "h": round(e.get("height") or 2, 2),
                      "rot": e.get("rotation") or 0,
                      # the part card / info layer (2026-10-22): value, LCSC number, pin-1 port name
                      **(lambda s: {"value": next((str(s[k]) for k in ("display_value", "display_resistance", "display_capacitance", "display_inductance", "resistance", "capacitance", "inductance", "manufacturer_part_number") if s.get(k) not in (None, "")), None),
                                    "lcsc": ((s.get("supplier_part_numbers") or {}).get("jlcpcb") or [None])[0]})(
                          next((s for s in by("source_component") if s["source_component_id"] == e.get("source_component_id")), {})),
                      "pin1": next((p.get("name") for p in port.values() if p.get("source_component_id") == e.get("source_component_id") and (p.get("pin_number") == 1 or "1" in (p.get("port_hints") or []))), None)})

    # Which face each part sits on. Copper and bare are the two faces of a
    # single-sided board: an all-SMD part sits on the copper face and goes through
    # the hot plate; anything with a hole is pushed in from the bare face and
    # soldered on the copper face after reflow. `faces` (from board.handroute)
    # overrides, for the same-side through-hole experiments.
    kinds = {}
    for p in pads:
        if p["comp"]:
            kinds.setdefault(p["comp"], set()).add("smd" if p["smd"] else "tht")
    for c in comps:
        k = kinds.get(c["name"], set())
        c["kind"] = "smd" if k == {"smd"} else "tht" if k == {"tht"} else "mixed" if k else "none"
        # mixed = SMD pads plus holes: an SMD body with anchor legs (a USB-C shell,
        # a JST with hold-downs). It sits on the copper face like any SMD part.
        c["face"] = (faces or {}).get(c["name"]) or ("bare" if c["kind"] == "tht" else "copper")

    # Keep-outs: no copper may be drawn here (an antenna, a module's underside).
    # From the circuit (tscircuit pcb_keepout) and from the drawing (board.keepouts,
    # polygons drawn in the UI). {x,y,w,h} | {x,y,r} | {poly}, plus "why".
    keepouts = []
    for e in by("pcb_keepout"):
        c = e.get("center") or {}
        k = {"x": c.get("x", 0), "y": c.get("y", 0), "why": e.get("description") or ""}
        # apply_moves names the owner from DESIGN positions whenever there are moves;
        # the guess below is only for an unmoved board, where design is what is here
        own = e["owner"] if "owner" in e else next((cc["name"] for cc in comps
                                      if abs(k["x"] - cc["x"]) <= cc["w"] / 2 + 0.01
                                      and abs(k["y"] - cc["y"]) <= cc["h"] / 2 + 0.01), None)
        if own:
            k["owner"] = own
        if e.get("shape") == "circle":
            k["r"] = e.get("radius", 0)
        else:
            k["w"], k["h"] = e.get("width", 0), e.get("height", 0)
            if e.get("trilha_rot"):          # a tilted rect keep-out is a polygon (every consumer reads those)
                t_ = math.radians(e["trilha_rot"]); cs, sn = math.cos(t_), math.sin(t_)
                hw, hh = k["w"] / 2.0, k["h"] / 2.0
                k["poly"] = [[round(k["x"] + a * cs - b * sn, 4), round(k["y"] + a * sn + b * cs, 4)]
                             for a, b in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        keepouts.append(k)
    for k in (board or {}).get("keepouts") or []:
        keepouts.append({"poly": [list(q) for q in k.get("poly", [])], "why": k.get("why", "")})

    return {"pads": pads, "nets": nets, "outline": outline,
            "holes": holes, "auto": auto, "comps": comps, "keepouts": keepouts,
            "ghost": ghost}


if __name__ == "__main__":
    import sys
    d = extract(sys.argv[1])
    print("pads   :", len(d["pads"]))
    print("outline:", len(d["outline"] or []), "points")
    print("auto   :", len(d["auto"]), "background traces")
    print("nets to draw (%d):" % len(d["nets"]))
    for k, v in sorted(d["nets"].items()):
        names = [d["pads"][i]["name"] for i in v]
        print("   %-8s %d pads: %s" % (k, len(v), ", ".join(names)))
