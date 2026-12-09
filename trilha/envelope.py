"""envelope.py · the 3D envelope of a trilha board (2026-11-04; from studio/trilha-envelope, merged in trilha-stage2).

Edson's rule: every placer / search / hand move acts on WHOLE COMPONENTS (pins + 3D body, as in the
components view), and no two bodies overlap: they keep a clearance (0.5 mm by default). Touching plastic
is allowed when the gap is 0; overlap never. place.mjs today sees pad boxes 1.2 mm apart, so modules
whose bodies reach past their pads end up stacked.

A component here = its pads + one silhouette (the body's plan view) + its face + its z range:

  silhouette  polygon in the part's LOCAL frame (footprint frame, rot 0), about trilha's PIVOT (the
              pcb_component centre = the pads' bbox centre, which trilha's moves and place.mjs turn
              about). The body centre may sit far from the pivot (the PD trigger: 10 mm).
  face        "copper" (top: stands up, z up) or "bare" (bottom: hangs below). netmap's rule: a part
              with holes sits on the bare face, SMD on copper; board.handroute "faces" overrides.
  z           [z0, z1] mm away from that face. Two bodies clash only on the same face with z overlap.

The silhouette ladder (first hit wins), as PART-SHAPES.md's ladder but in plan view:
  mesh       parts.glb has a node for the part (studio / maker / composed / kicad / lcsc / tscircuit):
             the exact projection of its triangles above the board (union, holes filled), lead tails
             through the board left out
  card-box   library/<card>/card.json "box" w x h (w along the footprint's x), centred on the map's
             offset, else on the part's largest closed silkscreen outline, else on the pads
  silkscreen the largest closed silkscreen outline of the footprint (modules draw their board there)
  footprint  the pads' box (pcb_component width x height), every size assumed

Poses: (x, y, rot) with rot in degrees CCW (geom.mjs rot(): 90 -> (-y, x)). `at` says what (x, y) is:
  "pivot"  trilha's frame: the pcb_component centre (design centre + moves), the default
  "origin" the footprint origin = tsx pcbX / pcbY (needs the origins: origins_from_tsx / Board.set_origins)
  "body"   the silhouette's bbox centre

Problems are 4-tuples (kind, a, b, value) with .dist_mm / .note attributes:
  overlap   a, b bodies       value = overlap area mm2
  gap       a, b bodies       value = overlap area of the two bodies grown by gap/2 (mm2); .dist_mm = gap now
  outside   a, "outline"      value = body area outside the outline (+ the part's outside_ok_mm) mm2
  keepout   a, keepout id     value = overlap area mm2 (with the keep-out's gap)
  too_tall  a, face           value = mm over the face's z_max
  anchor    a, anchor kind    value = mm off (edge) or area outside (region)

Python 3 + shapely 2 (+ numpy). Read-only on everything it is given. CLI at the end.
"""
import json
import math
import os
import re
import struct
import sys

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
TRILHA_LIB = os.environ.get("TRILHA_LIB") or os.path.join(HERE, "library")      # merged into trilha: its own cards
EPS_AREA = 1e-4          # mm2: below this an intersection is a touch, not an overlap
FACES = {"copper": "copper", "top": "copper", "bare": "bare", "bottom": "bare", "both": "both"}
DEFAULT_GAP = 0.5


# ------------------------------------------------------------------ small geometry

def R(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if abs(deg % 90) < 1e-9:                      # exact for trilha's quarter turns
        c, s = round(c), round(s)
    return lambda x, y: (c * x - s * y, s * x + c * y)


def _clean(g):
    """valid, holes filled (a ring-shaped body still blocks its middle), parts below 1e-4 mm2 dropped"""
    g = shapely.make_valid(g) if not g.is_valid else g
    polys = [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and p.area > EPS_AREA]
    polys += [q for p in getattr(g, "geoms", []) if not isinstance(p, Polygon)
              for q in getattr(p, "geoms", []) if isinstance(q, Polygon) and q.area > EPS_AREA]
    polys = [Polygon(p.exterior) for p in polys]
    u = unary_union(polys) if polys else Polygon()
    return u


def _read_text(p):
    with open(p) as f:
        return f.read()


def _read_json(p):
    return json.loads(_read_text(p))


def _rings(g):
    return [[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords[:-1]] for p in getattr(g, "geoms", [g]) if not p.is_empty]


# ------------------------------------------------------------------ parts.glb (as shapes3d.glb_meshes)

def glb_meshes(path):
    """{componentName: (V (n,3) PCB frame, F (m,3) indices)} + the converter board's top z."""
    with open(path, "rb") as f:
        b = f.read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n
    ln = struct.unpack("<I", b[off:off + 4])[0]
    bin_ = b[off + 8:off + 8 + ln]

    def acc(i):
        a = j["accessors"][i]
        bv = j["bufferViews"][a["bufferView"]]
        o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        size = np.dtype(dt).itemsize
        stride = bv.get("byteStride") or size * k
        if stride == size * k:
            return np.frombuffer(bin_, dtype=dt, count=a["count"] * k, offset=o).reshape(a["count"], k)
        return np.array([np.frombuffer(bin_, dtype=dt, count=k, offset=o + q * stride) for q in range(a["count"])])

    out, top = {}, 0.7
    for nd in j.get("nodes", []):
        if "mesh" not in nd:
            continue
        name = (((nd.get("extras") or {}).get("tscircuit")) or {}).get("componentName")
        t = np.array(nd.get("translation") or [0, 0, 0], float)
        s = np.array(nd.get("scale") or [1, 1, 1], float)
        q = nd.get("rotation")
        Vs, Fs, base = [], [], 0
        for prim in j["meshes"][nd["mesh"]]["primitives"]:
            v = acc(prim["attributes"]["POSITION"]).astype(float) * s
            if q:
                x, y, z, w = q
                M = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
                v = v @ M.T
            v = v + t
            P = np.stack([-v[:, 0], v[:, 2], v[:, 1]], axis=1)     # glTF -> PCB (view3d / shapes3d)
            f = acc(prim["indices"]).reshape(-1).astype(np.int64) if "indices" in prim else np.arange(len(P))
            Vs.append(P)
            Fs.append(f[: len(f) // 3 * 3].reshape(-1, 3) + base)
            base += len(P)
        V, F = np.concatenate(Vs), np.concatenate(Fs)
        if name:
            out[name] = (V, F)
        elif len(V) and 0 < V[:, 2].max() < 5:
            top = float(V[:, 2].max())
    return out, top


def mesh_silhouette(V, F, top, pivot, rot, above=0.05):
    """the exact plan view of the triangles that reach above the board (lead tails through it are left
    out), in the LOCAL frame about `pivot`, un-turned by the part's design rot -> (polygon, z0, z1)"""
    T = V[F]                                                  # (m, 3, 3)
    keep = T[:, :, 2].max(axis=1) > top + above
    T = T[keep]
    if not len(T):
        return Polygon(), 0.0, 0.0
    xy = T[:, :, :2] - np.array(pivot)
    a = math.radians(-rot)
    c, s = math.cos(a), math.sin(a)
    if abs(rot % 90) < 1e-9:
        c, s = round(c), round(s)
    lx = c * xy[:, :, 0] - s * xy[:, :, 1]
    ly = s * xy[:, :, 0] + c * xy[:, :, 1]
    L = np.stack([lx, ly], axis=2)
    area = 0.5 * np.abs((L[:, 1, 0] - L[:, 0, 0]) * (L[:, 2, 1] - L[:, 0, 1]) - (L[:, 2, 0] - L[:, 0, 0]) * (L[:, 1, 1] - L[:, 0, 1]))
    L = L[area > 1e-7]
    polys = shapely.polygons(np.concatenate([L, L[:, :1]], axis=1))
    sil = _clean(shapely.union_all(polys, grid_size=1e-4).simplify(0.01))
    zs = T[:, :, 2]
    zs = zs[zs > top + above] if (zs > top + above).any() else zs
    return sil, float(max(0.0, T[:, :, 2].min() - top)), float(T[:, :, 2].max() - top)


# ------------------------------------------------------------------ the board's components

class Component:
    """one part: pads + silhouette (local, about the pivot) + face + z. Immutable once built."""

    def __init__(self, name, local, face, z, pivot, rot, source, origin=(0.0, 0.0), pads=(), card=None,
                 notes=(), outside_ok=0.0):
        self.name = name
        self.local = local                  # shapely (Multi)Polygon, footprint frame, about the pivot
        self.face = FACES[face]
        self.z = (float(z[0]), float(z[1]))
        self.design = (float(pivot[0]), float(pivot[1]), float(rot))   # pivot pose in circuit.json
        self.source = source
        self.origin = tuple(origin)         # footprint origin (tsx pcbX/pcbY), local, about the pivot
        self.pads = list(pads)              # [(x, y)] local
        self.card = card
        self.notes = list(notes)
        self.outside_ok = float(outside_ok)
        b = local.bounds if not local.is_empty else (0, 0, 0, 0)
        self.body = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)       # body centre, local
        self._cache = {}

    def __repr__(self):
        b = self.local.bounds
        return "<%s %s %s %.1fx%.1f z%.1f..%.1f>" % (self.name, self.source, self.face, b[2] - b[0], b[3] - b[1], *self.z)

    def pivot_of(self, x, y, rot, at="pivot"):
        """the pivot's world position for a pose given by its pivot, footprint origin or body centre"""
        if at == "pivot":
            return x, y
        o = {"origin": self.origin, "body": self.body}[at]
        dx, dy = R(rot)(*o)
        return x - dx, y - dy

    def pose(self, x, y, rot, at="pivot"):
        """-> (pivot x, pivot y, rot) for any anchor"""
        px, py = self.pivot_of(x, y, rot, at)
        return px, py, rot

    def where(self, x, y, rot, what="body", at="pivot"):
        """world position of the pivot / origin / body centre for this pose"""
        px, py = self.pivot_of(x, y, rot, at)
        o = {"pivot": (0, 0), "origin": self.origin, "body": self.body}[what]
        dx, dy = R(rot)(*o)
        return px + dx, py + dy

    def placed(self, x, y, rot, clearance=0.0, at="pivot"):
        px, py = self.pivot_of(x, y, rot, at)
        key = (round(px, 6), round(py, 6), round(rot % 360, 6), round(clearance, 6))
        g = self._cache.get(key)
        if g is None:
            g = affinity.rotate(self.local, rot % 360, origin=(0, 0)) if rot % 360 else self.local
            g = affinity.translate(g, px, py)
            if clearance:
                g = g.buffer(clearance, join_style="mitre", mitre_limit=2.0)
            if len(self._cache) > 256:
                self._cache.clear()
            self._cache[key] = g
        return g

    def to_json(self):
        hull = self.local.convex_hull
        return {"name": self.name, "face": self.face, "z": [round(v, 3) for v in self.z], "source": self.source,
                "card": self.card, "design": [round(v, 4) for v in self.design],
                "origin": [round(v, 4) for v in self.origin], "body": [round(v, 4) for v in self.body],
                "poly": _rings(self.local), "hull": _rings(hull), "pads": [[round(a, 3), round(b, 3)] for a, b in self.pads],
                "outside_ok": self.outside_ok, "notes": self.notes}

    @classmethod
    def from_json(cls, d):
        local = unary_union([Polygon(r) for r in d["poly"]])
        return cls(d["name"], local, d["face"], d["z"], d["design"][:2], d["design"][2], d["source"],
                   d.get("origin") or (0, 0), d.get("pads") or (), d.get("card"), d.get("notes") or (), d.get("outside_ok", 0))


def with_own_holes(local, holes, unrot, cx, cy):
    """the part's silhouette (local frame about the pivot) united with the discs of its own holes, so the outline
    that the closeness check and the page draw covers everything the part drills (cap pegs, plated rings)."""
    if local is None or not holes:
        return local
    discs = []
    for x, y, r in holes:
        lx, ly = unrot(x - cx, y - cy)
        discs.append(Point(lx, ly).buffer(r, 16))
    return unary_union([local] + discs)


def silhouette(component, x, y, rot, clearance=0.0, at="pivot"):
    """the component's body in plan view, placed at (x, y, rot) (see `at`), grown by `clearance` mm"""
    return component.placed(x, y, rot, clearance, at)


# ------------------------------------------------------------------ cards (studio/trilha/library, read only)

def load_cards(lib=None):
    lib = lib or TRILHA_LIB
    out = {}
    if os.path.isdir(lib):
        for d in sorted(os.listdir(lib)):
            p = os.path.join(lib, d, "card.json")
            try:
                out[d] = _read_json(p)
            except (OSError, ValueError):
                pass
    return out


def match_card(cards, src):
    """shapes3d.match_card: identity.match against the MPN / supplier numbers"""
    mpn = src.get("manufacturer_part_number") or ""
    sup = [x for v in (src.get("supplier_part_numbers") or {}).values() for x in (v or [])]
    for cid, c in cards.items():
        m = ((c.get("identity") or {}).get("match")) or {}
        for t in m.get("mpn") or []:
            if t and mpn and (mpn == t or re.match(re.escape(t) + r"(\W|$)", mpn)):
                return cid
        for t in m.get("lcsc") or []:
            if t and t in sup:
                return cid
        for t in m.get("text") or []:
            if t and mpn and t in mpn:
                return cid
    return None


# ------------------------------------------------------------------ tsx origins

def origins_from_tsx(text):
    """{name: (pcbX, pcbY, pcbRotation)} from the JSX of a board file (numbers in braces or "Nmm")"""
    out = {}
    for m in re.finditer(r"<\w+\b([^<>]*?)/?>", text):
        attrs = m.group(1)
        nm = re.search(r'\bname="([^"]+)"', attrs)
        if not nm:
            continue
        def num(k, d=None):
            q = re.search(r"\b%s=\{\s*(-?[\d.]+)\s*\}|\b%s=\"(-?[\d.]+)(?:mm)?\"" % (k, k), attrs)
            return float(q.group(1) or q.group(2)) if q else d
        x, y = num("pcbX"), num("pcbY")
        if x is None or y is None:
            continue
        out[nm.group(1)] = (x, y, num("pcbRotation", 0.0))
    return out


# ------------------------------------------------------------------ keep-outs

class Keepout:
    """a zone on one face (or both) that no body may enter, optionally only from some height up, optionally
    owned by a part (it then moves and turns with it, coords about the owner's pivot, owner's local frame)."""

    def __init__(self, d):
        self.d = d
        self.id = d.get("id") or d.get("why") or "keepout"
        self.face = FACES[d.get("face", "both")]
        z = d.get("z") or [0, None]
        self.z = (float(z[0] or 0), math.inf if z[1] is None else float(z[1]))
        self.owner = d.get("owner")
        self.exc = set(d.get("except") or [])
        self.gap = d.get("gap")
        self.geom = self._shape(d)

    @staticmethod
    def _shape(d):
        s = d.get("shape") or ("poly" if "poly" in d else "ring" if "r1" in d else "circle" if "r" in d else "rect")
        if s == "circle":
            return Point(d["x"], d["y"]).buffer(d["r"], quad_segs=32)
        if s == "ring":
            return Point(d["x"], d["y"]).buffer(d["r1"], quad_segs=64).difference(Point(d["x"], d["y"]).buffer(d["r0"], quad_segs=64))
        if s == "rect":
            if "x0" in d:
                return sbox(d["x0"], d["y0"], d["x1"], d["y1"])
            return sbox(d["x"] - d["w"] / 2, d["y"] - d["h"] / 2, d["x"] + d["w"] / 2, d["y"] + d["h"] / 2)
        return Polygon(d["poly"])

    def at(self, poses, comps):
        """the zone as it sits now (an owned one under its owner's pose)"""
        if not self.owner:
            return self.geom
        c = comps.get(self.owner)
        x, y, r = poses.get(self.owner) or (c.design if c else (0, 0, 0))
        g = affinity.rotate(self.geom, r % 360, origin=(0, 0)) if r % 360 else self.geom
        return affinity.translate(g, x, y)

    def applies(self, comp):
        if comp.name in self.exc or comp.name == self.owner:
            return False
        if self.face != "both" and comp.face != self.face:
            return False
        return comp.z[1] > self.z[0] + 1e-9 and comp.z[0] < self.z[1] - 1e-9


# ------------------------------------------------------------------ the board

class Board:
    """every component's envelope + the outline + the keep-outs / anchors / face limits of envelope.json"""

    def __init__(self, components, outline, keepouts=(), anchors=(), face_limits=None, gap=DEFAULT_GAP, meta=None):
        self.components = {c.name: c for c in components}
        self.outline = outline
        self.keepouts = [k if isinstance(k, Keepout) else Keepout(k) for k in keepouts]
        self.anchors = list(anchors)
        self.face_limits = face_limits or {}
        self.gap = gap
        self.meta = meta or {}

    def __getitem__(self, name):
        return self.components[name]

    def set_origins(self, origins):
        """footprint origins from the design file: {name: (pcbX, pcbY, rot)} at the circuit.json's design pose"""
        for name, (ox, oy, _r) in origins.items():
            c = self.components.get(name)
            if c:
                px, py, rot = c.design
                c.origin = R(-rot)(ox - px, oy - py)

    def design_layout(self):
        return {n: c.design for n, c in self.components.items()}

    def layout(self, poses, at=None):
        """{name: (x, y, rot[, at])} -> {name: pivot pose}; parts not named keep their design pose"""
        out = self.design_layout()
        for n, p in poses.items():
            a = p[3] if len(p) > 3 else (at or "pivot")
            out[n] = self.components[n].pose(p[0], p[1], p[2], a)
        return out

    def problems(self, poses=None, gap=None, fixed=(), at=None, only=None):
        """layout_problems for this board: poses override the design ({name: (x, y, rot[, at])})"""
        L = self.layout(poses or {}, at)
        lay = {n: (self.components[n],) + tuple(p) for n, p in L.items()}
        return layout_problems(lay, self.outline, self.gap if gap is None else gap, fixed,
                               keepouts=self.keepouts, anchors=self.anchors, face_limits=self.face_limits, only=only)

    def to_json(self):
        return {"schema": "trilha-envelope/components@1", "meta": self.meta, "gap": self.gap,
                "outline": _rings(self.outline)[0] if not self.outline.is_empty else [],
                "components": [c.to_json() for c in self.components.values()],
                "keepouts": [k.d for k in self.keepouts], "anchors": self.anchors, "face_limits": self.face_limits}


def _faces_rule(pads_kinds, override):
    k = pads_kinds
    kind = "smd" if k == {"smd"} else "tht" if k == {"tht"} else "mixed" if k else "none"
    return override or ("bare" if kind == "tht" else "copper")


def load_board(circuit_json, glb=None, envelope=None, faces=None, cards=None, lib=None, tsx=None, pmap=None):
    """Build every component's envelope.
    circuit_json  path or list
    glb           parts.glb built from THIS circuit.json (same design positions), or None
    envelope      envelope.json (path or dict): keepouts, anchors, face_limits, gap, parts overrides
    faces         {name: copper|bare} (board.handroute "faces"), or a path to board.handroute
    cards         {id: card} (default: studio/trilha/library, read only)
    tsx           board .tsx path or text: footprint origins (tsx pcbX/pcbY) for at="origin"
    pmap          parts3d.map.json (path or dict): card + offset per part (box centre)"""
    cj = _read_json(circuit_json) if isinstance(circuit_json, str) else circuit_json
    env = (_read_json(envelope) if isinstance(envelope, str) else envelope) or {}
    if isinstance(faces, str):
        faces = (_read_json(faces).get("faces") or {}) if os.path.exists(faces) else {}
    faces = faces or {}
    pmap = (_read_json(pmap) if isinstance(pmap, str) and os.path.exists(pmap) else pmap) or {}
    pmap = {k: v for k, v in pmap.items() if not k.startswith("_")}
    cards = cards if cards is not None else load_cards(lib)
    over = env.get("parts") or {}

    by = {}
    for e in cj:
        by.setdefault(e.get("type"), []).append(e)
    src = {e["source_component_id"]: e for e in by.get("source_component", [])}
    pcb = by.get("pcb_component", [])
    pads, kinds, silk = {}, {}, {}
    ownholes = {}      # pcb_component_id -> [(x, y, radius)]: the part's own holes (cap pegs) and plated rings
    for t in ("pcb_hole", "pcb_plated_hole"):
        for e in by.get(t, []):
            if e.get("pcb_component_id") and "x" in e:
                r = (e.get("outer_diameter") or e.get("hole_diameter") or 0) / 2.0 if t == "pcb_plated_hole" else (e.get("hole_diameter") or 0) / 2.0
                if r > 0:
                    ownholes.setdefault(e["pcb_component_id"], []).append((e["x"], e["y"], r))
    for t in ("pcb_plated_hole", "pcb_smtpad"):
        for e in by.get(t, []):
            if e.get("pcb_component_id") and "x" in e:
                pads.setdefault(e["pcb_component_id"], []).append((e["x"], e["y"]))
                kinds.setdefault(e["pcb_component_id"], set()).add("tht" if t == "pcb_plated_hole" else "smd")
    for e in by.get("pcb_silkscreen_path", []):
        r = e.get("route") or []
        if len(r) >= 4 and abs(r[0]["x"] - r[-1]["x"]) < 1e-6 and abs(r[0]["y"] - r[-1]["y"]) < 1e-6:
            p = Polygon([(q["x"], q["y"]) for q in r])
            if p.is_valid and p.area > 0.5:
                silk.setdefault(e.get("pcb_component_id"), []).append(p)

    meshes, top = (glb_meshes(glb) if glb and os.path.exists(glb) else ({}, 0.7))
    comps = []
    for e in pcb:
        s = src.get(e.get("source_component_id"), {})
        name = s.get("name")
        if not name:
            continue
        pid = e.get("pcb_component_id")
        cx, cy = e["center"]["x"], e["center"]["y"]
        rot = float(e.get("rotation") or 0)
        unrot = R(-rot)
        P = [unrot(x - cx, y - cy) for x, y in pads.get(pid, [])]
        o = over.get(name) or {}
        entry = {k: v for k, v in (pmap.get(name) or {}).items()}
        cid = entry.get("card") or match_card(cards, s)
        card = cards.get(cid) if cid else None
        face = FACES[o.get("face") or _faces_rule(kinds.get(pid, set()), faces.get(name))]
        notes = []
        silks = sorted(silk.get(pid, []), key=lambda p: -p.area)
        silk_local = None
        if silks:
            g = affinity.translate(silks[0], -cx, -cy)
            silk_local = affinity.rotate(g, -rot, origin=(0, 0)) if rot else g
        smd = kinds.get(pid) == {"smd"}
        local, z, srcname = None, None, None
        if name in meshes and "box" not in o:
            V, F = meshes[name]
            if face == "bare" and pads.get(pid):
                # parts.glb holds a bare body BEFORE the view turns it over; the view (view3d.js turnOver)
                # rotates it 180 deg about its long axis through the MEAN OF ITS PADS. Do the same here, or an
                # off-centre body (the hub caps) lands mirrored about the wrong point.
                pp = pads[pid]
                mx, my = sum(p[0] for p in pp) / len(pp), sum(p[1] for p in pp) / len(pp)
                V = np.array(V, dtype=float).copy()
                if (V[:, 0].max() - V[:, 0].min()) >= (V[:, 1].max() - V[:, 1].min()):
                    V[:, 1] = 2 * my - V[:, 1]
                else:
                    V[:, 0] = 2 * mx - V[:, 0]
                notes.append("mesh turned over about the pads' mean like the view does")
            local, z0, z1 = mesh_silhouette(V, F, top, (cx, cy), rot)
            if not local.is_empty:
                z = (z0, z1)
                srcname = "mesh"
        if local is None or local.is_empty:
            bx = o.get("box") or (card or {}).get("box")
            if bx and all(k in bx for k in ("w", "h")):
                w = bx["w"]["v"] if isinstance(bx["w"], dict) else bx["w"]
                h = bx["h"]["v"] if isinstance(bx["h"], dict) else bx["h"]
                zz = bx.get("z")
                zz = (zz["v"] if isinstance(zz, dict) else zz) if zz is not None else (1 if smd else 3)
                if "body_offset" in o:
                    at, why = tuple(o["body_offset"]), "envelope.json body_offset"
                elif entry.get("offset") is not None:
                    pc = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)) if P else (0, 0)
                    at, why = (pc[0] + entry["offset"][0], pc[1] + entry["offset"][1]), "parts3d.map offset"
                elif silk_local is not None:
                    b = silk_local.bounds
                    at, why = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), "silkscreen outline centre"
                else:
                    at, why = (0.0, 0.0), "pads centre (no map, no silkscreen: the body may sit elsewhere)"
                local = sbox(at[0] - w / 2, at[1] - h / 2, at[0] + w / 2, at[1] + h / 2)
                z = (0.0, float(zz))
                srcname = "card-box"
                notes.append("box %s x %s x %s centred on the %s" % (w, h, zz, why))
            elif silk_local is not None:
                local, z, srcname = silk_local, (0.0, 1.0 if smd else 3.0), "silkscreen"
                notes.append("height assumed")
            else:
                w, h = e.get("width") or 1, e.get("height") or 1
                if round(rot) % 180 == 90:
                    w, h = h, w
                local, z, srcname = sbox(-w / 2, -h / 2, w / 2, h / 2), (0.0, 1.0 if smd else 3.0), "footprint"
                notes.append("footprint box, every size assumed")
        local = with_own_holes(local, ownholes.get(pid, []), unrot, cx, cy)     # ONE rule for every part: body + its pads' rings + its holes
        if "z" in o:
            z = tuple(o["z"]) if isinstance(o["z"], (list, tuple)) else (0.0, float(o["z"]))
            notes.append("z from envelope.json%s" % (": " + o["z_src"] if o.get("z_src") else ""))
        if srcname == "mesh" and P:
            pc = Point(sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
            if local.buffer(3).disjoint(pc):
                notes.append("STALE? the pads' centre is > 3 mm off the mesh body: parts.glb may be from another layout")
        comps.append(Component(name, local, face, z, (cx, cy), rot, srcname, pads=P, card=cid, notes=notes,
                               outside_ok=o.get("outside_ok_mm", 0.0)))

    outline = Polygon()
    for e in by.get("pcb_board", []):
        if e.get("outline"):
            outline = Polygon([(q["x"], q["y"]) for q in e["outline"]])
        else:
            c, w, h = e.get("center") or {"x": 0, "y": 0}, e.get("width", 100), e.get("height", 100)
            outline = sbox(c["x"] - w / 2, c["y"] - h / 2, c["x"] + w / 2, c["y"] + h / 2)
    if not outline.is_valid:
        outline = shapely.make_valid(outline)
    b = Board(comps, outline, env.get("keepouts") or [], env.get("anchors") or [], env.get("face_limits") or {},
              env.get("gap", DEFAULT_GAP), meta={"glb_top": top, "parts_with_mesh": sorted(meshes)})
    if tsx:
        text = _read_text(tsx) if os.path.exists(str(tsx)) else tsx
        b.set_origins(origins_from_tsx(text))
    return b


# ------------------------------------------------------------------ the check

class Problem(tuple):
    """(kind, a, b, value) + .dist_mm, .note"""

    def __new__(cls, kind, a, b, value, dist_mm=None, note=""):
        t = super().__new__(cls, (kind, a, b, round(float(value), 3)))
        t.dist_mm = None if dist_mm is None else round(float(dist_mm), 3)
        t.note = note
        return t

    kind = property(lambda s: s[0])
    a = property(lambda s: s[1])
    b = property(lambda s: s[2])
    value = property(lambda s: s[3])

    def to_json(self):
        return {"kind": self[0], "a": self[1], "b": self[2], "value": self[3], "dist_mm": self.dist_mm, "note": self.note}


def _entry(v):
    """layout value -> (component, pivot x, pivot y, rot)"""
    c, x, y, r = v[0], v[1], v[2], v[3]
    at = v[4] if len(v) > 4 else "pivot"
    px, py = c.pivot_of(x, y, r, at)
    return c, px, py, r


def layout_problems(layout, outline, gap=DEFAULT_GAP, fixed=(), keepouts=(), anchors=(), face_limits=None, only=None):
    """Every body against every other body on its face, the outline, the keep-outs, the anchors.
    layout   {name: (component, x, y, rot[, at])}  (Board.problems builds it from names)
    outline  shapely Polygon of the board (or a list of [x, y])
    gap      mm between bodies; 0 = touching allowed, overlap never
    fixed    names of parts the placer may not move: a problem between two of them is dropped ONLY while
             both sit at their design pose (accepted as drawn); moved, they are checked like any part.
             Keep-out dicts (as envelope.json's) may be mixed in.
    only     names: report only problems that involve at least one of them (a move's own problems)
    -> [Problem(kind, a, b, value)], empty = the layout holds."""
    if not isinstance(outline, (Polygon, MultiPolygon)):
        outline = Polygon(outline)
    fixed_names = {f for f in fixed if isinstance(f, str)}
    kos = [k if isinstance(k, Keepout) else Keepout(k) for k in list(keepouts) + [f for f in fixed if isinstance(f, dict)]]
    E = {n: _entry(v) for n, v in layout.items()}
    comps = {n: e[0] for n, e in E.items()}
    poses = {n: (e[1], e[2], e[3]) for n, e in E.items()}
    G = {n: e[0].placed(e[1], e[2], e[3]) for n, e in E.items()}
    only = set(only) if only else None
    # "fixed" = the placer may not move it, NOT "trusted wherever it is": a pair is dropped only when both
    # parts are fixed AND both still sit at their design pose (a search that moved them is checked in full)
    still = {n for n in fixed_names if n in E and abs(E[n][1] - E[n][0].design[0]) < 1e-6
             and abs(E[n][2] - E[n][0].design[1]) < 1e-6 and abs((E[n][3] - E[n][0].design[2]) % 360) < 1e-6}
    out = []
    names = sorted(E)
    for i, a in enumerate(names):
        ca, ga = comps[a], G[a]
        for b in names[i + 1:]:
            if only and a not in only and b not in only:
                continue
            if a in still and b in still:
                continue
            cb, gb = comps[b], G[b]
            if ca.face != cb.face or not (ca.z[1] > cb.z[0] + 1e-9 and ca.z[0] < cb.z[1] - 1e-9):
                continue
            ba, bb = ga.bounds, gb.bounds
            if ba[0] > bb[2] + gap or bb[0] > ba[2] + gap or ba[1] > bb[3] + gap or bb[1] > ba[3] + gap:
                continue
            inter = ga.intersection(gb).area
            if inter > EPS_AREA:
                out.append(Problem("overlap", a, b, inter, 0.0, "%s and %s bodies overlap on the %s face" % (a, b, ca.face)))
                continue
            if gap > 0:
                d = ga.distance(gb)
                if d < gap - 1e-6:
                    v = ga.buffer(gap / 2).intersection(gb.buffer(gap / 2)).area
                    out.append(Problem("gap", a, b, v, d, "%.2f mm apart, %.2f needed" % (d, gap)))
    if not outline.is_empty:
        for n in names:
            if only and n not in only:
                continue
            c = comps[n]
            ol = outline.buffer(c.outside_ok, join_style="mitre") if c.outside_ok else outline
            v = G[n].difference(ol).area
            if v > EPS_AREA:
                out.append(Problem("outside", n, "outline", v, None, "body past the board edge"))
    for k in kos:
        zone = k.at(poses, comps)
        g = gap if k.gap is None else k.gap
        for n in names:
            if only and n not in only and k.owner not in (only or ()):
                continue
            c = comps[n]
            if not k.applies(c):
                continue
            body = G[n]
            if body.disjoint(zone.buffer(g)) and g >= 0:
                continue
            inter = body.intersection(zone).area
            d = body.distance(zone)
            if inter > EPS_AREA or d < g - 1e-6:
                v = inter if inter > EPS_AREA else body.buffer(g / 2).intersection(zone.buffer(g / 2)).area
                out.append(Problem("keepout", n, k.id, v, d, k.d.get("why", "")))
    for f, lim in (face_limits or {}).items():
        zmax = lim.get("z_max") if isinstance(lim, dict) else lim
        exc = set(lim.get("except") or []) if isinstance(lim, dict) else set()
        for n in names:
            if (only and n not in only) or n in exc:
                continue
            c = comps[n]
            if c.face == FACES[f] and zmax is not None and c.z[1] > zmax + 1e-6:
                out.append(Problem("too_tall", n, c.face, c.z[1] - zmax, None, "%.2f tall, room %.2f" % (c.z[1], zmax)))
    for a in anchors:
        n = a.get("part")
        if n not in E or (only and n not in only):
            continue
        c, px, py, r = E[n]
        if a.get("kind") == "edge":
            qx, qy = R(r)(*a["point"])
            q = Point(px + qx, py + qy)
            d = outline.exterior.distance(q) if isinstance(outline, Polygon) else outline.boundary.distance(q)
            if d > a.get("max_mm", 1.0) + 1e-6:
                out.append(Problem("anchor", n, "edge", d, d, a.get("why", "")))
        elif a.get("kind") == "region":
            v = G[n].difference(Polygon(a["poly"])).area
            if v > EPS_AREA:
                out.append(Problem("anchor", n, "region", v, None, a.get("why", "")))
    return out


# ------------------------------------------------------------------ CLI

def moves_to_poses(board, moves):
    """trilha moves {name: [dx, dy(, rot)]} -> pivot poses {name: (x, y, rot)}; unknown names are skipped"""
    poses = {}
    for n, m in (moves or {}).items():
        c = board.components.get(n)
        if c is None:
            continue
        x, y, r = c.design
        poses[n] = (x + m[0], y + m[1], (r + (m[2] if len(m) > 2 else 0)) % 360)
    return poses


def job(req, board=None):
    """one request as server.py sends it (in-process, or through `envelope.py job` on stdin when the server's
    Python has no shapely): {cmd: build|check, circuit, glb, envelope, faces, moves, fixed, only, gap}"""
    if board is None:
        board = load_board(req["circuit"], glb=req.get("glb"), envelope=req.get("envelope"), faces=req.get("faces") or {})
    if req.get("cmd") == "build":
        return board.to_json()
    probs = board.problems(moves_to_poses(board, req.get("moves")), gap=req.get("gap"), fixed=req.get("fixed") or (),
                           only=req.get("only") or None)
    return {"ok": not probs, "problems": [p.to_json() for p in probs]}


def _cli(argv):
    if argv[:1] == ["job"]:                      # server.py's subprocess door: one JSON in, one JSON out
        sys.stdout.write(json.dumps(job(json.load(sys.stdin))) + "\n")
        return 0
    import argparse
    ap = argparse.ArgumentParser(description="trilha envelope: silhouettes + body clash check")
    ap.add_argument("cmd", choices=["build", "check"])
    ap.add_argument("circuit")
    ap.add_argument("--glb")
    ap.add_argument("--envelope")
    ap.add_argument("--handroute", help="board.handroute: faces (+ moves with --moves)")
    ap.add_argument("--tsx")
    ap.add_argument("--map")
    ap.add_argument("--layout", help="json {name: [x, y, rot] | [x, y, rot, at]} (check)")
    ap.add_argument("--moves", action="store_true", help="check the handroute's moves (trilha [dx, dy, rot] about the pivot)")
    ap.add_argument("--gap", type=float)
    ap.add_argument("--only", nargs="*", help="report only problems involving these parts (a move's own)")
    ap.add_argument("--fixed", nargs="*", help="parts nothing can move: problems between two of them are dropped")
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    d = os.path.dirname(os.path.abspath(a.circuit))
    glb = a.glb or os.path.join(d, "parts.glb")
    env = a.envelope or (os.path.join(d, "envelope.json") if os.path.exists(os.path.join(d, "envelope.json")) else None)
    hr = a.handroute or os.path.join(d, "board.handroute")
    b = load_board(a.circuit, glb=glb, envelope=env, faces=hr if os.path.exists(hr) else None, tsx=a.tsx, pmap=a.map)
    if a.cmd == "build":
        s = json.dumps(b.to_json(), indent=1)
        if a.out:
            with open(a.out, "w") as f:
                f.write(s)
        else:
            sys.stdout.write(s + "\n")
        return 0
    poses = {}
    if a.layout:
        poses = {k: tuple(v) for k, v in _read_json(a.layout).items() if not k.startswith("_")}
    if a.moves and os.path.exists(hr):
        for n, m in (_read_json(hr).get("moves") or {}).items():
            c = b[n]
            x, y, r = c.design
            poses[n] = (x + m[0], y + m[1], (r + (m[2] if len(m) > 2 else 0)) % 360)
    probs = b.problems(poses, gap=a.gap, fixed=a.fixed or (), only=a.only)
    print(json.dumps({"ok": not probs, "problems": [p.to_json() for p in probs]}, indent=1))
    return 0 if not probs else 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
