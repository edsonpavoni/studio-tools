#!/usr/bin/env python3
"""model.py: the 3D model of a part, rebuilt from its part.json (shape + dims) with build123d.

    ~/.venvs/cravado/bin/python model.py parts/<id>/part.json      → parts/<id>/model.stl (+ model.step)

The shape grammar (part.json "shape"):
  {"kind": "box", "w": 40, "d": 40, "h": 15.2, "r": 4, "z": 0, "holes": [{"x":16,"y":16,"dia":4.85,"what":"mounting"}]}
  {"kind": "cylinder", "dia": 41, "h": 14.8, "z": 15.2, "holes": [...], "bore": 12.6}
  {"kind": "stack", "parts": [shape, shape, ...]}           several primitives, each with its own z
  "features": [{"kind": "rect", "x", "y", "w", "d", "h", "what"}]   small boxes standing on the top face (x, y = a corner)
              [{"kind": "cyl", "x", "y", "dia", "h", "what"}]            round things standing on the top face (x, y = the centre)
  "pitch": "hole_cc"   the holes sit on a square of that side (their x/y only give the quadrant); "overall": "lens_h" names the total height
Any numeric field may instead name a dim id ("w": "base_w"): the value is read from dims, so the model follows
the measurements. Holes are cut through the primitive they belong to; "depth" limits them.
"""
import os, json, sys, pathlib
from build123d import *


def D(part):
    return {d["id"]: d.get("value") for d in part["dims"]}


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


def val(obj, key, dims, default=None):
    v = obj.get(key, default)
    if isinstance(v, str):
        r = _expr(v, dims)
        return default if r is None else r
    return v


def prim(sh, dims):
    z = val(sh, "z", dims, 0) or 0
    holes = sh.get("holes", [])
    if sh["kind"] == "cylinder":
        dia, h = val(sh, "dia", dims), val(sh, "h", dims)
        solid = Pos(0, 0, z + h / 2) * Cylinder(dia / 2, h)
        bore = val(sh, "bore", dims)
        if bore:
            solid -= Pos(0, 0, z + h / 2) * Cylinder(bore / 2, h + 1)
    else:
        w, d, h = val(sh, "w", dims), val(sh, "d", dims), val(sh, "h", dims)
        r = val(sh, "r", dims, 0) or 0
        solid = Pos(0, 0, z + h / 2) * Box(w, d, h)
        if r:
            solid = fillet(solid.edges().filter_by(Axis.Z), r)
    pitch = val(sh, "pitch", dims) if sh.get("pitch") else None
    for hole in holes:
        if pitch:
            hole = dict(hole, x=(pitch / 2) * (1 if hole.get("x", 0) >= 0 else -1), y=(pitch / 2) * (1 if hole.get("y", 0) >= 0 else -1))
        hd = val(hole, "dia", dims)
        depth = val(hole, "depth", dims, None)
        hh = (depth or h) + (0 if depth else 1)
        top = z + h
        solid -= Pos(val(hole, "x", dims, 0), val(hole, "y", dims, 0), top - hh / 2 + (0.5 if not depth else 0)) * Cylinder(hd / 2, hh)
        cb = hole.get("cbore")
        if cb:
            cd_, cdep = val(cb, "dia", dims), val(cb, "depth", dims)
            solid -= Pos(val(hole, "x", dims, 0), val(hole, "y", dims, 0), z + cdep / 2 - 0.01) * Cylinder(cd_ / 2, cdep)
    for ft in sh.get("features", []):
        if ft.get("kind") == "rect" and ft.get("h"):
            fw, fd, fh = val(ft, "w", dims), val(ft, "d", dims), val(ft, "h", dims)
            solid += Pos(val(ft, "x", dims, 0) + fw / 2, val(ft, "y", dims, 0) + fd / 2, z + h + fh / 2) * Box(fw, fd, fh)
        if ft.get("kind") == "cyl" and ft.get("h"):         # a round thing standing on the top face, centred at x, y
            fd, fh = val(ft, "dia", dims), val(ft, "h", dims)
            if fd and fh:
                solid += Pos(val(ft, "x", dims, 0), val(ft, "y", dims, 0), z + h + fh / 2) * Cylinder(fd / 2, fh)
    return solid


def build(part):
    dims = D(part)
    sh = part.get("shape")
    if not sh:
        return None
    if sh.get("kind") == "stack":
        solid = None
        for p in sh["parts"]:
            s = prim(p, dims)
            solid = s if solid is None else solid + s
        return solid
    return prim(sh, dims)


def main():
    pj = pathlib.Path(sys.argv[1]).resolve()
    part = json.loads(pj.read_text())
    solid = build(part)
    if solid is None:
        print("no shape"); return 1
    out = pj.parent / "model.stl"
    part_way = out.with_name("model.%d.tmp.stl" % os.getpid())        # written beside it and renamed: a build stopped in the middle never leaves half a model
    try:
        export_stl(solid, str(part_way), tolerance=0.02, angular_tolerance=0.1); os.replace(part_way, out)
    finally:
        part_way.unlink(missing_ok=True)
    try:
        export_step(solid, str(pj.parent / "model.step"))
    except Exception as e:
        print("step export failed:", e)
    bb = solid.bounding_box()
    print("wrote", out, "volume %.1f mm3" % solid.volume, "bbox", [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
