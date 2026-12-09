#!/usr/bin/env python3
"""raio · tests/fr4-dial/make_dial.py — the dial-down coupons on one 150 x 100 Qimoo FR4 blank (PLAN.md), 2026-11-05.

The blank is centred in the field. Coupons 1-3 share the centre (x -32..32, y -14..14); the field map uses the rest.
    ~/.venvs/raio/bin/python make_dial.py 1      # coupon 1: copper clear, passes x power
"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from job import model, geom  # noqa: E402

PB = 0.05                                    # v1 pullback per side, held through the dial
BLANK = [(-75, -50), (75, -50), (75, 50), (-75, 50)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def clear_loops(area, keeps):
    """Area minus the kept copper grown by the pullback, as loops for a fill layer."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    g = Polygon(area).difference(unary_union([Polygon(k).buffer(PB, quad_segs=16) for k in keeps]))
    return [model.polyline(l, True) for l in geom._loops_of(g)]


def ref_layers(extra):
    return [model.new_layer("L0", "BLANK_REF", 0, "line", 0, 1000, 30, 200, 1, output=False,
                            shapes=[model.polyline(BLANK, True)]),
            model.new_layer("L1", "COUPON_REF", 1, "line", 0, 1000, 30, 200, 1, output=False,
                            shapes=[model.polyline(extra, True)])]


def fill(passes):
    return {"interval_mm": 0.05, "angle_deg": 0, "angle_per_pass_deg": 13, "bidir": True, "cross": False, "even_odd": True}


def coupon1():
    """4 x 4 cells 6 x 5 mm at 8 mm pitch, x -32..-2, y -14..14. A cell: two 1.5 pads joined by a 0.30 trace,
    the rest of the cell cleared. Meter: pad-pad beeps; pad-to-copper outside the cell must NOT."""
    powers, passes = (45, 55, 65, 75), (1, 2, 3, 4)
    layers = ref_layers(rect(-32, -14, -2, 14)); n = 2
    for r, k in enumerate(passes):
        for c, p in enumerate(powers):
            x0, y1 = -31 + c * 7.5, 13 - r * 7
            x1, y0 = x0 + 6, y1 - 5
            cy = (y0 + y1) / 2
            keeps = [rect(x0 + 0.8, cy - 0.75, x0 + 2.3, cy + 0.75), rect(x1 - 2.3, cy - 0.75, x1 - 0.8, cy + 0.75),
                     rect(x0 + 2.3, cy - 0.15, x1 - 2.3, cy + 0.15)]
            tag = "ABCD"[r] + str(c + 1)
            layers.append(model.new_layer(f"L{n}", f"{tag}_x{k}_P{p}", n, "fill", p, 1500, 40, 200, k, fill=fill(k),
                                          shapes=clear_loops(rect(x0, y0, x1, y1), keeps)))
            n += 1
    notes = ("Dial coupon 1 · copper clear (tests/fr4-dial/PLAN.md). Qimoo FR4 1.6 blank 150 x 100, copper up, centred, "
             "lifted, air on. Cells 6 x 5 at x -31..-1, y -14..13: rows A-D = passes 1/2/3/4, columns 1-4 = power "
             "45/55/65/75 % (v1 = D4); 1500 mm/s, 40 kHz, 200 ns, interval 0.05, +13 deg/pass. Each cell: two 1.5 pads "
             "joined by a 0.30 trace (drawn, +0.05 pullback). Pass = pad-pad beeps, pad to the copper around the cell "
             "does NOT, no brown halo. Columns left to right = power up; top row = 1 pass.")
    model.save(model.new_job("fr4-dial-1-clear", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-1-clear.raio")
    print("wrote fr4-dial-1-clear.raio")


def coupon1b():
    """Coupon 1 read (Edson 06:20, cells 5 9 10 13 14 15 by his photo = D2 D3 C3 D4 C4 B4 pass the meter): power per pass
    decides; the cheapest pass was 2 x 75 % (half of v1). 1b: fewer passes at more power, or faster. Same cell, 2 x 4,
    at x -31..-1, y 16..28 (clear of coupon 1 and the field map)."""
    cells = [[(1, 85, 1500), (1, 100, 1500), (1, 100, 1000), (1, 100, 750)],
             [(2, 75, 2000), (2, 75, 2500), (2, 85, 2500), (2, 85, 3000)]]
    layers = ref_layers(rect(-32, 15, -2, 29)); n = 2
    for r, row in enumerate(cells):
        for c, (k, p, v) in enumerate(row):
            x0, y1 = -31 + c * 7.5, 28 - r * 7
            x1, y0 = x0 + 6, y1 - 5
            cy = (y0 + y1) / 2
            keeps = [rect(x0 + 0.8, cy - 0.75, x0 + 2.3, cy + 0.75), rect(x1 - 2.3, cy - 0.75, x1 - 0.8, cy + 0.75),
                     rect(x0 + 2.3, cy - 0.15, x1 - 2.3, cy + 0.15)]
            tag = "EF"[r] + str(c + 1)
            layers.append(model.new_layer(f"L{n}", f"{tag}_x{k}_P{p}_S{v}", n, "fill", p, v, 40, 200, k, fill=fill(k),
                                          shapes=clear_loops(rect(x0, y0, x1, y1), keeps)))
            n += 1
    notes = ("Dial coupon 1b · copper clear, fewer passes at more power (tests/fr4-dial/PLAN.md). Same blank, same cell, "
             "above coupon 1 (x -31..-1, y 16..28). Row E (top) = 1 pass: 85 %/1500, 100 %/1500, 100 %/1000, 100 %/750 mm/s. "
             "Row F = 2 passes: 75 %/2000, 75 %/2500, 85 %/2500, 85 %/3000. 40 kHz, 200 ns, 0.05, +13 deg/pass. "
             "Pass = pad-pad beeps, pad to outside copper does NOT, even dark green, no halo. Reference: 2 x 75 %/1500 passed in coupon 1.")
    model.save(model.new_job("fr4-dial-1b-clear", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-1b-clear.raio")
    print("wrote fr4-dial-1b-clear.raio")


CLEAR = dict(power=75, speed=1500, passes=3)  # Edson 06:27: "the best ones are 5 and 14" = D2 (4 x 55) and C4 (3 x 75); 3 x 75 keeps power margin


def coupon2():
    """Holes. Rows = 3 / 4 / 5 / 6 / 8 passes at 70 % (v1 = 8), each row Ø0.8 / 0.9 / 1.0 finished (drawn d - 0.24),
    1.8 pads, the pads' surround cleared with the new clear. x 3..14, y 1..14."""
    ds, rows = (0.8, 0.9, 1.0), (3, 4, 5, 6, 8)
    import math as m
    layers = ref_layers(rect(2, 0, 15, 15)); n = 2
    pads, row_y = [], [13 - i * 2.8 for i in range(len(rows))]
    for r, k in enumerate(rows):
        circ = []
        for c, d in enumerate(ds):
            x, y = 5 + c * 2.54, row_y[r]
            pads.append(rect(x - 0.9, y - 0.9, x + 0.9, y + 0.9))
            dd = d - 0.24
            circ.append(model.polyline([(x + dd / 2 * m.cos(2 * m.pi * i / 48), y + dd / 2 * m.sin(2 * m.pi * i / 48)) for i in range(48)], True))
        layers.append(model.new_layer(f"L{n}", f"H{r + 1}_x{k}_P70", n, "line", 70, 400, 40, 200, k,
                                      wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=circ)); n += 1
    layers.append(model.new_layer(f"L{n}", "CLEAR_3x75", n, "fill", CLEAR["power"], CLEAR["speed"], 40, 200, CLEAR["passes"],
                                  fill=fill(3), shapes=clear_loops(rect(3, 0.5, 13.5, 14.5), pads)))
    notes = ("Dial coupon 2 · holes (tests/fr4-dial/PLAN.md). Same blank, right of centre (x 3..14, y 0.5..14.5). Rows top "
             "to bottom H1-H5 = 3 / 4 / 5 / 6 / 8 passes at 70 %, 400 mm/s, 40 kHz, 200 ns, wobble 0.10/0.02; left to right "
             "Ø0.8 / 0.9 / 1.0 finished (drawn d - 0.24), 1.8 pads; then the surround cleared 3 x 75 %/1500 (coupon 1 pick, cell 14). "
             "Pass = light through, ring intact all round, header pin seats in Ø1.0, smallest halo. Note the finished Ø.")
    model.save(model.new_job("fr4-dial-2-holes", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-2-holes.raio")
    print("wrote fr4-dial-2-holes.raio")


def coupon3():
    """Cutout, read pass by pass: 8 squares 6 x 6 at x 2..32, y -14..-2, ONE pass each per run. Edson fires the same job
    again and again without moving the blank; after each run he says which squares fell: run number = release pass.
    Top row wobble 0.30/0.04 (v1), bottom row 0.15/0.04; left to right 100 / 90 / 80 / 70 %. 400 mm/s, 40 kHz, 200 ns."""
    layers = ref_layers(rect(1, -15, 33, -1)); n = 2
    for r, wob in enumerate((0.30, 0.15)):
        for c, p in enumerate((100, 90, 80, 70)):
            x0, y1 = 2 + c * 8, -2 - r * 6.5
            sq = rect(x0, y1 - 6, x0 + 6, y1)
            tag = "GH"[r] + str(c + 1)
            layers.append(model.new_layer(f"L{n}", f"{tag}_P{p}_w{wob}", n, "line", p, 400, 40, 200, 1,
                                          wobble={"size_mm": wob, "step_mm": 0.04}, shapes=[model.polyline(sq, True)]))
            n += 1
    notes = ("Dial coupon 3 · cutout, ONE pass per run (tests/fr4-dial/PLAN.md). Same blank, x 2..32, y -14..-2. Fire this "
             "same job again and again without moving anything; after each run note which squares fell (run number = "
             "release pass). Top row G = wobble 0.30/0.04 (v1), bottom row H = 0.15/0.04; left to right 100 / 90 / 80 / 70 %. "
             "400 mm/s, 40 kHz, 200 ns. Also note the char on each square's edge. Stop when all have fallen or after 8 runs.")
    model.save(model.new_job("fr4-dial-3-cut", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-3-cut.raio")
    print("wrote fr4-dial-3-cut.raio")


def coupon3b():
    """Coupon 3 again (06:57: the blank moved between runs, and rows sat 0.5 mm apart, too close to tell squares apart).
    Same 8 cells, 5 x 5 squares with 4 mm between all of them, on fresh copper at x 2..34, y 18..32."""
    layers = ref_layers(rect(1, 17, 35, 33)); n = 2
    for r, wob in enumerate((0.30, 0.15)):
        for c, p in enumerate((100, 90, 80, 70)):
            x0, y1 = 3 + c * 9, 32 - r * 9
            tag = "GH"[r] + str(c + 1)
            layers.append(model.new_layer(f"L{n}", f"{tag}_P{p}_w{wob}", n, "line", p, 400, 40, 200, 1,
                                          wobble={"size_mm": wob, "step_mm": 0.04}, shapes=[model.polyline(rect(x0, y1 - 5, x0 + 5, y1), True)]))
            n += 1
    notes = ("Dial coupon 3b · cutout, ONE pass per run (tests/fr4-dial/PLAN.md). Redo of 3: 5 x 5 squares, 4 mm apart, fresh "
             "copper at x 3..35, y 18..32. DO NOT MOVE THE BLANK between runs: fire, note which squares fell, fire again. "
             "Top row G = wobble 0.30/0.04 (v1), bottom row H = 0.15/0.04; left to right 100 / 90 / 80 / 70 %. "
             "400 mm/s, 40 kHz, 200 ns. Run number when a square falls = its release pass. One photo at the end.")
    model.save(model.new_job("fr4-dial-3b-cut", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-3b-cut.raio")
    print("wrote fr4-dial-3b-cut.raio")


# where the gambiarra (139.5 x 36) reaches. Numbered in Edson's view: he turns every job 90 deg clockwise on the page, so his
# rows top to bottom are x = -66 .. +66 and, in a row, left to right is y = -18, 0, +18 (book order: 1 top-left ... 18 bottom-right)
FIELD = [(x, y) for x in (-66, -56, -46, 46, 56, 66) for y in (-18, 0, 18)]


def _cell(cx, cy):
    """A field cell: a 5 x 5 square to cut (left) and a 4 x 4 patch with a 1.8 pad and a Ø0.9 hole (right)."""
    sq = rect(cx - 5, cy - 2.5, cx, cy + 2.5)
    pad = rect(cx + 2.6, cy - 0.9, cx + 4.4, cy + 0.9)
    return sq, rect(cx + 1.5, cy - 2, cx + 5.5, cy + 2), pad, (cx + 3.5, cy)


def coupon5():
    """Field map (PLAN.md coupon 5, Edson 06:03: the margins). 18 cells across the gambiarra's reach, x ±46..±66, y -18/0/+18.
    5a: holes (4 x 70 %) + clear (3 x 75 %) of every cell, once.
    5b: every square cut 4 x 100 %, w0.15 (one short of the centre's release, coupon 3b), no tabs.
    5c: the same squares, ONE pass per run, fired again until all fall; fallen ones are taken out (as in 3b).
    Release pass at a place = 4 + the 5c run it fell on. Squares and holes measured W x H across the field after."""
    import math as m
    ha, cl, sqs = [], [], []
    for cx, cy in FIELD:
        sq, patch, pad, (hx, hy) = _cell(cx, cy)
        dd = 0.9 - 0.24
        ha.append(model.polyline([(hx + dd / 2 * m.cos(2 * m.pi * i / 48), hy + dd / 2 * m.sin(2 * m.pi * i / 48)) for i in range(48)], True))
        cl += clear_loops(patch, [pad])
        sqs.append(sq)
    mat = {"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}
    refs = lambda: [model.new_layer("L0", "BLANK_REF", 0, "line", 0, 1000, 30, 200, 1, output=False, shapes=[model.polyline(BLANK, True)])]
    a = refs() + [model.new_layer("L1", "HOLES", 1, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=ha),
                  model.new_layer("L2", "CLEAR", 2, "fill", 75, 1500, 40, 200, 3, fill=fill(3), shapes=cl)]
    model.save(model.new_job("fr4-dial-5a-field", a, notes="Field map 5a: holes Ø0.9 (4 x 70 %) and clear (3 x 75 %) at 18 places, "
               "x ±46/56/66, y -18/0/+18 (the gambiarra's reach). Once. Then 5b.", material=mat), HERE / "fr4-dial-5a-field.raio")
    sq_layers = lambda k: refs() + [model.new_layer(f"L{i + 1}", f"S{i + 1:02d}", i + 1, "line", 100, 400, 40, 200, k,
                                                    wobble={"size_mm": 0.15, "step_mm": 0.04}, shapes=[model.polyline(q, True)])
                                    for i, q in enumerate(sqs)]
    model.save(model.new_job("fr4-dial-5b-field", sq_layers(4), notes="Field map 5b: the 18 squares cut 4 x 100 %, w0.15 "
               "(the centre releases on 5). Once, without moving the blank. Then 5c.", material=mat), HERE / "fr4-dial-5b-field.raio")
    model.save(model.new_job("fr4-dial-5c-field", sq_layers(1), notes="Field map 5c: ONE pass on every square still in. Fire, "
               "say which fell (numbers on the map), fire again; fallen ones are taken out.", material=mat), HERE / "fr4-dial-5c-field.raio")
    print("wrote 5a, 5b, 5c")


def coupon6():
    """Direction test (Edson 08:23): three pieces cut with the v2 cutout exactly as `raio board` does it (line 0.105 outside,
    part-depth tabs), so each should measure its drawn size both ways. A long one lying along x, one along y, a square.
    Each carries its mark cleared in the copper: a corner triangle (where it sat: the triangle's corner is the piece's
    top-left in the drawing) and 1 / 2 / 3 dots (which one). Clean copper at y 34..48, x -30..10."""
    import sys as _s
    _s.path.insert(0, str(HERE.parents[1]))
    from job.board import tabbed
    pieces = [("R1 14 x 5, long along x", rect(-30, 38, -16, 43)),
              ("R2 5 x 14, long along y", rect(-10, 34, -5, 48)),
              ("R3 10 x 10", rect(0, 36, 10, 46))]
    from shapely.geometry import Polygon
    marks, tabs, cuts = [], [], []
    for n, (_, r) in enumerate(pieces, 1):
        x0, y0 = r[0]; x1, y1 = r[2]
        marks.append(model.polyline([(x0 + 0.6, y1 - 0.6), (x0 + 2.4, y1 - 0.6), (x0 + 0.6, y1 - 2.4)], True))
        for k in range(n):                                   # dots, along the bottom edge from the left
            cx, cy = x0 + 1.2 + k * 1.3, y0 + 1.1
            marks.append(model.polyline(rect(cx - 0.4, cy - 0.4, cx + 0.4, cy + 0.4), True))
        ring = [tuple(c) for c in list(Polygon(r).buffer(0.105, join_style=2, mitre_limit=4).exterior.coords)[:-1]]
        runs, _, spans = tabbed(ring, 2, 1.0 + 0.21)
        cuts += [model.polyline(q, False) for q in runs]
        tabs += [model.polyline(q, False) for q in spans]
    layers = [model.new_layer("L0", "BLANK_REF", 0, "line", 0, 1000, 30, 200, 1, output=False, shapes=[model.polyline(BLANK, True)]),
              model.new_layer("L1", "MARKS", 1, "fill", 75, 1500, 40, 200, 3, fill=fill(3), shapes=marks),
              model.new_layer("L2", "TABS", 2, "line", 100, 400, 40, 200, 3, wobble={"size_mm": 0.15, "step_mm": 0.04}, shapes=tabs),
              model.new_layer("L3", "CUTOUT", 3, "line", 100, 400, 40, 200, 5, wobble={"size_mm": 0.15, "step_mm": 0.04}, shapes=cuts)]
    notes = ("Dial coupon 6 · direction test (Edson 08:23). Three pieces, v2 cutout as raio board cuts it (line 0.105 outside, 2 "
             "part-depth tabs): R1 14 x 5 (long along x, 1 dot), R2 5 x 14 (long along y, 2 dots), R3 10 x 10 (3 dots). The cleared "
             "triangle marks each piece's top-left corner in the drawing. Measure each W x H, away from the tabs, triangle at "
             "top-left as you see it on the bed. Clean copper at y 34..48, x -30..10.")
    model.save(model.new_job("fr4-dial-6-direction", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-6-direction.raio")
    print("wrote fr4-dial-6-direction.raio")


def coupon7():
    """Slant scale (Edson 10:35: the gambiarra's off-centre holes, stretched by the full lens model, take the leg very loose).
    Ø1.0 finished (most of the board's holes) at five places on the strip above where the board sat (y 21..31): x 0 (r ~26),
    ±40 (r ~48), ±58 (r ~64). At each place five holes stacked along y, stretched toward the centre by 0, 1/4, 1/2, 3/4, 1 of
    1.6·tan(r/210). A cleared square beside the 0 hole marks where to start counting. Holes only, 4 x 70 %, no cutout.
    Edson pushes a 0.64 header leg in each: which number takes it snug and upright, per place."""
    from shapely.geometry import LineString
    import math as m
    ha, hb, marks, ref = [], [], [], []
    FR, D, KERF = (0, 0.25, 0.5, 0.75, 1.0), 1.0, 0.24
    for sx in (-58, -40, 0, 40, 58):
        for k, f in enumerate(FR):
            x, y = float(sx), 21.0 + k * 2.54
            r = m.hypot(x, y); dl = f * 1.6 * m.tan(r / 210)
            ux, uy = x / r, y / r
            g = LineString([(x, y), (x - ux * max(dl, 1e-4), y - uy * max(dl, 1e-4))]).buffer((D - KERF) / 2, quad_segs=24)
            (ha if k % 2 == 0 else hb).append(model.polyline([tuple(c) for c in list(g.exterior.coords)[:-1]], True))
        marks.append(model.polyline(rect(sx + 1.6, 20.3, sx + 3.0, 21.7), True))
    area = rect(-62, 18.8, 62, 33.5)
    layers = [model.new_layer("L0", "COUPON_REF", 0, "line", 0, 1000, 30, 200, 1, output=False, shapes=[model.polyline(area, True)]),
              model.new_layer("L1", "HOLES_A", 1, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=ha),
              model.new_layer("L2", "HOLES_B", 2, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=hb),
              model.new_layer("L3", "MARKS", 3, "fill", 75, 1500, 40, 200, 3, fill=fill(3), shapes=marks)]
    notes = ("Dial coupon 7 · slant scale (Edson 10:35, edge holes loose). Ø1.0 holes at x -58/-40/0/+40/+58, y 21..31: five per "
             "place, stretched toward the centre by 0, 1/4, 1/2, 3/4, 1 of the lens model, hole 1 beside the cleared square. "
             "Frame first: the red must sit on copper (y 18.8..33.5, x ±62). Push a 0.64 header leg: best number per place.")
    model.save(model.new_job("fr4-dial-7-slant", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-7-slant.raio")
    print("wrote fr4-dial-7-slant.raio")


def coupon8():
    """Snug (Edson 11:13 on coupon 7: "much better ... straight ... snug but a little bit loose, can be a little more snuggy").
    The same five places, mirrored onto the strip below the board (y -21..-26): at each a 3 x 3 grid of the board's Ø1.0
    hole. Columns (going +x) = drawn 0.76 / 0.72 / 0.68 (kerf 0.24 / 0.28 / 0.32); rows (going away from the centre,
    -y) = stretch 1/4, 1/2, 3/4 of the lens model. A cleared square sits left of column 1, row 1."""
    from shapely.geometry import LineString
    import math as m
    ha, hb, marks = [], [], []
    DRAWN, FR = (0.76, 0.72, 0.68), (0.25, 0.5, 0.75)
    for sx in (-58, -40, 0, 40, 58):
        for c, dr in enumerate(DRAWN):
            for k, f in enumerate(FR):
                x, y = sx + c * 2.54, -21.0 - k * 2.54
                r = m.hypot(x, y); dl = f * 1.6 * m.tan(r / 210); ux, uy = x / r, y / r
                g = LineString([(x, y), (x - ux * dl, y - uy * dl)]).buffer(dr / 2, quad_segs=24)
                (ha if (c + k) % 2 == 0 else hb).append(model.polyline([tuple(q) for q in list(g.exterior.coords)[:-1]], True))
        marks.append(model.polyline(rect(sx - 3.0, -21.7, sx - 1.6, -20.3), True))
    area = rect(-62, -28.5, 64, -18.8)
    layers = [model.new_layer("L0", "COUPON_REF", 0, "line", 0, 1000, 30, 200, 1, output=False, shapes=[model.polyline(area, True)]),
              model.new_layer("L1", "HOLES_A", 1, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=ha),
              model.new_layer("L2", "HOLES_B", 2, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=hb),
              model.new_layer("L3", "MARKS", 3, "fill", 75, 1500, 40, 200, 3, fill=fill(3), shapes=marks)]
    notes = ("Dial coupon 8 · snug (Edson 11:13). Five places x -58/-40/0/+40/+58 on the strip below the board, y -21..-26. "
             "Each a 3 x 3 grid of Ø1.0: columns from the cleared square = drawn 0.76 / 0.72 / 0.68, rows from the square = "
             "stretch 1/4, 1/2, 3/4. Frame first (y -28.5..-18.8, x -62..64). Best column + row per place, header leg.")
    model.save(model.new_job("fr4-dial-8-snug", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-8-snug.raio")
    print("wrote fr4-dial-8-snug.raio")


def coupon9():
    """Snugger (Edson 12:33 on coupon 8: "the third column is much better ... all straight ... even a little snuggier").
    Stretch held at 1/2 (every row of 8 went in straight). The same five places on a strip further out, y +35: at each a row
    of Ø1.0 going +x from a cleared square, drawn 0.68 (coupon 8's column 3, the reference) / 0.64 / 0.60 / 0.56."""
    from shapely.geometry import LineString
    import math as m
    ha, hb, marks = [], [], []
    DRAWN = (0.68, 0.64, 0.60, 0.56)
    for sx in (-58, -40, 0, 40, 58):
        for c, dr in enumerate(DRAWN):
            x, y = sx + c * 2.54, 35.0
            r = m.hypot(x, y); dl = 0.5 * 1.6 * m.tan(r / 210); ux, uy = x / r, y / r
            g = LineString([(x, y), (x - ux * dl, y - uy * dl)]).buffer(dr / 2, quad_segs=24)
            (ha if c % 2 == 0 else hb).append(model.polyline([tuple(q) for q in list(g.exterior.coords)[:-1]], True))
        marks.append(model.polyline(rect(sx - 3.0, 34.3, sx - 1.6, 35.7), True))
    area = rect(-62, 32.5, 67, 37.5)
    layers = [model.new_layer("L0", "COUPON_REF", 0, "line", 0, 1000, 30, 200, 1, output=False, shapes=[model.polyline(area, True)]),
              model.new_layer("L1", "HOLES_A", 1, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=ha),
              model.new_layer("L2", "HOLES_B", 2, "line", 70, 400, 40, 200, 4, wobble={"size_mm": 0.10, "step_mm": 0.02}, shapes=hb),
              model.new_layer("L3", "MARKS", 3, "fill", 75, 1500, 40, 200, 3, fill=fill(3), shapes=marks)]
    notes = ("Dial coupon 9 · snugger (Edson 12:33). Five places x -58/-40/0/+40/+58 at y +35, stretch 1/2. Each a row of four Ø1.0 "
             "from the cleared square: drawn 0.68 (coupon 8 col 3) / 0.64 / 0.60 / 0.56. Frame first (y 32.5..37.5, x -62..67).")
    model.save(model.new_job("fr4-dial-9-snugger", layers, notes=notes,
                             material={"name": "Qimoo FR4 1.6 mm, 35 um Cu, single-sided", "thickness_mm": 1.6}),
               HERE / "fr4-dial-9-snugger.raio")
    print("wrote fr4-dial-9-snugger.raio")


if __name__ == "__main__":
    {"1": coupon1, "1b": coupon1b, "2": coupon2, "3": coupon3, "3b": coupon3b, "5": coupon5, "6": coupon6, "7": coupon7, "8": coupon8, "9": coupon9}[(sys.argv[1:] or ["1"])[0]]()
