#!/usr/bin/env python3
"""module3d/figures.py: the measure sheet's drawings, drawn with cravado's own engine (2026-11-03).

cravado's figures.py (Sheet, hdim, vdim, leader, lab, fmt: the dimension grammar) and figures_shape.py (the generic
top/side views of a "shape") are IMPORTED read-only from studio/cravado, never copied or edited. This file only turns
a trilha module (module3d's composed meta) or an honest box into what those functions take, and adds the views they
cannot draw (a module's side with its pin tails under the board; a distance from a far edge). The SVGs carry cravado's
classes only (ln hid cl dim lit t q cap); the page styles them with measure.html's .dwg rules, so they look the same.

    python3 -B -I module3d/figures.py module <composed meta.json> <out dir>      -> <dim>-<view>.svg + index.json
    python3 -B -I module3d/figures.py box '<json>'                               -> one svg on stdout
        json = {"name": "U_X", "dims": {"w": {"v": 11, "src": "measured"}, "h": {...}, "z": {...}}, "dim": "w", "view": "top"}

-B: no bytecode, so nothing is ever written in studio/cravado (no __pycache__ there from us).
"""
import html
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FORK = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FORK))                     # 0000 AI
CRAVADO = os.path.join(ROOT, "studio", "cravado")
LIB = os.environ.get("TRILHA3D_LIB") or os.path.join(FORK, "library")


def _load(name):
    """cravado's module by its path, registered under its own name (figures_shape does `from figures import ...`;
    this file is also called figures.py, so the name must point at cravado's before figures_shape loads)"""
    spec = importlib.util.spec_from_file_location(name, os.path.join(CRAVADO, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


CF = _load("figures")            # cravado: Sheet, lab, fmt, dims
CS = _load("figures_shape")      # cravado: shape_top, shape_side


class HookSheet(CF.Sheet):
    """cravado's Sheet, with one hook: draw a few more dimensions on the same sheet (same scale, same grammar)
    before it is closed, and name the view in the caption. Set on figures_shape for the length of one call."""
    extra = None
    caption = None
    window = None        # (x0, y0, x1, y1) mm: frame this instead of the shape's own square (a detail, or a tighter fit)

    def __init__(self, x0, y0, x1, y1, pad=0.03):
        super().__init__(*(HookSheet.window or (x0, y0, x1, y1)), pad=pad)

    def svg(self, caption=""):
        if HookSheet.extra:
            HookSheet.extra(self)
        return super().svg(HookSheet.caption or caption)


def _shape_view(fn, part, ask, extra=None, caption=None, window=None):
    HookSheet.extra, HookSheet.caption, HookSheet.window = extra, caption, window
    CS.Sheet = HookSheet
    try:
        return fn(part, ask)
    finally:
        CS.Sheet = CF.Sheet
        HookSheet.extra = HookSheet.caption = HookSheet.window = None


def _source(src):
    """trilha's words -> cravado's (lab() tags by the first word: ·e estimated, ·a assumed, ·d datasheet, ·x)"""
    return (src or "assumed").split(" ")[0]


SOURCES = ("measured", "datasheet", "estimated", "assumed", "extrapolated", "intent")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _cdims(dims):
    """cravado's dims. cravado's Sheet writes text into the SVG as it is, and the page inserts the SVG: every
    string is escaped, every value a number, every source one of cravado's words (GET /figure3d takes them
    from the URL)."""
    out = []
    for k, d in dims.items():
        d = d if isinstance(d, dict) else {}
        src = _source(d.get("src"))
        out.append({"id": html.escape(str(k)), "value": _num(d.get("v")), "source": src if src in SOURCES else "assumed",
                    "what": html.escape(str(d["what"])) if d.get("what") is not None else None})
    return out


# ------------------------------------------------------------------ the honest box (any box part)

# the view (view3d.js BOX_SHEET) says which views each of w / h / z gets and where the caliper goes


def box_svg(name, dims, ask, view):
    """trilha's w (x) / h (y) / z (tall) = cravado's shape w / d / h"""
    name = html.escape(str(name))
    part = {"id": name, "name": name, "dims": _cdims(dims), "shape": {"kind": "box", "w": "w", "d": "h", "h": "z"}}
    fn = CS.shape_top if view == "top" else CS.shape_side
    return fn(part, ask)


# ------------------------------------------------------------------ a module3d module (the PD trigger and its kin)

def _v(D, k, d=0.0):
    x = (D.get(k) or {}).get("v")
    return float(x) if isinstance(x, (int, float)) else d


def module_back(meta, ask, detail=False):
    """the back, USB-C up (as the back photo and the caliper see it): cravado's shape_top, frame turned so the far
    end (the old terminal) is the -y edge (cravado's hole_dims.edge reads from there); GND left.
    module frame (front) -> this view: x' = x, y' = -y (the back seen with USB-C away from you)."""
    D = meta["dims"]
    W, L = _v(D, "board_w", 11), _v(D, "board_l", 28)
    ov, hd = _v(D, "usb_overhang"), _v(D, "hole_d", 1)
    holes = [{"x": h["x"], "y": -h["y"], "dia": "hole_d", "name": h.get("name")} for h in meta.get("holes") or []]
    holes.sort(key=lambda h: h["x"])      # GND (left) first: cravado's leader then reads outward, clear of the pair
    feats = [{"kind": "rect", "x": -4.47, "y": L / 2 + ov - 7.35, "w": 8.94, "d": 7.35, "what": "USB-C · front"}]
    if "dip_body_x" in D:
        bx, by, dy = _v(D, "dip_body_x"), _v(D, "dip_body_y"), _v(D, "dip_y")
        feats.append({"kind": "rect", "x": -bx / 2, "y": -dy - by / 2, "w": bx, "d": by, "what": "DIP · front"})
    shape = {"kind": "box", "w": "board_w", "d": "board_l", "h": "board_t", "holes": holes,
             "hole_dims": {"pitch": "hole_pitch", "edge": "hole_from_far_end"}, "features": feats}
    CD = {d["id"]: d for d in _cdims(D)}
    part = {"id": meta.get("id"), "name": meta.get("id"), "dims": list(CD.values()), "shape": shape}

    def extra(s):
        # the one cravado's shape cannot say: GND hole to the long edge on its side (an x distance)
        g = [h for h in holes if (h.get("name") or "").upper() == "GND"]
        if g and "gnd_hole_from_edge" in CD:
            h = g[0]; lit = ask == "gnd_hole_from_edge"
            s.hdim(-W / 2, h["x"], h["y"] + hd / 2 + 2.6, CF.lab(CD["gnd_hole_from_edge"], lit), lit, ext_from=h["y"])
        for h in holes:
            s.text(h["x"] + hd / 2 + 0.5, h["y"] + hd / 2 + 0.4, h.get("name") or "", "t q", anchor="start")
        s.text(W / 2 + 1, -L / 2 - 2.6, "far end", "t q", anchor="start")
    # detail: a square on the far end, the holes and their distances big enough to read; else the whole board, tighter
    win = (-W / 2 - 9, -L / 2 - 9, W / 2 + 9, -L / 2 + W + 9) if detail else (-L / 2 - 6, -L / 2 - 9, L / 2 + 6, L / 2 + 3)
    return _shape_view(CS.shape_top, part, ask, extra, "%s · back, USB-C up%s" % (meta.get("id"), " · the holes' end" if detail else ""), win)


def module_side(meta, ask):
    """the side, USB-C left: host surface at z 0, the pin tails, the board, the parts on the front (cravado's Sheet,
    dimensions in cravado's grammar). shape_side cannot draw it: its features only stand on top, and a 28 x 1.6 slab
    would be cut to one end."""
    D = {d["id"]: d for d in _cdims(meta["dims"])}
    R = meta["dims"]
    L, t, so = _v(R, "board_l", 28), _v(R, "board_t", 1.6), _v(R, "standoff", 2)
    th, ov, uh = _v(R, "total_h", 9.6), _v(R, "usb_overhang"), _v(R, "usb_h", 3.31)
    dy, by, bh = _v(R, "dip_y"), _v(R, "dip_body_y", 9.78), _v(R, "dip_body_h", 5)
    front = so + t
    s = CF.Sheet(-L / 2 - ov - 12, -8, L / 2 + 15, th + 9, pad=0.02)
    lit = lambda k: ask == k
    s.line(-L / 2 - ov - 4, 0, L / 2 + 4, 0, "cl")
    s.text(L / 2 - 1, -2.4, "host surface", "t q", anchor="end")
    s.rect(-L / 2, so, L, t, "ln")
    s.rect(-L / 2 - ov, front, 7.35, uh, "ln")
    s.text(-L / 2 - ov + 3.7, front + uh + 1, "USB-C", "t q")
    if "dip_body_y" in R:
        s.rect(dy - by / 2, front, by, bh, "ln")
        s.rect(dy - by / 2 + 1, front + bh, by - 2, max(th - front - bh, 0), "hid")
        s.text(dy, front + bh / 2 - 0.6, "DIP", "t q")
        for k in (-2.54, 0, 2.54):
            s.line(dy + k, so, dy + k, 0, "ln lit" if lit("standoff") else "ln")
        s.text(dy + 4.2, so / 2 - 0.5, "pin tails", "t q", anchor="start")
    if "chip_y" in R:
        cy = _v(R, "chip_y")
        s.rect(cy - 2.45, so - min(1.5, so), 4.9, min(1.5, so), "hid")
    # the chain on the left: board, then the USB-C over it
    s.vdim(so, front, -L / 2 - ov - 3, CF.lab(D["board_t"], lit("board_t")) if "board_t" in D else CF.fmt(t),
           lit("board_t"), ext_from=-L / 2 - ov, side="left")
    if "usb_h" in D:
        s.vdim(front, front + uh, -L / 2 - ov - 3, CF.lab(D["usb_h"], lit("usb_h")), lit("usb_h"),
               ext_from=-L / 2 - ov, side="left")
    # the right: what stands under the board, then the whole height
    if "standoff" in D:
        s.vdim(0, so, L / 2 + 3, CF.lab(D["standoff"], lit("standoff")), lit("standoff"), ext_from=L / 2, side="right")
    if "total_h" in D:
        s.vdim(0, th, L / 2 + 9, CF.lab(D["total_h"], lit("total_h")), lit("total_h"), ext_from=L / 2, side="right")
    # the USB-C mouth against the board's end (0 = flush): extension lines from both, the dimension above
    if "usb_overhang" in D:
        s.hdim(-L / 2 - ov, -L / 2, front + uh + 4, CF.lab(D["usb_overhang"], lit("usb_overhang")) + " past the end",
               lit("usb_overhang"), ext_from=front)
    if "board_l" in D:
        s.hdim(-L / 2, L / 2, -5, CF.lab(D["board_l"], lit("board_l")), lit("board_l"), ext_from=0)
    return s.svg("%s · side, USB-C left" % meta.get("id"))


MODULE_VIEWS = {"holes": lambda m, a: module_back(m, a, True), "back": module_back, "side": module_side}
DEFAULT_SHEET = {"face": "back", "views": ["back", "side"]}   # a dim whose spec has no "sheet" (module.json dims[k].sheet)


def module_marks(meta):
    """marks for cravado's viewer (VIZ.md, CAD mm in the composed STL's own frame: z 0 = host surface)"""
    R = meta["dims"]; v = lambda k, d=0.0: _v(R, k, d)
    W, L, t, so, th = v("board_w", 11), v("board_l", 28), v("board_t", 1.6), v("standoff", 2), v("total_h", 9.6)
    hy, gx, vx, ov, uh, dy = v("hole_y"), v("gnd_x"), v("vbus_x"), v("usb_overhang"), v("usb_h", 3.31), v("dip_y")
    M = {"hole_from_far_end": [[gx, hy, so], [gx, L / 2, so]], "gnd_hole_from_edge": [[-W / 2, hy, so], [gx, hy, so]],
         "hole_pitch": [[gx, hy, so], [vx, hy, so]], "standoff": [[-3.81, dy, 0], [-3.81, dy, so]],
         "board_t": [[W / 2, 4, so], [W / 2, 4, so + t]], "board_w": [[-W / 2, 0, so + t], [W / 2, 0, so + t]],
         "board_l": [[W / 2, -L / 2, so + t], [W / 2, L / 2, so + t]], "total_h": [[W / 2, L / 2, 0], [W / 2, L / 2, th]],
         "usb_overhang": [[0, -L / 2, so + t + uh / 2], [0, -L / 2 - ov - (0 if abs(ov) > .2 else 1.5), so + t + uh / 2]],
         "usb_h": [[0, -L / 2 - ov, so + t], [0, -L / 2 - ov, so + t + uh]]}
    return M


def rows_of(meta):
    """the same rows the 3D panel lists (shapes3d.module_dims): asked, or touching something and not derived"""
    asked = {a["dim"] for a in meta.get("asks") or []}
    return [k for k, d in meta["dims"].items() if k in asked or (d.get("touches") and not d.get("expr"))]


def build_module(meta_path, out):
    meta = json.load(open(meta_path))
    os.makedirs(out, exist_ok=True)
    marks, asks = module_marks(meta), {a["dim"]: a for a in meta.get("asks") or []}
    try:     # the spec's own asks: once a dim is measured, compose puts the ask's id where its words were
        spec = json.load(open(os.path.join(LIB, meta.get("id") or "", "module.json")))["dims"]
    except (OSError, ValueError, KeyError):
        spec = {}
    sask = lambda k: (spec.get(k) or {}).get("ask") if isinstance((spec.get(k) or {}).get("ask"), dict) else {}
    # the STL beside this meta (compose writes absolute paths; the folder may have moved since)
    stl = os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(meta_path)), os.path.basename(meta["stl"])), ROOT) \
        if meta.get("stl") else None
    index = {"tag": meta.get("tag"), "id": meta.get("id"), "stl": stl, "dims": {},
             "engine": "studio/cravado/figures.py + figures_shape.py (imported read-only)"}
    keep = {"index.json"}
    for k in rows_of(meta):
        d = meta["dims"][k]
        sh = dict(DEFAULT_SHEET)
        sh.update(d.get("sheet") or {})
        files = {}
        for view in sh["views"]:
            fn = MODULE_VIEWS.get(view)
            if not fn:
                continue
            f = "%s-%s.svg" % (k, view)
            open(os.path.join(out, f), "w").write(fn(meta, k))
            files[view] = f; keep.add(f)
        a = asks.get(k) or {}
        m = marks.get(k)
        index["dims"][k] = {"views": list(files), "files": files, "face": sh.get("face"),
                            "caliper": a.get("figure") or sask(k).get("figure") or sh.get("caliper"),
                            "q": a.get("q") or sask(k).get("q"), "why": a.get("why") or sask(k).get("why"), "what": d.get("what"),
                            "mark": [{"line": m, "label": "?" if a else CF.fmt(d.get("v"))}] if m else None}
    for f in os.listdir(out):                 # only this build's drawings stay
        if f.endswith(".svg") and f not in keep:
            os.unlink(os.path.join(out, f))
    tmp = os.path.join(out, ".index.json.%d.tmp" % os.getpid())
    with open(tmp, "w") as f:
        json.dump(index, f, indent=1)
    os.replace(tmp, os.path.join(out, "index.json"))
    print(json.dumps({"ok": True, "n": sum(len(x["files"]) for x in index["dims"].values()), "tag": index["tag"]}))


def main(argv):
    if len(argv) >= 3 and argv[0] == "module":
        build_module(argv[1], argv[2]); return 0
    if len(argv) >= 2 and argv[0] == "box":
        q = json.loads(argv[1])
        if not isinstance(q, dict) or not isinstance(q.get("dims") or {}, dict):
            raise SystemExit("box: a JSON object {name, dims: {w, h, z}, dim, view}")
        dims = {k: (q.get("dims") or {}).get(k) or {"v": 1, "src": "assumed"} for k in ("w", "h", "z")}
        dims = {k: d if isinstance(d, dict) and _num(d.get("v")) else {"v": 1, "src": "assumed"} for k, d in dims.items()}
        sys.stdout.write(box_svg(str(q.get("name") or "part"), dims, q.get("dim"), q.get("view") or "top")); return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
