#!/usr/bin/env python3
"""fastghost.py · the ghost made by a Specctra router (from the trilha-fastroute fork, merged 2026-11-04).

The board AS DRAWN (netmap.apply_moves + apply_board, the one geometry) is written as a
Specctra DSN, routed by fastroute or Freerouting run as a SEPARATE PROGRAM (both are GPL:
only a .dsn goes in and a .ses comes out, no code of theirs lives here), and the session is
read back into the same ghost.json ghost.mjs writes: {traces:[{source_trace_id, pts}],
jumpers:[{source_trace_id, from, to, a, b, len}], ...}.

Two board models:
  layers=1  one copper layer. What does not route is a jumper: the islands left on a net are
            joined, nearest pads first, and each join is one jumper.
  layers=2  copper + "J", a jumper layer with a high via cost and the maximum bend cost, so
            its routes come out as straight links. Every pad sits on copper only, so a J route
            must drop a via at both ends: the via cost IS the price of a jumper. Each J wire
            becomes one jumper, its ends the two vias (Edson's bridges as a second layer).

GND is routed like every net. There is no plane here, ever.

    python3 fastghost.py <circuit.json> [--drawing board.handroute] [--engine fastroute|freerouting]
        [--layers 1|2] [--out ghost.json] [--max-time 20] [--multi-start 4] [--threads 0]
        [--via-cost 300] [--passes 0] [--dsn-only out.dsn]
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netmap  # noqa: E402

# the tools live beside the code (tools/README.md: versions, sha256, GPL note); TRILHA_FASTROUTE_TOOLS overrides
TOOLS = os.environ.get("TRILHA_FASTROUTE_TOOLS", os.path.join(HERE, "tools"))
FASTROUTE = os.path.join(TOOLS, "fastroute-0.1.14", "fastroute")
# Freerouting 2.5.0: the official jar on a JDK. The native macOS arm64 CLI of the same release
# dies on every board here (GraalVM "SerializationConstructorAccessor class not found", FORK.md).
# The 64 MB jar is not copied into tools/ (it only feeds the freerouting engines, which lose to fastroute on
# every board measured); TRILHA_FREEROUTING_JAR points at one, else the engine refuses with a clear message.
FREEROUTING_JAR = os.environ.get("TRILHA_FREEROUTING_JAR",
                                 os.path.join(TOOLS, "freerouting-2.5.0", "freerouting-2.5.0.jar"))
JAVA = os.environ.get("TRILHA_JAVA", "/opt/homebrew/opt/openjdk/bin/java")

RES = 10            # DSN resolution: 10 units per um (0.1 um)
# Merge into trilha (2026-11-04), found by verify.py at 0.3 mm on rev3: trilha cuts a pill pad as its bounding
# rect (circuitgeom.copper_shapes) and verify/netmap measure it so. Routed against the true pill, fastroute
# passed U3's and J1's pill corners at 0.11-0.26 mm. So the router sees the rect, as the laser cuts it.
# TRILHA_PILL_AS=pill restores the exact pill (the fork's measured runs).
PILL_AS = os.environ.get("TRILHA_PILL_AS", "rect")
# netmap rounds pad sizes to 0.01 mm (a pad can read 0.005 mm wider than circuit.json), so the router keeps a
# hair more than the rule; ghost.json still says 0.3. TRILHA_CLEAR_MARGIN=0 restores the bare rule.
CLEAR_MARGIN = float(os.environ.get("TRILHA_CLEAR_MARGIN", "0.01"))
CU, JL = "F.Cu", "J"


def um(v):
    return round(v * 1000.0, 1)


# ------------------------------------------------------------------ the board as drawn

def board_model(cj_path, drawing=None):
    """-> dict: pads (exact copper), nets (label -> pad idx), stid (label -> a source_trace_id
    the page resolves to that label), outline, holes, keepouts, the moved cj itself."""
    d = drawing or {}
    moves, board = d.get("moves") or {}, d.get("board") or {}
    x = netmap.extract(cj_path, moves=moves, board=board)      # labels, names, keep-outs
    cj = json.load(open(cj_path))
    netmap.apply_moves(cj, moves)
    netmap.apply_board(cj, board)
    by = lambda t: [e for e in cj if e.get("type") == t]
    els = by("pcb_plated_hole") + by("pcb_smtpad")               # extract()'s order
    assert len(els) == len(x["pads"]), "pad lists disagree"
    pads = []
    for i, (e, p) in enumerate(zip(els, x["pads"])):
        assert abs(e["x"] - p["x"]) < 0.01 and abs(e["y"] - p["y"]) < 0.01, "pad %d moved apart" % i
        pads.append(dict(p, i=i, port=e.get("pcb_port_id"), geom=pad_shape(e),
                         tht=e["type"] == "pcb_plated_hole"))
    # label -> a source id the page's _label_st maps back to that label
    lab_of_port = {}
    for p, e in zip(pads, els):
        if e.get("pcb_port_id"):
            lab_of_port[e["pcb_port_id"]] = p["net"]
    sp2pcb = {e.get("source_port_id"): e["pcb_port_id"] for e in by("pcb_port")}
    stid = {}
    for t in by("source_trace"):
        pids = t.get("connected_source_port_ids") or []
        if pids:
            lab = lab_of_port.get(sp2pcb.get(pids[0]))
            if lab and lab not in stid:
                stid[lab] = t["source_trace_id"]
    nets = x["nets"]
    missing = [k for k in nets if k not in stid]
    assert not missing, "nets without a source_trace: %s" % missing
    bd = by("pcb_board")[0]
    if bd.get("outline"):
        outline = [(q["x"], q["y"]) for q in bd["outline"]]
    else:
        cx, cy = bd.get("center", {}).get("x", 0), bd.get("center", {}).get("y", 0)
        w, h = bd["width"], bd["height"]
        outline = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    holes = [(e["x"], e["y"], e.get("hole_diameter") or 1.0) for e in by("pcb_hole")]
    return {"cj": cj, "pads": pads, "nets": nets, "stid": stid, "outline": outline,
            "holes": holes, "keepouts": x["keepouts"]}


def pad_shape(e):
    """exact copper of a pad: ('c', x, y, r) | ('rect', x, y, w, h) | ('pill', x, y, w, h), axis-aligned
    unless the part was turned by a free angle: then rect / pill carry the tilt in degrees as a 6th item"""
    g = _pad_shape0(e)
    t = e.get("trilha_rot") or 0
    return g + (t,) if t and g[0] in ("rect", "pill") else g


def _pad_shape0(e):
    x, y, s = e["x"], e["y"], e.get("shape")
    if e["type"] == "pcb_smtpad":
        if s == "circle":
            return ("c", x, y, e["radius"])
        if s == "pill":
            return ("pill", x, y, e["width"], e["height"])
        if s == "rect":
            return ("rect", x, y, e["width"], e["height"])
        raise ValueError("smtpad shape %s" % s)
    if s == "circle":
        return ("c", x, y, e["outer_diameter"] / 2)
    if s in ("pill", "oval"):
        return ("pill", x, y, e["outer_width"], e["outer_height"])
    if e.get("rect_pad_width"):
        return ("rect", x, y, e["rect_pad_width"], e["rect_pad_height"])
    raise ValueError("plated hole shape %s" % s)


def keepout_shapes(k):
    """a netmap keep-out -> ('rect', x0,y0,x1,y1) | ('c', x,y,r) | ('poly', pts)"""
    if "poly" in k:
        return ("poly", [tuple(q) for q in k["poly"]])
    if "r" in k:
        return ("c", k["x"], k["y"], k["r"])
    return ("rect", k["x"] - k["w"] / 2, k["y"] - k["h"] / 2, k["x"] + k["w"] / 2, k["y"] + k["h"] / 2)


# ------------------------------------------------------------------ DSN

def q(s):
    return '"%s"' % str(s).replace('"', "'")


def to_dsn(m, layers=1, width=0.3, clearance=0.3, via_d=1.0, via_drill=0.5):
    """the DSN text and the pin map. Every pad is its own one-pin part at its absolute place,
    on copper only; a pad on no net is still there, as an obstacle."""
    L = [CU] + ([JL] if layers == 2 else [])
    W, C = um(width), um(clearance + CLEAR_MARGIN)
    out = ["(pcb trilha",
           '  (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "trilha-fastroute") (host_version "1"))',
           "  (resolution um %d)" % RES, "  (unit um)", "  (structure"]
    for k, ln in enumerate(L):
        out.append("    (layer %s (type signal) (property (index %d)))" % (ln, k))
    ol = m["outline"] + [m["outline"][0]]
    out.append("    (boundary (path pcb 0 %s))" % " ".join("%s %s" % (um(px), um(py)) for px, py in ol))
    via = "JUMPER_%d" % int(um(via_d))
    out.append("    (via %s)" % via)
    out.append("    (rule (width %s) (clearance %s) (clearance %s (type default_smd)) (clearance %s (type smd_smd)))" % (W, C, C, C))
    n = 0
    for (hx, hy, hd) in m["holes"]:          # mounting holes: no copper, no wire over them
        for ln in L:
            n += 1
            out.append("    (keepout %s (circle %s %s %s %s))" % (q("hole%d" % n), ln, um(hd), um(hx), um(hy)))
    for k in m["keepouts"]:
        s = keepout_shapes(k)
        for ln in L:
            n += 1
            if s[0] == "rect":
                out.append("    (keepout %s (rect %s %s %s %s %s))" % (q("ko%d" % n), ln, um(s[1]), um(s[2]), um(s[3]), um(s[4])))
            elif s[0] == "c":
                out.append("    (keepout %s (circle %s %s %s %s))" % (q("ko%d" % n), ln, um(2 * s[3]), um(s[1]), um(s[2])))
            else:
                pts = s[1] + [s[1][0]]
                out.append("    (keepout %s (polygon %s 0 %s))" % (q("ko%d" % n), ln, " ".join("%s %s" % (um(a), um(b)) for a, b in pts)))
    out.append("  )")
    # placement + library: one image per pad
    stacks, pin_of = {}, {}
    plc, imgs = ["  (placement"], []
    for p in m["pads"]:
        g = p["geom"]
        if g[0] == "c":
            key, shp = "C%s" % um(2 * g[3]), "(circle %s %s)" % (CU, um(2 * g[3]))
        elif len(g) > 5 and (g[0] == "rect" or PILL_AS == "rect"):         # tilted by a free angle: a polygon
            t_ = math.radians(g[5]); cs, sn = math.cos(t_), math.sin(t_)
            w2, h2 = um(g[3]) / 2, um(g[4]) / 2
            pts = [(round(a * cs - b * sn, 1), round(a * sn + b * cs, 1)) for a, b in ((-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2))]
            key = "T%sx%sr%s" % (um(g[3]), um(g[4]), round(g[5], 3))
            shp = "(polygon %s 0 %s)" % (CU, " ".join("%s %s" % q_ for q_ in pts + pts[:1]))
        elif g[0] == "rect" or (g[0] == "pill" and PILL_AS == "rect"):     # a pill as the laser cuts it
            w2, h2 = um(g[3]) / 2, um(g[4]) / 2
            key, shp = "R%sx%s" % (um(g[3]), um(g[4])), "(rect %s %s %s %s %s)" % (CU, -w2, -h2, w2, h2)
        else:                                 # pill: a path of the short side's width
            w_, h_ = g[3], g[4]
            r = min(w_, h_)
            ax, ay = (max(0.0, (w_ - h_) / 2), 0.0) if w_ >= h_ else (0.0, max(0.0, (h_ - w_) / 2))
            if len(g) > 5:                    # tilted: the path's ends turn with the pad
                t_ = math.radians(g[5]); ax, ay = ax * math.cos(t_) - ay * math.sin(t_), ax * math.sin(t_) + ay * math.cos(t_)
            key = "P%sx%s%s" % (um(w_), um(h_), ("r%s" % round(g[5], 3)) if len(g) > 5 else "")
            shp = "(path %s %s %s %s %s %s)" % (CU, um(r), um(-ax), um(-ay), um(ax), um(ay))
        if key not in stacks:
            stacks[key] = "    (padstack %s (shape %s) (attach off))" % (key, shp)
        ref = "P%d" % p["i"]
        plc.append("    (component IMG_%s (place %s %s %s front 0))" % (ref, ref, um(g[1]), um(g[2])))
        imgs.append("    (image IMG_%s (pin %s 1 0 0))" % (ref, key))
        pin_of[p["i"]] = "%s-1" % ref
    plc.append("  )")
    out += plc
    out.append("  (library")
    out += imgs
    out += stacks.values()
    vshape = " ".join("(shape (circle %s %s))" % (ln, um(via_d)) for ln in L)
    out.append("    (padstack %s %s (attach off))" % (via, vshape))
    out.append("  )")
    out.append("  (network")
    for lab, idx in m["nets"].items():
        out.append("    (net %s (pins %s))" % (q(lab), " ".join(pin_of[i] for i in idx)))
    out.append("    (class default %s (circuit (use_via %s)) (rule (width %s) (clearance %s)))" % (
        " ".join(q(k) for k in m["nets"]), via, W, C))
    out.append("  )")
    out.append("  (wiring)")
    out.append(")")
    return "\n".join(out) + "\n", pin_of


# ------------------------------------------------------------------ SES

def sexp(s):
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)
    st = [[]]
    for t in toks:
        if t == "(":
            st.append([])
        elif t == ")":
            if len(st) == 1:
                break
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t.strip('"'))
    return st[0]


def parse_ses(path):
    """-> {"wires": [{net, layer, width, pts}], "vias": [{net, x, y}]} in mm"""
    txt = open(path).read()
    r = re.search(r"\(routes\s*\(resolution\s+(\w+)\s+(\d+)\)", txt)
    unit, per = (r.group(1), int(r.group(2))) if r else ("um", RES)
    k = {"um": 0.001, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[unit] / per
    wires, vias = [], []
    i = txt.find("(network_out")
    if i < 0:
        return {"wires": wires, "vias": vias}
    for net in sexp(txt[i:])[0][1:]:
        if not isinstance(net, list) or net[0] != "net":
            continue
        name = net[1]
        for w in net[2:]:
            if not isinstance(w, list):
                continue
            if w[0] == "wire":
                path = next((p for p in w[1:] if isinstance(p, list) and p[0] == "path"), None)
                if not path:
                    continue
                pts = [(float(path[j]) * k, float(path[j + 1]) * k) for j in range(3, len(path) - 1, 2)]
                wires.append({"net": name, "layer": path[1], "width": float(path[2]) * k, "pts": pts})
            elif w[0] == "via":
                vias.append({"net": name, "x": float(w[2]) * k, "y": float(w[3]) * k})
    return {"wires": wires, "vias": vias}


# ------------------------------------------------------------------ engines

def run_engine(engine, dsn_path, ses_path, layers=1, max_time=20, multi_start=4, threads=0,
               via_cost=300, passes=0, report=None):
    if engine == "fastroute":
        if not os.access(FASTROUTE, os.X_OK):
            raise RuntimeError("fastroute: no binary at %s (tools/README.md)" % FASTROUTE)
        cmd = [FASTROUTE, "-de", dsn_path, "-do", ses_path, "--router.min_trace_width_um=300",
               "--multi-start=%d" % multi_start]
        if max_time:
            cmd.append("--max-time=%s" % max_time)
        if threads:
            cmd.append("--router.autorouter.max_threads=%d" % threads)
        if report:
            cmd.append("--report=%s" % report)
    elif engine == "freerouting":
        if not os.path.exists(FREEROUTING_JAR):
            raise RuntimeError("freerouting: no jar at %s (set TRILHA_FREEROUTING_JAR; tools/README.md)" % FREEROUTING_JAR)
        cmd = [JAVA, "-jar", FREEROUTING_JAR, "-de", dsn_path, "-do", ses_path, "--gui.enabled=false",
               "--router.automatic_neckdown=false"]
        if max_time:
            cmd.append("--router.job_timeout=00:%02d:%02d" % (int(max_time) // 60, int(max_time) % 60))
    else:
        raise ValueError("engine %s" % engine)
    if passes:
        cmd.append("--router.autorouter.max_passes=%d" % passes)
    if layers == 2:
        cmd += ["--router.scoring.via_costs=%d" % via_cost, "--router.layers.bend_cost=0,9.9"]
    # no fanout stage: on these boards every pad is a one-layer pad, so fanout would drop a
    # via (a jumper end) beside each one whatever the via cost
    cmd.append("--router.fanout.enabled=false")
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True,
                       timeout=(max_time or 600) * 3 + 120)
    secs = time.time() - t0
    open(os.path.join(os.path.dirname(dsn_path), "engine.log"), "w").write(r.stdout + r.stderr)
    if r.returncode != 0 or not os.path.exists(ses_path):
        raise RuntimeError("%s failed (%d): %s" % (engine, r.returncode, (r.stderr or r.stdout)[-600:]))
    return secs, r.stdout + r.stderr


# ------------------------------------------------------------------ ghost.json

def _seg_d(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def islands(m, wires, vias):
    """per net: lists of pad indices joined by copper (F.Cu wires + vias), by endpoint touch
    and same-net segment contact. Light on purpose: the honest measure is measure.py."""
    out = {}
    for lab, idx in m["nets"].items():
        segs = [(a, b) for w in wires if w["net"] == lab and w["layer"] == CU
                for a, b in zip(w["pts"], w["pts"][1:])]
        par = {}

        def f(a):
            par.setdefault(a, a)
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a

        def u(a, b):
            par[f(a)] = f(b)
        for i in idx:
            f(("p", i))
        for s, (a, b) in enumerate(segs):
            f(("s", s))
            for i in idx:
                if _pad_d(m["pads"][i]["geom"], a, b) <= 0.16:
                    u(("s", s), ("p", i))
        for s, (a, b) in enumerate(segs):
            for t in range(s + 1, len(segs)):
                c, d = segs[t]
                if min(_seg_d(a, c, d), _seg_d(b, c, d), _seg_d(c, a, b), _seg_d(d, a, b)) <= 0.3 or _cross(a, b, c, d):
                    u(("s", s), ("s", t))
        groups = {}
        for i in idx:
            groups.setdefault(f(("p", i)), []).append(i)
        out[lab] = list(groups.values())
    return out


def _cross(a, b, c, d):
    def o(p, q_, r):
        return (q_[0] - p[0]) * (r[1] - p[1]) - (q_[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    return d1 * d2 < 0 and d3 * d4 < 0


def _pad_d(g, a, b):
    """centreline of segment a-b to the pad's copper edge (0 inside)"""
    if len(g) > 5 and g[5]:               # tilted pad: turn the segment into the pad's own frame (distances survive)
        t_ = math.radians(-g[5]); cs, sn = math.cos(t_), math.sin(t_)
        tr = lambda q_: (g[1] + (q_[0] - g[1]) * cs - (q_[1] - g[2]) * sn, g[2] + (q_[0] - g[1]) * sn + (q_[1] - g[2]) * cs)
        a, b, g = tr(a), tr(b), g[:5]
    if g[0] == "c":
        return max(0.0, _seg_d((g[1], g[2]), a, b) - g[3])
    if g[0] == "pill":
        w, h = g[3], g[4]
        r = min(w, h) / 2
        ax, ay = (w / 2 - r, 0) if w >= h else (0, h / 2 - r)
        c1, c2 = (g[1] - ax, g[2] - ay), (g[1] + ax, g[2] + ay)
        dd = min(_seg_d(c1, a, b), _seg_d(c2, a, b), _seg_d(a, c1, c2), _seg_d(b, c1, c2))
        if _cross(a, b, c1, c2):
            dd = 0
        return max(0.0, dd - r)
    x0, y0, x1, y1 = g[1] - g[3] / 2, g[2] - g[4] / 2, g[1] + g[3] / 2, g[2] + g[4] / 2
    if any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in (a, b)):
        return 0.0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    ed = [(cs[k], cs[(k + 1) % 4]) for k in range(4)]
    if any(_cross(a, b, c, d) for c, d in ed):
        return 0.0
    return min(min(_seg_d(c, a, b), _seg_d(a, c, d), _seg_d(b, c, d)) for c, d in ed)


def nearest_pad(m, lab, pt):
    idx = m["nets"].get(lab) or range(len(m["pads"]))
    return min(idx, key=lambda i: math.hypot(m["pads"][i]["x"] - pt[0], m["pads"][i]["y"] - pt[1]))


def make_ghost_json(m, ses, layers, width, clearance, extra):
    wires, vias = ses["wires"], ses["vias"]
    traces = [{"source_trace_id": m["stid"].get(w["net"], w["net"]),
               "pts": [[round(x, 3), round(y, 3)] for x, y in w["pts"]]}
              for w in wires if w["layer"] == CU and len(w["pts"]) > 1]
    jumpers = []
    # the jumper layer's wires: each one a bridge, its ends the two vias
    for w in wires:
        if w["layer"] != JL or len(w["pts"]) < 2:
            continue
        a, b = w["pts"][0], w["pts"][-1]
        ia = nearest_pad(m, w["net"], a)
        others = [i for i in m["nets"].get(w["net"], []) if i != ia] or [ia]   # a bridge joins two pads
        ib = min(others, key=lambda i: math.hypot(m["pads"][i]["x"] - b[0], m["pads"][i]["y"] - b[1]))
        jumpers.append({"source_trace_id": m["stid"].get(w["net"], w["net"]),
                        "from": m["pads"][ia]["name"], "to": m["pads"][ib]["name"],
                        "a": [round(a[0], 3), round(a[1], 3)], "b": [round(b[0], 3), round(b[1], 3)],
                        "len": round(math.hypot(b[0] - a[0], b[1] - a[1]), 1),
                        "bends": len(w["pts"]) - 2, "layer": "J"})
    # what is still apart on copper (with the J wires counted as joins): nearest pads of
    # the islands, joined like Prim, one jumper per join
    joined = wires if layers == 1 else wires + [dict(w, layer=CU) for w in wires if w["layer"] == JL]
    isl = islands(m, joined, vias)
    for lab, groups in isl.items():
        if len(groups) < 2:
            continue
        done = [groups[0]]
        rest = groups[1:]
        while rest:
            best = None
            for gi, g in enumerate(rest):
                for i in g:
                    for d_ in done:
                        for j in d_:
                            pi, pj = m["pads"][i], m["pads"][j]
                            dd = math.hypot(pi["x"] - pj["x"], pi["y"] - pj["y"])
                            if best is None or dd < best[0]:
                                best = (dd, gi, j, i)
            dd, gi, j, i = best
            pj, pi = m["pads"][j], m["pads"][i]
            jumpers.append({"source_trace_id": m["stid"][lab], "from": pj["name"], "to": pi["name"],
                            "a": [pj["x"], pj["y"]], "b": [pi["x"], pi["y"]], "len": round(dd, 1)})
            done.append(rest.pop(gi))
    pairs = sum(len(v) - 1 for v in m["nets"].values())
    unjoined = sum(len(g) - 1 for g in isl.values())
    copper = sum(len(g) - 1 for g in islands(m, wires, vias).values()) if layers == 2 else unjoined
    return dict(extra, width=width, clearance=clearance, pairs=pairs, routed=pairs - copper,
                traces=traces, jumpers=jumpers, layers=layers)


def route(cj_path, drawing=None, engine="fastroute", layers=1, width=0.3, clearance=0.3,
          max_time=20, multi_start=4, threads=0, via_cost=300, passes=0, keep=None):
    """the whole trip: board -> DSN -> engine -> SES -> ghost dict. keep: a folder to leave
    the .dsn/.ses/report in (else a temp folder, removed)."""
    t0 = time.time()
    m = board_model(cj_path, drawing)
    dsn, _ = to_dsn(m, layers, width, clearance)
    tmpd = keep or tempfile.mkdtemp(prefix="fastghost-")
    os.makedirs(tmpd, exist_ok=True)
    dp, sp, rp = (os.path.join(tmpd, "board.dsn"), os.path.join(tmpd, "board.ses"),
                  os.path.join(tmpd, "report.json"))
    open(dp, "w").write(dsn)
    if os.path.exists(sp):
        os.remove(sp)
    try:
        rsecs, log = run_engine(engine, dp, sp, layers, max_time, multi_start, threads, via_cost,
                                passes, report=rp if engine == "fastroute" else None)
        ses = parse_ses(sp)
    finally:
        if not keep:
            import shutil
            shutil.rmtree(tmpd, ignore_errors=True)
    g = make_ghost_json(m, ses, layers, width, clearance,
                        {"engine": engine, "router_secs": round(rsecs, 2)})
    g["secs"] = round(time.time() - t0, 1)
    return g, m, ses


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cj")
    ap.add_argument("--drawing")
    ap.add_argument("--engine", default="fastroute")
    ap.add_argument("--layers", type=int, default=1)
    ap.add_argument("--out")
    ap.add_argument("--max-time", type=float, default=20)
    ap.add_argument("--multi-start", type=int, default=4)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--via-cost", type=int, default=300)
    ap.add_argument("--passes", type=int, default=0)
    ap.add_argument("--keep")
    ap.add_argument("--dsn-only")
    ap.add_argument("--source-mtime", type=float)
    ap.add_argument("--moves-hash")
    a = ap.parse_args(argv)
    drawing = json.load(open(a.drawing)) if a.drawing and os.path.exists(a.drawing) else {}
    if a.dsn_only:
        m = board_model(a.cj, drawing)
        open(a.dsn_only, "w").write(to_dsn(m, a.layers)[0])
        print("dsn: %d pads, %d nets -> %s" % (len(m["pads"]), len(m["nets"]), a.dsn_only))
        return 0
    g, m, ses = route(a.cj, drawing, a.engine, a.layers, max_time=a.max_time, multi_start=a.multi_start,
                      threads=a.threads, via_cost=a.via_cost, passes=a.passes, keep=a.keep)
    g["made"] = time.time()
    g["source_mtime"] = a.source_mtime if a.source_mtime is not None else os.path.getmtime(a.cj)
    if a.moves_hash:
        g["moves_hash"] = a.moves_hash
    out = a.out or os.path.join(os.path.dirname(a.cj), "ghost.json")
    json.dump(g, open(out, "w"))
    print("ghost (%s, %d layer%s): %d/%d pairs on copper, %d jumpers, %.1f s (router %.1f s) -> %s" % (
        a.engine, a.layers, "" if a.layers == 1 else "s", g["routed"], g["pairs"], len(g["jumpers"]),
        g["secs"], g["router_secs"], out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
