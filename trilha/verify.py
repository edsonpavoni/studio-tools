"""
verify.py — independent verification of a hand-routed board.

The drawing UI ticks connections live, but the UI is not trusted: this reimplements
the connectivity and clearance checks from the pad/net data and the saved strokes,
and it is what the converter runs before writing a laser file. If the two disagree,
this one wins.
"""

import math


def _dist_pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = ((px - ax) * dx + (py - ay) * dy) / L2 if L2 else 0.0
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _dist_pt_stroke(px, py, pts):
    return min(_dist_pt_seg(px, py, pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1])
               for i in range(len(pts) - 1))


def _seg_seg(ax, ay, bx, by, cx, cy, dx, dy):
    """Distance between segments AB and CD. Vertex-to-segment alone is NOT enough:
    two long segments crossing near mid-span have their closest point far from any
    vertex, and that blindness let six real welds through on 2026-08-22."""
    # if they intersect, distance is zero
    def ccw(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    d1 = ccw(cx, cy, dx, dy, ax, ay)
    d2 = ccw(cx, cy, dx, dy, bx, by)
    d3 = ccw(ax, ay, bx, by, cx, cy)
    d4 = ccw(ax, ay, bx, by, dx, dy)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(_dist_pt_seg(ax, ay, cx, cy, dx, dy),
               _dist_pt_seg(bx, by, cx, cy, dx, dy),
               _dist_pt_seg(cx, cy, ax, ay, bx, by),
               _dist_pt_seg(dx, dy, ax, ay, bx, by))


def _bbox(pts, r=0.0):
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
    return (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)


def _bbox_apart(a, b, d):
    """True when the two boxes are more than d apart (so the strokes inside them are too)"""
    return a[0] - b[2] > d or b[0] - a[2] > d or a[1] - b[3] > d or b[1] - a[3] > d


def _dist_strokes(a, b):
    m = 1e9
    for i in range(len(a) - 1):
        for j in range(len(b) - 1):
            m = min(m, _seg_seg(a[i][0], a[i][1], a[i+1][0], a[i+1][1],
                                b[j][0], b[j][1], b[j+1][0], b[j+1][1]))
    return m


def _pad_r(p):
    return max(p["d"], p.get("pad_w") or 0, p.get("pad_h") or 0) / 2.0


def _seg_rect(ax, ay, bx, by, cx, cy, hw, hh):
    """Distance from segment AB to an axis-aligned rect centred (cx,cy), half-size
    (hw,hh). A circle model under-reaches a square pad's CORNER by 0.41r - more
    than the whole clearance floor - which hid six real welds on 2026-08-22."""
    if (abs(ax - cx) <= hw and abs(ay - cy) <= hh) or        (abs(bx - cx) <= hw and abs(by - cy) <= hh):
        return 0.0
    corners = [(cx - hw, cy - hh), (cx + hw, cy - hh),
               (cx + hw, cy + hh), (cx - hw, cy + hh)]
    m = 1e18
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        m = min(m, _seg_seg(ax, ay, bx, by, x1, y1, x2, y2))
    return m


def _stroke_pad_surf(s, p):
    """Surface distance between a stroke and a pad's real footprint."""
    pts = s["pts"]
    if p.get("shape") == "rect":
        hw = (p.get("pad_w") or p["d"]) / 2.0
        hh = (p.get("pad_h") or p["d"]) / 2.0
        if p.get("rot"):                  # a free-angle pad: the stroke turned into the pad's own frame, its true size
            t = math.radians(-p["rot"]); cs, sn = math.cos(t), math.sin(t)
            pts = [(p["x"] + (q[0] - p["x"]) * cs - (q[1] - p["y"]) * sn,
                    p["y"] + (q[0] - p["x"]) * sn + (q[1] - p["y"]) * cs) for q in pts]
            hw, hh = (p.get("pad_w0") or p["d"]) / 2.0, (p.get("pad_h0") or p["d"]) / 2.0
        m = min(_seg_rect(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1],
                          p["x"], p["y"], hw, hh)
                for i in range(len(pts) - 1))
        return m - s["w"] / 2.0
    return _dist_pt_stroke(p["x"], p["y"], pts) - s["w"] / 2.0 - _pad_r(p)


def _seg_hits(ax, ay, bx, by, cx, cy, dx, dy):
    """True if segments AB and CD properly cross (shared endpoints don't count)."""
    def ccw(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    d1 = ccw(cx, cy, dx, dy, ax, ay)
    d2 = ccw(cx, cy, dx, dy, bx, by)
    d3 = ccw(ax, ay, bx, by, cx, cy)
    d4 = ccw(ax, ay, bx, by, dx, dy)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _point_in_poly(px, py, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > py) != (y2 > py):
            xin = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < xin:
                inside = not inside
    return inside


def _dist_pt_poly(px, py, poly):
    n = len(poly)
    return min(_dist_pt_seg(px, py, poly[i][0], poly[i][1],
                            poly[(i + 1) % n][0], poly[(i + 1) % n][1])
               for i in range(n))


def pad_touch_groups(pads, strokes):
    """-> (find, n_p): the SAME union-find check() uses (stroke-pad contact <= 0.08, stroke-stroke
    contact within half-widths + 0.05), pads of one net NOT pre-joined. Shared by check(), the
    exemption below and full_check(), so every caller reads one geometry."""
    n_p, n_s = len(pads), len(strokes)
    parent = list(range(n_p + n_s))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    sbox = [_bbox(s["pts"], s["w"] / 2.0 + 0.1) for s in strokes]
    for si, s in enumerate(strokes):
        for pi, p in enumerate(pads):
            r = _pad_r(p)
            if _bbox_apart(sbox[si], (p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r), 0.2):
                continue
            if _stroke_pad_surf(s, p) <= 0.08:
                union(n_p + si, pi)
    for i in range(n_s):
        for j in range(i + 1, n_s):
            if _bbox_apart(sbox[i], sbox[j], 0.2):
                continue
            if _dist_strokes(strokes[i]["pts"], strokes[j]["pts"]) <= \
               (strokes[i]["w"] + strokes[j]["w"]) / 2.0 + 0.05:
                union(n_p + i, n_p + j)
    return find, n_p


def stroke_connected(pads, strokes):
    """-> [bool per stroke]: True when the stroke is copper that touches a pad, directly or through
    other strokes. A stroke or cluster touching no pad is ART (a composition on the board, Edson
    2026-11-05): the edge / hole / outline rules do not apply to it. Shorts still do: art that
    touches two nets' pads is connected to both, so it is a short and is caught by check()."""
    find, n_p = pad_touch_groups(pads, strokes)
    padroots = {find(i) for i in range(n_p)}
    return [find(n_p + si) in padroots for si in range(len(strokes))]


def check_board(board, strokes, pad_margin=0.5, edge_web=1.0, min_gap=0.271, stats=None, detail=False, conn_flags=None):
    """Rules for a board whose OUTLINE and free holes were drawn in the UI.

    Separate from check() because these are about the object, not the circuit:
    a laser cannot cut a self-crossing outline, copper that runs off the edge is
    copper that does not exist, and a hole too close to the rim tears its web of
    FR4 out. Returns a list of problem strings; empty means manufacturable.

    edge_web default 1.0 mm is an ASSUMPTION awaiting the PLAN-BOARD P5 coupon.
    Raise it there if the ladder says so.

    ART EXEMPTION (Edson 2026-11-05): the edge margin and the stroke-to-hole clearance apply only to
    strokes that are connected to a pad (stroke_connected). Strokes touching no pad are composition,
    not circuit: skipped here, and counted in stats["exempt"] when a dict is passed. A stroke that
    LEAVES the board is still reported (copper off the board is not a drawing).
    detail=True returns [{"msg", "x", "y", "kind"}] instead of strings."""
    problems = []
    def add(kind, msg, x, y):
        problems.append({"kind": kind, "msg": msg, "x": round(x, 2), "y": round(y, 2)})
    if conn_flags is None:
        conn_flags = stroke_connected(board.get("pads", []), strokes) if strokes else []
    if stats is not None:
        stats["exempt"] = sum(1 for f in conn_flags if not f)
    outline = board.get("outline")
    if not outline or len(outline) < 3:
        return ([] if not detail else []) if outline is None else (
            [{"kind": "outline", "msg": "board outline has fewer than 3 points", "x": 0, "y": 0}] if detail
            else ["board outline has fewer than 3 points"])
    n = len(outline)

    # 1. simple polygon: no edge may cross a non-adjacent edge
    for i in range(n):
        ax, ay = outline[i]
        bx, by = outline[(i + 1) % n]
        for j in range(i + 1, n):
            if j == i or (j + 1) % n == i or (i + 1) % n == j:
                continue
            cx, cy = outline[j]
            dx, dy = outline[(j + 1) % n]
            if _seg_hits(ax, ay, bx, by, cx, cy, dx, dy):
                add("outline", "outline crosses itself near (%.1f, %.1f)" % (ax, ay), ax, ay)
                break
        if problems:
            break

    # 2. every pad inside, with margin. A pad off the edge is not a board.
    for p in board.get("pads", []):
        r = _pad_r(p)
        if not _point_in_poly(p["x"], p["y"], outline):
            add("pad-edge", "pad %s is outside the board outline" % p["name"], p["x"], p["y"])
        elif _dist_pt_poly(p["x"], p["y"], outline) - r < pad_margin:
            add("pad-edge", "pad %s sits %.2f mm from the board edge (need %.2f)"
                % (p["name"], _dist_pt_poly(p["x"], p["y"], outline) - r, pad_margin), p["x"], p["y"])

    # 3. drawn copper inside, same margin: only copper connected to a pad (art is exempt, but off the board is off)
    for si, s in enumerate(strokes):
        for (qx, qy) in s["pts"]:
            if not _point_in_poly(qx, qy, outline):
                if not conn_flags[si]:
                    continue        # art past the outline is clipped to the board (page and export), not an error
                add("trace-edge", "a drawn trace leaves the board near (%.1f, %.1f)" % (qx, qy), qx, qy)
                break
            if not conn_flags[si]:
                continue
            if _dist_pt_poly(qx, qy, outline) - s["w"] / 2.0 < pad_margin:
                add("trace-edge", "a drawn trace runs %.2f mm from the board edge near (%.1f, %.1f)"
                    % (_dist_pt_poly(qx, qy, outline) - s["w"] / 2.0, qx, qy), qx, qy)
                break

    # 4. holes: inside, web to the rim, clearance to copper (art strokes exempt)
    for h in board.get("holes", []):
        hr = h["d"] / 2.0
        if not _point_in_poly(h["x"], h["y"], outline):
            add("hole-edge", "hole at (%.1f, %.1f) is outside the board" % (h["x"], h["y"]), h["x"], h["y"])
            continue
        web = _dist_pt_poly(h["x"], h["y"], outline) - hr
        if web < edge_web:
            add("hole-edge", "hole at (%.1f, %.1f) leaves a %.2f mm web to the edge (need %.2f)"
                % (h["x"], h["y"], web, edge_web), h["x"], h["y"])
        for p in board.get("pads", []):
            gap = math.hypot(h["x"] - p["x"], h["y"] - p["y"]) - hr - _pad_r(p)
            if gap < min_gap:
                add("hole-pad", "hole at (%.1f, %.1f) is %.2f mm from pad %s"
                    % (h["x"], h["y"], gap, p["name"]), h["x"], h["y"])
        for si, s in enumerate(strokes):
            if not conn_flags[si]:
                continue
            gap = _dist_pt_stroke(h["x"], h["y"], s["pts"]) - hr - s["w"] / 2.0
            if gap < min_gap:
                add("hole-trace", "hole at (%.1f, %.1f) is %.2f mm from a drawn trace"
                    % (h["x"], h["y"], gap), h["x"], h["y"])
                break
    return problems if detail else [q["msg"] for q in problems]


def check(board, strokes, min_gap=0.271):
    """board: netmap.extract() output. strokes: [{'pts':[[x,y]..],'w':mm}].
    -> dict(complete, incomplete=[net..], shorts=[[netA,netB]..], gaps=[msg..])"""
    pads = board["pads"]
    pour = board.get("pour_net")
    n_p, n_s = len(pads), len(strokes)

    parent = list(range(n_p + n_s))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for si, s in enumerate(strokes):
        for pi, p in enumerate(pads):
            # Contact tolerance MUST be below the minimum clearance (0.08 < 0.171),
            # or passing legally close reads as touching. Segment- and rect-accurate:
            # vertex sampling and circle pads both hid real contacts (2026-08-22).
            if _stroke_pad_surf(s, p) <= 0.08:
                union(n_p + si, pi)
    for i in range(n_s):
        for j in range(i + 1, n_s):
            if _dist_strokes(strokes[i]["pts"], strokes[j]["pts"]) <= \
               (strokes[i]["w"] + strokes[j]["w"]) / 2.0 + 0.05:
                union(n_p + i, n_p + j)

    # completeness per net (through drawn copper only)
    incomplete = []
    for net, idxs in board["nets"].items():
        if net == pour:
            continue
        if any(find(i) != find(idxs[0]) for i in idxs):
            incomplete.append(net)

    # shorts: any component containing pads of two different nets
    group_nets = {}
    for pi, p in enumerate(pads):
        if p.get("net"):
            group_nets.setdefault(find(pi), set()).add(p["net"])
    shorts = sorted(sorted(v) for v in group_nets.values() if len(v) > 1)

    # stroke net assignment for the gap check
    snet = []
    for si in range(n_s):
        nets = group_nets.get(find(n_p + si), set())
        snet.append(next(iter(nets)) if len(nets) == 1 else None)

    gaps = []
    for si, s in enumerate(strokes):
        if snet[si] is None:
            continue
        for p in pads:
            if not p.get("net") or p["net"] == snet[si]:
                continue
            surf = _stroke_pad_surf(s, p)
            if -0.01 < surf < min_gap:
                gaps.append("%s to %s (%s): %.3f mm"
                            % (snet[si], p["name"], p["net"], surf))
        for oj in range(si + 1, n_s):
            if snet[oj] is None or snet[oj] == snet[si]:
                continue
            surf = _dist_strokes(s["pts"], strokes[oj]["pts"]) \
                - s["w"]/2.0 - strokes[oj]["w"]/2.0
            if -0.01 < surf < min_gap:
                gaps.append("%s to %s: %.3f mm" % (snet[si], snet[oj], surf))

    return {"complete": not incomplete and not shorts,
            "incomplete": sorted(incomplete), "shorts": shorts, "gaps": gaps,
            "stroke_nets": snet}


def full_check(board, strokes, outline=None, holes=None, min_gap=0.271, pad_margin=0.5, edge_web=1.0):
    """THE ONE CHECK (Edson 2026-11-05): what the Check button, the live alerts and the converter's gate all
    read. board: netmap.extract() output. -> JSON-able dict:
      nets      [{net, complete, pads, islands: [{pads:[names], at:[x,y]}]}]  islands = the net's pads grouped by
                drawn copper; one island = complete, more = open (GND in two islands is two entries)
      shorts    [{nets:[..], at:[x,y]}]
      gaps      [{msg, at:[x,y]}]            copper closer than min_gap to another net's copper
      board     [{kind, msg, x, y}]          outline / edge / hole rules (check_board, art strokes exempt)
      exempt    strokes that touch no pad (composition), left out of the edge and hole rules
      counts    strokes, pads, nets, open, shorts, gaps, board
    ok = nothing open, no short, no gap, no board problem."""
    pads = board["pads"]
    pour = board.get("pour_net")
    n_p, n_s = len(pads), len(strokes)
    find, _ = pad_touch_groups(pads, strokes)

    nets_out = []
    for net, idxs in board["nets"].items():
        if net == pour:
            continue
        groups = {}
        for i in idxs:
            groups.setdefault(find(i), []).append(i)
        isl = []
        for g in groups.values():
            xs = [pads[i]["x"] for i in g]
            ys = [pads[i]["y"] for i in g]
            isl.append({"pads": [pads[i]["name"] for i in g],
                        "at": [round(sum(xs) / len(xs), 2), round(sum(ys) / len(ys), 2)]})
        isl.sort(key=lambda d: -len(d["pads"]))
        started = any(find(n_p + si) in groups for si in range(n_s))
        nets_out.append({"net": net, "complete": len(isl) <= 1, "pads": len(idxs),
                         "islands": isl, "started": started})

    group_nets = {}
    for pi, p in enumerate(pads):
        if p.get("net"):
            group_nets.setdefault(find(pi), set()).add(p["net"])
    shorts = []
    for g, v in group_nets.items():
        if len(v) > 1:
            pts = [(pads[i]["x"], pads[i]["y"]) for i in range(n_p) if find(i) == g]
            shorts.append({"nets": sorted(v), "at": [round(sum(a for a, _ in pts) / len(pts), 2),
                                                     round(sum(b for _, b in pts) / len(pts), 2)]})

    snet = []
    for si in range(n_s):
        ns = group_nets.get(find(n_p + si), set())
        snet.append(next(iter(ns)) if len(ns) == 1 else None)
    gaps = []
    sbox = [_bbox(s["pts"], s["w"] / 2.0 + min_gap + 0.1) for s in strokes]
    for si, s in enumerate(strokes):
        if snet[si] is None:
            continue
        for p in pads:
            if not p.get("net") or p["net"] == snet[si]:
                continue
            r = _pad_r(p)
            if _bbox_apart(sbox[si], (p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r), 0.0):
                continue
            surf = _stroke_pad_surf(s, p)
            if -0.01 < surf < min_gap:
                gaps.append({"mm": round(surf, 3), "msg": "%s to %s (%s): %.3f mm" % (snet[si], p["name"], p["net"], surf),
                             "at": [round((s["pts"][0][0] + p["x"]) / 2, 2), round((s["pts"][0][1] + p["y"]) / 2, 2)]})
        for oj in range(si + 1, n_s):
            if snet[oj] is None or snet[oj] == snet[si]:
                continue
            if _bbox_apart(sbox[si], sbox[oj], 0.0):
                continue
            surf = _dist_strokes(s["pts"], strokes[oj]["pts"]) - s["w"] / 2.0 - strokes[oj]["w"] / 2.0
            if -0.01 < surf < min_gap:
                best, loc = 1e18, s["pts"][0]
                for q in s["pts"]:
                    dd = _dist_pt_stroke(q[0], q[1], strokes[oj]["pts"])
                    if dd < best:
                        best, loc = dd, q
                gaps.append({"mm": round(surf, 3), "msg": "%s to %s: %.3f mm" % (snet[si], snet[oj], surf),
                             "at": [round(loc[0], 2), round(loc[1], 2)]})

    stats = {}
    bprob = []
    padroots = {find(i) for i in range(n_p)}
    cflags = [find(n_p + si) in padroots for si in range(n_s)]
    if outline:
        bprob = check_board({"outline": [tuple(q) for q in outline], "pads": pads, "holes": holes or []},
                            strokes, pad_margin=pad_margin, edge_web=edge_web, min_gap=min_gap,
                            stats=stats, detail=True, conn_flags=cflags)
    else:
        stats["exempt"] = sum(1 for f in cflags if not f)
    nopen = sum(1 for n in nets_out if not n["complete"])
    return {"ok": not (nopen or shorts or gaps or bprob), "nets": nets_out, "shorts": shorts, "gaps": gaps,
            "board": bprob, "exempt": stats.get("exempt", 0),
            "counts": {"strokes": n_s, "pads": n_p, "nets": len(nets_out), "open": nopen,
                       "shorts": len(shorts), "gaps": len(gaps), "board": len(bprob)}}


# ---- SMD checks (PLAN-SMD.md, 2026-10-22) -----------------------------------
# Every number below is PROVISIONAL until the hot-plate coupons (PLAN-SMD "The
# order", step 3) measure it. Change the constant, not the logic.
SMD_PROVEN_GAP = 0.30   # drawn pad-to-pad gap no SMD coupon has cut yet below this
NECK_FRAC = 0.6         # a trace wider than this x the pad's narrow side wicks solder
IRON_ROOM = 2.0         # mm from a through-hole pad to any SMD pad, for the iron
CONNECTOR_PREFIX = ("J", "CN", "USB", "X")


def _rect_of(p):
    hw = (p.get("pad_w") or p["d"]) / 2.0
    hh = (p.get("pad_h") or p["d"]) / 2.0
    return p["x"] - hw, p["y"] - hh, p["x"] + hw, p["y"] + hh


def _pad_pad_gap(a, b):
    """Edge-to-edge gap between two pads. A round pad is measured as a circle: its
    bounding rect reaches 0.41 r further at the corners, and on a diagonal neighbour
    that reads as a gap smaller than the copper has, which pitch turns into a FAIL
    that refuses the laser file."""
    ra, rb = a.get("shape") != "rect", b.get("shape") != "rect"
    if ra and rb:
        return max(0.0, math.hypot(a["x"] - b["x"], a["y"] - b["y"]) - _pad_r(a) - _pad_r(b))
    if ra or rb:
        c, r = (a, b) if ra else (b, a)
        x0, y0, x1, y1 = _rect_of(r)
        dx = max(x0 - c["x"], c["x"] - x1, 0.0)
        dy = max(y0 - c["y"], c["y"] - y1, 0.0)
        return max(0.0, math.hypot(dx, dy) - _pad_r(c))
    ax0, ay0, ax1, ay1 = _rect_of(a)
    bx0, by0, bx1, by1 = _rect_of(b)
    dx = max(bx0 - ax1, ax0 - bx1, 0.0)
    dy = max(by0 - ay1, ay0 - by1, 0.0)
    return math.hypot(dx, dy)


def _in_keepout(x, y, k, m=0.0):
    """Is (x, y) within m of the keep-out? m is a trace's half width: its copper
    edge, not its centre line, is what may not enter."""
    if k.get("poly"):
        return _point_in_poly(x, y, k["poly"]) or _dist_pt_poly(x, y, k["poly"]) <= m
    if k.get("r"):
        return math.hypot(x - k["x"], y - k["y"]) <= k["r"] + m
    return abs(x - k["x"]) <= k["w"] / 2.0 + m and abs(y - k["y"]) <= k["h"] / 2.0 + m


def check_smd(board, strokes, min_gap=0.171):      # SMD pad pitch keeps its own proven floor; 0.271 is the trace-to-trace rule
    """The rules SMD adds. board: netmap.extract() output (pads carry smd/comp,
    comps carry kind/face/ftype, keepouts optional). strokes as in check().
    -> list of {level: FAIL|WARN, code, msg, at: [x, y], comp}. FAIL refuses a
    laser file; WARN is for the eye."""
    pads = board["pads"]
    comps = {c["name"]: c for c in board.get("comps", [])}
    out = []

    def add(level, code, msg, x, y, comp=None):
        out.append({"level": level, "code": code, "msg": msg,
                    "at": [round(x, 2), round(y, 2)], "comp": comp})

    # PITCH: the tightest gap between pads of different nets, per part. The
    # global raster check finds the same thing but cannot say WHICH part.
    worst = {}
    for i in range(len(pads)):
        a = pads[i]
        if not a.get("smd") or not a.get("net"):
            continue
        for j in range(len(pads)):
            b = pads[j]
            if j == i or not b.get("net") or b["net"] == a["net"]:
                continue
            g = _pad_pad_gap(a, b)
            c = a.get("comp")
            if c and (c not in worst or g < worst[c][0]):
                worst[c] = (g, a, b)
    for c, (g, a, b) in sorted(worst.items()):
        if g < min_gap:
            add("FAIL", "pitch", "%s: pads %.3f mm apart (%s / %s), under the %.3f mm "
                "floor. No laser can separate them." % (c, g, a["name"], b["name"], min_gap),
                a["x"], a["y"], c)
        elif g < SMD_PROVEN_GAP:
            add("WARN", "pitch", "%s: pads %.3f mm apart, finer than any SMD gap cut "
                "so far (%.2f). Coupon 1 decides." % (c, g, SMD_PROVEN_GAP),
                a["x"], a["y"], c)

    # NECK: a fat trace into a small SMD pad drains the solder off the joint.
    for s in strokes:
        if len(s["pts"]) < 2:
            continue
        for end in (s["pts"][0], s["pts"][-1]):
            for p in pads:
                if not p.get("smd"):
                    continue
                if _stroke_pad_surf({"pts": [end, end], "w": s["w"]}, p) > 0.08:
                    continue
                narrow = min(p.get("pad_w") or p["d"], p.get("pad_h") or p["d"])
                if s["w"] > NECK_FRAC * narrow:
                    add("WARN", "neck", "%s: %.2f mm trace into a %.2f mm pad. Neck it "
                        "to %.2f mm where it lands, or solder runs down the trace."
                        % (p["name"], s["w"], narrow, NECK_FRAC * narrow),
                        end[0], end[1], p.get("comp"))
                break

    # IRON: a through-hole joint is soldered by hand after reflow; the iron
    # needs room around it.
    for t in pads:
        if t.get("smd") or not t.get("comp"):
            continue
        for p in pads:
            if p.get("smd") and p.get("comp") != t["comp"] \
                    and _pad_pad_gap(t, p) < IRON_ROOM:
                add("WARN", "iron", "%s: SMD pad %s is %.1f mm away; the iron needs "
                    "%.1f after reflow." % (t["name"], p["name"], _pad_pad_gap(t, p),
                                            IRON_ROOM), t["x"], t["y"], t["comp"])
                break

    # PULL: an SMD connector holds a cable by its copper alone, and laser copper
    # peels (PROBLEMS B1).
    for name, c in sorted(comps.items()):
        ft = (c.get("ftype") or "").lower()
        is_conn = (name.upper().startswith(CONNECTOR_PREFIX) or
                   "connector" in ft or "pin_header" in ft or "pinheader" in ft) \
            and "resistor" not in ft and not name.upper().startswith("JP") \
            and "crystal" not in ft and "resonator" not in ft   # a 0 Ω jumper or an X1 crystal is not a connector
        if is_conn and c.get("kind") in ("smd", "mixed") and c.get("face") == "copper":
            add("WARN", "pull", "%s is a surface-mounted connector: a cable pull peels "
                "its pads. Give it a cable-tie slot or glue." % name, c["x"], c["y"], name)

    # KEEPOUT: no drawn copper where the board says none may be (antenna,
    # module underside).
    for k in board.get("keepouts") or []:
        for s in strokes:
            # sample every 0.2 mm: smoothed strokes keep few vertices on a long run
            samples = []
            for a, b in zip(s["pts"], s["pts"][1:]):
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.2))
                samples += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)
                            for t in range(n + 1)]
            hit = next((q for q in samples if _in_keepout(q[0], q[1], k, s["w"] / 2.0)), None)
            if hit:
                add("FAIL", "keepout", "a trace runs through the keep-out%s."
                    % (" (%s)" % k["why"] if k.get("why") else ""), hit[0], hit[1])
                break
    return out
