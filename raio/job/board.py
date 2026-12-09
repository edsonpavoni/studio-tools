"""raio · job/board.py — a trilha board job (intent) → a .raio job + the reply (BOARD-PROTOCOL.md, 2026-11-05).

trilha says what the board must be, in finished sizes; the recipe (recipes/<material>.json) says how this laser
makes it. What raio adds to the drawing, all from the recipe:
  holes     drawn d − hole_kerf, split on a checkerboard (HOLES_A/B) so neighbours cool, and stretched toward the
            field centre by thickness · tan(r/f) where the f-theta beam comes in slanted (`tilt`); a plated hole's pad
            grows toward the centre by as much (`pad_grow`), clipped by the gap rule, so its ring survives
  copper    copper_keep grown by the pullback; CLEAR = the board minus that (or an isolation band)
  outline   the cut line outline_kerf_half outside the board (finishes at drawn size), with part-depth tabs:
            TABS (the tab lines, depth_frac of the passes) runs before CUTOUT (the rest), so the board stays held
Nothing here opens the laser.
"""
import hashlib, json, math
from pathlib import Path

from shapely.affinity import translate
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from . import model, geom

RAIO = Path(__file__).resolve().parents[1]
RECIPES = RAIO / "recipes"
FIELD_HALF = model.HALF_USABLE


def recipe(material):
    p = RECIPES / f"{material}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())


def _circle(cx, cy, d, n=None):
    r = d / 2
    n = n or max(24, int(math.ceil(2 * math.pi * r / 0.02)))
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _layer(step, n, shapes, name=None):
    return model.new_layer(f"L{n}", name or step["name"], n, step["mode"], step["power_pct"], step["speed_mm_s"],
                           step["freq_khz"], step["pulse_ns"], step["passes"], wobble=step.get("wobble"),
                           fill=step.get("fill"), shapes=shapes)


def build(b):
    """b: the board job dict. Returns (job or None, reply dict)."""
    reply = {"board": 1, "name": b.get("name"), "stamp": (b.get("stamp") or {}).get("hash"), "status": "refused",
             "reasons": [], "warnings": [], "compensated": {"holes": []}, "steps": []}
    R = reply["reasons"]; W = reply["warnings"]
    if b.get("board") != 1:
        R.append(f"board format {b.get('board')!r} unknown (this raio reads 1)")
    st = b.get("stamp") or {}
    if not st.get("hash") or not st.get("verify"):
        R.append("no stamp {hash, verify}: raio cuts only a board that passed trilha's verify")
    rc = recipe(b.get("material", ""))
    if rc is None:
        R.append(f"no recipe for material {b.get('material')!r} in studio/raio/recipes/ — a new material starts with coupons")
    if b.get("face_up", "copper") != "copper":
        R.append("face_up must be 'copper' for the board run (the legend on the bare face is its own job after the flip)")
    out = b.get("outline") or []
    if len(out) < 3:
        R.append("outline missing")
    if R:
        return None, reply
    reply["recipe"] = {"material": rc["material"], "version": rc["version"], "proven_in_raio": rc["proven_in_raio"]}
    if not rc["proven_in_raio"]:
        W.append({"feature": "recipe", "say": "recipe v%d is not yet proven from raio (its coupons first)" % rc["version"]})
    comp, fl, env = rc["compensation"], rc["floors"], rc["envelope"]
    steps = {s["name"]: s for s in rc["steps"]}
    kerf, pb, pitch = comp["hole_kerf_d_mm"], comp["pullback_mm_per_side"], comp["hole_interleave_pitch_mm"]
    tl = rc.get("tilt")
    reply["compensated"].update(hole_kerf=kerf, pullback=pb)

    board = Polygon(out)
    if not board.is_valid:
        R.append("outline polygon is not valid (self-crossing?)")
        return None, reply
    x0, y0, x1, y1 = board.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2                    # the board goes to the field centre
    if b.get("origin") == "field":                           # coordinates already in the field (coupons placed on a blank)
        cx = cy = 0.0
    w, h = x1 - x0, y1 - y0
    if max(w, h) > 2 * FIELD_HALF:
        R.append(f"board {w:.1f} x {h:.1f} mm is larger than the 150 mm field")
    bmax = sorted(env["board_max_mm"])
    if sorted((w, h))[1] > bmax[1] or sorted((w, h))[0] > bmax[0]:
        W.append({"feature": "outline", "say": f"board {w:.1f} x {h:.1f} mm is beyond the proven {bmax[1]} x {bmax[0]}"})
    mv = lambda pts: [(x - cx, y - cy) for x, y in pts]

    # holes: finished d → drawn d − kerf, checkerboard on the pitch so neighbours cool
    ha, hb, slanted = [], [], []
    lo, hi = env["hole_proven_d_mm"]
    for i, hole in enumerate(b.get("holes") or []):
        d, ref = float(hole["d"]), hole.get("ref") or f"hole {i + 1}"
        if d < fl["min_hole_finished_mm"]:
            if not b.get("coupon"):                          # a coupon is how a floor moves: it may go below it
                R.append(f"{ref}: Ø{d} is below the recipe floor Ø{fl['min_hole_finished_mm']}")
                continue
            W.append({"feature": ref, "say": f"Ø{d} below the floor Ø{fl['min_hole_finished_mm']} (coupon)"})
        if not (lo <= d <= hi):
            W.append({"feature": ref, "say": f"Ø{d} is outside the proven Ø{lo}–{hi}"})
        if not board.contains(Polygon(_circle(hole["x"], hole["y"], d))):
            R.append(f"{ref}: hole not inside the outline")
            continue
        # a leg hole's fit was dialed by Edson (coupons 8-9): its own kerf for that finished d, else the general one
        k = next((fk for fd, fk in comp.get("hole_fit_kerf_mm", []) if abs(fd - d) < 0.005), kerf)
        drawn = round(d - k, 3)
        x, y = hole["x"], hole["y"]
        fx, fy = mv([(x, y)])[0]                             # where it sits in the field
        row = {"ref": ref, "d": d, "drawn": drawn}
        r = math.hypot(fx, fy)
        delta = tl.get("scale", 1.0) * tl["thickness_mm"] * math.tan(r / tl["f_mm"]) if tl else 0.0   # scale: coupon 7
        if tl and delta >= tl.get("min_mm", 0.03):
            # Edson 2026-11-05: off-centre the beam comes in slanted, so a round hole goes through on a slant and the leg leans.
            # Stretched toward the field centre by the slant, its straight-through opening stays a full d.
            ux, uy = fx / r, fy / r
            g = LineString([(fx, fy), (fx - ux * delta, fy - uy * delta)]).buffer(drawn / 2, quad_segs=24)
            shape = model.polyline([tuple(c) for c in list(g.exterior.coords)[:-1]], True)
            row.update(tilt_mm=round(delta, 3), toward_centre=[round(-ux, 3), round(-uy, 3)])
            if hole.get("kind", "plated") == "plated":
                slanted.append((row, x, y, d, ux, uy, delta))
        else:
            shape = model.polyline(mv(_circle(x, y, drawn)), True)
        reply["compensated"]["holes"].append(row)
        (ha if (math.floor(x / pitch) + math.floor(y / pitch)) % 2 == 0 else hb).append(shape)

    # copper: keep grown by the pullback; clear = board minus that (full) or a band around it (isolate)
    keeps = [Polygon(k).buffer(0) for k in (b.get("copper_keep") or []) if len(k) >= 3]
    islands = [Polygon(r).buffer(0) for r in (b.get("copper_keep_holes") or []) if len(r) >= 3]
    if islands:                                              # clear islands enclosed by copper: cut out of their region
        isl = unary_union(islands)
        keeps = [k.difference(isl) for k in keeps]
    # the slant stretch eats the pad's ring on the side facing the centre: raio grows that pad toward the centre by the
    # stretch + margin (trilha sends the true board; Edson 2026-11-05: every laser peculiarity is raio's), never closer to
    # another region than the gap rule, and reports the ring left
    pg = rc.get("pad_grow") or {}
    for row, x, y, d, ux, uy, delta in slanted:
        if not pg or delta < pg.get("min_mm", 0.1):
            continue
        k = next((i for i, g in enumerate(keeps) if g.contains(Polygon(_circle(x, y, d)))), None)
        if k is None:
            continue
        grow = delta + pg.get("margin_mm", 0.05)
        local = keeps[k].intersection(Polygon(_circle(x, y, d + 2 * pg.get("reach_mm", 0.8))))
        swept = unary_union([local, translate(local, -ux * grow, -uy * grow)]).convex_hull.intersection(board)
        others = [g for i, g in enumerate(keeps) if i != k]
        if others:
            swept = swept.difference(unary_union(others).buffer(2 * pb + fl["min_gap_mm"]))
        keeps[k] = keeps[k].union(swept)
        hole_f = LineString([(x, y), (x - ux * delta, y - uy * delta)]).buffer(d / 2, quad_segs=24)
        ring = keeps[k].boundary.distance(hole_f)
        row.update(pad_grown_mm=round(grow, 3), ring_min_mm=round(ring, 3))
        if ring < pg.get("ring_min_mm", 0.25):
            W.append({"feature": row["ref"], "say": f"copper ring {ring:.2f} mm toward the centre after the slant (wanted {pg.get('ring_min_mm', 0.25)})"})
    grown = [k.buffer(pb, quad_segs=16) for k in keeps]
    gap_floor = fl["min_gap_mm"]
    for i in range(len(keeps)):
        for j in range(i + 1, len(keeps)):
            gap = keeps[i].distance(keeps[j])
            if gap < 2 * pb + gap_floor:
                R.append(f"copper regions {i + 1} and {j + 1}: gap {gap:.3f} mm < {2 * pb + gap_floor:.3f} "
                         f"(pullback 2 x {pb} + isolation floor {gap_floor})")
    clear_shapes = []
    if keeps:
        keep_u = unary_union(grown)
        mode = b.get("clear", "full")
        if mode == "full":
            clr = board.difference(keep_u)
        elif isinstance(mode, dict) and mode.get("isolate_mm"):
            clr = keep_u.buffer(float(mode["isolate_mm"])).difference(keep_u).intersection(board)
        else:
            R.append(f"clear {mode!r}: use \"full\" or {{\"isolate_mm\": w}}")
            clr = None
        if clr is not None and not clr.is_empty:
            clear_shapes = [model.polyline(mv(l), True) for l in geom._loops_of(clr)]
    rules = b.get("rules") or {}
    if rules.get("min_trace") and rules["min_trace"] < fl["min_trace_drawn_mm"]:     # design (drawn) width; the pullback adds copper
        R.append(f"min_trace {rules['min_trace']} (as drawn) is below the recipe's {fl['min_trace_drawn_mm']}")
    if b.get("legend"):
        small = [t["text"] for t in b["legend"] if t.get("cap", 0) < fl["min_legend_cap_mm"]]
        if small:
            W.append({"feature": "legend", "say": f"{len(small)} label(s) under {fl['min_legend_cap_mm']} mm cap will not read on bare FR4"})
        W.append({"feature": "legend", "say": "the bare-face legend is its own mirrored job after the flip; not built by `raio board` yet"})
    if R:
        return None, reply

    layers, n = [], 0
    layers.append(model.new_layer("L0", "BOARD_REF", 0, "line", 0, 1000, 30, 200, 1, output=False,
                                  shapes=[model.polyline(mv(out), True)])); n = 1
    for nm, sh in (("HOLES_A", ha), ("HOLES_B", hb)):
        if sh:
            layers.append(_layer(steps[nm], n, sh)); n += 1
    if clear_shapes:
        layers.append(_layer(steps["CLEAR"], n, clear_shapes)); n += 1
    ck = comp.get("outline_kerf_half_mm", 0)                  # the groove's half width: the line runs outside the board by it
    cut = Polygon(out).buffer(ck, join_style=2, mitre_limit=4) if ck else Polygon(out)
    cut_pts = [tuple(c) for c in list(cut.exterior.coords)[:-1]]
    reply["compensated"]["outline_offset"] = ck
    tb = dict(rc.get("tabs") or {}, **(b.get("tabs") or {})) if b.get("tabs") is not False else {}
    if tb.get("width_mm"):
        n_tabs = tb["count_long"] if max(w, h) >= tb["long_mm"] else tb["count_short"]
        gap = tb["width_mm"] + 2 * ck                       # the path stops this far: the groove's ends eat ck each side
        runs, where, spans = tabbed(cut_pts, n_tabs, gap)
        depth = tb.get("depth_frac", 0)
        k_tab = round(steps["CUTOUT"]["passes"] * depth)    # Edson: cut 2/3 of each tab, the last third breaks clean
        reply["tabs"] = {"count": len(where), "width_mm": tb["width_mm"], "depth_frac": depth, "passes": k_tab,
                         "at": [[round(x, 2), round(y, 2)] for x, y in where]}
        if k_tab:                                            # the tabs first, while the board is whole: copper cut by the beam
            layers.append(_layer(dict(steps["CUTOUT"], passes=k_tab), n, [model.polyline(mv(r), False) for r in spans], name="TABS")); n += 1
        layers.append(_layer(steps["CUTOUT"], n, [model.polyline(mv(r), False) for r in runs])); n += 1
    else:
        layers.append(_layer(steps["CUTOUT"], n, [model.polyline(mv(cut_pts), True)])); n += 1
    notes = (f"Board '{b.get('name')}' from trilha ({st.get('verify')}, stamp {st['hash'][:12]}), "
             f"recipe {rc['material']} v{rc['version']}{'' if rc['proven_in_raio'] else ' (unproven in raio)'}. "
             f"Copper face up, lifted, air on; board centred in the field. Holes drawn d - {kerf} (stretched toward the centre "
             f"off-axis); copper kept +{pb}/side; outline {ck} outside, held by its tabs. Order: HOLES_A, HOLES_B, CLEAR, TABS, "
             f"CUTOUT ({steps['CUTOUT']['passes']} passes). Snap the board out after.")
    job = model.new_job(b.get("name") or "board", layers, notes=notes,
                        material={"name": rc["name"], "thickness_mm": rc.get("thickness_mm")},
                        source={"board": b.get("name"), "stamp": st["hash"]})
    reply["status"] = "accepted"
    return job, reply


def tabbed(ring, count, gap):
    """A closed ring cut open at `count` gaps of length `gap` (the tabs: Edson 2026-11-05, the board stays held through every
    pass and never lies loose under the beam). Gaps sit on the longest edges, away from corners: count 2 = the middles of the
    two longest edges, otherwise 1/3 and 2/3 of each of the count/2 longest. Returns (runs, gap centres, gap spans), runs and
    spans as open polylines; together they trace the whole ring once."""
    m = len(ring)
    seg = [math.dist(ring[i], ring[(i + 1) % m]) for i in range(m)]
    start = [sum(seg[:i]) for i in range(m)]
    P = sum(seg)

    def at(s):                                               # the point at arc length s (mod P)
        s %= P
        i = max(j for j in range(m) if start[j] <= s + 1e-12)
        t = (s - start[i]) / seg[i] if seg[i] else 0.0
        a, c = ring[i], ring[(i + 1) % m]
        return (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t)

    def path(s0, s1):                                        # from s0 forward to s1 along the ring, corners included
        s1 = s1 if s1 > s0 else s1 + P
        pts = [at(s0)]
        for k in range(m * 2):
            v = start[k % m] + P * (k // m)
            if s0 < v < s1:
                pts.append(ring[k % m])
        return pts + [at(s1)]

    longest = sorted(range(m), key=lambda i: -seg[i])
    fr = [0.5] if count <= 2 else [1 / 3, 2 / 3]
    centres = sorted(start[i] + f * seg[i] for i in longest[:max(1, count // len(fr))] for f in fr)
    gaps = [(c - gap / 2, c + gap / 2) for c in centres]
    runs = [path(gaps[k][1], gaps[(k + 1) % len(gaps)][0]) for k in range(len(gaps))]
    spans = [path(g0, g1) for g0, g1 in gaps]
    return runs, [at(c) for c in centres], spans


def stamp_of(b):
    """sha256 of the drawing part of a board job (what trilha should hash): outline, holes, copper_keep, clear."""
    core = {k: b.get(k) for k in ("outline", "holes", "copper_keep", "clear")}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()
