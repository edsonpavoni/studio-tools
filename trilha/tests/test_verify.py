"""verify: check (complete / incomplete / short / gap, the plane), check_smd (each of
its five codes fires on a built case and not on a clean one), check_board."""

import unittest

import common
import netmap
import verify

setUpModule = common.quiet

W = 0.4      # under 0.6 x R1's 0.8 mm narrow side, so the clean drawing has no neck


def st(*pts, w=W):
    return {"pts": [list(p) for p in pts], "w": w}


# the clean drawing on fixtures/mixed.circuit.json: NET_1 round the left, GND round the
# right with a spur into U1.pin1 under its keep-out
NET1 = st((-1, 5), (-4, 5), (-4, -5), (-1.27, -5))
GND = st((1, 5), (4, 5), (4, -5), (1.27, -5))
GND_U1 = st((4, 0), (7, 0))
CLEAN = [NET1, GND, GND_U1]


def mixed(**kw):
    return netmap.extract(common.MIXED, **kw)


class Check(unittest.TestCase):
    def test_complete(self):
        v = verify.check(mixed(), CLEAN)
        self.assertTrue(v["complete"], v)
        self.assertEqual((v["incomplete"], v["shorts"], v["gaps"]), ([], [], []))
        self.assertEqual(v["stroke_nets"], ["NET_1", "GND", "GND"])

    def test_incomplete(self):
        v = verify.check(mixed(), [NET1, GND])          # U1.pin1 not reached
        self.assertFalse(v["complete"])
        self.assertEqual(v["incomplete"], ["GND"])

    def test_plane_is_not_drawn(self):
        bd = mixed()
        bd["pour_net"] = "GND"
        v = verify.check(bd, [NET1])
        self.assertTrue(v["complete"], v)

    def test_short(self):
        v = verify.check(mixed(), CLEAN + [st((-1, 5), (1, 5))])
        self.assertFalse(v["complete"])
        self.assertEqual(v["shorts"], [["GND", "NET_1"]])

    def test_gap(self):
        # NET_1's left run moved to pass 0.1 mm from GND's J1.pin2 ring (r 0.8 at 1.27,-5)
        near = st((-1.27, -5), (-1.27, -3.9), (1.27, -3.9))   # edge 0.2 above, ring top -4.2
        v = verify.check(mixed(), [st((-1, 5), (-4, 5), (-4, -5), (-1.27, -5)), near, GND, GND_U1])
        self.assertTrue(v["gaps"], v)
        self.assertTrue(any("J1.pin2" in g for g in v["gaps"]))


def pad(name, x, y, w, h, net, smd=True, shape="rect"):
    return {"x": x, "y": y, "d": max(w, h), "shape": shape, "name": name, "net": net,
            "smd": smd, "comp": name.split(".")[0], "pad_w": w, "pad_h": h}


def comp(name, ftype="simple_chip", kind="smd", face="copper", x=0, y=0):
    return {"name": name, "ftype": ftype, "kind": kind, "face": face, "x": x, "y": y, "w": 2, "h": 2}


def codes(board, strokes=()):
    return sorted((x["level"], x["code"]) for x in verify.check_smd(board, list(strokes)))


class CheckSmd(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(codes(mixed(), CLEAN), [])

    def test_pitch_fail_and_warn(self):
        fail = {"pads": [pad("U1.1", 0, 0, 0.5, 0.5, "A"), pad("U1.2", 0.6, 0, 0.5, 0.5, "B")],
                "comps": [comp("U1")]}               # 0.10 mm apart
        self.assertEqual(codes(fail), [("FAIL", "pitch")])      # one row per part
        warn = {"pads": [pad("U1.1", 0, 0, 0.5, 0.5, "A"), pad("U1.2", 0.75, 0, 0.5, 0.5, "B")],
                "comps": [comp("U1")]}               # 0.25: under the proven 0.30
        self.assertEqual(codes(warn), [("WARN", "pitch")])

    def test_pitch_round_pads_are_circles(self):
        # diagonal round pads 0.25 apart edge to edge: their bounding rects are 0.07
        # apart, which used to read as a FAIL and refuse the file
        r = 0.5
        g = (2 * r + 0.25) / 2 ** 0.5               # centres on the diagonal
        b = {"pads": [pad("U1.1", 0, 0, 2 * r, 2 * r, "A", shape="circle"),
                      pad("U1.2", g, g, 2 * r, 2 * r, "B", shape="circle")], "comps": [comp("U1")]}
        self.assertEqual(codes(b), [("WARN", "pitch")])
        self.assertAlmostEqual(verify._pad_pad_gap(b["pads"][0], b["pads"][1]), 0.25, places=6)

    def test_neck(self):
        b = mixed()
        fat = [st((-1, 5), (-4, 5), (-4, -5), (-1.27, -5), w=0.8), GND, GND_U1]
        self.assertIn(("WARN", "neck"), codes(b, fat))

    def test_iron(self):
        b = {"pads": [pad("J1.1", 0, 0, 1.6, 1.6, "A", smd=False, shape="circle"),
                      pad("R1.1", 2.0, 0, 0.8, 1.0, "B")],
             "comps": [comp("J1", kind="tht", face="bare"), comp("R1")]}
        self.assertIn(("WARN", "iron"), codes(b))
        b["pads"][1]["x"] = 4.0                      # 2.8 mm off: room for the iron
        self.assertNotIn(("WARN", "iron"), codes(b))

    def test_pull(self):
        b = {"pads": [], "comps": [comp("J2", "simple_chip"), comp("CN1", "simple_connector"),
                                   comp("X1", "simple_crystal"), comp("JP1", "simple_resistor"),
                                   comp("J3", kind="tht", face="bare"),
                                   comp("H1", "simple_pin_header", kind="mixed")]}
        out = [x["comp"] for x in verify.check_smd(b, []) if x["code"] == "pull"]
        self.assertEqual(sorted(out), ["CN1", "H1", "J2"])

    def test_keepout(self):
        b = mixed()
        through = st((4, 0), (7, 0), (8, 2), (8, 5))
        self.assertIn(("FAIL", "keepout"), codes(b, [through]))

    def test_keepout_counts_the_trace_width(self):
        # centre line 0.3 mm under the keep-out's lower edge (y 1.25), copper 0.4 wide:
        # its edge is 0.1 mm inside
        b = mixed()
        self.assertIn(("FAIL", "keepout"), codes(b, [st((6, 0.95), (10, 0.95), w=0.8)]))
        self.assertNotIn(("FAIL", "keepout"), codes(b, [st((6, 0.95), (10, 0.95), w=0.4)]))

    def test_keepout_drawn_polygon(self):
        b = mixed(board={"keepouts": [{"poly": [[-14, -9], [-10, -9], [-10, -6], [-14, -6]]}]})
        self.assertIn(("FAIL", "keepout"), codes(b, [st((-12, -8), (-12, -2))]))


class CheckBoard(unittest.TestCase):
    SQ = [(-10, -10), (10, -10), (10, 10), (-10, 10)]
    P = [pad("R1.1", 0, 0, 1, 1, "A")]

    def test_clean(self):
        b = {"outline": self.SQ, "pads": self.P, "holes": [{"x": 6, "y": 6, "d": 3}]}
        self.assertEqual(verify.check_board(b, [st((0, 0), (5, 0))]), [])

    def test_self_crossing(self):
        bow = [(-10, -10), (10, 10), (10, -10), (-10, 10)]
        out = verify.check_board({"outline": bow, "pads": []}, [])
        self.assertTrue(any("crosses itself" in p for p in out), out)

    def test_pad_outside_and_near_edge(self):
        out = verify.check_board({"outline": self.SQ, "pads": [pad("A.1", 12, 0, 1, 1, "A"),
                                                               pad("B.1", 9.3, 0, 1, 1, "B")]}, [])
        self.assertTrue(any("A.1 is outside" in p for p in out), out)
        self.assertTrue(any("B.1 sits" in p for p in out), out)

    def test_trace_leaves(self):
        out = verify.check_board({"outline": self.SQ, "pads": [pad("A.1", 0, 0, 1, 1, "A")]}, [st((0, 0), (12, 0))])
        self.assertTrue(any("leaves the board" in p for p in out), out)

    def test_hole_web_and_clearance(self):
        out = verify.check_board({"outline": self.SQ, "pads": self.P,
                                  "holes": [{"x": 8.8, "y": 0, "d": 2}, {"x": 1.6, "y": 0, "d": 2}]}, [])
        self.assertTrue(any("web" in p for p in out), out)
        self.assertTrue(any("from pad R1.1" in p for p in out), out)

    def test_too_few_points(self):
        self.assertEqual(verify.check_board({"outline": [(0, 0), (1, 1)]}, []),
                         ["board outline has fewer than 3 points"])
        self.assertEqual(verify.check_board({}, []), [])


class FullCheckAndArt(unittest.TestCase):
    """2026-11-05 (Edson): the one check (full_check), islands named, and the art exemption."""

    def test_two_islands_named(self):
        # GND drawn round the right but NOT into U1.pin1: GND is two islands, and the check says which pads
        r = verify.full_check(mixed(), [NET1, GND])
        gnd = next(n for n in r["nets"] if n["net"] == "GND")
        self.assertFalse(gnd["complete"])
        self.assertEqual(len(gnd["islands"]), 2, gnd)
        self.assertTrue(all(isl["pads"] for isl in gnd["islands"]))
        self.assertTrue(gnd["started"])
        self.assertEqual(r["counts"]["open"], 1)
        self.assertFalse(r["ok"])

    def test_clean_drawing_is_ok(self):
        r = verify.full_check(mixed(), CLEAN)
        self.assertTrue(r["ok"], r)
        self.assertEqual([n["complete"] for n in r["nets"]], [True] * len(r["nets"]))

    def test_not_started_net_is_quiet(self):
        r = verify.full_check(mixed(), [])
        self.assertTrue(all(not n["started"] for n in r["nets"]))

    SQ = [(0, 0), (20, 0), (20, 10), (0, 10)]
    P = [{"x": 10, "y": 5, "d": 1.6, "name": "A.1", "net": "N"}, {"x": 15, "y": 5, "d": 1.6, "name": "A.2", "net": "N"}]

    def test_art_near_the_edge_passes(self):
        dab = st((10, 0.2), (10.5, 0.2), w=0.5)          # touches no pad, 0.2 mm from the edge
        stats = {}
        out = verify.check_board({"outline": self.SQ, "pads": self.P}, [dab], stats=stats)
        self.assertEqual(out, [])
        self.assertEqual(stats["exempt"], 1)

    def test_connected_stroke_near_the_edge_fails(self):
        run = st((10, 5), (10, 0.3), (14, 0.3), (15, 5), w=0.5)      # starts on pad A.1, runs 0.05 from the edge
        stats = {}
        out = verify.check_board({"outline": self.SQ, "pads": self.P}, [run], stats=stats)
        self.assertTrue(any("from the board edge" in p for p in out), out)
        self.assertEqual(stats["exempt"], 0)

    def test_chain_to_a_pad_counts_as_connected(self):
        a = st((10, 5), (10, 3), w=0.5)
        b = st((10, 3), (10, 0.3), w=0.5)                              # touches only a, a touches the pad
        out = verify.check_board({"outline": self.SQ, "pads": self.P}, [a, b])
        self.assertTrue(any("from the board edge" in p for p in out), out)

    def test_art_leaving_the_board_is_clipped_not_reported(self):
        # Edson 2026-11-05: the board is the only place to draw; art past the outline is cut off by the page and the export
        out = verify.check_board({"outline": self.SQ, "pads": self.P}, [st((10, 9), (10, 12), w=0.5)])
        self.assertFalse(any("leaves the board" in p for p in out), out)

    def test_art_near_a_hole_passes_but_a_trace_does_not(self):
        hole = {"x": 5, "y": 5, "d": 2}
        art = st((6.1, 5), (6.3, 5), w=0.3)                            # 0.1 mm from the hole rim, no pad
        self.assertEqual(verify.check_board({"outline": self.SQ, "pads": self.P, "holes": [hole]}, [art]), [])
        run = st((10, 5), (6.1, 5), w=0.3)                             # same spot, but joined to pad A.1
        out = verify.check_board({"outline": self.SQ, "pads": self.P, "holes": [hole]}, [run])
        self.assertTrue(any("drawn trace" in p for p in out), out)

    def test_detail_has_places(self):
        run = st((10, 5), (10, 0.3), w=0.5)
        out = verify.check_board({"outline": self.SQ, "pads": self.P}, [run], detail=True)
        self.assertTrue(out and {"kind", "msg", "x", "y"} <= set(out[0]), out)

    def test_art_that_touches_two_nets_is_still_a_short(self):
        r = verify.full_check(mixed(), CLEAN + [st((-1, 5), (1, 5))])
        self.assertTrue(r["shorts"], r)


if __name__ == "__main__":
    unittest.main()
