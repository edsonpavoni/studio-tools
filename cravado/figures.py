#!/usr/bin/env python3
"""figures.py: technical drawings for the cards, generated from the part files. Standard library only.

A view is drawn in millimetres from parts/<part>/part.json, then fitted into a 400 x 400 box. Every known
dimension is drawn in ash with its value; the dimension the card asks for is lit and shows '?'. Lines are
hairlines (vector-effect: non-scaling-stroke), so the drawing reads the same on the laptop and the iPad.

    figure(card, part) -> svg string          (classes: ln hid cl dim lit t  — styled by the page)

Views: side · bottom · top · rotor-section · bearing · bearing-side. Phase 1 replaces the hand-built
geometry with build123d projections; the dimension grammar here stays.
"""
import math, re

W = 400  # px, square
CHAR, TALL = 6.5, 11  # px of one letter and of one line (the pages write these labels in 10 px mono)


# ------------------------------------------------------------------ primitives (px space after fit)
class Sheet:
    def __init__(self, x0, y0, x1, y1, pad=0.03):
        """World window in mm (y up). Fits into W x W with a margin."""
        w, h = x1 - x0, y1 - y0
        s = W * (1 - 2 * pad) / max(w, h)
        self.s = s
        self.ox = W / 2 - s * (x0 + x1) / 2
        self.oy = W / 2 + s * (y0 + y1) / 2
        self.out = []
        self.edges = []              # what a note is not written on: solid horizontal edges, and anything asked
        self.words = []              # every label, placed together in svg(): only then is it known what it would land on

    def word(self, x, y, s, cls, anchor, mid=False):
        self.words.append({"x": x, "y": y, "s": str(s), "cls": cls, "anchor": anchor, "mid": mid, "at": len(self.out)})
        self.out.append("")          # its place in the drawing's order

    def p(self, x, y):
        return self.ox + self.s * x, self.oy - self.s * y

    def line(self, x1, y1, x2, y2, cls="ln"):
        a, b = self.p(x1, y1), self.p(x2, y2)
        self.out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="%s"/>' % (a[0], a[1], b[0], b[1], cls))

    def rect(self, x, y, w, h, cls="ln", r=0):
        a = self.p(x, y + h)
        if cls.startswith("ln") and "q" not in cls.split():
            self.edges += [(a[0], a[1], a[0] + w * self.s, a[1] + h * self.s)] if "lit" in cls else [(a[0], t - 0.5, a[0] + w * self.s, t + 0.5) for t in (a[1], a[1] + h * self.s)]
        self.out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" class="%s"/>' % (a[0], a[1], w * self.s, h * self.s, r * self.s, cls))

    def circle(self, x, y, d, cls="ln"):
        a = self.p(x, y); e = d / 2 * self.s
        if "lit" in cls:
            self.edges.append((a[0] - e, a[1] - e, a[0] + e, a[1] + e))
        self.out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" class="%s"/>' % (a[0], a[1], d / 2 * self.s, cls))

    def cross(self, x, y, d, cls="cl"):
        """centre mark"""
        e = d * 0.65
        self.line(x - e, y, x + e, y, cls); self.line(x, y - e, x, y + e, cls)

    def text(self, x, y, s, cls="t", anchor="middle", dx=0, dy=0):
        a = self.p(x, y)
        self.word(a[0] + dx, a[1] + dy, s, cls, anchor)

    # dimensions
    def hdim(self, x1, x2, y, label, lit=False, off=0, ext_from=None):
        """horizontal dimension between x1 and x2 at height y (dimension line), extension lines from ext_from (y) or y."""
        cls = "dim lit" if lit else "dim"
        ey = ext_from if ext_from is not None else y
        g = 0.8 / self.s * 10  # px gap in mm
        for x in (x1, x2):
            self.line(x, ey + (g if y > ey else -g), x, y + (1.2 if y > ey else -1.2) * 10 / self.s, cls)
        self.line(x1, y, x2, y, cls)
        if lit:
            a, b = self.p(x1, y), self.p(x2, y); self.edges.append((a[0] - 4, a[1] - 14, b[0] + 4, a[1] + 8))
        self._tick(x1, y, cls); self._tick(x2, y, cls)
        self.text((x1 + x2) / 2, y, label, "t lit" if lit else "t", dy=-5)

    def vdim(self, y1, y2, x, label, lit=False, ext_from=None, side="right"):
        cls = "dim lit" if lit else "dim"
        ex = ext_from if ext_from is not None else x
        g = 8 / self.s
        for y in (y1, y2):
            self.line(ex + (g if x > ex else -g), y, x + (12 / self.s if x > ex else -12 / self.s), y, cls)
        self.line(x, y1, x, y2, cls)
        self._tick(x, y1, cls); self._tick(x, y2, cls)
        a = self.p(x, (y1 + y2) / 2)
        anchor = "start" if side == "right" else "end"
        dx = 6 if side == "right" else -6
        self.word(a[0] + dx, a[1], label, "t lit" if lit else "t", anchor, True)

    def _tick(self, x, y, cls):
        a = self.p(x, y); t = 3.5
        self.out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="%s"/>' % (a[0] - t, a[1] + t, a[0] + t, a[1] - t, cls))

    def leader(self, x, y, label, lx, ly, lit=False, anchor="start"):
        """a leader from (x,y) on the object to a label at (lx,ly)"""
        cls = "dim lit" if lit else "dim"
        self.line(x, y, lx, ly, cls)
        a = self.p(lx, ly)
        self.word(a[0] + (5 if anchor == "start" else -5), a[1], label, "t lit" if lit else "t", anchor, True)

    def place(self, taken):
        """No label on another, none cut at the edge. The asked one is placed first, then the dimensions, the notes last: a note
        loses its brackets, then moves up or down, and is left out when there is no room. A label that is free stays put."""
        rank = lambda w: 0 if "lit" in w["cls"] else 2 if "q" in w["cls"].split() else 1
        for w in sorted(self.words, key=rank):
            note, short = rank(w) == 2, re.sub(r"\s*\([^)]*\)", "", w["s"]).strip()
            done = None
            for text in [w["s"], short] if note and short and short != w["s"] else [w["s"]]:
                wide = CHAR * len(text)
                if note and wide > W - 8:
                    continue
                left = w["x"] - {"start": 0, "middle": wide / 2, "end": wide}[w["anchor"]]
                x = max(4, min(left, W - 4 - wide)) - left       # pushed back in from the edge
                top = w["y"] - (TALL / 2 if w["mid"] else TALL - 2.5)
                for k in range(8 if text is short or not note or short == w["s"] else 1):
                    for dy in ([0] if k == 0 else [-k * TALL, k * TALL]):
                        b = (left + x, top + dy, left + x + wide, top + dy + TALL)
                        if b[1] >= 0 and b[3] <= W and not any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in taken + (self.edges if note else [])):
                            done = done or (text, x, dy, b)
                if done:
                    break
            if not done:
                if note:
                    continue
                done = (w["s"], 0, 0, (left, top, left + wide, top + TALL))      # a number is never left out
            text, x, dy, b = done
            taken.append(b)
            self.out[w["at"]] = '<text x="%.1f" y="%.1f" text-anchor="%s" class="%s"%s>%s</text>' % (
                w["x"] + x, w["y"] + dy, w["anchor"], w["cls"], ' dominant-baseline="middle"' if w["mid"] else "", text)

    def svg(self, caption=""):
        fits = int((W - 14) / CHAR)          # a long name loses its brackets, then its middle; the view's name at the end stays
        if len(caption) > fits:
            caption = re.sub(r"\s*\([^)]*\)", "", caption)
        if len(caption) > fits:
            name, _, view = caption.partition(" · values ") if " · values " in caption else caption.rpartition(" · ")
            caption = name + "\nvalues " + view if " · values " in caption else name[:max(8, fits - len(view) - 4)].rstrip() + "… · " + view
        lines = caption.split("\n") if caption else []
        self.place([(10, W - 10 - TALL * (len(lines) - i), 10 + CHAR * len(l), W - TALL * (len(lines) - 1 - i)) for i, l in enumerate(lines)])
        body = "\n".join(x for x in self.out if x)
        cap = "".join('<text x="10" y="%d" class="t cap">%s</text>' % (W - 10 - 12 * (len(lines) - 1 - i), l) for i, l in enumerate(lines))
        return '<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s\n%s</svg>' % (W, W, body, cap)


def fmt(v):
    if v is None:
        return "?"
    if isinstance(v, (list, tuple)):
        return " × ".join(fmt(x) for x in v)
    return ("%.2f" % v).rstrip("0").rstrip(".") if abs(v - round(v)) > 1e-9 else "%d" % round(v)


def dims(part):
    return {d["id"]: d for d in part["dims"]}


def lab(d, ask):
    """label for a dimension: '?' when asked, else its value; a tag for the source"""
    if ask:
        return "?"
    v = fmt(d.get("value"))
    tag = {"measured": "", "extrapolated": " ·x", "datasheet": " ·d", "estimated": " ·e", "assumed": " ·a"}.get(d.get("source"), "")
    return v + tag


# ------------------------------------------------------------------ the motor
def motor_side(part, ask, marks=None):
    D = dims(part)
    bw, bh = D["base_w"]["value"], D["base_h"]["value"]
    cd, ch = D["can_d"]["value"], D["can_h"]["value"]
    th = D["total_h"]["value"] or (bh + ch)
    s = Sheet(-42, -6, 48, th + 12)
    # base, can, rotor face
    s.rect(-bw / 2, 0, bw, bh)
    s.rect(-cd / 2, bh, cd, ch)
    s.line(-cd / 2 + 1.5, th, cd / 2 - 1.5, th, "ln")           # rotor face (top of the can)
    s.line(-bw / 2, bh, bw / 2, bh, "hid")                        # base / can seam
    s.line(0, -3, 0, th + 3, "cl")                                # axis
    # ports on the base (keep-out hint)
    s.rect(-bw / 2 - 2.5, 3, 2.5, 7, "hid"); s.rect(bw / 2, 3, 2.5, 7, "hid")
    s.text(-bw / 2 - 3.2, 1.0, "ports", "t q", anchor="end")
    # dims
    s.vdim(0, bh, -bw / 2 - 6, lab(D["base_h"], ask == "base_h"), ask == "base_h", ext_from=-bw / 2, side="left")
    s.vdim(bh, th, -cd / 2 - 6, lab(D["can_h"], ask == "can_h"), ask == "can_h", ext_from=-cd / 2, side="left")
    s.vdim(0, th, cd / 2 + 8, lab(D["total_h"], ask == "total_h"), ask == "total_h", ext_from=cd / 2, side="right")
    s.hdim(-bw / 2, bw / 2, -4, lab(D["base_w"], ask == "base_w"), ask == "base_w", ext_from=0)
    s.hdim(-cd / 2, cd / 2, th + 7, "Ø " + lab(D["can_d"], ask == "can_d"), ask == "can_d", ext_from=th)
    s.text(cd / 2 - 1, th + 1.2, "rotor face", "t q", anchor="end")
    s.text(cd / 2 - 1, bh + ch / 2 - 1, "can · turns", "t q", anchor="end")
    s.text(bw / 2 - 1, bh / 2 - 1, "base", "t q", anchor="end")
    return s.svg("motor · side · values ·d datasheet ·e estimated ·a assumed ·x extrapolated")


def motor_bottom(part, ask, marks=None):
    D = dims(part)
    bw = D["base_w"]["value"]; r = D["corner_r"]["value"]
    cc = D["corner_hole_cc"]["value"]; hd = D["corner_hole_d"]["value"]
    cb = D["corner_hole_cbore"]["value"][0] if isinstance(D["corner_hole_cbore"]["value"], list) else 8
    hs = D["housing_screws"]["value"]; sm = D["small_holes"]["value"]
    cd = D["can_d"]["value"]
    s = Sheet(-46, -36, 42, 36)
    s.rect(-bw / 2, -bw / 2, bw, bw, "ln", r=r)
    s.circle(0, 0, cd, "hid")                                    # the can above, projected
    s.line(-bw / 2 - 3, 0, bw / 2 + 3, 0, "cl"); s.line(0, -bw / 2 - 3, 0, bw / 2 + 3, "cl")
    q = cc / 2
    corners = [(-q, q), (q, q), (q, -q), (-q, -q)]
    lit_corners = marks in ("corners-cc", "all") or ask in ("corner_hole_cc", "corner_hole_d")
    for i, (x, y) in enumerate(corners):
        one = (marks == "corner-one" and i == 0)
        s.circle(x, y, hd, "ln lit" if (lit_corners or one) else "ln")
        s.circle(x, y, cb, "hid")
        s.cross(x, y, hd)
    h = hs / 2
    for (x, y) in [(-h, h), (h, h), (h, -h), (-h, -h)]:
        s.circle(x, y, 3.0, "ln q"); s.circle(x, y, 1.4, "ln q")        # screw heads (housing)
        s.circle(x + (5 if x > 0 else -5), y, sm, "ln q")             # the small holes sit beside the screws, outward
    s.rect(-9, -5, 18, 10, "hid"); s.text(0, -0.8, "ports", "t q")
    # dims
    s.hdim(-q, q, -bw / 2 - 6, lab(D["corner_hole_cc"], ask == "corner_hole_cc"), ask == "corner_hole_cc", ext_from=-q)
    s.vdim(-q, q, bw / 2 + 6, lab(D["corner_hole_cc"], ask == "corner_hole_cc"), ask == "corner_hole_cc", ext_from=q, side="right")
    s.hdim(-bw / 2, bw / 2, bw / 2 + 9, lab(D["base_w"], False), False, ext_from=bw / 2)
    s.leader(q + hd / 2 * 0.7, -q + hd / 2 * 0.7, "Ø " + lab(D["corner_hole_d"], ask == "corner_hole_d") + " ×4", q + 6, -q + 9, ask == "corner_hole_d")
    s.leader(-h, h + 1.5, "housing screws · %s sq ·d" % fmt(hs), -h + 3, bw / 2 + 4, False, anchor="start") if ask != "head_vs_can" else None
    s.leader(-h - 5 - sm / 2, -h, "small Ø%s ·d" % fmt(sm), -bw / 2 - 3, -h - 7, False, anchor="end")
    s.leader(-cd / 2 * 0.707, -cd / 2 * 0.707, "can Ø%s" % fmt(cd), -bw / 2 - 3, -bw / 2 - 3, False, anchor="end")
    if marks == "all":
        s.text(-q, q + hd / 2 + 1.5, "corners", "t lit")
    if ask == "head_vs_can":
        # an M3 head on a corner hole vs the can edge
        x, y = corners[0]
        s.circle(x, y, 5.5, "ln lit")
        s.circle(0, 0, cd, "ln lit")
        s.leader(x, y + 2.75, "head Ø5.5 vs the can", x - 2, bw / 2 + 4, True, anchor="start")
    return s.svg("motor · underside · mounting through the 4 corners")


def motor_top(part, ask, marks=None):
    D = dims(part)
    cd = D["can_d"]["value"]; bcd = D["rotor_bcd"]["value"]; bore = D["rotor_bore_d"]["value"]; bw = D["base_w"]["value"]
    s = Sheet(-36, -31, 36, 31)
    s.rect(-bw / 2, -bw / 2, bw, bw, "hid", r=D["corner_r"]["value"])
    s.circle(0, 0, cd, "ln"); s.circle(0, 0, cd - 3, "ln q")
    s.circle(0, 0, bore, "ln"); s.circle(0, 0, bcd, "cl")
    s.line(-cd / 2 - 3, 0, cd / 2 + 3, 0, "cl"); s.line(0, -cd / 2 - 3, 0, cd / 2 + 3, "cl")
    lit = ask == "rotor_bcd"
    pts = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, y = bcd / 2 * math.cos(a), bcd / 2 * math.sin(a)
        pts.append((x, y))
        s.circle(x, y, 3.1, "ln lit" if (lit or (marks == "one-hole" and k == 0)) else "ln"); s.cross(x, y, 3.1)
    if lit:
        (x1, y1), (x2, y2) = pts[0], pts[2]
        s.line(x1, y1, x2, y2, "dim lit")
        s.leader(x1, y1, "bolt circle Ø ?", x1 + 4, y1 + 7, True, anchor="end")
    else:
        s.leader(pts[0][0], pts[0][1], "4× M3 on Ø %s" % lab(D["rotor_bcd"], False), pts[0][0] + 4, pts[0][1] + 7, False, anchor="end")
    s.leader(bore / 2 * 0.707, -bore / 2 * 0.707, "bore Ø " + lab(D["rotor_bore_d"], False), bore / 2 + 5, -bore / 2 - 7, False, anchor="end")
    s.hdim(-cd / 2, cd / 2, -cd / 2 - 7, "Ø " + lab(D["can_d"], False), False, ext_from=-cd / 2)
    return s.svg("motor · rotor face · the drum plate screws here")


def rotor_section(part, ask, marks=None):
    D = dims(part)
    cd = D["can_d"]["value"]; ch = D["can_h"]["value"]; bcd = D["rotor_bcd"]["value"]; dep = D["rotor_tap_depth"]["value"]; bore = D["rotor_bore_d"]["value"]
    s = Sheet(-30, -6, 40, ch + 12)
    s.rect(-cd / 2, 0, cd, ch)
    s.line(-cd / 2 - 3, ch, cd / 2 + 3, ch, "ln")
    s.rect(-bore / 2, ch - 6, bore, 6, "hid")
    s.line(0, -2, 0, ch + 4, "cl")
    for x in (-bcd / 2, bcd / 2):
        s.rect(x - 1.25, ch - (dep or 2.5), 2.5, dep or 2.5, "ln lit" if ask == "rotor_tap_depth" else "hid")
        s.line(x, ch - (dep or 2.5) - 1, x, ch + 1, "cl")
    s.vdim(ch - (dep or 2.5), ch, bcd / 2 + 8, lab(D["rotor_tap_depth"], ask == "rotor_tap_depth"), ask == "rotor_tap_depth", ext_from=bcd / 2 + 1.25, side="right")
    s.hdim(-bcd / 2, bcd / 2, -3, "Ø " + lab(D["rotor_bcd"], False), False, ext_from=0)
    s.text(0, ch + 4.5, "rotor face · screw in by hand, subtract", "t q")
    return s.svg("motor · section through the rotor face")


# ------------------------------------------------------------------ the bearing
def bearing_front(part, ask, marks=None):
    D = dims(part)
    od, idd, w = D["od"]["value"], D["id"]["value"], D["w"]["value"]
    s = Sheet(-16, -16, 16, 16)
    s.circle(0, 0, od, "ln lit" if ask == "od" else "ln")
    s.circle(0, 0, od - 1.6, "ln q"); s.circle(0, 0, idd + 1.6, "ln q")
    s.circle(0, 0, idd, "ln lit" if ask == "id" else "ln")
    s.circle(0, 0, (od + idd) / 2, "cl")
    s.line(-od / 2 - 3, 0, od / 2 + 3, 0, "cl"); s.line(0, -od / 2 - 3, 0, od / 2 + 3, "cl")
    s.hdim(-od / 2, od / 2, -od / 2 - 5, "Ø " + lab(D["od"], ask == "od"), ask == "od", ext_from=-od / 2)
    s.hdim(-idd / 2, idd / 2, od / 2 + 4, "Ø " + lab(D["id"], ask == "id"), ask == "id", ext_from=idd / 2)
    s.text(od / 2 + 1, od / 2 - 2, "w %s" % lab(D["w"], False), "t q", anchor="start")
    return s.svg("bearing 6701ZZ · 12 × 18 × 4")


def switch_side(part, ask, marks=None):
    """the lever microswitch from its face (2026-10-30): body, the two holes, pins down, the lever up at its free angle;
    lever_free / lever_click asked at the tip, the pin length and pitch below."""
    import math
    D = dims(part); v = lambda k, d=0: (D.get(k) or {}).get("value") or d
    L, H, ll, ang = v("body_l", 12.9), v("body_h", 6), v("lever_l", 13), v("lever_angle", 16)
    pc, hd, hp, hf, pl, pp = v("hole_pitch", 6.5), v("hole_d", 2), v("hole_pitch", 6.5), v("hole_from_pins", 2.9), v("pin_l", 3), v("pin_pitch", 5)
    s = Sheet(-L / 2 - 8, -H / 2 - pl - 8, L / 2 + 10, H / 2 + ll * 0.45 + 8)
    s.rect(-L / 2, -H / 2, L, H, "ln")
    for x in (-hp / 2, hp / 2):
        s.circle(x, -H / 2 + hf, hd, "ln lit" if ask in ("hole_d",) else "ln")
    for x in (-pp, 0, pp):
        s.line(x, -H / 2, x, -H / 2 - pl, "ln lit" if ask == "pin_l" else "ln")
    s.text(0, -H / 2 - pl - 3, "pins C · NO · NC", "t q")
    x0, y0 = -L / 2 + 1, H / 2 + 0.4                   # the lever's pivot end
    tx, ty = x0 + ll * math.cos(math.radians(ang)), y0 + ll * math.sin(math.radians(ang))
    s.line(x0, y0, tx, ty, "ln lit" if ask in ("lever_l", "lever_free") else "ln")
    s.circle(x0 + 4, H / 2 + 0.6, 1.2, "hid"); s.text(x0 + 4, H / 2 - 1.6, "button", "t q")
    if ask == "lever_click":
        cy = H / 2 + v("lever_click", 1.5)
        s.line(x0, y0, tx, cy, "ln lit"); s.text(tx - 3, cy - 2.2, "at the click", "t lit", anchor="end")
        s.vdim(H / 2, cy, tx + 4, "?", True, ext_from=tx)
    else:
        s.vdim(H / 2, ty, tx + 4, lab(D["lever_free"], ask == "lever_free") if "lever_free" in D else fmt(ty - H / 2), ask == "lever_free", ext_from=tx)
    s.text(x0 + 6, y0 + 3.2, "%s°" % fmt(ang), "t q", anchor="start")
    return s.svg("%s · face, lever up" % part.get("name", part["id"]))


VIEWS = {"side": motor_side, "bottom": motor_bottom, "top": motor_top, "rotor-section": rotor_section, "bearing": bearing_front, "switch-side": switch_side}


def figure(card, part):
    view = card.get("view")
    if view and view.startswith("file:"):           # a hand-made figure: parts/<id>/figures/<name>.svg (where the caliper goes)
        import os
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts", part.get("id", ""), "figures", os.path.basename(view[5:]))
        return open(f).read() if os.path.isfile(f) else ""
    if view in ("shape-top", "shape-side"):
        import figures_shape
        fn = figures_shape.shape_top if view == "shape-top" else figures_shape.shape_side
        return fn(part, card.get("dim"), card.get("marks"))
    fn = VIEWS.get(view)
    if not fn:
        return ""
    return fn(part, card.get("dim"), card.get("marks"))


if __name__ == "__main__":
    import json, sys
    part = json.load(open(sys.argv[1])); card = {"view": sys.argv[2], "dim": sys.argv[3] if len(sys.argv) > 3 else None}
    print(figure(card, part))
