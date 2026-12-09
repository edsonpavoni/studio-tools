"""envelope.py tests (from studio/trilha-envelope/tests, merged in trilha-stage2 2026-11-04). unittest classes
(pytest collects them too); they need shapely + numpy (~/.venvs/trilha has them) and skip without them.

    cd studio/trilha && ~/.venvs/trilha/bin/python -m unittest discover -s tests

Fixtures are copies, in tests/fixtures/envelope (gambiarra = artworks/sunrise-sunset/pcb/gambiarra at 2026-11-04 06:47:
circuit.json + the parts.glb built from it, board.handroute, the tsx files; fixtures/rot90 = trilha's
tests/fixtures/board3d-gambiarra circuit, which has a part at rot 90). Nothing outside this folder is read
except studio/trilha/library/*/card.json (read only)."""
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FX = os.path.join(HERE, "fixtures", "envelope")
sys.path.insert(0, ROOT)
try:
    import envelope as E  # noqa: E402
except ImportError:           # no shapely in this Python: the whole module skips
    raise unittest.SkipTest("envelope.py needs shapely + numpy (~/.venvs/trilha)")

F = os.path.join(FX, "gambiarra")
LIB = os.path.join(FX, "library")      # the cards as they were at 07:12 (live's library moves on: hubcaps, CAN card)
E.TRILHA_LIB = LIB
MORNING = os.path.join(F, "index.circuit.split-30of31.tsx")    # the 05:50 layout Edson saw overlap at 06:30


def board(env=True):
    return E.load_board(os.path.join(F, "circuit.json"), glb=os.path.join(F, "parts.glb"),
                        faces=os.path.join(F, "board.handroute"), tsx=os.path.join(F, "index.circuit.tsx"),
                        envelope=os.path.join(F, "envelope.json") if env else None)


B = board()


def pairs(probs, kind="overlap"):
    return {frozenset((p.a, p.b)) for p in probs if p.kind == kind}


def size(g):
    x0, y0, x1, y1 = g.bounds
    return x1 - x0, y1 - y0


class TestSilhouettes(unittest.TestCase):
    """the ladder gives the real bodies (a frame bug shows here first)"""

    def test_sources(self):
        src = {n: c.source for n, c in B.components.items()}
        for n in ("U1", "U_PD", "U_CAN", "D_5V_R", "SW_L", "SW_R"):
            self.assertEqual(src[n], "mesh", n)
        self.assertEqual(src["C_BULK"], "card-box")
        self.assertEqual(src["HL"], "silkscreen")

    def test_sizes_match_the_measures(self):
        w, h = size(B["U_PD"].local)
        self.assertAlmostEqual(w, 11.0, delta=0.15)       # calipers 11 x 28
        self.assertAlmostEqual(h, 28.0, delta=0.15)
        w, h = size(B["U_CAN"].local)                      # STEP slab 27.18 x 10.08
        self.assertAlmostEqual(w, 10.1, delta=0.2)
        self.assertAlmostEqual(h, 27.2, delta=0.2)
        w, h = size(B["U1"].local)                         # XIAO 17.78 x 22.48 (USB-C overhang)
        self.assertAlmostEqual(w, 17.8, delta=0.1)
        self.assertAlmostEqual(h, 22.5, delta=0.1)
        w, h = size(B["C_BULK"].local)                     # card box 8.1 x 14, lying
        self.assertAlmostEqual(w, 8.1, delta=1e-6)
        self.assertAlmostEqual(h, 14.0, delta=1e-6)
        w, h = size(B["D_5V_R"].local)                     # DO-41 with its bent leads: P10.16 + lead
        self.assertGreater(w, 10.5)
        self.assertLess(h, 3.0)

    def test_bodies_where_the_drawing_says(self):
        # the PD's body: the drawn outline (modules.tsx box(11, 28) at tsx (0, -3.2)), 10 mm off its pads
        x, y = B["U_PD"].where(*B["U_PD"].design, what="body")
        self.assertAlmostEqual(x, 0.0, delta=0.4)
        self.assertAlmostEqual(y, -3.2, delta=0.2)
        px, py = B["U_PD"].design[:2]
        self.assertGreater(math.hypot(x - px, y - py), 9.5)
        # the cap's body = its footprint origin since Nov 4 (modules.tsx), not its legs
        x, y = B["C_BULK"].where(*B["C_BULK"].design, what="body")
        ox, oy = B["C_BULK"].where(*B["C_BULK"].design, what="origin")
        self.assertAlmostEqual(x, ox, delta=1e-6)
        self.assertAlmostEqual(y, oy, delta=1e-6)
        self.assertAlmostEqual((x, y)[1], 0.0, delta=1e-6)

    def test_faces(self):
        self.assertEqual(B["SW_L"].face, "copper")           # board.handroute faces
        for n in ("U1", "U_PD", "U_CAN", "D_5V_R", "C_BULK", "HL", "HR"):
            self.assertEqual(B[n].face, "bare", n)
        self.assertEqual(B["HL"].z, (0.0, 2.8))              # envelope.json override

    def test_no_stale_glb(self):
        for c in B.components.values():
            self.assertFalse([n for n in c.notes if "STALE" in n], c.name)


class TestMorningMistakes(unittest.TestCase):
    """(a) the two real mistakes of 2026-11-04 (LOG 06:30: 'cap on the CAN module, diode on the PD')"""

    def morning(self=None):
        m = E.origins_from_tsx(E._read_text(MORNING))
        assert m["U1"] == (22.0, -8.0, 270.0) and m["U_CAN"] == (-27.0, -3.0, 0.0)
        assert m["D_5V_R"] == (9.0, -8.0, 0.0) and m["C_BULK"] == (-20.0, 6.0, 90.0)
        poses = {n: (x, y, r, "origin") for n, (x, y, r) in m.items() if n in B.components}
        poses["C_BULK"] = (-20.0, 6.0, 90.0, "body")         # (-20, 6) is the cap's BODY centre
        return poses

    def test_design_layout_is_clean(self):
        self.assertEqual(B.problems(), [])

    def test_diode_on_the_pd(self):
        probs = B.problems(self.morning())
        self.assertIn(frozenset(("D_5V_R", "U_PD")), pairs(probs))
        # the diode is horizontal (rot 0): 11 x 2.7 along x
        x, y, r, at = self.morning()["D_5V_R"]
        g = B["D_5V_R"].placed(x, y, r, at=at)
        w, h = size(g)
        self.assertGreater(w, h)
        # and it is its bent leads that reach the PD: the silkscreen body box(5, 2.4) alone would not
        from shapely.geometry import box
        pd = B["U_PD"].placed(*B["U_PD"].design)
        self.assertTrue(box(9 - 2.5, -8 - 1.2, 9 + 2.5, -8 + 1.2).disjoint(pd))

    def test_cap_on_the_can_module(self):
        probs = B.problems(self.morning())
        self.assertIn(frozenset(("C_BULK", "U_CAN")), pairs(probs))
        over = [p for p in probs if p.kind == "overlap" and {p.a, p.b} == {"C_BULK", "U_CAN"}][0]
        self.assertGreater(over.value, 20)

    def test_cap_centred_on_the_can_edge(self):
        can = B["U_CAN"]
        cx, cy, cr = can.pose(-27, -3, 0, "origin")
        g = can.placed(cx, cy, cr)
        x0, y0, x1, y1 = g.bounds
        for rot in (0, 90):
            probs = B.problems({"U_CAN": (-27, -3, 0, "origin"), "C_BULK": (x1, (y0 + y1) / 2, rot, "body")})
            self.assertIn(frozenset(("C_BULK", "U_CAN")), pairs(probs), rot)
        # moved clear by its half width + 0.5 it holds
        probs = B.problems({"U_CAN": (-27, -3, 0, "origin"), "C_BULK": (x1 + 4.05 + 0.6, (y0 + y1) / 2, 0, "body")},
                           only=["C_BULK"])
        self.assertNotIn(frozenset(("C_BULK", "U_CAN")), pairs(probs) | pairs(probs, "gap"))

    def test_morning_extras_are_real(self):
        """every flag of that layout has a name: the XIAO at 270 also sits on the diode's lead and 0.37 from
        the (38, -11) standoff (LOG 21:55: the XIAO must clear it)"""
        probs = B.problems(self.morning())
        got = {(p.kind, frozenset((p.a, p.b))) for p in probs}
        self.assertEqual(got, {("overlap", frozenset(("C_BULK", "U_CAN"))), ("overlap", frozenset(("D_5V_R", "U_PD"))),
                               ("overlap", frozenset(("D_5V_R", "U1"))), ("keepout", frozenset(("U1", "spacer-38--11")))})


class TestRotation(unittest.TestCase):
    """(b) a quarter turn swaps the extents; the turn is CCW like geom.mjs rot() and tscircuit"""

    def test_extents_swap(self):
        for n, c in B.components.items():
            w0, h0 = size(c.placed(0, 0, 0))
            w1, h1 = size(c.placed(0, 0, 90))
            self.assertAlmostEqual(w0, h1, delta=1e-6, msg=n)
            self.assertAlmostEqual(h0, w1, delta=1e-6, msg=n)
            w2, h2 = size(c.placed(0, 0, 180))
            self.assertAlmostEqual(w0, w2, delta=1e-6, msg=n)

    def test_ccw(self):
        # the PD body sits at local (0, -10.1): turned 90 CCW about the pivot it goes to +x
        x, y = B["U_PD"].where(0, 0, 90, what="body")
        self.assertGreater(x, 9.5)
        self.assertAlmostEqual(y, 0, delta=0.2)

    def test_local_frame_matches_tscircuit(self):
        # a real rot-90 part (trilha fixture D_5V_L at (-8.6, -3) rot 90): its pads come back to ±5.08 local
        b = E.load_board(os.path.join(FX, "rot90", "circuit.json"))
        c = b["D_5V_L"]
        self.assertEqual(c.design[2], 90)
        xs = sorted(round(p[0], 3) for p in c.pads)
        self.assertEqual(xs, [-5.08, 5.08])
        self.assertTrue(all(abs(p[1]) < 1e-6 for p in c.pads))
        w, h = size(c.local)                          # footprint box in the local frame: long along x
        self.assertGreater(w, h)


class TestOffsetBody(unittest.TestCase):
    """(c) the PD's body is 10 mm off its pads and stays there, moved or turned"""

    def test_moves_with_its_pads(self):
        pd = B["U_PD"]
        base = pd.placed(0, 0, 0)
        for rot in (0, 90, 180, 270, 30):
            g = pd.placed(12.5, -4.0, rot)
            # same shape, same area
            self.assertAlmostEqual(g.area, base.area, delta=1e-6)
            # the body centre is pivot + R(rot)(body offset)
            bx, by = pd.where(12.5, -4.0, rot, what="body")
            ox, oy = E.R(rot)(*pd.body)
            self.assertAlmostEqual(bx, 12.5 + ox, delta=1e-9)
            self.assertAlmostEqual(by, -4.0 + oy, delta=1e-9)
            # every pad keeps its distance to the body
            for (lx, ly), (dx, dy) in zip(pd.pads, pd.pads):
                wx, wy = E.R(rot)(lx, ly)
                from shapely.geometry import Point
                d_now = g.exterior.distance(Point(12.5 + wx, -4.0 + wy))
                d_0 = base.exterior.distance(Point(lx, ly))
                self.assertAlmostEqual(d_now, d_0, delta=1e-6)

    def test_at_body_puts_the_body_there(self):
        pd = B["U_PD"]
        for rot in (0, 90, 180, 270):
            g = pd.placed(*pd.pose(10, 5, rot, "body"))
            x0, y0, x1, y1 = g.bounds
            self.assertAlmostEqual((x0 + x1) / 2, 10, delta=1e-6)
            self.assertAlmostEqual((y0 + y1) / 2, 5, delta=1e-6)

    def test_at_origin_is_the_tsx_frame(self):
        # the design pose given as the tsx origin gives back the design silhouette exactly
        for n, (x, y, r) in E.origins_from_tsx(E._read_text(os.path.join(F, "index.circuit.tsx"))).items():
            if n not in B.components:
                continue
            c = B[n]
            px, py, pr = c.pose(x, y, r, "origin")
            self.assertAlmostEqual(px, c.design[0], delta=1e-6, msg=n)
            self.assertAlmostEqual(py, c.design[1], delta=1e-6, msg=n)


class TestClearance(unittest.TestCase):
    """(d) 0.5 mm between bodies by default; 0 = touching allowed; overlap never"""

    def two(self, d, gap):
        # cap to the right of the CAN module, `d` mm between the bodies, both on the bare face
        can = B["U_CAN"]
        g = can.placed(*can.pose(-27, -3, 0, "origin"))
        x1 = g.bounds[2]
        y = -3
        cap = B["C_BULK"]
        poses = {"U_CAN": (-27, -3, 0, "origin"), "C_BULK": (x1 + 4.05 + d, y, 0, "body")}
        return [p for p in B.problems(poses, gap=gap) if {p.a, p.b} == {"U_CAN", "C_BULK"}]

    def test_gap_05(self):
        p = self.two(0.3, 0.5)
        self.assertEqual([q.kind for q in p], ["gap"])
        self.assertAlmostEqual(p[0].dist_mm, 0.3, delta=0.02)
        self.assertEqual(self.two(0.6, 0.5), [])

    def test_gap_0_allows_touching(self):
        self.assertEqual(self.two(0.3, 0.0), [])
        self.assertEqual(self.two(0.0, 0.0), [])            # touching plastic is fine
        self.assertEqual([q.kind for q in self.two(0.0, 0.5)], ["gap"])

    def test_overlap_never(self):
        for gap in (0.0, 0.5):
            self.assertEqual([q.kind for q in self.two(-0.2, gap)], ["overlap"])

    def test_silhouette_clearance(self):
        c = B["C_BULK"]
        w0, h0 = size(E.silhouette(c, 0, 0, 0))
        w1, h1 = size(E.silhouette(c, 0, 0, 0, clearance=0.5))
        self.assertAlmostEqual(w1 - w0, 1.0, delta=1e-6)
        self.assertAlmostEqual(h1 - h0, 1.0, delta=1e-6)


class TestFacesAndKeepouts(unittest.TestCase):

    def test_other_face_never_clashes(self):
        # a standing switch over a hanging module: different faces, no problem
        sw = B["SW_L"]
        probs = B.problems({"SW_L": (*B["U_PD"].where(*B["U_PD"].design, what="body"), 0, "body")})
        self.assertNotIn(frozenset(("SW_L", "U_PD")), pairs(probs) | pairs(probs, "gap"))

    def test_dog_sweep_height(self):
        ko = [k for k in B.keepouts if k.id == "dog-sweep-right"][0]
        self.assertFalse(ko.applies(B["SW_R"]))                  # excepted
        from shapely.geometry import box
        tall = E.Component("T", box(-1, -1, 1, 1), "copper", (0, 9), (0, 0), 0, "test")
        low = E.Component("L", box(-1, -1, 1, 1), "copper", (0, 5), (0, 0), 0, "test")
        self.assertTrue(ko.applies(tall))
        self.assertFalse(ko.applies(low))
        lay = {n: (c,) + c.design for n, c in B.components.items()}
        lay["T"] = (tall, 47, 10, 0)          # inside the ring r 32.5..50 about (95, 0), off the switch-arm zone
        lay["L"] = (low, 47, -10, 0)
        probs = E.layout_problems(lay, B.outline, keepouts=B.keepouts)
        self.assertIn(("keepout", "T", "dog-sweep-right"), {p[:3] for p in probs})
        self.assertNotIn("L", {p.a for p in probs if p.kind == "keepout"})

    def test_owner_keepout_moves_with_its_owner(self):
        # the switch-arm zone follows SW_R: a copper part just outboard of it clashes wherever SW_R goes
        probe = E.Component("P", B["D_5V_R"].local, "copper", (0, 3), (0, 0), 0, "test")
        for sx in (51, 30):
            lay = {n: (c,) + c.design for n, c in B.components.items()}
            lay["SW_R"] = (B["SW_R"], sx, 0, 180)
            lay["P"] = (probe, sx + 0, 12, 90)
            probs = E.layout_problems(lay, B.outline, keepouts=B.keepouts, only=["P"])
            self.assertIn("switch-arm-SW_R", {p.b for p in probs}, sx)

    def test_spacers_and_hang_room(self):
        probs = B.problems({"U_CAN": (38, 0, 0, "origin")}, only=["U_CAN"])
        self.assertTrue({"spacer-38-11", "spacer-38--11"} <= {p.b for p in probs})
        lim = E.layout_problems({"U_PD": (B["U_PD"],) + B["U_PD"].design}, B.outline, face_limits={"bare": {"z_max": 9.0}})
        self.assertEqual([p.kind for p in lim], ["too_tall"])

    def test_fixed_is_not_trusted_once_moved(self):
        # fixed = the placer may not move it. Moved anyway (a search, a hand), it is checked in full
        poses = {"U_CAN": B["U_PD"].where(*B["U_PD"].design, what="body") + (0, "body")}
        self.assertIn(frozenset(("U_CAN", "U_PD")), pairs(B.problems(poses)))
        self.assertIn(frozenset(("U_CAN", "U_PD")), pairs(B.problems(poses, fixed=["U_CAN", "U_PD"])))

    def test_fixed_pair_at_design_is_dropped(self):
        # two fixed parts, both where the design put them: whatever lies between them was accepted as drawn
        shift = E.Component("X", B["U_PD"].local, "bare", B["U_PD"].z, B["U_PD"].design[:2], 0, "test")
        lay = {"U_PD": (B["U_PD"],) + B["U_PD"].design, "X": (shift,) + shift.design}
        self.assertEqual([p.kind for p in E.layout_problems(lay, B.outline)], ["overlap"])
        self.assertEqual(E.layout_problems(lay, B.outline, fixed=["U_PD", "X"]), [])

    def test_morning_with_placement_fixed_still_flags(self):
        fixed = E._read_json(os.path.join(F, "placement.json"))["fixed"]
        self.assertTrue({"U1", "U_CAN", "D_5V_R", "C_BULK"} <= set(fixed))
        probs = B.problems(TestMorningMistakes.morning(self), fixed=fixed)
        self.assertIn(frozenset(("D_5V_R", "U_PD")), pairs(probs))
        self.assertIn(frozenset(("C_BULK", "U_CAN")), pairs(probs))

    def test_outline_and_anchor(self):
        probs = B.problems({"C_BULK": (0, 16, 0, "body")}, only=["C_BULK"])
        self.assertIn("outside", {p.kind for p in probs})
        probs = B.problems({"U_PD": (0, 2, 0, "body")}, only=["U_PD"])
        self.assertIn(("anchor", "U_PD", "edge"), {p[:3] for p in probs})
        # the switches' 0.4 overhang over the notch is accepted (outside_ok_mm)
        self.assertNotIn("outside", {p.kind for p in B.problems()})
        self.assertEqual({p.a for p in board(env=False).problems() if p.kind == "outside"}, {"SW_L", "SW_R"})


class TestExport(unittest.TestCase):

    def test_roundtrip_and_cli(self):
        d = B.to_json()
        for cj in d["components"]:
            c = E.Component.from_json(cj)
            self.assertAlmostEqual(c.local.symmetric_difference(B[c.name].local).area, 0, delta=0.05)
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "envelopes.json")
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "envelope.py"), "build", os.path.join(F, "circuit.json"),
                                "--envelope", os.path.join(F, "envelope.json"), "--tsx", os.path.join(F, "index.circuit.tsx"),
                                "-o", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(E._read_json(out)["components"]), 9)
            lay = os.path.join(t, "lay.json")
            with open(lay, "w") as f:
                json.dump({"D_5V_R": [9, -8, 0, "origin"]}, f)
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "envelope.py"), "check", os.path.join(F, "circuit.json"),
                                "--envelope", os.path.join(F, "envelope.json"), "--tsx", os.path.join(F, "index.circuit.tsx"),
                                "--layout", lay, "--only", "D_5V_R"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("U_PD", {p["b"] for p in json.loads(r.stdout)["problems"]} | {p["a"] for p in json.loads(r.stdout)["problems"]})

    def test_fast_enough_for_a_gate(self):
        poses = {"D_5V_R": (9, -8, 0, "origin")}
        t = time.perf_counter()
        for _ in range(20):
            B.problems(poses)
        self.assertLess((time.perf_counter() - t) / 20, 0.05)


if __name__ == "__main__":
    unittest.main()


class OwnHolesInSilhouette(unittest.TestCase):
    """the one rule: a part's silhouette covers its own holes (cap pegs), at any move"""
    def test_with_own_holes_unites_discs(self):
        import envelope as ev
        from shapely.geometry import box
        local = box(-5, -2, 5, 2)
        u = ev.with_own_holes(local, [(8.0, 0.0, 0.85)], lambda x, y: (x, y), 0.0, 0.0)
        self.assertTrue(u.contains(__import__("shapely").geometry.Point(8.5, 0)))
        self.assertGreater(u.area, local.area)
        self.assertIs(ev.with_own_holes(local, [], lambda x, y: (x, y), 0, 0), local)

    def test_real_cap_outline_covers_its_pegs(self):
        import envelope as ev
        from shapely.geometry import Point
        cj = os.path.join(HERE, "..", "..", "..", "artworks", "sunrise-sunset", "pcb", "gambiarra", "dist", "index", "circuit.json")
        if not os.path.exists(cj):
            self.skipTest("gambiarra project not on this machine")
        data = json.load(open(cj))
        b = ev.load_board(cj)
        pcb = {e["pcb_component_id"]: e for e in data if e.get("type") == "pcb_component"}
        src = {e["source_component_id"]: e["name"] for e in data if e.get("type") == "source_component"}
        n = 0
        for h in (e for e in data if e.get("type") == "pcb_hole" and e.get("pcb_component_id")):
            comp = pcb[h["pcb_component_id"]]
            c = b.components[src[comp["source_component_id"]]]
            lx, ly = ev.R(-float(comp.get("rotation") or 0))(h["x"] - comp["center"]["x"], h["y"] - comp["center"]["y"])
            self.assertTrue(c.local.buffer(1e-6).contains(Point(lx, ly)), c.name + " peg outside its outline")
            n += 1
        self.assertGreaterEqual(n, 4, "the three caps' peg holes")
