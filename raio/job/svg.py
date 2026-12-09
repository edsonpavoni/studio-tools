"""raio · job/svg.py — an SVG part (the disc session's format, 2026-11-09) → a .raio job.

The format (agreed with ss disc, LOG.md 2026-11-09): one SVG per part, width/height in mm, viewBox in mm, paths only.
`<g id="tone-N">` = closed regions hatched as one fill layer per tone (N = 1 lightest); `<g id="line">` or an open
path = a line layer. Path commands M L H V Z (absolute or relative) and C Q (flattened); anything else (text, image,
transform, clip, arcs) is refused, as `raio import` refuses Text in a .lbrn2. y is flipped (SVG down, raio up) and the
viewBox centre goes to the field centre. A `<part>.json` beside the file is copied into `source.part`.

There is no recipe for a material here: every layer carries the settings passed in (`settings`), marked as such in the
notes, until a recipe for the material says otherwise.
"""
import json, re
import xml.etree.ElementTree as ET
from pathlib import Path

from . import model

NS = "{http://www.w3.org/2000/svg}"
ALLOWED = {"svg", "g", "path", "title", "desc", "metadata"}
FILL = {"interval_mm": 0.05, "angle_deg": 0, "angle_per_pass_deg": 13, "bidir": True, "cross": False, "even_odd": True}
FIELD_HALF = 75.0


class SvgError(Exception):
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__("; ".join(self.reasons))


def _mm(v, what, errors):
    m = re.fullmatch(r"\s*([0-9.]+)\s*(mm)?\s*", v or "")
    if not m:
        errors.append(f"{what} '{v}' is not a length")
        return None
    if m.group(2) != "mm":
        errors.append(f"{what} '{v}' has no mm unit (the format is mm throughout)")
    return float(m.group(1))


def _tokens(d):
    for t in re.finditer(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d):
        yield t.group(0)


def path_loops(d, steps=12):
    """A path's d → [(pts, closed)]. M L H V Z C Q, absolute or relative; raises ValueError on anything else."""
    out, pts, cur, start, cmd = [], [], (0.0, 0.0), (0.0, 0.0), None
    toks = list(_tokens(d)); i = 0

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v

    def flush(closed):
        nonlocal pts
        if len(pts) >= 2:
            out.append((pts, closed))
        pts = []

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                flush(True); cur = start; continue
        elif cmd is None:
            raise ValueError("path data starts without a command")
        rel = cmd.islower(); C = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)
        if C == "M":
            flush(False)
            cur = (ox + num(), oy + num()); start = cur; pts = [cur]
            cmd = "l" if rel else "L"                        # extra pairs after M are line-tos
        elif C == "L":
            cur = (ox + num(), oy + num()); pts.append(cur)
        elif C == "H":
            cur = ((cur[0] if rel else 0.0) + num(), cur[1]); pts.append(cur)
        elif C == "V":
            cur = (cur[0], (cur[1] if rel else 0.0) + num()); pts.append(cur)
        elif C in "CQ":
            ctrl = [(ox + num(), oy + num()) for _ in range(2 if C == "C" else 1)]
            end = (ox + num(), oy + num())
            P = [cur] + ctrl + [end]
            for k in range(1, steps + 1):
                t = k / steps
                Q = P[:]
                while len(Q) > 1:                            # de Casteljau
                    Q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(Q, Q[1:])]
                pts.append(Q[0])
            cur = end
        else:
            raise ValueError(f"path command '{cmd}' (raio reads M L H V Z C Q)")
    flush(False)
    return out


def import_file(path, settings=None, name=None):
    """Parse a part SVG; return a validated .raio job. Raises SvgError on anything raio cannot mark as drawn."""
    path = Path(path)
    try:
        root = ET.fromstring(path.read_bytes())
    except ET.ParseError as e:
        raise SvgError([f"not valid XML: {e}"])
    errors, warns = [], []
    if root.tag != NS + "svg":
        raise SvgError([f"root element is {root.tag}, not svg"])
    W, H = _mm(root.get("width"), "width", errors), _mm(root.get("height"), "height", errors)
    vb = [float(v) for v in re.split(r"[\s,]+", (root.get("viewBox") or "").strip()) if v]
    if len(vb) != 4:
        errors.append("viewBox missing")
    elif W and H and (abs(vb[2] - W) > 1e-3 or abs(vb[3] - H) > 1e-3):
        errors.append(f"viewBox {vb[2]} x {vb[3]} is not the size {W} x {H} mm (1 unit must be 1 mm)")
    if errors:
        raise SvgError(errors)
    cx, cy = vb[0] + vb[2] / 2, vb[1] + vb[3] / 2
    if max(vb[2], vb[3]) > 2 * FIELD_HALF:
        errors.append(f"part {vb[2]:.1f} x {vb[3]:.1f} mm is larger than the 150 mm field")
    elif max(vb[2], vb[3]) > 140:
        warns.append(f"part {vb[2]:.1f} x {vb[3]:.1f} mm leaves under 5 mm of field around it for the red frame")

    groups = {}                                              # layer key → [(pts, closed)]
    def walk(el, key):
        tag = el.tag.replace(NS, "")
        if tag not in ALLOWED:
            errors.append(f"<{tag}> is not read (paths only)")
            return
        for a in ("transform", "clip-path", "mask"):
            if el.get(a):
                errors.append(f"<{tag} {a}> is not read (bake it into the coordinates)")
        if tag == "g" and el.get("id"):
            gid = el.get("id")
            if re.fullmatch(r"tone-\d+", gid) or gid == "line":
                key = gid
        if tag == "path":
            try:
                loops = path_loops(el.get("d") or "")
            except (ValueError, IndexError) as e:
                errors.append(f"path {el.get('id') or ''}: {e}")
                return
            for pts, closed in loops:
                k = key if closed and key and key.startswith("tone-") else "line"
                if key and key.startswith("tone-") and not closed:
                    warns.append(f"an open path in {key} goes to the line layer")
                groups.setdefault(k, []).append((pts, closed))
        for ch in el:
            walk(ch, key)
    walk(root, None)
    if errors:
        raise SvgError(sorted(set(errors)))
    if not groups:
        raise SvgError(["no paths"])

    st = {"power_pct": 30, "speed_mm_s": 2000, "freq_khz": 40, "pulse_ns": 200, "passes": 1, **(settings or {})}
    keys = sorted((k for k in groups if k.startswith("tone-")), key=lambda k: int(k[5:])) + (["line"] if "line" in groups else [])
    layers = []
    for n, k in enumerate(keys, 1):
        shapes = [model.polyline([(x - cx, -(y - cy)) for x, y in pts], closed) for pts, closed in groups[k]]
        fill = k.startswith("tone-")
        layers.append(model.new_layer(f"L{n}", k.upper().replace("-", "_"), n, "fill" if fill else "line",
                                      st["power_pct"], st["speed_mm_s"], st["freq_khz"], st["pulse_ns"], st["passes"],
                                      fill=dict(FILL) if fill else None, shapes=shapes))
    frame = [(-vb[2] / 2, -vb[3] / 2), (vb[2] / 2, -vb[3] / 2), (vb[2] / 2, vb[3] / 2), (-vb[2] / 2, vb[3] / 2)]
    layers.insert(0, model.new_layer("L0", "PART_REF", 0, "line", 0, 1000, 30, 200, 1, output=False,
                                     shapes=[model.polyline(frame, True)]))
    part = None
    side = path.with_suffix(".json")
    if side.exists():
        try:
            part = json.loads(side.read_text())
        except ValueError:
            warns.append(f"{side.name} is not valid JSON (ignored)")
    src = {"kind": "svg", "file": str(path), "part": part, "import_warnings": warns, "defaults_applied": [],
           "defaults_by_layer": {}}
    notes = (f"SVG part {path.stem}, {vb[2]:.1f} x {vb[3]:.1f} mm, centred. Settings are placeholders "
             f"({st['power_pct']} % {st['speed_mm_s']} mm/s, interval {FILL['interval_mm']}): no recipe for this material yet.")
    job = model.new_job(name or path.stem, layers, notes=notes, source=src)
    errs = model.validate(job)
    if errs:
        raise SvgError(errs)
    return job
