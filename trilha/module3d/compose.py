#!/usr/bin/env python3
"""module3d/compose.py: a small PCB module with no maker model -> a composed 3D model.

A module spec (library/<card>/module.json) says what the module is made of: a board slab (outline,
thickness, holes) and its components (USB-C receptacle, chips, passives, DIP switch...), each placed
at a position read off Edson's photos and anchored by the measured dims. Every number is a named
dim with cravado's words (measured / datasheet / estimated (photo) / assumed / extrapolated), a
sigma (how wrong it may be, mm), a tol (how wrong it may be before a fit breaks) and what it
touches. Positions are expressions over the dims ("-board_l/2 + hole_from_far_end"), so typing one
measured number rebuilds everything that hangs on it.

    compose.py build <module.json> <out dir> [--asks asks.json] [--card id]   -> <id>.stl/.step/.glb + <id>.json
    compose.py asks  <module.json> [--asks asks.json] [--card id]             -> the ask list, ranked

The ask rule ("ask only what touches something"): a dim is asked when it touches something
(host pads/holes, the keep-out under or over the module, an enclosure wall or opening) AND its
sigma is larger than the tol of what it touches. Rank = sigma / tol x the weight of what it
touches (host pads 3, keep-out 2, enclosure 1). Dims that touch nothing (where the chip sits,
which passive is where) are drawn from the photo and never asked.

Component models: KiCad packages3D STEP files (CC-BY-SA 4.0 with the design exception; fetched
once into module3d/cache/, never republished) or simple parametric bodies (ours). Built with
build123d (Apache-2.0) in ~/.venvs/trilha-3d. The output is a compound (no boolean union of the
STEPs): the slab with its holes is the only boolean.

Module frame (the card's model frame): origin = the board's centre in x, y; x across the width,
y along the length; z = 0 at the HOST surface (the module's lowest point: what sticks out of its
back), the module's back face at z = standoff, its front face at z = standoff + board_t.
"""
import ast
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
KICAD_RAW = os.environ.get("TRILHA3D_KICAD_RAW") or "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"

# what a dim can touch, and how much a wrong number there costs
TOUCH_W = {"host": 3, "keepout": 2, "enclosure": 1}
SIGMA = {"measured": 0.05, "datasheet": 0.1, "extrapolated": 0.3, "estimated (photo)": 0.4,
         "estimated (photo of a listing)": 0.6, "assumed": 1.0}


# ------------------------------------------------------------------ dims and expressions

def load(path):
    return json.load(open(path))


def resolve_dims(spec, asks=None, card=None):
    """The spec's dims with Edson's measured numbers on top (asks.json, last one wins), then the
    derived ones (src extrapolated, from an expression)."""
    dims = {k: dict(v) for k, v in spec["dims"].items() if not k.startswith("_")}
    alias = spec.get("ask_alias") or {}           # the view's w/h/z -> this spec's dims
    for a in asks or []:
        if card and a.get("card") != card:
            continue
        k = alias.get(a.get("dim"), a.get("dim"))
        if k in dims and not dims[k].get("expr"):
            prev = {x: dims[k].get(x) for x in ("v", "src")}
            dims[k].update(v=float(a["value"]), src="measured", who=a.get("who"), at=a.get("at"),
                           ask=a.get("id"), prev=prev, sigma=SIGMA["measured"])
    env = {}
    for k, d in dims.items():
        if not d.get("expr"):
            env[k] = float(d["v"])
    for _ in range(len(dims)):                     # derived dims may chain
        for k, d in dims.items():
            if d.get("expr") and k not in env:
                try:
                    env[k] = ev(d["expr"], env)
                    d["v"] = round(env[k], 3)
                except KeyError:
                    pass
    for k, d in dims.items():
        d.setdefault("sigma", SIGMA.get(d.get("src"), 0.5))
        if d.get("expr"):
            srcs = [dims[n]["src"] for n in names(d["expr"]) if n in dims]
            d["src"] = "extrapolated" if any(s != "measured" for s in srcs) else "measured"
            d["sigma"] = round(math.sqrt(sum(dims[n].get("sigma", .5) ** 2 for n in names(d["expr"]) if n in dims)), 3)
    return dims, env


_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.USub: lambda a: -a, ast.UAdd: lambda a: a}


def ev(expr, env):
    """+ - * / over numbers and dim names; nothing else."""
    if isinstance(expr, (int, float)):
        return float(expr)

    def f(n):
        if isinstance(n, ast.Expression):
            return f(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](f(n.left), f(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](f(n.operand))
        raise ValueError("not allowed in a dim expression: %s" % ast.dump(n))
    return f(ast.parse(str(expr), mode="eval"))


def names(expr):
    if isinstance(expr, (int, float)):
        return []
    return [n.id for n in ast.walk(ast.parse(str(expr), mode="eval")) if isinstance(n, ast.Name)]


def ask_list(dims):
    """The rule: touches something AND sigma > tol. Ranked by sigma/tol x weight."""
    out = []
    for k, d in dims.items():
        t = d.get("touches") or []
        if not t or d.get("expr") or d.get("src") == "measured":
            continue
        tol = float(d.get("tol") or 0.2)
        if d["sigma"] <= tol:
            continue
        w = sum(TOUCH_W.get(x.split(":")[0], 1) for x in t)
        out.append({"dim": k, "score": round(d["sigma"] / tol * w, 2), "v": d["v"], "src": d["src"],
                    "sigma": d["sigma"], "tol": tol, "touches": t, "what": d.get("what"),
                    "q": (d.get("ask") or {}).get("q"), "figure": (d.get("ask") or {}).get("figure"),
                    "why": (d.get("ask") or {}).get("why")})
    out.sort(key=lambda a: -a["score"])
    for i, a in enumerate(out):
        a["rank"] = i + 1
    return out


# ------------------------------------------------------------------ geometry (build123d)

def kicad_step(rel):
    """A KiCad packages3D STEP, fetched once into module3d/cache/."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "kicad-" + rel.replace(".3dshapes/", "__").replace("/", "_"))
    if not os.path.exists(p):
        import urllib.request
        req = urllib.request.Request(KICAD_RAW + rel, headers={"User-Agent": "trilha-3d module3d (one fetch per model)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        if not data.lstrip().startswith(b"ISO-10303"):
            raise IOError("not a STEP file: " + rel)
        open(p + ".part", "wb").write(data)
        os.replace(p + ".part", p)
    return p


def param_body(kind, P, env):
    """Our own parametric bodies, KiCad convention: centred in x, y; z 0 = the board face, up."""
    from build123d import Box, Pos
    g = lambda k, d=None: ev(P[k], env) if k in P else d
    if kind == "dip-slide":
        bx, by, bh, ah = g("body_x"), g("body_y"), g("body_h"), g("act_h", 0.8)
        n, pitch, row = int(P.get("n", 3)), g("pitch", 2.54), g("row", 7.62)
        tail = g("tail", 2.0) + g("board_t", 1.6)
        parts = [("body", Pos(0, 0, bh / 2) * Box(bx, by, bh), "#c8262b")]
        for i in range(n):
            y = (i - (n - 1) / 2) * pitch
            parts.append(("act%d" % (i + 1), Pos(0, y, bh + ah / 2) * Box(bx * 0.42, pitch * 0.45, ah), "#f2f2f2"))
            for sx in (-1, 1):
                parts.append(("pin%d%s" % (i + 1, "ab"[sx > 0]), Pos(sx * row / 2, y, -tail / 2 + 0.3) * Box(0.5, 0.25, tail + 0.6), "#c0c0c0"))
        return parts
    if kind == "box":
        return [("body", Pos(0, 0, g("h") / 2) * Box(g("x"), g("y"), g("h")), P.get("color", "#333333"))]
    raise ValueError("no parametric body for kind %r" % kind)


def build(spec, dims, env, out_dir, tag):
    from build123d import Box, Cylinder, Pos, Rot, Compound, import_step, export_step, export_stl, Color
    L, W, T, so = env["board_l"], env["board_w"], env["board_t"], env["standoff"]
    zb, zf = so, so + T
    # the slab with its holes: the one boolean
    slab = Pos(0, 0, zb + T / 2) * Box(W, L, T)
    holes = []
    for h in spec.get("holes", []):
        x, y, d = ev(h["x"], env), ev(h["y"], env), ev(h["d"], env)
        holes.append({"name": h["name"], "pin": h.get("pin"), "x": round(x, 3), "y": round(y, 3), "d": d})
        slab = slab - Pos(x, y, zb + T / 2) * Cylinder(d / 2, T + 0.2)
    slab.label, slab.color = "board", Color(spec["board"].get("color", "#1f4e8c"))
    children = [slab]
    placed = []
    for c in spec["components"]:
        side = c.get("side", "top")
        rot = float(c.get("rot", 0))
        src = c.get("model") or {}
        if "kicad" in src:
            shp = import_step(kicad_step(src["kicad"]))
            bodies = [(c["ref"], shp, c.get("color", "#2a2a2a"))]
        else:
            bodies = param_body(src.get("param"), src, env)
        # in-plane turn first (KiCad frame), then where its xy reference lands
        turned = [(n, Rot(0, 0, rot) * s, col) for n, s, col in bodies]
        allbb = Compound([s for _, s, _ in turned]).bounding_box()
        at = c["at"]
        if "y_min" in at:                       # an edge anchor (the USB-C mouth at the board's end)
            ty = ev(at["y_min"], env) - allbb.min.Y
        elif "y_max" in at:
            ty = ev(at["y_max"], env) - allbb.max.Y
        else:
            ty = ev(at["y"], env) - (allbb.min.Y + allbb.max.Y) / 2
        tx = ev(at["x"], env) - (allbb.min.X + allbb.max.X) / 2
        for n, s, col in turned:
            if side == "top":
                s2 = Pos(tx, ty, zf) * s
            else:                               # the back: turned over about x, hanging under the back face
                s2 = Pos(0, 0, zb) * Rot(180, 0, 0) * Pos(tx, -ty, 0) * s
            s2.label, s2.color = "%s.%s" % (c["ref"], n) if len(bodies) > 1 else c["ref"], Color(col)
            children.append(s2)
        placed.append({"ref": c["ref"], "kind": c["kind"], "side": side, "src": c.get("src"),
                       "model": src.get("kicad") or ("param:" + str(src.get("param"))), "rot": rot,
                       "at": {k: round(ev(v, env), 3) for k, v in at.items()}})
    comp = Compound(children=children)
    comp.label = spec["id"]
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, "%s-%s" % (spec["id"], tag))
    export_step(comp, base + ".step")
    export_stl(comp, base + ".stl", tolerance=0.02, angular_tolerance=0.2)
    glb = None
    try:
        from build123d import export_gltf
        export_gltf(comp, base + ".glb", binary=True, linear_deflection=0.02, angular_deflection=0.2)
        glb = base + ".glb"
    except Exception as e:                       # the GLB is a convenience; STL + STEP are the output
        glb = "not written: %s" % e
    bb = comp.bounding_box()
    return {"step": base + ".step", "stl": base + ".stl", "glb": glb, "holes": holes, "placed": placed,
            "bbox": [[round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3)],
                     [round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3)]]}


def tag_of(spec_path, dims):
    h = hashlib.sha1()
    h.update(open(spec_path, "rb").read())
    h.update(open(os.path.abspath(__file__), "rb").read())
    h.update(json.dumps({k: d["v"] for k, d in dims.items()}, sort_keys=True).encode())
    return h.hexdigest()[:10]


def main(argv):
    if len(argv) < 2 or argv[0] not in ("build", "asks"):
        print(__doc__)
        return 2
    cmd, spec_path = argv[0], argv[1]
    opt = {argv[i]: argv[i + 1] for i in range(2, len(argv) - 1) if argv[i].startswith("--")}
    out_dir = argv[2] if cmd == "build" and len(argv) > 2 and not argv[2].startswith("--") else None
    spec = load(spec_path)
    asks = load(opt["--asks"]) if opt.get("--asks") and os.path.exists(opt["--asks"]) else []
    dims, env = resolve_dims(spec, asks, opt.get("--card") or spec["id"])
    al = ask_list(dims)
    if cmd == "asks":
        for a in al:
            print("%d. %s = %s (%s, ±%s; tol %s; score %s) touches %s\n   %s\n   caliper: %s" % (
                a["rank"], a["dim"], a["v"], a["src"], a["sigma"], a["tol"], a["score"], ", ".join(a["touches"]),
                a["q"], a["figure"]))
        return 0
    tag = tag_of(spec_path, dims)
    meta_p = os.path.join(out_dir, "%s-%s.json" % (spec["id"], tag))
    try:
        if os.path.exists(meta_p):
            print(json.dumps(load(meta_p)))
            return 0
    except ValueError:                      # a half-written meta from a killed build: build again
        pass
    r = build(spec, dims, env, out_dir, tag)
    meta = {"ok": True, "id": spec["id"], "tag": tag, "stl": r["stl"], "step": r["step"], "glb": r["glb"],
            "bbox": r["bbox"], "holes": r["holes"], "placed": r["placed"],
            "pins": {h["pin"]: [h["x"], h["y"], 0] for h in r["holes"] if h.get("pin")},
            "dims": dims, "asks": al, "frame": spec.get("frame")}
    # the meta last, in one rename: its presence means the build is whole (the cache check above)
    tmp = meta_p + ".%d.tmp" % os.getpid()
    with open(tmp, "w") as f:
        json.dump(meta, f, indent=1)
    os.replace(tmp, meta_p)
    # keep only this build of the module in out_dir
    for f in os.listdir(out_dir):
        if f.startswith(spec["id"] + "-") and tag not in f and not f.endswith(".tmp"):
            try:
                os.unlink(os.path.join(out_dir, f))
            except OSError:
                pass
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
