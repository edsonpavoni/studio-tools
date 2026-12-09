"""v5.21 · hub cap: ONE wire cap per board end (Edson 2026-11-03 23:21 via Trilha), under the copper-UP board (+7).
Footprint = Trilha 23:27 (pitch 3.2 so a 0.3 trace passes between rings): RIGHT hub, board-local (left = x mirrored):
  OUTER row x 46.7, 7 holes y -9.6..+9.6 (step 3.2), wires exit +x (to the motor)
  INNER row x 43.7, 8 holes y -11.2..+11.2 (step 3.2, staggered 1.6), wires exit -x (links, under the board)
  pegs Ø1.7 in unplated holes at (45.2, +-13.9); body x 42.5..48.7, y +-15.6, 2.8 below the board's underside.
The wires come in under the board, flat in a groove each, and turn up into their hole (soldered on the top copper).
Holding: the wire-cone idea turned 90 deg. Each end carries its peg on a block hung from a short end beam (span 3.0,
0.6 thick: the tested cap's 2.9 x 0.63); at rest the peg sits 0.25 further out (|y| 14.15) than its hole, so you squeeze the
two ends, push the pegs in, let go, and each peg presses on its hole's outer wall. Peg Ø1.7, through the 1.6 FR4 + 0.8.
Frame: board-local x/y, z 0 = board underside, cap below (z -2.8..0), pegs up. Print: the flat back on the bed, the
grooved board face and the pegs up (no bridges, pegs printed upright).
Run: ~/.venvs/cravado/bin/python make_hubcap_v521.py   (writes hubcap-right.stl, hubcap-left.stl, hubcap-print.stl)"""
from build123d import *
import os
HERE = os.path.dirname(os.path.abspath(__file__))
A = (Align.CENTER, Align.CENTER, Align.MIN)
X0, X1, YH, BH = 42.5, 48.7, 15.6, 2.8
XI, XO, PITCH = 43.7, 46.7, 3.2
YI = [-11.2 + PITCH * i for i in range(8)]
YO = [-9.6 + PITCH * i for i in range(7)]
PEG_X, PEG_Y, PEG_D, PEG_OUT, T, PEG_LEN = 45.2, 13.9, 1.7, 0.40, 1.6, 0.8   # 0.40 = variant A, Edson 11-04 07:33 "A is the best" (was 0.25)
GROOVE_W, GROOVE_D, RECESS_D, RECESS_H = 1.3, 1.3, 2.6, 1.6   # recess r 1.3 breaks out of the inner edge (r 1.2 was tangent)
BEAM_T, SLOT = 0.6, 0.5
BLK_X0, BLK_X1 = 44.2, 46.2                     # the peg block; side slots 0.5 to the rails at 43.7 / 46.7

def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=A)

def hub(peg_out=PEG_OUT, barb=0.0):
    c = Pos((X0 + X1) / 2, 0, -BH) * extrude(RectangleRounded(X1 - X0, 2 * YH, 1.0), BH)
    for y in YI:                                  # inner: groove to the -x edge
        c -= box(X0 - 0.1, XI, y - GROOVE_W / 2, y + GROOVE_W / 2, -GROOVE_D, 0.1)
        c -= Pos(XI, y, -RECESS_H) * Cylinder(RECESS_D / 2, RECESS_H + 0.1, align=A)
    for y in YO:                                  # outer: groove to the +x edge
        c -= box(XO, X1 + 0.1, y - GROOVE_W / 2, y + GROOVE_W / 2, -GROOVE_D, 0.1)
        c -= Pos(XO, y, -RECESS_H) * Cylinder(RECESS_D / 2, RECESS_H + 0.1, align=A)
    for s in (-1, 1):                             # spring ends
        yb = YH - BEAM_T                          # beam inner face (|y| 15.0)
        ys0, ys1 = 12.6, 12.6 + SLOT              # slot between body and block
        def Y(a, b): return (min(s * a, s * b), max(s * a, s * b))
        c -= box(BLK_X0 - SLOT, BLK_X1 + SLOT, *Y(ys0, ys1), -BH - 0.1, 0.1)        # cross slot
        c -= box(BLK_X0 - SLOT, BLK_X0, *Y(ys0, yb), -BH - 0.1, 0.1)                 # side slots
        c -= box(BLK_X1, BLK_X1 + SLOT, *Y(ys0, yb), -BH - 0.1, 0.1)
        py = s * (PEG_Y + peg_out)
        c += Pos(PEG_X, py, -0.2) * Cylinder(PEG_D / 2, T + PEG_LEN - 0.3 + 0.2, align=A)
        c += Pos(PEG_X, py, T + PEG_LEN - 0.3) * Cone(PEG_D / 2, PEG_D / 2 - 0.35, 0.3, align=A)
        if barb:                                  # a lip on the peg's OUTER side, just above the board's top face: ramp up
            lip = Pos(PEG_X, py, T + 0.05) * Cone(PEG_D / 2 + barb, PEG_D / 2, 0.4, align=A)   # going in, flat face hooks the top
            c += lip & box(PEG_X - 1.5, PEG_X + 1.5, *((py, py + 1.5) if s > 0 else (py - 1.5, py)), T, T + 0.6)
    return c

if __name__ == "__main__":
    r = hub()
    export_stl(r, tolerance=0.01, angular_tolerance=0.1, file_path=os.path.join(HERE, "hubcap-right.stl"))
    export_stl(mirror(r, Plane.YZ), tolerance=0.01, angular_tolerance=0.1, file_path=os.path.join(HERE, "hubcap-left.stl"))
    p = Pos(-(X0 + X1) / 2, 0, BH) * r           # print: the flat back on the bed, pegs up
    export_stl(p, tolerance=0.01, angular_tolerance=0.1, file_path=os.path.join(HERE, "hubcap-print.stl"))
    # firmer variants (Edson 11-04 06:18: "it could be a little more firm"): A = preload 0.40, B = preload 0.40 + 0.18 barb
    for tag, kw in (("A", dict(peg_out=0.40)), ("B", dict(peg_out=0.40, barb=0.18))):
        v = Pos(-(X0 + X1) / 2, 0, BH) * hub(**kw)
        export_stl(v, tolerance=0.01, angular_tolerance=0.1, file_path=os.path.join(HERE, f"hubcap-print-{tag}.stl"))
    bb = r.bounding_box(); print("hub right", round(bb.min.X, 2), round(bb.max.X, 2), round(bb.min.Y, 2), round(bb.max.Y, 2), round(bb.min.Z, 2), round(bb.max.Z, 2), "vol", round(r.volume, 1))
