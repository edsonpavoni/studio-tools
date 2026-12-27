#!/usr/bin/env python3
"""figures_shape.py: generic views for a part that has a 'shape' in its part.json, so a new part drawn from
photos gets a sheet without hand-written geometry. Used by figures.py when a card's view is 'shape-top' or
'shape-side'.

shape = {"kind": "box", "w": 21, "d": 17.8, "h": 3.5, "holes": [{"x": 0, "y": 0, "dia": 3, "what": "mounting"}],
         "features": [{"kind": "rect", "x": -5, "y": 8.9, "w": 9, "d": 3.2, "h": 3.2, "what": "USB-C", "face": "top"}]}
shape = {"kind": "cylinder", "dia": 41, "h": 14.8, "holes": [...on the top face...]}

Values come from the dims when a dim id is named: "w": "outline_w" reads dims[outline_w].value.
"""
import re

from figures import Sheet, lab, dims, fmt


def _expr(v, values):
    """a dim id, or a small expression of dim ids ("lens_h - board_t"); None when a name has no number"""
    import re as _re
    if v in values:
        return values[v]
    names = [n for n in _re.findall(r"[A-Za-z_][A-Za-z0-9_]*", v) if n in values]
    if not names or any(not isinstance(values[n], (int, float)) for n in names):
        return None
    try:
        return float(eval(v, {"__builtins__": {}}, {n: values[n] for n in names}))
    except Exception:
        return None


def val(shape, key, D):
    v = shape.get(key)
    if isinstance(v, str):
        return _expr(v, {k: d.get("value") for k, d in D.items()})
    return v


def asked(shape, key, ask):
    v = shape.get(key)
    return isinstance(v, str) and v == ask


def rect_of(ft, D):
    """a rect feature with its x, y, w, d as numbers (they may be dim ids or expressions: the iPad's camera turret)"""
    return dict(ft, **{k: (val(ft, k, D) or 0) for k in ("x", "y", "w", "d")})


def away(s, room, near, end):
    """how far a dimension line stands from the body, in mm: 6, but at least `near` px (on the iPad 6 mm is 8 px, and the width was
    written on its own edge) and with `end` px left before the sheet ends (on a 13 mm switch 6 mm was outside it)"""
    return max(near / s.s, min(6, room - end / s.s))


def shape_top(part, ask, marks=None):
    D = dims(part); sh = part.get("shape") or {}
    if sh.get("kind") == "cylinder":
        dia = val(sh, "dia", D) or 10
        s = Sheet(-dia * 0.85, -dia * 0.85, dia * 0.85, dia * 0.85)
        s.circle(0, 0, dia, "ln lit" if asked(sh, "dia", ask) else "ln")
        s.line(-dia / 2 - 3, 0, dia / 2 + 3, 0, "cl"); s.line(0, -dia / 2 - 3, 0, dia / 2 + 3, "cl")
        s.hdim(-dia / 2, dia / 2, -dia / 2 - away(s, dia * 0.35, 22, 14), "Ø " + (lab(D[sh["dia"]], asked(sh, "dia", ask)) if isinstance(sh.get("dia"), str) else fmt(dia)), asked(sh, "dia", ask), ext_from=-dia / 2)
    else:
        w, d = val(sh, "w", D) or 10, val(sh, "d", D) or 10
        m = max(w, d)
        s = Sheet(-m * 0.85, -m * 0.85, m * 0.85, m * 0.85)
        s.rect(-w / 2, -d / 2, w, d, "ln", r=val(sh, "r", D) or 0)
        s.line(-w / 2 - 3, 0, w / 2 + 3, 0, "cl"); s.line(0, -d / 2 - 3, 0, d / 2 + 3, "cl")
        wl = lab(D[sh["w"]], asked(sh, "w", ask)) if isinstance(sh.get("w"), str) else fmt(w)
        dl = lab(D[sh["d"]], asked(sh, "d", ask)) if isinstance(sh.get("d"), str) else fmt(d)
        s.hdim(-w / 2, w / 2, -d / 2 - away(s, m * 0.85 - d / 2, 22, 14), wl, asked(sh, "w", ask), ext_from=-d / 2)
        s.vdim(-d / 2, d / 2, w / 2 + away(s, m * 0.85 - w / 2, 14, 50), dl, asked(sh, "d", ask), ext_from=w / 2, side="right")
    pitch = val(sh, "pitch", D) if sh.get("pitch") else None
    holes = []
    for hole in sh.get("holes", []):
        h2 = dict(hole)
        if pitch:   # holes sit on a square of side `pitch`, centred
            h2["x"] = (pitch / 2) * (1 if hole.get("x", 0) >= 0 else -1); h2["y"] = (pitch / 2) * (1 if hole.get("y", 0) >= 0 else -1)
        else:       # x / y may name a dim or a small expression of dims ("hole_pitch / 2"), as in model.py
            h2["x"] = val(hole, "x", D) or 0; h2["y"] = val(hole, "y", D) or 0
        holes.append(h2)
    for i, hole in enumerate(holes):
        hd = val(hole, "dia", D) or 1
        lit = bool(ask) and ((isinstance(hole.get("dia"), str) and hole["dia"] == ask) or (hole.get("dim") == ask))
        s.circle(hole["x"], hole["y"], hd, "ln lit" if lit else "ln"); s.cross(hole["x"], hole["y"], hd)
        if i == 0:
            # a short leader along the band between the two top holes, clear of the features in the middle
            top = sorted([h for h in holes if h["y"] > 0], key=lambda h: -h["x"])
            hh = top[0] if top else hole
            s.leader(hh["x"] - hd / 2, hh["y"], "Ø %s ×%d" % ("?" if lit else fmt(hd), len(holes)), hh["x"] - hd / 2 - 2.5, hh["y"], lit, anchor="end")
    if pitch and len(holes) >= 2:
        top = sorted([h for h in holes if h["y"] > 0], key=lambda h: h["x"])
        if len(top) >= 2:
            pl = lab(D[sh["pitch"]], sh["pitch"] == ask) if isinstance(sh.get("pitch"), str) else fmt(pitch)
            s.hdim(top[0]["x"], top[-1]["x"], top[0]["y"] + (val(top[0], "dia", D) or 1) / 2 + 4, pl, sh.get("pitch") == ask, ext_from=top[0]["y"])
    # "hole_dims": {"pitch": <dim>, "edge": <dim>}: the holes' spacing and their line's distance from the -y edge (2026-10-30, the switch)
    hdm = sh.get("hole_dims") or {}
    if hdm and len(holes) >= 2 and sh.get("kind") != "cylinder":
        a_, b_ = sorted(holes, key=lambda h: h["x"])[0], sorted(holes, key=lambda h: h["x"])[-1]
        if hdm.get("pitch") in D:
            lit = hdm["pitch"] == ask
            s.hdim(a_["x"], b_["x"], a_["y"] - (val(a_, "dia", D) or 1) / 2 - 2.5, lab(D[hdm["pitch"]], lit), lit, ext_from=a_["y"])
        if hdm.get("edge") in D:
            lit = hdm["edge"] == ask; d0 = -(val(sh, "d", D) or 10) / 2
            s.vdim(d0, a_["y"], a_["x"] - (val(a_, "dia", D) or 1) / 2 - 2.5, lab(D[hdm["edge"]], lit), lit, ext_from=a_["x"], side="left")
    for ft in sh.get("features", []):
        if ft.get("kind") == "cyl":
            fd = val(ft, "dia", D) or 1
            lit = bool(ask) and isinstance(ft.get("dia"), str) and ft["dia"] == ask
            s.circle(val(ft, "x", D) or 0, val(ft, "y", D) or 0, fd, "ln lit" if lit else "hid")
    cyls = [ft for ft in sh.get("features", []) if ft.get("kind") == "cyl"]
    for k, ft in enumerate(sorted(cyls, key=lambda ft: -(val(ft, "dia", D) or 0))):
        fd = val(ft, "dia", D) or 1; cx, cy = val(ft, "x", D) or 0, val(ft, "y", D) or 0
        lit = bool(ask) and isinstance(ft.get("dia"), str) and ft["dia"] == ask
        lab_ = ("Ø " + lab(D[ft["dia"]], lit)) if isinstance(ft.get("dia"), str) and ft["dia"] in D else "Ø " + fmt(fd)
        s.text(cx, cy - fd / 2 + 1.6 + 2.2 * k, "%s %s" % (ft.get("what", ""), lab_), "t lit" if lit else "t q")
    feats = [(ft, rect_of(ft, D)) for ft in sh.get("features", []) if ft.get("kind") == "rect"]
    uses = lambda v: isinstance(v, str) and bool(ask) and ask in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", v) and ask not in (sh.get("w"), sh.get("d"))
    for k, (raw, ft) in enumerate(feats):
        lit = {key: uses(raw.get(key)) for key in ("x", "y", "w", "d")}
        s.rect(ft["x"], ft["y"], ft["w"], ft["d"], "ln lit" if any(lit.values()) else "hid")
        x1, y1, x2, y2, gap = ft["x"], ft["y"], ft["x"] + ft["w"], ft["y"] + ft["d"], 16 / s.s
        n = (D.get(ask) or {}).get("value")
        if lit["w"]:                 # the asked size of a feature, shown where the caliper goes
            s.hdim(x1, x2, y1 - gap, "?", True, ext_from=y1)
        elif lit["d"]:
            s.vdim(y1, y2, x2 + gap, "?", True, ext_from=x2)
        elif isinstance(n, (int, float)) and sh.get("kind") != "cylinder":     # or its distance from an edge of the body
            if lit["x"]:
                for a, b in ((-w / 2, x1), (x2, w / 2)):
                    if abs(b - a - n) < 0.02:
                        s.hdim(a, b, y1 - gap, "?", True, ext_from=y1); break
            elif lit["y"]:
                for a, b in ((-d / 2, y1), (y2, d / 2)):
                    if abs(b - a - n) < 0.02:
                        s.vdim(a, b, x2 + gap, "?", True, ext_from=x2); break
        # nested features (a holder, then a lens on it) would print on top of each other: label each at its own top edge
        s.text(ft["x"] + ft["w"] / 2, ft["y"] + ft["d"] - 1.2 - 2.2 * k, ft.get("what", ""), "t q")
    return s.svg("%s · top" % part.get("name", part["id"]))


def shape_side(part, ask, marks=None):
    D = dims(part); sh = part.get("shape") or {}
    if sh.get("kind") == "cylinder":
        w = val(sh, "dia", D) or 10
    else:
        w = val(sh, "w", D) or 10
    h = val(sh, "h", D) or 2
    x0 = -w / 2                      # left end of what is drawn
    w_full = w
    if w > 12 * h:                   # a thin slab: draw its left end, 10 thicknesses long, so the thickness is readable (Edson 01:31)
        w = 10 * h
    tallest0 = 0 if w < w_full else max([val(ft, "h", D) or 0 for ft in sh.get("features", [])] + [0])
    top = max(h + tallest0, val(sh, "overall", D) or 0) if sh.get("overall") else h + tallest0
    nf = 0 if w < w_full else sum(1 for ft in sh.get("features", []) if isinstance(ft.get("h"), str) and ft["h"] in D)
    # a tight frame around the object and its dimension lines (Edson 22:38: the drawing must be big enough to read)
    s = Sheet(-w / 2 - 14, -9, w / 2 + 12 + 7 * max(nf, 1), top + 6, pad=0.02)
    s.rect(-w / 2, 0, w, h, "ln")
    if w == w_full:      # an end drawn alone has no centre in view
        s.line(0, -2, 0, h + 2, "cl")
    import re as _re
    k = 0
    for ft in ([] if w < w_full else sh.get("features", [])):    # a thin slab's end: the body only, its features would bury the thickness
        fh = val(ft, "h", D)
        if ft.get("kind") == "cyl" and fh:
            fd = val(ft, "dia", D) or 1
            ft = dict(ft, kind="rect", x=(val(ft, "x", D) or 0) - fd / 2, w=fd)
        if ft.get("kind") == "rect":
            ft = rect_of(ft, D)
            ft["x"] -= (w - w_full) / 2              # the thin slab's window: its left end stays where it is
            if ft["x"] + ft["w"] < -w / 2 or ft["x"] > w / 2:
                continue                             # outside the drawn end
        if ft.get("kind") == "rect" and fh:
            hv = ft.get("h")
            lit = isinstance(hv, str) and bool(ask) and ask in _re.findall(r"[A-Za-z_][A-Za-z0-9_]*", hv) and ask != sh.get("overall")
            s.rect(ft["x"], h, ft["w"], fh, "ln lit" if lit else "hid")
            s.text(ft["x"] + ft["w"] / 2, h + fh + 1, ft.get("what", ""), "t q")
            if isinstance(hv, str) and hv in D:      # a feature height that is its own dimension: dimensioned on the right
                s.vdim(h, h + fh, w / 2 + 6 + 7 * k, lab(D[hv], lit), lit, ext_from=ft["x"] + ft["w"], side="right"); k += 1
    hl = lab(D[sh["h"]], asked(sh, "h", ask)) if isinstance(sh.get("h"), str) else fmt(h)
    s.vdim(0, h, w / 2 + 6, hl, asked(sh, "h", ask), ext_from=w / 2, side="right")
    wl = (lab(D[sh["dia"]], asked(sh, "dia", ask)) if isinstance(sh.get("dia"), str) else fmt(w)) if sh.get("kind") == "cylinder" else (lab(D[sh["w"]], asked(sh, "w", ask)) if isinstance(sh.get("w"), str) else fmt(w))
    if w < w_full:     # only an end is drawn: no width dimension, a break line where it stops
        s.line(w / 2, -1, w / 2, h + 1, "cl"); s.text(0, -5, "one end only · %s wide" % wl, "t q")
    else:
        s.hdim(-w / 2, w / 2, -4, ("Ø " if sh.get("kind") == "cylinder" else "") + wl, asked(sh, "dia" if sh.get("kind") == "cylinder" else "w", ask), ext_from=0)
    tallest = max([val(ft, "h", D) or 0 for ft in sh.get("features", [])] + [0])
    ov = sh.get("overall")     # a dim that is the total height, board included (lit when asked)
    if w < w_full:
        pass
    elif ov and ov in D and isinstance(D[ov].get("value"), (int, float)):
        s.vdim(0, D[ov]["value"], -w / 2 - 6, lab(D[ov], ov == ask), ov == ask, ext_from=-w / 2, side="left")
    elif tallest:
        s.vdim(0, h + tallest, -w / 2 - 6, fmt(h + tallest) + " overall", False, ext_from=-w / 2, side="left")
    return s.svg("%s · side" % part.get("name", part["id"]))
