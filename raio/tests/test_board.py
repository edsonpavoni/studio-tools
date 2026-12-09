#!/usr/bin/env python3
"""raio · tests/test_board.py — the trilha → raio board route (job/board.py, BOARD-PROTOCOL.md), 2026-11-05.
Reads the real recipe (recipes/fr4-1.6-cu35-1s.json); never opens the laser, never writes the board page.

    ~/.venvs/raio/bin/python -m unittest studio/raio/tests/test_board.py -v
"""
import json, math, os, sys, unittest
from pathlib import Path

os.environ["RAIO_NO_USB"] = "1"
RAIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIO))

from job import board  # noqa: E402

RC = board.recipe("fr4-1.6-cu35-1s")


def rect(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def job(**kw):
    """A small valid board: 30 x 20 centred on (15, 10), two pads joined by a trace, three holes."""
    b = {"board": 1, "name": "t", "material": "fr4-1.6-cu35-1s", "face_up": "copper", "outline": rect(0, 0, 30, 20),
         "holes": [{"x": 5, "y": 10, "d": 1.0, "ref": "A"}, {"x": 7.54, "y": 10, "d": 0.9, "ref": "B"},
                   {"x": 25, "y": 10, "d": 1.0, "ref": "C"}],
         "copper_keep": [[[3.5, 8.5], [9, 8.5], [9, 9.8], [23.5, 9.8], [23.5, 8.5], [26.5, 8.5], [26.5, 11.5], [23.5, 11.5],
                          [23.5, 10.2], [9, 10.2], [9, 11.5], [3.5, 11.5]]],
         "clear": "full", "rules": {"min_trace": 0.4}}
    b.update(kw)
    b["stamp"] = kw.get("stamp", {"hash": board.stamp_of(b), "verify": "1/1 nets"})
    return b


def layer(j, name):
    return next(L for L in j["layers"] if L["name"] == name)


def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


class Board(unittest.TestCase):
    def test_accepts_and_orders_the_layers(self):
        j, r = board.build(job())
        self.assertEqual(r["status"], "accepted", r["reasons"])
        out = [L["name"] for L in j["layers"] if L["output"]]
        self.assertEqual(out[-2:], ["TABS", "CUTOUT"])
        self.assertIn("CLEAR", out)
        self.assertLess(out.index("CLEAR"), out.index("TABS"))
        self.assertTrue(all(n.startswith("HOLES") for n in out[:out.index("CLEAR")]))

    def test_refusals(self):
        b = job(); b.pop("stamp")
        self.assertIn("stamp", board.build(b)[1]["reasons"][0])
        b = job(holes=[{"x": 5, "y": 10, "d": 0.8, "ref": "S"}])
        self.assertTrue(any("floor" in x for x in board.build(b)[1]["reasons"]))
        b = job(copper_keep=[rect(2, 2, 6, 6), rect(6.2, 2, 9, 6)])       # 0.2 apart < 2 x 0.05 + 0.171
        self.assertTrue(any("gap" in x for x in board.build(b)[1]["reasons"]))
        self.assertEqual(board.build(job(material="nope"))[1]["status"], "refused")

    def test_coupon_may_go_below_the_floor(self):
        j, r = board.build(job(coupon=True, holes=[{"x": 5, "y": 10, "d": 0.8, "ref": "S"}]))
        self.assertEqual(r["status"], "accepted")

    def test_hole_kerf_and_centre_hole_is_round(self):
        j, r = board.build(job(holes=[{"x": 15, "y": 10, "d": 1.2, "ref": "M"}]))   # the board's centre = the field's
        h = r["compensated"]["holes"][0]
        self.assertAlmostEqual(h["drawn"], 1.2 - RC["compensation"]["hole_kerf_d_mm"])
        self.assertNotIn("tilt_mm", h)

    def test_leg_hole_has_its_own_fit(self):
        for d, k in RC["compensation"].get("hole_fit_kerf_mm", []):
            r = board.build(job(holes=[{"x": 15, "y": 10, "d": d, "ref": "L"}]))[1]
            self.assertAlmostEqual(r["compensated"]["holes"][0]["drawn"], round(d - k, 3))

    def test_off_centre_holes_stretch_toward_the_centre(self):
        b = job(outline=rect(-70, -18, 70, 18), copper_keep=[], origin="field",
                holes=[{"x": 66, "y": 0, "d": 0.9, "ref": "E"}, {"x": 20, "y": 0, "d": 0.9, "ref": "N"}])
        j, r = board.build(b)
        e, n = r["compensated"]["holes"]
        t, f = RC["tilt"]["thickness_mm"], RC["tilt"]["f_mm"]
        self.assertAlmostEqual(e["tilt_mm"], RC["tilt"].get("scale", 1.0) * t * math.tan(66 / f), places=3)
        self.assertAlmostEqual(n["tilt_mm"], RC["tilt"].get("scale", 1.0) * t * math.tan(20 / f), places=3)
        self.assertEqual(e["toward_centre"], [-1.0, 0.0])
        shape = next(s for L in j["layers"] if L["name"].startswith("HOLES") for s in L["shapes"] if max(p[0] for p in s["pts"]) > 60)
        xs = [p[0] for p in shape["pts"]]
        self.assertAlmostEqual(max(xs) - min(xs), e["drawn"] + e["tilt_mm"], places=2)   # a stadium, longer by the slant
        self.assertAlmostEqual(max(xs), 66 + e["drawn"] / 2, places=2)                     # the outer end stays where drawn

    def test_slanted_pad_grows_toward_the_centre_and_keeps_its_ring(self):
        pad = rect(65.1, -0.9, 66.9, 0.9)                                         # a 1.8 pad around a Ø0.9 hole at x 66
        near = rect(62.0, -0.9, 63.3, 0.9)                                        # another net just inside of it
        b = job(outline=rect(-70, -18, 70, 18), origin="field", copper_keep=[pad, near],
                holes=[{"x": 66, "y": 0, "d": 0.9, "ref": "E", "kind": "plated"}])
        j, r = board.build(b)
        h = r["compensated"]["holes"][0]
        self.assertAlmostEqual(h["pad_grown_mm"], h["tilt_mm"] + RC["pad_grow"]["margin_mm"], places=3)
        self.assertGreaterEqual(h["ring_min_mm"], 0.2)
        # the cleared copper no longer reaches the pad's inner side: the pad now extends toward x = 66 - 0.9 - grow
        clear = [p for s in layer(j, "CLEAR")["shapes"] for p in s["pts"] if abs(p[1]) < 0.5 and 63.5 < p[0] < 65.1]
        self.assertFalse(any(64.6 < p[0] < 65.0 for p in clear))
        b2 = job(outline=rect(-70, -18, 70, 18), origin="field", copper_keep=[pad],
                 holes=[{"x": 66, "y": 0, "d": 0.9, "ref": "M", "kind": "mount"}])
        self.assertNotIn("pad_grown_mm", board.build(b2)[1]["compensated"]["holes"][0])   # only plated holes

    def test_outline_offset_and_tabs(self):
        j, r = board.build(job())
        ck = RC["compensation"]["outline_kerf_half_mm"]
        tb = RC["tabs"]
        self.assertEqual(r["compensated"]["outline_offset"], ck)
        self.assertEqual(r["tabs"]["count"], tb["count_short"])                      # 30 mm < long_mm
        self.assertEqual(r["tabs"]["passes"], round(layer(j, "CUTOUT")["passes"] * tb["depth_frac"]))
        runs = [s["pts"] for s in layer(j, "CUTOUT")["shapes"]]
        spans = [s["pts"] for s in layer(j, "TABS")["shapes"]]
        ring = 2 * (30 + 2 * ck) + 2 * (20 + 2 * ck)
        gap = tb["width_mm"] + 2 * ck
        self.assertAlmostEqual(sum(map(length, runs)), ring - len(spans) * gap, places=3)
        self.assertAlmostEqual(sum(map(length, spans)), len(spans) * gap, places=3)
        xs = [p[0] for q in runs for p in q]
        self.assertAlmostEqual(max(xs) - min(xs), 30 + 2 * ck, places=3)

    def test_long_board_gets_four_tabs_and_tabs_can_be_off(self):
        b = job(outline=rect(0, 0, 100, 30), copper_keep=[], holes=[])
        self.assertEqual(board.build(b)[1]["tabs"]["count"], RC["tabs"]["count_long"])
        j, r = board.build(job(tabs=False))
        self.assertNotIn("tabs", r)
        self.assertEqual(len(layer(j, "CUTOUT")["shapes"]), 1)
        self.assertTrue(layer(j, "CUTOUT")["shapes"][0]["closed"])

    def test_tabbed_traces_the_ring_once(self):
        ring = [(0, 0), (40, 0), (40, 12), (0, 12)]
        for count in (2, 4):
            runs, where, spans = board.tabbed(ring, count, 1.2)
            self.assertEqual(len(runs), count)
            self.assertAlmostEqual(sum(map(length, runs)) + sum(map(length, spans)), 104, places=6)
            self.assertTrue(all(abs(y) < 1e-9 or abs(y - 12) < 1e-9 for _, y in where))   # on the two long edges

    def test_islands_are_cleared(self):
        outer = rect(5, 5, 15, 15)
        j, r = board.build(job(copper_keep=[outer], copper_keep_holes=[rect(8, 8, 12, 12)], holes=[]))
        clear = layer(j, "CLEAR")["shapes"]
        inside = [s for s in clear if all(-7 < p[0] < 7 and -7 < p[1] < 7 for p in s["pts"])]
        self.assertTrue(inside, "the island inside the copper region is in the clear")

    def test_recipe_file_is_whole(self):
        for k in ("compensation", "steps", "tabs", "tilt", "floors", "envelope"):
            self.assertIn(k, RC)
        self.assertEqual({s["name"] for s in RC["steps"]}, {"HOLES_A", "HOLES_B", "CLEAR", "CUTOUT"})
        json.dumps(RC)


if __name__ == "__main__":
    unittest.main()
