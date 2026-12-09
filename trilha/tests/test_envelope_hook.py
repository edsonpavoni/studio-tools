"""The 3D envelope wired into the server and the placer (trilha-stage2, 2026-11-04; studio/trilha-envelope/place_hook.md).

Edson's rule: moves act on whole components (pins + 3D body); bodies never overlap and keep 0.5 mm. Here:
- a hand move that puts one body on another is flagged by server.envelope_check (the gate /envelope-check and
  /place use), and place.mjs never accepts such a move once the parts are clean;
- gambiarra's morning layout (index.circuit.split-30of31, 05:50) is flagged: cap on the CAN module, diode on
  the PD, the XIAO on the diode's lead and on the (38, -11) standoff;
- /place on the sandbox gambiarra with only the anchors fixed (SW_L, SW_R, U_PD) saves a layout with 0
  problems, judged by the default engine (fastroute), while the pad-only placer on the same seed does not.
Scratch copies only (tempfile), never a real board, never a port."""

import json
import os
import shutil
import tempfile
import unittest

import common

setUpModule = common.quiet
import netmap  # noqa: E402

try:
    import envelope as E  # noqa: E402
except ImportError:
    raise unittest.SkipTest("envelope.py needs shapely + numpy (~/.venvs/trilha)")

FX = os.path.join(common.TESTS, "fixtures", "envelope", "gambiarra")
FXLIB = os.path.join(common.TESTS, "fixtures", "envelope", "library")    # the cards frozen with the fixture
GAMB = os.path.join(common.HERE, "sandbox", "ss-gambiarra")


def fixture_board():
    """the envelope fixture (gambiarra at 06:47, clean design) as a scratch board; parts.glb pinned to its copy"""
    import server
    root = tempfile.mkdtemp(prefix="trilha-test-")
    d = os.path.join(root, "gambiarra", "dist", "index")
    os.makedirs(d)
    for f in ("circuit.json", "parts.glb", "envelope.json", "board.handroute"):
        shutil.copy(os.path.join(FX, f), d)
    glb = os.path.join(d, "parts.glb")
    server.parts_glb = lambda b, want_parts=False: (glb, "fixture")      # the fixture's glb, never rebuilt here
    return root, server.Board(os.path.join(d, "circuit.json"))


def kinds(probs):
    return {(p["kind"], frozenset((p["a"], p["b"]))) for p in probs}


class HandMoves(unittest.TestCase):
    def setUp(self):
        import server
        self.server = server
        self._pg, self._lib = server.parts_glb, E.TRILHA_LIB
        E.TRILHA_LIB = FXLIB
        self.root, self.b = fixture_board()

    def tearDown(self):
        self.server.parts_glb, E.TRILHA_LIB = self._pg, self._lib
        shutil.rmtree(self.root, ignore_errors=True)

    def test_design_is_clean(self):
        self.assertEqual(self.server.envelope_check(self.b, {}), [])

    def test_move_onto_another_body_is_rejected(self):
        s = self.server
        env = s.envelopes_json(self.b)
        by = {c["name"]: c for c in env["components"]}
        # C_BULK's body centre onto U_CAN's body centre: an overlap, the rule says no
        cb, cu = by["C_BULK"], by["U_CAN"]
        R = E.R
        wb = [cb["design"][i] + R(cb["design"][2])(*cb["body"])[i] for i in (0, 1)]
        wu = [cu["design"][i] + R(cu["design"][2])(*cu["body"])[i] for i in (0, 1)]
        mv = {"C_BULK": [round(wu[0] - wb[0], 2), round(wu[1] - wb[1], 2), 0]}
        pr = s.envelope_check(self.b, mv, only=["C_BULK"])
        self.assertIn(("overlap", frozenset(("C_BULK", "U_CAN"))), kinds(pr))
        # the same part 0.3 mm short of the 0.5 gap: a gap problem with its distance
        x0, y0, x1, y1 = E.Component.from_json(cu).placed(*cu["design"]).bounds
        bx0, by0, bx1, by1 = E.Component.from_json(cb).placed(*cb["design"]).bounds
        dx = (x1 + 0.2) - bx0                            # cap's left edge 0.2 mm right of the CAN's right edge
        dy = ((y0 + y1) - (by0 + by1)) / 2
        pr = s.envelope_check(self.b, {"C_BULK": [round(dx, 3), round(dy, 3), 0]}, only=["C_BULK"])
        g = [p for p in pr if p["kind"] == "gap" and {p["a"], p["b"]} == {"C_BULK", "U_CAN"}]
        self.assertTrue(g, pr)
        self.assertAlmostEqual(g[0]["dist_mm"], 0.2, delta=0.02)
        # 0.6 mm clear: nothing between those two
        pr = s.envelope_check(self.b, {"C_BULK": [round(dx + 0.4, 3), round(dy, 3), 0]}, only=["C_BULK"])
        self.assertNotIn(frozenset(("C_BULK", "U_CAN")), {frozenset((p["a"], p["b"])) for p in pr})

    def test_flip_face_changes_the_clash(self):
        """the page sends its unsaved faces: on the copper face the cap no longer meets the hanging CAN module"""
        s = self.server
        env = s.envelopes_json(self.b)
        by = {c["name"]: c for c in env["components"]}
        cb, cu = by["C_BULK"], by["U_CAN"]
        mv = {"C_BULK": [round(cu["design"][0] - cb["design"][0], 2), round(cu["design"][1] - cb["design"][1], 2), 0]}
        self.assertIn(("overlap", frozenset(("C_BULK", "U_CAN"))), kinds(s.envelope_check(self.b, mv, only=["C_BULK"])))
        faces = dict(json.load(open(self.b.out_path)).get("faces") or {}, C_BULK="copper")
        pr = s.envelope_check(self.b, mv, only=["C_BULK"], faces=faces)
        self.assertNotIn(("overlap", frozenset(("C_BULK", "U_CAN"))), kinds(pr))

    def test_morning_layout_is_flagged(self):
        """index.circuit.split-30of31.tsx (the 05:50 layout Edson saw overlap at 06:30), loaded as trilha moves"""
        s = self.server
        board = E.load_board(self.b.cj_path, glb=os.path.join(os.path.dirname(self.b.cj_path), "parts.glb"),
                             envelope=os.path.join(os.path.dirname(self.b.cj_path), "envelope.json"),
                             tsx=os.path.join(FX, "index.circuit.tsx"))
        m = E.origins_from_tsx(open(os.path.join(FX, "index.circuit.split-30of31.tsx")).read())
        moves = {}
        for n, (x, y, r) in m.items():
            if n not in board.components:
                continue
            at = "body" if n == "C_BULK" else "origin"           # (-20, 6) is the cap's BODY centre (test_envelope)
            px, py, pr_ = board[n].pose(x, y, r, at)
            dx, dy, dr = px - board[n].design[0], py - board[n].design[1], (pr_ - board[n].design[2]) % 360
            if abs(dx) > 1e-6 or abs(dy) > 1e-6 or dr:
                moves[n] = [round(dx, 4), round(dy, 4), dr]
        got = kinds(s.envelope_check(self.b, moves, fixed=[]))
        self.assertEqual(got, {("overlap", frozenset(("C_BULK", "U_CAN"))), ("overlap", frozenset(("D_5V_R", "U_PD"))),
                               ("overlap", frozenset(("D_5V_R", "U1"))), ("keepout", frozenset(("U1", "spacer-38--11")))})
        # placement.json's old "fixed" list does not hide it: those parts were moved (place_hook: fixed != trusted)
        got = kinds(s.envelope_check(self.b, moves, fixed=["U1", "U_PD", "U_CAN", "C_BULK", "SW_L", "SW_R", "D_5V_R"]))
        self.assertIn(("overlap", frozenset(("C_BULK", "U_CAN"))), got)

    def test_as_drawn_leftovers(self):
        """a one-part problem of a fixed part still at its design pose is the drawing's, not the placer's"""
        s = self.server
        pr = [{"kind": "outside", "a": "SW_L", "b": "outline", "value": 0.3},
              {"kind": "outside", "a": "C_BULK", "b": "outline", "value": 3},
              {"kind": "keepout", "a": "U_PD", "b": "switch-arm-SW_L", "value": 1}]
        mine, drawn = s.as_drawn({"keepouts": [{"id": "switch-arm-SW_L", "owner": "SW_L"}]}, pr,
                                 {"C_BULK": [1, 0, 0]}, ["SW_L", "SW_R", "U_PD"])
        self.assertEqual([p["a"] for p in mine], ["C_BULK"])
        self.assertEqual({p["a"] for p in drawn}, {"SW_L", "U_PD"})
        mine, drawn = s.as_drawn({"keepouts": [{"id": "switch-arm-SW_L", "owner": "SW_L"}]}, pr[2:],
                                 {"SW_L": [0, 1, 0]}, ["SW_L", "SW_R", "U_PD"])
        self.assertEqual(len(mine), 1, "the zone moved with its (moved) owner: the placer's problem")


@unittest.skipUnless(os.path.exists(GAMB), "the sandbox gambiarra is not here")
class PlaceKeepsBodies(unittest.TestCase):
    def test_place_anchors_only_zero_problems(self):
        import server
        import fastghost
        if not server.find_node():
            self.skipTest("no node")
        root = tempfile.mkdtemp(prefix="trilha-test-")
        old = os.environ.get("OFFLINE")
        os.environ["OFFLINE"] = "1"
        try:
            proj = os.path.join(root, "ss-gambiarra")
            shutil.copytree(GAMB, proj, ignore=shutil.ignore_patterns("handroute-history", "*.bak"))
            cj = os.path.join(proj, "dist", "index", "circuit.json")
            self.assertTrue(os.path.exists(os.path.join(proj, "dist", "index", "envelope.json")),
                            "sandbox/ss-gambiarra/dist/index/envelope.json (MERGE-ENVELOPE.md FILE LIST) is missing")
            b = server.Board(cj)
            start = server.envelope_check(b, {})
            self.assertTrue(start, "the sandbox's design is this morning's layout: an invalid start")
            engine = "fastroute" if os.access(fastghost.FASTROUTE, os.X_OK) else "krt"
            ok, note, res = server.place_endpoint(b, iters=20000, cands=2, placement="placement-anchors.json", engine=engine)
            self.assertTrue(ok, note)
            self.assertEqual(res["problems"], [])
            self.assertEqual(res["engine"], engine)
            self.assertTrue(res.get("ghost_reused"), note)
            mv = json.load(open(b.out_path))["moves"]
            self.assertFalse({"SW_L", "SW_R", "U_PD"} & set(mv), mv)
            self.assertEqual(server.envelope_check(b, mv), [])
            g = json.load(open(os.path.join(os.path.dirname(cj), "ghost.json")))
            self.assertEqual(g.get("engine", "krt"), engine)
            self.assertEqual(netmap.extract(cj, moves=mv)["ghost"]["state"], "fresh")
            self.assertEqual(res["jumpers"], len(g["jumpers"]))
            # the pad-only placer (no bd.env), same seed and iterations: its layout breaks the rule
            conf, _ = server._placement_conf(b, "placement-anchors.json")
            bd = netmap.extract(cj, board=b.drawing().get("board") or {})
            bd.update({"plane": None, "edge": [], "fixed": conf["fixed"], "swaps": []})
            r = server.node_job("place", {"board": bd, "iters": 20000, "restarts": 1, "seed": 1, "swaps": False}, 600)
            self.assertTrue(r["ok"], r.get("error"))
            self.assertTrue(server.envelope_check(b, r["result"]["moves"]), "the pad-only placer happened to hold the bodies")
        finally:
            if old is None:
                os.environ.pop("OFFLINE", None)
            else:
                os.environ["OFFLINE"] = old
            shutil.rmtree(root, ignore_errors=True)


class RejectedIsNotSaved(unittest.TestCase):
    """no candidate holds the bodies -> ok False, the drawing and the ghost untouched (place_hook: never save
    a rejected candidate's moves)"""

    def test_nothing_saved(self):
        import server
        if not server.find_node():
            self.skipTest("no node")
        pg, lib, chk = server.parts_glb, E.TRILHA_LIB, server.envelope_check
        E.TRILHA_LIB = FXLIB
        root, b = fixture_board()
        try:
            server.envelope_check = lambda *a, **k: [{"kind": "overlap", "a": "C_BULK", "b": "U_CAN", "value": 9.0, "dist_mm": 0.0, "note": ""}]
            before = open(b.out_path, "rb").read()
            gpath = os.path.join(os.path.dirname(b.cj_path), "ghost.json")
            g0 = open(gpath, "rb").read() if os.path.exists(gpath) else None
            ok, note, res = server.place_endpoint(b, iters=2000, cands=2, placement="placement.json", engine="krt")
            self.assertFalse(ok, note)
            self.assertIn("nothing saved", note)
            self.assertTrue(res["problems"])
            self.assertEqual(open(b.out_path, "rb").read(), before)
            self.assertEqual(open(gpath, "rb").read() if os.path.exists(gpath) else None, g0)
            self.assertTrue(all(c["jumpers"] == 999 for c in res["candidates"]), "a rejected candidate is never routed")
        finally:
            server.parts_glb, E.TRILHA_LIB, server.envelope_check = pg, lib, chk
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
