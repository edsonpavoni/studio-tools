"""circuitgeom.py: the readers of a tscircuit circuit.json that the board job (boardjob.py), the checks and the tests share:
the board outline, the holes and the copper shapes (pads) at their real size.

Moved here verbatim from circuit2lbrn.py when LightBurn was retired (2026-11-05): that file, lbrn.py, gerber2lbrn.py and
negative.py are in archive/2026-11-05-lightburn/. Nothing here knows about a laser: raio owns every laser peculiarity,
trilha only says what the board is."""


def elements(cj, kind):
    return [e for e in cj if e.get("type") == kind]


def board_outline(cj):
    """-> list of (x, y) in mm, closed. Falls back to width/height when the board
    has no explicit outline polygon."""
    boards = elements(cj, "pcb_board")
    if not boards:
        return None, None
    b = boards[0]
    if b.get("outline"):
        return [(p["x"], p["y"]) for p in b["outline"]], b
    cx = b.get("center", {}).get("x", 0.0)
    cy = b.get("center", {}).get("y", 0.0)
    w, h = b["width"], b["height"]
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
            (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], b


def holes(cj):
    """-> list of (x, y, diameter_mm, kind). Plated and unplated both get drilled;
    the laser does not know the difference."""
    out = []
    for e in elements(cj, "pcb_plated_hole"):
        d = e.get("hole_diameter") or e.get("hole_width")
        if d:
            out.append((e["x"], e["y"], d, "plated"))
    for e in elements(cj, "pcb_hole"):
        d = e.get("hole_diameter") or e.get("hole_width")
        if d:
            out.append((e["x"], e["y"], d, "hole"))
    return out


def _tilt(e, shape):
    """a rect carries a 6th item, its tilt in degrees, only when its part was turned by a free angle"""
    t = e.get("trilha_rot") or 0
    return shape + (t,) if t else shape


def copper_shapes(cj):
    """-> list of ('rect', cx, cy, w, h[, tilt_deg]) / ('circle', cx, cy, dia) for every piece of
    top-layer copper. Used as the registration reference and the visual check."""
    out = []
    for e in elements(cj, "pcb_smtpad"):
        if e.get("layer") not in (None, "top"):
            continue
        shape = e.get("shape")
        if shape in ("rect", "rotated_rect"):
            out.append(_tilt(e, ("rect", e["x"], e["y"], e["width"], e["height"])))
        elif shape == "circle":
            out.append(("circle", e["x"], e["y"], e.get("radius", 0) * 2))
        elif shape == "pill":
            out.append(_tilt(e, ("rect", e["x"], e["y"], e.get("width", 0), e.get("height", 0))))
    for e in elements(cj, "pcb_plated_hole"):
        if e.get("rect_pad_width"):
            out.append(_tilt(e, ("rect", e["x"], e["y"], e["rect_pad_width"], e["rect_pad_height"])))
        elif e.get("outer_diameter"):
            out.append(("circle", e["x"], e["y"], e["outer_diameter"]))
        elif e.get("outer_width") and e.get("outer_height"):
            # a pill (a USB-C shell's leg): as its bounding rect, so its ring is copper
            # we keep. Left out, --clear burned the ring away and verify never saw it.
            out.append(_tilt(e, ("rect", e["x"], e["y"], e["outer_width"], e["outer_height"])))
    return out
