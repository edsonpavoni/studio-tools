"""Free-angle rotation (2026-11-05): a part may turn by ANY angle. At multiples of 90 nothing differs from the
quarter-turn geometry (no tilt keys appear); at other angles positions turn by the real trigonometry and a rect /
pill pad carries its tilt (trilha_rot -> extract() rot, pad_w0/pad_h0 true size, pad_w/pad_h the bounding box),
a rect keep-out becomes a polygon, verify measures the tilted copper, the DSN draws it as a polygon, the
converter's copper shape carries the angle. Fixture: mixed.circuit.json (R1 two 0.8 x 1.0 rect pads at (-1,5),(1,5))."""

import json
import math
import re
import unittest

import common
import circuitgeom
import fastghost
import netmap
import verify

setUpModule = common.quiet


def load():
    return json.load(open(common.MIXED))


def pad(cj, name):
    return next(e for e in cj if e.get("pcb_smtpad_id") == name)


class Netmap(unittest.TestCase):
    def test_37_turns_positions_and_tilts_pads(self):
        cj = load()
        netmap.apply_moves(cj, {"R1": [0, 0, 37]})
        p = pad(cj, "pad_R1_1")                                   # design (-1, 5) about (0, 5)
        t = math.radians(37)
        self.assertAlmostEqual(p["x"], -math.cos(t), 6)
        self.assertAlmostEqual(p["y"], 5 - math.sin(t), 6)
        self.assertEqual((p["width"], p["height"]), (0.8, 1.0))   # its own size; the tilt rides along
        self.assertAlmostEqual(p["trilha_rot"], 37, 6)
        c = next(e for e in cj if e.get("pcb_component_id") == "pc_R1")
        self.assertEqual(c["rotation"], 37)

    def test_90_has_no_tilt_key(self):
        cj = load()
        netmap.apply_moves(cj, {"R1": [0, 0, 90]})
        p = pad(cj, "pad_R1_1")
        self.assertNotIn("trilha_rot", p)
        self.assertEqual((p["width"], p["height"]), (1.0, 0.8))

    def test_100_is_a_quarter_plus_ten(self):
        cj = load()
        netmap.apply_moves(cj, {"R1": [0, 0, 100]})
        p = pad(cj, "pad_R1_1")
        self.assertEqual((p["width"], p["height"]), (1.0, 0.8))   # swapped at the quarter
        self.assertAlmostEqual(p["trilha_rot"], 10, 6)

    def test_extract_round_trip(self):
        x0 = netmap.extract(common.MIXED)
        x90 = netmap.extract(common.MIXED, moves={"R1": [0, 0, 90]})
        self.assertTrue(all("rot" not in p for p in x90["pads"]))
        x37 = netmap.extract(common.MIXED, moves={"R1": [0, 0, 37]})
        r1 = [p for p in x37["pads"] if p["name"].startswith("R1.")]
        self.assertEqual(len(r1), 2)
        t = math.radians(37)
        for p in r1:
            self.assertAlmostEqual(p["rot"], 37, 4)
            self.assertEqual((p["pad_w0"], p["pad_h0"]), (0.8, 1.0))
            self.assertAlmostEqual(p["pad_w"], round(0.8 * math.cos(t) + 1.0 * math.sin(t), 2), 2)
            self.assertAlmostEqual(p["pad_h"], round(0.8 * math.sin(t) + 1.0 * math.cos(t), 2), 2)
        # the other parts did not change
        others0 = [(p["x"], p["y"]) for p in x0["pads"] if not p["name"].startswith("R1.")]
        others37 = [(p["x"], p["y"]) for p in x37["pads"] if not p["name"].startswith("R1.")]
        self.assertEqual(others0, others37)

    def test_keepout_tilts_into_a_polygon(self):
        x = netmap.extract(common.MIXED, moves={"U1": [0, 0, 37]})
        k = next(k for k in x["keepouts"] if k.get("owner") == "U1")
        self.assertEqual(len(k["poly"]), 4)
        cx = sum(q[0] for q in k["poly"]) / 4
        cy = sum(q[1] for q in k["poly"]) / 4
        self.assertAlmostEqual(cx, k["x"], 3)
        self.assertAlmostEqual(cy, k["y"], 3)
        # side lengths are the keep-out's own 3 x 1.5
        d = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
        self.assertAlmostEqual(d(k["poly"][0], k["poly"][1]), 3, 3)
        self.assertAlmostEqual(d(k["poly"][1], k["poly"][2]), 1.5, 3)


class Verify(unittest.TestCase):
    def test_stroke_measured_against_the_tilted_copper(self):
        # a 2 x 1 pad tilted 45° at the origin: its corner reaches 1.06 along the diagonal; a stroke's end at (1.2, 0)
        # is 0.2 mm off the +x tip (bounding box says it is inside)
        pad_ = {"x": 0.0, "y": 0.0, "d": 2.0, "shape": "rect", "pad_w": 2.1213, "pad_h": 2.1213,
                "rot": 45.0, "pad_w0": 2.0, "pad_h0": 1.0}
        stroke = {"pts": [(1.2, -0.3), (1.2, 0.3)], "w": 0.0}
        s = verify._stroke_pad_surf(stroke, pad_)
        self.assertGreater(s, 0.0)                              # a gap, as the tilted copper has it
        straight = dict(pad_, rot=0.0, pad_w=2.0, pad_h=1.0)
        self.assertAlmostEqual(verify._stroke_pad_surf({"pts": [(1.2, -0.1), (1.2, 0.1)], "w": 0.0}, straight), 0.2, 6)


class Dsn(unittest.TestCase):
    def test_tilted_rect_pad_is_a_polygon_padstack(self):
        m = fastghost.board_model(common.MIXED, {"moves": {"R1": [0, 0, 37]}})
        dsn, _ = fastghost.to_dsn(m, 1)
        stacks = [l for l in dsn.splitlines() if l.strip().startswith("(padstack") and "polygon" in l]
        self.assertTrue(stacks and "r37" in stacks[0])
        # at 90° there is no polygon pad
        m90 = fastghost.board_model(common.MIXED, {"moves": {"R1": [0, 0, 90]}})
        dsn90, _ = fastghost.to_dsn(m90, 1)
        self.assertNotIn("(polygon", "\n".join(l for l in dsn90.splitlines() if l.strip().startswith("(padstack")))


class Converter(unittest.TestCase):
    def test_copper_shape_carries_the_angle(self):
        cj = load()
        netmap.apply_moves(cj, {"R1": [0, 0, 37]})
        r = [s for s in circuitgeom.copper_shapes(cj) if s[0] == "rect" and abs(s[2] - 5) < 1.5 and len(s) > 5]
        self.assertEqual(len(r), 2)
        self.assertAlmostEqual(r[0][5], 37, 4)
        cj90 = load()
        netmap.apply_moves(cj90, {"R1": [0, 0, 90]})
        self.assertTrue(all(len(s) == 5 for s in circuitgeom.copper_shapes(cj90) if s[0] == "rect"))


if __name__ == "__main__":
    unittest.main()
