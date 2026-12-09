#!/usr/bin/env python3
"""raio · tests/fr4-back/make_coupon.py — legend coupon for the bare FR4 face (Qimoo FR4 1.6, the green side), 2026-11-04.

4 x 4 cells: rows = power, columns = speed; frequency follows speed so the pulse spacing stays 0.01 mm
in every cell. Each cell: its id, text at 1.2 / 0.8 / 0.6 / 0.4 mm cap height, a diode, a polarised
cap with +, a pin-1 dot, and three line pairs 0.15 / 0.20 / 0.30 mm apart. One pass, line mode.
Single-stroke Hershey font (pip --target into the scratchpad: Hershey-Fonts), path in HERSHEY.

Coupon B (same day, after A): A showed dark broken marks, best at 40 % 500-1000 mm/s; 8 % left nothing.
B holds 40 % / 750 mm/s / 75 kHz and walks pulse (rows 50/100/200/350 ns) x passes (columns 1-4).

Coupon C (same day): the green face painted (Edson 07:18), the beam only takes the paint off. Rows = power
10/20/35/55 %, columns = speed 500/1000/2000/3000 mm/s, freq = speed/0.01 mm, 100 ns, 1 pass.

    HERSHEY=<dir> ~/.venvs/raio/bin/python make_coupon.py [A|B|C]
"""
import math, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
if os.environ.get("HERSHEY"): sys.path.insert(0, os.environ["HERSHEY"])
from HersheyFonts import HersheyFonts  # noqa: E402
from job import model  # noqa: E402

POWERS = [8, 15, 25, 40]                  # rows, top to bottom
SPEEDS = [250, 500, 1000, 2000]           # columns, left to right; freq = speed / 0.01 mm
PULSE = 200
CW, CH, GAP = 12.0, 10.0, 2.0

F = HersheyFonts(); F.load_default_font("futural"); F.normalize_rendering(1.0)
_cap = max(y for s in F.lines_for_text("H") for _, y in s) - min(y for s in F.lines_for_text("H") for _, y in s)


def text(s, x, y, cap):
    """Strokes of s with the baseline-left at (x, y), capitals `cap` mm tall, as joined polylines."""
    k = cap / _cap
    y0 = min(yy for seg in F.lines_for_text("H") for _, yy in seg)
    out = []
    for (a, b) in F.lines_for_text(s):
        p, q = (x + a[0] * k, y + (a[1] - y0) * k), (x + b[0] * k, y + (b[1] - y0) * k)
        if out and math.dist(out[-1][-1], p) < 1e-6: out[-1].append(q)
        else: out.append([p, q])
    return [model.polyline(o, False) for o in out]


def circle(cx, cy, r, n=36):
    return model.polyline([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)], True)


def cell(x, y, tag):
    """Shapes of one cell with its lower-left at (x, y)."""
    sh = text(tag, x + 0.4, y + CH - 1.6, 1.2)
    sh += text("R12 C3", x + 0.4, y + CH - 3.0, 0.8)
    sh += text("U1 D2+ Q4", x + 0.4, y + CH - 4.1, 0.6)
    sh += text("10k 100nF", x + 0.4, y + CH - 4.9, 0.4)
    # diode: triangle pointing right + bar, 2 mm
    dx, dy = x + 0.6, y + 2.6
    sh.append(model.polyline([(dx, dy - 0.8), (dx + 1.4, dy), (dx, dy + 0.8)], True))
    sh.append(model.polyline([(dx + 1.45, dy - 0.8), (dx + 1.45, dy + 0.8)], False))
    # polarised cap: circle + plus
    cx, cy = x + 4.6, y + 2.6
    sh.append(circle(cx, cy, 1.2))
    sh.append(model.polyline([(cx - 0.9, cy + 1.6), (cx - 0.3, cy + 1.6)], False))
    sh.append(model.polyline([(cx - 0.6, cy + 1.3), (cx - 0.6, cy + 1.9)], False))
    # pin-1 dot + IC corner
    sh.append(circle(x + 7.2, y + 3.4, 0.2, 16))
    sh.append(model.polyline([(x + 6.8, y + 1.0), (x + 6.8, y + 3.8), (x + 8.6, y + 3.8)], False))
    # line pairs 0.15 / 0.20 / 0.30 apart, 2 mm long
    for i, d in enumerate((0.15, 0.20, 0.30)):
        lx = x + 9.2 + i * 0.9
        for j in (0, 1):
            sh.append(model.polyline([(lx + j * d, y + 1.0), (lx + j * d, y + 4.0)], False))
    return sh



def build(name, cells, notes):
    """cells: rows of (power, speed, freq, pulse, passes); writes <name>.raio next to this file."""
    W = 4 * CW + 3 * GAP; H = 4 * CH + 3 * GAP
    x0, y0 = -W / 2, -H / 2
    layers = [model.new_layer("L0", "COUPON_REF", 0, "line", 0, 1000, 30, PULSE, 1, output=False,
                              shapes=[model.polyline([(x0, y0), (x0 + W, y0), (x0 + W, y0 + H), (x0, y0 + H)], True)])]
    n = 1
    for r, row in enumerate(cells):
        for c, (p, s, f, pw, k) in enumerate(row):
            tag = "ABCD"[r] + str(c + 1)
            cx, cy = x0 + c * (CW + GAP), y0 + H - (r + 1) * CH - r * GAP
            layers.append(model.new_layer(f"L{n}", f"{tag}_P{p}_S{s}_{pw}ns_x{k}", n, "line", p, s, f, pw, k,
                                          shapes=cell(cx, cy, tag)))
            n += 1
    job = model.new_job(name, layers, notes=notes + f" Frame = COUPON_REF {W:.0f} x {H:.0f} mm.",
                        material={"name": "Qimoo FR4 1.6 mm, bare substrate face", "thickness_mm": 1.6})
    model.save(job, HERE / f"{name}.raio")
    print("wrote", HERE / f"{name}.raio", f"{W} x {H} mm, {n - 1} cells")


which = (sys.argv[1:] or ["A"])[0].upper()
if which == "A":
    build("fr4-legend-coupon-A", [[(p, s, s / 10, PULSE, 1) for s in SPEEDS] for p in POWERS],
          "Legend coupon for the BARE FR4 face of Qimoo FR4 1.6 (green side, no copper), 2026-11-04, Edson: "
          "\"engrave that greenish plastic ... very sharp ... very small text, very small symbols\". "
          "Rows A-D = power " + "/".join(map(str, POWERS)) + " %; columns 1-4 = speed " + "/".join(map(str, SPEEDS)) +
          " mm/s, freq = speed/0.01 mm (25/50/100/200 kHz), 200 ns, 1 pass, air assist on. "
          "Read: which cell is darkest/whitest without melt, smallest readable text (1.2/0.8/0.6/0.4 cap), "
          "which line pair still separates (0.15/0.20/0.30).")
elif which == "C":
    build("fr4-legend-coupon-C", [[(p, s, s / 10, 100, 1) for s in (500, 1000, 2000, 3000)] for p in (10, 20, 35, 55)],
          "Legend coupon C, PAINTED green FR4 face (Edson painted one board 2026-11-04 07:18): the beam removes "
          "the paint, the weave no longer decides the line. Rows A-D = power 10/20/35/55 %; columns 1-4 = speed "
          "500/1000/2000/3000 mm/s, freq = speed/0.01 mm (50/100/200/300 kHz), 100 ns, 1 pass, air assist on. "
          "Read: the lowest power that clears the paint cleanly (no brown under it), smallest text that reads.")
else:
    build("fr4-legend-coupon-B", [[(40, 750, 75, pw, k) for k in (1, 2, 3, 4)] for pw in (50, 100, 200, 350)],
          "Legend coupon B, BARE FR4 face of Qimoo FR4 1.6, 2026-11-04. After A (photo 07:10): marks dark brown, "
          "broken into dots; 8 % nothing, 15 % faint, best 40 % at 500-1000 mm/s; 1.2 mm text reads, 0.8 just, "
          "0.6/0.4 lost. B: 40 % / 750 mm/s / 75 kHz fixed; rows A-D = pulse 50/100/200/350 ns; columns 1-4 = "
          "passes 1/2/3/4. Read: which cell gives solid (not dotted) lines without a burned halo, smallest text.")
