#!/usr/bin/env python3
"""measure.py · one honest yardstick for every ghost engine (trilha-fastroute, 2026-11-04).

Measures a route against the board AS DRAWN (moves + board applied, exact pad copper from
circuit.json, never from the DSN or the router's own report):
  - pairs routed on copper = sum(pads-1) - sum(copper islands - 1) per net (netmap's nets)
  - clearance violations at 0.3 mm: trace-trace and trace-pad of different nets, via-trace,
    via-pad (copper layer); trace/via to a mounting hole edge; anything inside a keep-out
  - shorts: different-net copper that touches (gap <= 0)
  - min trace width, jumper-layer wires (count, bends, length)

  python3 measure.py <circuit.json> <board.handroute> (--ses board.ses | --ghost ghost.json) [--label X] [--json]

Geometry follows check.py (research/ghost-krt), extended to plated holes, pills, vias,
holes and keep-outs. A trace whose net cannot be named is an error, not a free pass.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORK = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, FORK)
import fastghost  # noqa: E402  (board_model + parse_ses: the same moved geometry)

CL, TOL = 0.3, 0.005          # a gap under 0.295 mm is a violation
VIA_D = 1.0


def seg_d(p, a, b):
    return fastghost._seg_d(p, a, b)


def seg_seg(a, b, c, d):
    if fastghost._cross(a, b, c, d):
        return 0.0
    return min(seg_d(a, c, d), seg_d(b, c, d), seg_d(c, a, b), seg_d(d, a, b))


def pad_gap(g, a, b):
    return fastghost._pad_d(g, a, b)


def poly_inside(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


def label_by_stid(cj):
    """source_trace_id / source_net_id -> netmap label (as netmap._label_st does)"""
    by = lambda t: [e for e in cj if e.get("type") == t]
    par = {}

    def f(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for t in by("source_trace"):
        ids = [("p", i) for i in t.get("connected_source_port_ids", [])] + [("n", i) for i in t.get("connected_source_net_ids", [])]
        for a in ids[1:]:
            par[f(a)] = f(ids[0])
    return f, by


def measure(cj_path, drawing, ses_path=None, ghost_path=None, width=0.3):
    m = fastghost.board_model(cj_path, drawing)
    pads = m["pads"]
    # port -> label, root -> label (for stid lookup)
    f, by = label_by_stid(m["cj"])
    pcb2sp = {e["pcb_port_id"]: e.get("source_port_id") for e in by("pcb_port")}
    root_lab = {}
    for p in pads:
        if p["net"] and p["port"]:
            root_lab[f(("p", pcb2sp[p["port"]]))] = p["net"]
    stid_lab = {}
    for t in by("source_trace"):
        ids = t.get("connected_source_port_ids", [])
        if ids:
            stid_lab[t["source_trace_id"]] = root_lab.get(f(("p", ids[0])))
    for n in by("source_net"):
        stid_lab[n["source_net_id"]] = root_lab.get(f(("n", n["source_net_id"])))

    wires, vias = [], []
    if ses_path:
        s = fastghost.parse_ses(ses_path)
        wires = [w for w in s["wires"] if len(w["pts"]) > 1]
        vias = s["vias"]
    else:
        g = json.load(open(ghost_path))
        for t in g.get("traces", []):
            sid = t.get("source_trace_id") or ""
            lab = stid_lab.get(sid) or stid_lab.get(sid.split("__")[0])
            if lab is None:          # last resort: the net of a pad an end touches
                for pt in (t["pts"][0], t["pts"][-1]):
                    for p in pads:
                        if p["net"] and pad_gap(p["geom"], tuple(pt), tuple(pt)) <= 0.01:
                            lab = p["net"]
                            break
                    if lab:
                        break
            if lab is None:
                raise SystemExit("trace %s: no net" % sid)
            wires.append({"net": lab, "layer": fastghost.CU, "width": width, "pts": [tuple(q) for q in t["pts"]]})
    unknown = {w["net"] for w in wires} - set(m["nets"])
    if unknown:
        raise SystemExit("wires on unknown nets: %s" % unknown)

    cu = [w for w in wires if w["layer"] == fastghost.CU]
    jw = [w for w in wires if w["layer"] != fastghost.CU]
    segs = []
    for wi, w in enumerate(cu):
        for a, b in zip(w["pts"], w["pts"][1:]):
            if a != b:
                segs.append((w["net"], tuple(a), tuple(b), w["width"], wi))
    widths = [w["width"] for w in cu]

    # ---- connectivity on copper
    par = {}

    def cf(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def cu_(a, b):
        par[cf(a)] = cf(b)
    viols = collections.Counter()
    shorts = collections.Counter()
    worst = {}

    def note(kind, gap, where):
        if gap < CL - TOL:
            viols[kind] += 1
            if kind not in worst or gap < worst[kind][0]:
                worst[kind] = (round(gap, 3), where)
        if gap <= 1e-6:
            shorts[kind] += 1

    for i, (net, a, b, w, _) in enumerate(segs):
        cf(("s", i))
        for p in pads:
            gp = pad_gap(p["geom"], a, b) - w / 2
            if p["net"] == net:
                if gp <= 0.01:
                    cu_(("s", i), ("p", p["i"]))
            else:
                note("trace-pad", gp, (net, p["name"], a))
    for k, v in enumerate(vias):
        cf(("v", k))
        c = (v["x"], v["y"])
        for p in pads:
            gp = pad_gap(p["geom"], c, c) - VIA_D / 2
            if p["net"] == v["net"]:
                if gp <= 0.01:
                    cu_(("v", k), ("p", p["i"]))
            else:
                note("via-pad", gp, (v["net"], p["name"], c))
        for i, (net, a, b, w, _) in enumerate(segs):
            gp = seg_d(c, a, b) - w / 2 - VIA_D / 2
            if net == v["net"]:
                if gp <= 0.01:
                    cu_(("v", k), ("s", i))
            else:
                note("via-trace", gp, (v["net"], net, c))
        for k2 in range(k + 1, len(vias)):
            v2 = vias[k2]
            gp = math.hypot(v2["x"] - v["x"], v2["y"] - v["y"]) - VIA_D
            if v2["net"] != v["net"]:
                note("via-via", gp, (v["net"], v2["net"], c))
    # trace-trace, bucketed
    G = 2.0
    grid = collections.defaultdict(list)
    for i, (net, a, b, w, _) in enumerate(segs):
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        mg = w + CL
        for gx in range(int(math.floor((x0 - mg) / G)), int(math.floor((x1 + mg) / G)) + 1):
            for gy in range(int(math.floor((y0 - mg) / G)), int(math.floor((y1 + mg) / G)) + 1):
                grid[(gx, gy)].append(i)
    seen = set()
    for ids in grid.values():
        for ii in range(len(ids)):
            for jj in range(ii + 1, len(ids)):
                i, j = ids[ii], ids[jj]
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                A, B = segs[i], segs[j]
                gp = seg_seg(A[1], A[2], B[1], B[2]) - A[3] / 2 - B[3] / 2
                if A[0] == B[0]:
                    if gp <= 0.01:
                        cu_(("s", i), ("s", j))
                else:
                    note("trace-trace", gp, (A[0], B[0], A[1]))
    # holes and keep-outs (copper and vias)
    for (hx, hy, hd) in m["holes"]:
        for net, a, b, w, _ in segs:
            note("trace-hole", seg_d((hx, hy), a, b) - w / 2 - hd / 2, (net, "hole", (hx, hy)))
        for v in vias:
            note("via-hole", math.hypot(v["x"] - hx, v["y"] - hy) - VIA_D / 2 - hd / 2, (v["net"], "hole", (hx, hy)))
    ko_hits = 0
    for k in m["keepouts"]:
        s = fastghost.keepout_shapes(k)
        if s[0] == "rect":
            g = ("rect", (s[1] + s[3]) / 2, (s[2] + s[4]) / 2, s[3] - s[1], s[4] - s[2])
            for net, a, b, w, _ in segs:
                if pad_gap(g, a, b) - w / 2 < -1e-6:
                    ko_hits += 1
        elif s[0] == "c":
            for net, a, b, w, _ in segs:
                if seg_d((s[1], s[2]), a, b) - w / 2 < s[3] - 1e-6:
                    ko_hits += 1
        else:
            for net, a, b, w, _ in segs:
                if poly_inside(a, s[1]) or poly_inside(b, s[1]):
                    ko_hits += 1
    # ---- islands per net
    jumpers_needed = 0
    open_nets = {}
    for lab, idx in m["nets"].items():
        r = {cf(("p", i)) for i in idx}
        if len(r) > 1:
            open_nets[lab] = len(r)
            jumpers_needed += len(r) - 1
    pairs = sum(len(v) - 1 for v in m["nets"].values())
    jl = [(w["net"], len(w["pts"]) - 2, sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(w["pts"], w["pts"][1:]))) for w in jw]
    return {
        "pads": len(pads), "nets": len(m["nets"]), "pairs": pairs,
        "copper_pairs": pairs - jumpers_needed, "jumpers_needed": jumpers_needed, "open_nets": open_nets,
        "violations": sum(viols.values()), "by_kind": dict(viols), "worst": worst,
        "shorts": sum(shorts.values()), "shorts_by_kind": dict(shorts), "keepout_hits": ko_hits,
        "min_width": round(min(widths), 3) if widths else None, "cu_wires": len(cu), "vias": len(vias),
        "j_wires": len(jl), "j_bends": sum(x[1] for x in jl), "j_len": round(sum(x[2] for x in jl), 1),
        "cu_len": round(sum(math.hypot(b[0] - a[0], b[1] - a[1]) for _, a, b, _, _ in segs), 1),
    }


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cj")
    ap.add_argument("drawing")
    ap.add_argument("--ses")
    ap.add_argument("--ghost")
    ap.add_argument("--label", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    d = json.load(open(a.drawing)) if os.path.exists(a.drawing) else {}
    r = measure(a.cj, d, a.ses, a.ghost)
    r["label"] = a.label
    if a.json:
        print(json.dumps(r))
    else:
        print("== %s" % a.label)
        for k, v in r.items():
            print("  %s: %s" % (k, v))


if __name__ == "__main__":
    main(sys.argv[1:])
