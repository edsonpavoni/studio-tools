"""netmap: apply_moves (translate, turn, keep-outs follow their owner) and extract
(kind and face per part, keep-outs, the ghost's freshness), on fixtures/mixed.circuit.json:
R1 two SMD pads, J1 two round holes, U1 one SMD pad + one pill hole (mixed) with a
keep-out over its top half."""

import copy
import math
import json
import os
import shutil
import unittest

import common
import netmap

setUpModule = common.quiet


def load():
    return json.load(open(common.MIXED))


def of(cj, t, key, val):
    return next(e for e in cj if e.get("type") == t and e.get(key) == val)


class ApplyMoves(unittest.TestCase):
    def test_translate(self):
        cj = load()
        n = netmap.apply_moves(cj, {"R1": [2, 3]})
        self.assertGreater(n, 0)
        self.assertEqual(of(cj, "pcb_component", "pcb_component_id", "pc_R1")["center"], {"x": 2, "y": 8})
        p = of(cj, "pcb_smtpad", "pcb_smtpad_id", "pad_R1_1")
        self.assertEqual((p["x"], p["y"], p["width"], p["height"]), (1, 8, 0.8, 1.0))
        port = of(cj, "pcb_port", "pcb_port_id", "pp_R1_1")
        self.assertEqual((port["x"], port["y"]), (1, 8))
        # J1 did not move
        self.assertEqual(of(cj, "pcb_plated_hole", "pcb_plated_hole_id", "ph_J1_1")["x"], -1.27)

    def _turn(self, rot):
        cj = load()
        netmap.apply_moves(cj, {"R1": [0, 0, rot]})
        p = of(cj, "pcb_smtpad", "pcb_smtpad_id", "pad_R1_1")      # design (-1, 5), 0.8 x 1.0
        c = of(cj, "pcb_component", "pcb_component_id", "pc_R1")
        return (round(p["x"], 6), round(p["y"], 6), p["width"], p["height"]), c

    def test_rotate_90_swaps_pad(self):
        pad, c = self._turn(90)            # counter-clockwise about the design centre (0, 5)
        self.assertEqual(pad, (0, 4, 1.0, 0.8))
        self.assertEqual((c["rotation"], c["width"], c["height"]), (90, 1, 3))

    def test_rotate_180_keeps_pad(self):
        pad, c = self._turn(180)
        self.assertEqual(pad, (1, 5, 0.8, 1.0))
        self.assertEqual((c["rotation"], c["width"], c["height"]), (180, 3, 1))

    def test_rotate_270_swaps_pad(self):
        pad, c = self._turn(270)
        self.assertEqual(pad, (0, 6, 1.0, 0.8))
        self.assertEqual(c["rotation"], 270)

    def test_rotate_negative_is_270(self):
        self.assertEqual(self._turn(-90)[0], (0, 6, 1.0, 0.8))

    def test_half_step_splits_like_the_page(self):
        # free angles (2026-11-05): 45 is no longer snapped; its quarter is 90 (floor(x/90 + .5), like the
        # page's Math.round, Python's round() would give 0) and its residual -45
        self.assertEqual(netmap.split_turn(45), (90, -45.0, 45.0))
        self.assertEqual(netmap.split_turn(-90), (270, 0.0, 270.0))
        self.assertEqual(netmap.split_turn(37), (0, 37.0, 37.0))
        pad, c = self._turn(45)
        self.assertAlmostEqual(pad[0], -math.sqrt(2) / 2, 5)         # (-1, 0) turned 45° CCW about (0, 5)
        self.assertAlmostEqual(pad[1], 5 - math.sqrt(2) / 2, 5)
        self.assertEqual(c["rotation"], 45)

    def test_pill_hole_turns_with_its_part(self):
        cj = load()
        netmap.apply_moves(cj, {"U1": [0, 0, 90]})
        h = of(cj, "pcb_plated_hole", "pcb_plated_hole_id", "ph_U1_2")   # design (9, 0) 1.2 x 2.0
        self.assertEqual((round(h["x"], 6), round(h["y"], 6)), (8, 1))
        self.assertEqual((h["outer_width"], h["outer_height"], h["hole_width"], h["hole_height"]),
                         (2.0, 1.2, 1.3, 0.6))

    def test_keepout_follows_owner(self):
        cj = load()
        netmap.apply_moves(cj, {"U1": [1, 0, 90]})
        k = of(cj, "pcb_keepout", "pcb_keepout_id", "ko_0")       # design (8, 2) 3 x 1.5
        self.assertEqual((round(k["center"]["x"], 6), round(k["center"]["y"], 6)), (7, 0))
        self.assertEqual((k["width"], k["height"], k["owner"]), (1.5, 3, "U1"))

    def test_keepout_stays_when_another_part_moves(self):
        cj = load()
        netmap.apply_moves(cj, {"R1": [5, -3]})       # R1 lands on U1's keep-out
        k = of(cj, "pcb_keepout", "pcb_keepout_id", "ko_0")
        self.assertEqual((k["center"], k["owner"]), ({"x": 8, "y": 2}, "U1"))

    def test_keepout_owner_is_not_stolen_by_an_overlapping_moved_part(self):
        cj = load()
        # R1's design footprint made to cover U1's keep-out too: the owner is the first
        # part in order whose footprint holds it (R1 here), moved or not, as extract() says
        c = of(cj, "pcb_component", "pcb_component_id", "pc_R1")
        c["width"], c["height"] = 40, 40
        cj2 = copy.deepcopy(cj)
        netmap.apply_moves(cj2, {"U1": [1, 1]})
        k = of(cj2, "pcb_keepout", "pcb_keepout_id", "ko_0")
        self.assertEqual((k["center"], k["owner"]), ({"x": 8, "y": 2}, "R1"))

    def test_unknown_component_refuses(self):
        with self.assertRaises(ValueError):
            netmap.apply_moves(load(), {"R9": [1, 1]})

    def test_moves_hash(self):
        self.assertEqual(netmap.moves_hash({}), netmap.moves_hash(None))
        self.assertEqual(netmap.moves_hash({"a": [1, 2], "b": [0, 0, 90]}),
                         netmap.moves_hash({"b": [0, 0, 90], "a": [1, 2]}))
        self.assertNotEqual(netmap.moves_hash({"a": [1, 2]}), netmap.moves_hash({"a": [1, 3]}))


class Extract(unittest.TestCase):
    def setUp(self):
        self.root, self.cj = common.board_dir(common.MIXED)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def comps(self, **kw):
        return {c["name"]: c for c in netmap.extract(self.cj, **kw)["comps"]}

    def test_kind_and_face(self):
        c = self.comps()
        self.assertEqual((c["R1"]["kind"], c["R1"]["face"]), ("smd", "copper"))
        self.assertEqual((c["J1"]["kind"], c["J1"]["face"]), ("tht", "bare"))
        self.assertEqual((c["U1"]["kind"], c["U1"]["face"]), ("mixed", "copper"))
        self.assertEqual((c["R1"]["value"], c["R1"]["pin1"]), ("10k", "pin1"))

    def test_faces_override(self):
        c = self.comps(faces={"J1": "copper", "R1": "bare"})
        self.assertEqual((c["J1"]["face"], c["R1"]["face"], c["U1"]["face"]),
                         ("copper", "bare", "copper"))

    def test_nets_and_pads(self):
        d = netmap.extract(self.cj)
        names = lambda net: sorted(d["pads"][i]["name"] for i in d["nets"][net])
        self.assertEqual(names("GND"), ["J1.pin2", "R1.pin2", "U1.pin1"])
        self.assertEqual(names("NET_1"), ["J1.pin1", "R1.pin1"])
        self.assertNotIn("NET_2", d["nets"])           # one pad: nothing to draw
        pill = next(p for p in d["pads"] if p["name"] == "U1.pin2")
        self.assertEqual((pill["pad_w"], pill["pad_h"], pill["smd"]), (1.2, 2.0, False))

    def test_keepouts_from_circuit_and_drawing(self):
        poly = [[-14, -9], [-10, -9], [-10, -6]]
        d = netmap.extract(self.cj, board={"keepouts": [{"poly": poly, "why": "logo"}]})
        ko = d["keepouts"]
        self.assertEqual(len(ko), 2)
        self.assertEqual((ko[0]["x"], ko[0]["y"], ko[0]["w"], ko[0]["h"], ko[0]["owner"], ko[0]["why"]),
                         (8, 2, 3, 1.5, "U1", "antenna"))
        self.assertEqual((ko[1]["poly"], ko[1]["why"]), (poly, "logo"))

    def test_keepout_moves_in_extract(self):
        ko = netmap.extract(self.cj, moves={"U1": [-2, 0]})["keepouts"][0]
        self.assertEqual((ko["x"], ko["y"], ko["owner"]), (6, 2, "U1"))

    def test_drawn_board_overrides_outline_and_holes(self):
        d = netmap.extract(self.cj, board={"outline": [[-5, -5], [5, -5], [5, 5]],
                                           "holes": [{"x": 1, "y": 1, "d": 3}]})
        self.assertEqual(d["outline"], [[-5.0, -5.0], [5.0, -5.0], [5.0, 5.0]])
        self.assertEqual(d["holes"], [{"x": 1.0, "y": 1.0, "d": 3.0}])

    def _ghost(self, mtime_shift):
        g = {"source_mtime": os.path.getmtime(self.cj) + mtime_shift, "moves_hash": netmap.moves_hash({}),
             "routed": 1, "pairs": 2, "width": 0.3,
             "traces": [{"source_trace_id": "st_1", "pts": [[-1, 5], [-1.27, -5]]},
                        {"source_trace_id": "sn_GND", "pts": [[1, 5], [1.27, -5]]}],
             "jumpers": [{"source_trace_id": "st_4", "from": "U1.pin1", "to": "R1.pin2",
                          "a": [7, 0], "b": [1, 5], "len": 8.6}]}
        json.dump(g, open(os.path.join(os.path.dirname(self.cj), "ghost.json"), "w"))
        return netmap.extract(self.cj)

    def test_ghost_fresh(self):
        d = self._ghost(0)
        self.assertEqual(d["ghost"]["state"], "fresh")
        self.assertEqual(sorted(t["net"] for t in d["auto"]), ["GND", "NET_1"])
        self.assertEqual(d["ghost"]["jumpers"][0]["net"], "GND")
        self.assertEqual(d["ghost"]["moves_hash"], netmap.moves_hash({}))

    def test_ghost_stale_by_mtime(self):
        d = self._ghost(5.0)
        self.assertEqual((d["ghost"]["state"], d["ghost"]["jumpers"], d["auto"]), ("stale", [], []))

    def test_ghost_broken(self):
        open(os.path.join(os.path.dirname(self.cj), "ghost.json"), "w").write("{not json")
        self.assertEqual(netmap.extract(self.cj)["ghost"]["state"], "broken")


if __name__ == "__main__":
    unittest.main()
