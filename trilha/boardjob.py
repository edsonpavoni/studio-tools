"""
boardjob.py — trilha's side of the raio board protocol (studio/raio/BOARD-PROTOCOL.md, agreed 2026-11-05).

trilha owns the BOARD (what it should be), raio owns the LASER (what the recipe makes of it). So this module
sends INTENT only, in true FINISHED millimetres, in the board's own frame (the one the page draws and
the old LightBurn exporter used: x right, y up, copper face UP, no mirror):

  outline       the board polygon (cut)
  holes         every hole at its FINISHED diameter, kind plated | peg | mount   (no kerf shrink: raio does it)
  copper_keep   every region of copper that stays, at finished size: pads at their real size + every drawn
                stroke at its drawn width (art strokes included) + islands, unioned (no pullback: raio does it)
  copper_keep_holes   the inner rings of those regions (clear islands enclosed by copper)  [extra key, see notes]
  clear         "full"
  rules         narrowest drawn trace, the design gap
  stamp         {hash, verify}: raio refuses a board without one; we refuse to write a job that fails verify

Nothing here touches the drawing: it only reads it. Nothing here fires or frames anything; dropping the job in
raio's inbox is a separate, explicit act (server /boardjob?drop=1, the UI button asks Edson first).

LightBurn is retired (2026-11-05): circuit2lbrn.py and friends are in archive/2026-11-05-lightburn/. This is the one laser route.
The circuit.json readers (outline, holes, pad copper) live in circuitgeom.py. `preview_lbrn2` stays in the job only because the protocol lists it (always null).
"""

import hashlib
import json
import math
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import netmap          # noqa: E402
import verify          # noqa: E402

RAIO_DIR = os.path.normpath(os.path.join(HERE, "..", "raio"))
RECIPE_DIR = os.path.join(RAIO_DIR, "recipes")
INBOX = os.path.join(RAIO_DIR, "job", "inbox")
MATERIAL = "fr4-1.6-cu35-1s"
SCHEMA_VERSION = 1
CLOSE_MM = 0.05          # gaps under 2 x this fuse after raio's 0.05 pullback anyway (see geometry())
# the keys the protocol lists, used by the tests when raio has no schema file
SPEC_KEYS = ["board", "name", "material", "face_up", "origin", "outline", "holes", "copper_keep", "clear",
             "rules", "legend", "stamp", "preview_lbrn2"]


def _r(v, n=4):
    return round(float(v), n)


def _safe_name(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "board"


# ------------------------------------------------------------------ reading the board as drawn

def load(cj_path, drawing):
    """-> (cj with the drawing's moves + board applied, strokes, bd, raw drawing dict). Read-only."""
    cj = json.load(open(cj_path))
    if isinstance(cj, dict):
        cj = cj.get("circuit_json") or cj.get("elements") or []
    moves = drawing.get("moves") or {}
    board = drawing.get("board") or {}
    if moves:
        netmap.apply_moves(cj, moves)
    if board:
        netmap.apply_board(cj, board)
    strokes = []
    for s in drawing.get("strokes") or []:
        pts = s.get("pts") or s.get("points")
        if pts:
            strokes.append({"pts": [tuple(p) for p in pts], "w": float(s.get("w", s.get("width", 0.3)))})
    bd = netmap.extract(cj_path, moves=moves, board=board, faces=drawing.get("faces") or {})
    bd["pour_net"] = None
    return cj, strokes, bd


def stamp_of(job):
    """raio's stamp (job/board.py stamp_of): sha256 of json.dumps({outline, holes, copper_keep, clear}, sort_keys=True)"""
    core = {k: job.get(k) for k in ("outline", "holes", "copper_keep", "clear")}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()


def stamp_hash(cj_path, drawing):
    """trilha's own identity of circuit.json + drawing + moves (kept in stamp.drawing)"""
    h = hashlib.sha256()
    h.update(open(cj_path, "rb").read())
    h.update(json.dumps({k: drawing.get(k) for k in ("strokes", "moves", "faces", "board")},
                        sort_keys=True, separators=(",", ":")).encode())
    return h.hexdigest()


# ------------------------------------------------------------------ the checks (read-only)

def check(cj_path, drawing, envelope=None):
    """verify.full_check on the drawing, the same one the Check button runs. envelope = the 3D bodies result
    (a list of problems) when the caller has it, else not judged here.
    -> dict(clean, reasons[list], summary str, counts, raw)"""
    cj, strokes, bd = load(cj_path, drawing)
    r = verify.full_check(bd, strokes, outline=bd.get("outline"), holes=bd.get("holes"), min_gap=0.271)
    floor = 0.271
    reasons = []
    c = r["counts"]
    for n in r["nets"]:
        if not n.get("complete"):
            if len(n.get("islands") or []) > 1:
                reasons.append("net %s is open: %d islands" % (n["net"], len(n["islands"])))
            else:
                reasons.append("net %s is not drawn or not complete" % n["net"])
    for s in r["shorts"]:
        reasons.append("short: %s" % (s if isinstance(s, str) else json.dumps(s)[:120]))
    fails = [g for g in r["gaps"] if g.get("mm", 1) < floor]
    for g in fails[:5]:
        reasons.append("gap %.3f mm is under the converter floor %.3f" % (g.get("mm", 0), floor))
    for b in (r["board"] or [])[:5]:
        reasons.append("board/edge: %s" % (b if isinstance(b, str) else json.dumps(b)[:120]))
    if envelope:
        reasons.append("%d 3D body problem(s)" % len(envelope))
    nets_done = sum(1 for n in r["nets"] if n.get("complete"))
    summary = "%d/%d nets, %d shorts, %d gaps, %d edge, %d art exempt%s" % (
        nets_done, len(r["nets"]), len(r["shorts"]), len(r["gaps"]), len(r["board"] or []), r.get("exempt", 0),
        "" if envelope is None else ", %d body problems" % len(envelope))
    return {"clean": not reasons, "reasons": reasons, "summary": summary, "counts": c,
            "warn_gaps": len(r["gaps"]) - len(fails), "raw": r}


# ------------------------------------------------------------------ the geometry

def _shapely():
    try:
        import shapely  # noqa: F401
        from shapely import geometry, ops  # noqa: F401
        return shapely
    except ImportError as e:      # the runner's interpreter may lack it: ~/.venvs/trilha has it
        raise RuntimeError("boardjob needs shapely (use ~/.venvs/trilha/bin/python): %s" % e)


def _holes(cj):
    """-> [(x, y, d, kind, ref)] finished diameters. plated = pcb_plated_hole; peg = a hole owned by a part
    (the cap's peg holes); mount = a free hole (the board's own screws)."""
    comp_name = {}
    src = {e["source_component_id"]: e.get("name", "?") for e in cj if e.get("type") == "source_component"}
    for e in cj:
        if e.get("type") == "pcb_component":
            comp_name[e["pcb_component_id"]] = src.get(e.get("source_component_id"), "?")
    port_name = {}
    sp = {e["source_port_id"]: e.get("name", "?") for e in cj if e.get("type") == "source_port"}
    for e in cj:
        if e.get("type") == "pcb_port":
            port_name[e["pcb_port_id"]] = sp.get(e.get("source_port_id"), "?")
    out = []
    for e in cj:
        if e.get("type") == "pcb_plated_hole":
            d = e.get("hole_diameter") or e.get("hole_width")
            if d:
                ref = "%s.%s" % (comp_name.get(e.get("pcb_component_id"), "?"), port_name.get(e.get("pcb_port_id"), "?"))
                out.append([e["x"], e["y"], d, "plated", ref])
    pegn, mountn = {}, 0
    for e in cj:
        if e.get("type") == "pcb_hole":
            d = e.get("hole_diameter") or e.get("hole_width")
            if not d:
                continue
            owner = comp_name.get(e.get("pcb_component_id"))
            if owner:
                pegn[owner] = pegn.get(owner, 0) + 1
                out.append([e["x"], e["y"], d, "peg", "%s.peg%d" % (owner, pegn[owner])])
            else:
                mountn += 1
                out.append([e["x"], e["y"], d, "mount", "mount%d" % mountn])
    return out


def _pad_polys(cj, geometry):
    """copper of the pads at their real size (circle / rect / tilted rect), as shapely polygons"""
    import circuitgeom as c2l
    polys = []
    for s in c2l.copper_shapes(cj):
        if s[0] == "circle":
            polys.append(geometry.Point(s[1], s[2]).buffer(s[3] / 2.0, 32))
        else:
            cx, cy, w, h = s[1], s[2], s[3], s[4]
            t = math.radians(s[5]) if len(s) > 5 else 0.0
            cs, sn = math.cos(t), math.sin(t)
            polys.append(geometry.Polygon([(cx + a * cs - b * sn, cy + a * sn + b * cs)
                                           for a, b in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]))
    return polys


def clipped_copper(outline, free_holes, strokes, close=CLOSE_MM):
    """THE ONE CLIP (Edson, 2026-11-05): the drawn copper, exactly inside the board outline and outside the free holes.
    strokes: [{pts, w}] (or [(pts, w)]); free_holes: [(x, y, d)]. -> [{"ext": [[x,y]..], "holes": [[[x,y]..]..]}]
    The page's 3D view, the copper view, the board job all read this, so none of them can show copper past the edge."""
    _shapely()
    from shapely import geometry as g
    from shapely.ops import unary_union
    parts = []
    for st in strokes:
        pts, w = (st["pts"], st["w"]) if isinstance(st, dict) else st
        pts = [tuple(q) for q in pts]
        if not pts:
            continue
        if len(pts) < 2 or all(math.dist(pts[0], q) < 1e-9 for q in pts):
            parts.append(g.Point(pts[0]).buffer(w / 2.0, 16))
        else:
            parts.append(g.LineString(pts).buffer(w / 2.0, resolution=16, cap_style=1, join_style=1))
    if not parts:
        return []
    keep = unary_union(parts)
    op = g.Polygon(outline)
    if op.is_valid and not op.is_empty:
        keep = keep.intersection(op)
    for hx, hy, hd in free_holes:
        keep = keep.difference(g.Point(hx, hy).buffer(hd / 2.0, 32))
    out = []
    for poly in (list(keep.geoms) if hasattr(keep, "geoms") else [keep]):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        out.append({"ext": [[round(x, 4), round(y, 4)] for x, y in list(poly.exterior.coords)[:-1]],
                    "holes": [[[round(x, 4), round(y, 4)] for x, y in list(r.coords)[:-1]] for r in poly.interiors]})
    return out


ISOLATION = 0.271      # the laser reliably separates 0.271 mm or more (Edson, raio): the least gap between any two copper regions
ART_YIELD = 0.32       # art keeps this far from any electrical copper (min_gap 0.30 + slack)


def geometry(cj, strokes, pads=None):
    """-> dict(outline, holes, keep[list of polygons (shapely)], stats). Finished size, board frame.
    pads (the drawing's pad list) lets art be told from circuit: copper that touches no pad, directly or through
    other strokes, is ART (Edson 2026-11-05). Art is composition: it yields to the circuit (it never comes closer
    than ART_YIELD to electrical copper) and its own gaps under the isolation distance are closed, so the board
    carries nothing raio cannot burn apart. The circuit is never touched."""
    _shapely()
    from shapely import geometry as g
    from shapely.ops import unary_union
    import circuitgeom as c2l
    outline, _b = c2l.board_outline(cj)
    pad_parts = _pad_polys(cj, g)
    flags = None
    if pads is not None and strokes:
        flags = verify.stroke_connected(pads, [{"pts": s["pts"], "w": s["w"]} for s in strokes])

    def stroke_poly(s):
        pts = s["pts"]
        if len(pts) < 2 or all(math.dist(pts[0], p) < 1e-9 for p in pts):
            return g.Point(pts[0]).buffer(s["w"] / 2.0, 16)
        return g.LineString(pts).buffer(s["w"] / 2.0, resolution=16, cap_style=1, join_style=1)

    net_parts, art_parts = list(pad_parts), []
    for i, s in enumerate(strokes):
        (art_parts if flags is not None and not flags[i] else net_parts).append(stroke_poly(s))
    net = unary_union(net_parts)
    if art_parts:
        art = unary_union(art_parts)
        art = art.buffer(ISOLATION / 2 + 0.01, 16).buffer(-(ISOLATION / 2 + 0.01), 16)     # art gaps under the isolation close
        art = art.difference(net.buffer(ART_YIELD, 16))
        art = g.MultiPolygon([q for q in (art.geoms if hasattr(art, "geoms") else [art]) if q.area > 0.05]) if not art.is_empty else art
        keep = unary_union([net, art])
    else:
        keep = net
    try:       # the board is the only place copper can be: anything drawn past the outline is cut off (Edson, 2026-11-05)
        op = g.Polygon(outline)
        if op.is_valid and not op.is_empty:
            keep = keep.intersection(op)
        # free holes (mounts, cap pegs) are empty too: strokes never cover them
        for hx, hy, hd, hk, _r in _holes(cj):
            if hk in ("mount", "peg"):
                keep = keep.difference(g.Point(hx, hy).buffer(hd / 2.0, 32))
    except Exception:
        pass
    # a gap under 2 x the pullback (0.1 mm) closes by itself once raio grows the copper by the pullback, and the
    # drawing's own check already rejects any such gap between two nets, so what is left is the same net
    # almost touching: send it as ONE region. Closing radius 0.05.
    keep = keep.buffer(CLOSE_MM, 16).buffer(-CLOSE_MM, 16)
    keep = list(keep.geoms) if hasattr(keep, "geoms") else [keep]
    return {"outline": outline, "holes": _holes(cj), "keep": keep}


def close_regions(keep, limit=ISOLATION):
    """-> [(i, j, gap_mm, (x, y))] for every pair of copper regions closer than the isolation distance (raio refuses them)."""
    out = []
    from shapely.ops import nearest_points
    from shapely.strtree import STRtree
    tree = STRtree(keep)
    for i, a in enumerate(keep):
        for j in tree.query(a.buffer(limit)):
            if j <= i:
                continue
            d = a.distance(keep[j])
            if d < limit:
                p, q = nearest_points(a, keep[j])
                out.append((i + 1, int(j) + 1, round(d, 3), ((p.x + q.x) / 2, (p.y + q.y) / 2)))
    return out


def _ring(coords):
    return [[_r(x), _r(y)] for x, y in list(coords)[:-1]]


# ------------------------------------------------------------------ the recipe floors (informational)

def recipe(material=MATERIAL):
    p = os.path.join(RECIPE_DIR, material + ".json")
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return None


def recipe_warnings(job, rec=None):
    """The raio recipe's floors and proven envelope, read from the file raio keeps. Level 'floor' = raio's recipe
    says it cannot hold it (raio may refuse); 'warn' = outside the proven envelope. Informational only."""
    rec = rec or recipe(job.get("material", MATERIAL))
    if not rec:
        return [{"level": "info", "feature": "recipe", "say": "no recipe file for %s in studio/raio/recipes" % job.get("material")}]
    out = []
    fl, env = rec.get("floors") or {}, rec.get("envelope") or {}
    minh = fl.get("min_hole_finished_mm")
    if minh:
        small = [h for h in job["holes"] if h["d"] < minh - 1e-9]
        if small:
            ds = sorted({h["d"] for h in small})
            out.append({"level": "floor", "feature": "%d hole(s)" % len(small),
                        "say": "Ø%s finished is below the recipe floor Ø%.1f (raio may refuse them): %s" % (
                            "/".join("%.2f" % d for d in ds), minh, ", ".join(h["ref"] for h in small[:6]) + ("…" if len(small) > 6 else ""))})
    lo, hi = (env.get("hole_proven_d_mm") or [None, None])
    if hi:
        big = [h for h in job["holes"] if h["d"] > hi + 1e-9]
        if big:
            out.append({"level": "warn", "feature": "%d hole(s)" % len(big),
                        "say": "Ø%s is above the proven Ø%.1f: %s" % (
                            "/".join("%.1f" % d for d in sorted({h["d"] for h in big})), hi, ", ".join(h["ref"] for h in big))})
    bm = env.get("board_max_mm")
    xs = [p[0] for p in job["outline"]]
    ys = [p[1] for p in job["outline"]]
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    if bm and (bw > bm[0] or bh > bm[1]):
        out.append({"level": "warn", "feature": "board",
                    "say": "%.1f × %.1f mm is outside the proven %d × %d mm envelope" % (bw, bh, bm[0], bm[1])})
    mt = fl.get("min_trace_drawn_mm")
    if mt and job["rules"].get("min_trace") is not None and job["rules"]["min_trace"] < mt - 1e-9:
        out.append({"level": "warn", "feature": "traces",
                    "say": "narrowest drawn trace %.2f mm is under the recipe's %.2f mm" % (job["rules"]["min_trace"], mt)})
    if not rec.get("proven_in_raio", True):
        out.append({"level": "info", "feature": "recipe",
                    "say": "recipe %s v%s is not proven in raio yet (ported from LightBurn numbers)" % (rec.get("material"), rec.get("version"))})
    return out


def light_warnings(cj_path, bd, drawing_strokes=None, material=MATERIAL):
    """The recipe warnings for the Check button: the real HOLE diameters (circuit.json's hole_diameter, not the pad
    ring), the outline from the netmap board data, the narrowest drawn stroke. No geometry union. Same wording as
    recipe_warnings."""
    cj = json.load(open(cj_path))
    if isinstance(cj, dict):
        cj = cj.get("circuit_json") or cj.get("elements") or []
    holes = [{"d": float(d), "ref": ref} for _x, _y, d, _k, ref in _holes(cj)]
    widths = [s.get("w") for s in (drawing_strokes or []) if s.get("w")]
    job = {"material": material, "holes": holes, "outline": bd.get("outline") or [[0, 0], [0, 0], [0, 0]],
           "rules": {"min_trace": min(widths) if widths else None}}
    return recipe_warnings(job)


# ------------------------------------------------------------------ the job

def build(cj_path, drawing, name, envelope=None, require_clean=True):
    """-> {ok, job | None, reasons, check, warnings, summary}. Read-only on the drawing."""
    chk = check(cj_path, drawing, envelope=envelope)
    if require_clean and not chk["clean"]:
        return {"ok": False, "job": None, "reasons": chk["reasons"], "check": chk["summary"], "warnings": [], "summary": None}
    cj, strokes, _bd = load(cj_path, drawing)
    geo = geometry(cj, strokes, pads=_bd.get("pads"))
    tight = close_regions(geo["keep"])
    if tight and require_clean:
        why = ["copper regions %d and %d are %.3f mm apart near (%.1f, %.1f): raio needs %.3f" % (a, b, d, xy[0], xy[1], ISOLATION) for a, b, d, xy in tight[:5]]
        return {"ok": False, "job": None, "reasons": why, "check": chk["summary"], "warnings": [], "summary": None}
    keep_rings, keep_holes = [], []
    area = 0.0
    for poly in geo["keep"]:
        if poly.is_empty:
            continue
        poly = poly.simplify(0.002)
        area += poly.area
        keep_rings.append(_ring(poly.exterior.coords))
        for ir in poly.interiors:
            keep_holes.append(_ring(ir.coords))
    widths = [s["w"] for s in strokes]
    job = {
        "board": SCHEMA_VERSION,
        "name": _safe_name(name),
        "material": MATERIAL,
        "face_up": "copper",
        "origin": "as drawn",
        "outline": [[_r(x), _r(y)] for x, y in geo["outline"]],
        "holes": [{"x": _r(x), "y": _r(y), "d": _r(d, 3), "kind": k, "tol": 0.05, "ref": ref}
                  for x, y, d, k, ref in sorted(geo["holes"], key=lambda h: (h[3], h[4]))],
        "copper_keep": keep_rings,
        "copper_keep_holes": keep_holes,
        "clear": "full",
        "rules": {"min_trace": _r(min(widths), 3) if widths else 0.3, "min_gap": 0.271},
        "legend": [],
        "stamp": {"hash": "", "verify": chk["summary"], "drawing": stamp_hash(cj_path, drawing)},
        "preview_lbrn2": None,
    }
    job["stamp"]["hash"] = stamp_of(job)
    kinds = {}
    for h in job["holes"]:
        kinds[h["kind"]] = kinds.get(h["kind"], 0) + 1
    xs = [p[0] for p in job["outline"]]
    ys = [p[1] for p in job["outline"]]
    summary = {"holes": len(job["holes"]), "by_kind": kinds,
               "hole_diameters": sorted({h["d"] for h in job["holes"]}),
               "copper_regions": len(keep_rings), "copper_inner_rings": len(keep_holes),
               "copper_mm2": round(area, 1),
               "board_mm": [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)],
               "board_area_mm2": round(_poly_area(job["outline"]), 1),
               "strokes": len(strokes), "stamp_verify": chk["summary"], "hash": job["stamp"]["hash"][:12]}
    return {"ok": True, "job": job, "reasons": [], "check": chk["summary"],
            "warnings": recipe_warnings(job), "summary": summary}


def _poly_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2.0


def validate(job):
    """-> list of problems against the protocol's field list (raio ships no schema file yet)"""
    bad = []
    for k in SPEC_KEYS:
        if k not in job:
            bad.append("missing key %s" % k)
    if job.get("board") != 1:
        bad.append("board must be 1")
    if job.get("face_up") != "copper":
        bad.append("face_up")
    if not (isinstance(job.get("outline"), list) and len(job["outline"]) >= 3):
        bad.append("outline needs >= 3 points")
    for h in job.get("holes", []):
        if not all(k in h for k in ("x", "y", "d", "kind")) or h["kind"] not in ("plated", "peg", "mount"):
            bad.append("hole %s" % h)
            break
    for ring in job.get("copper_keep", []):
        if len(ring) < 3:
            bad.append("copper_keep ring with < 3 points")
            break
    st = job.get("stamp") or {}
    if not st.get("hash") or not st.get("verify"):
        bad.append("stamp needs hash and verify")
    if job.get("clear") != "full" and not isinstance(job.get("clear"), dict):
        bad.append("clear")
    return bad


def write(job, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(job, f, separators=(",", ":"))
    os.replace(tmp, path)
    return path


def drop(path):
    """copy a written job into raio's inbox. Only ever called on Edson's explicit go (/boardjob?drop=1)."""
    os.makedirs(INBOX, exist_ok=True)
    dst = os.path.join(INBOX, os.path.basename(path))
    shutil.copyfile(path, dst)
    return dst


def reply(name):
    """-> the parsed <name>.reply.json beside the drop, or None"""
    p = os.path.join(INBOX, _safe_name(name) + ".reply.json")
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="write a raio board job from a circuit.json + board.handroute (read-only)")
    ap.add_argument("circuit_json")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.circuit_json)), "board.handroute")))
    res = build(a.circuit_json, d, a.name or os.path.splitext(os.path.basename(a.out))[0])
    if not res["ok"]:
        print("REFUSED:", "; ".join(res["reasons"]))
        sys.exit(1)
    write(res["job"], a.out)
    print("wrote", a.out, json.dumps(res["summary"]))
    for w in res["warnings"]:
        print("  %-5s %s: %s" % (w["level"], w["feature"], w["say"]))
