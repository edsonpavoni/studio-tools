"""boardjob.py: trilha's side of the raio board protocol (studio/raio/BOARD-PROTOCOL.md). Runs on a fixture COPY of
the gambiarra (circuit.json + the saved drawing of 2026-11-05), never on the live files."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest

from common import HERE, FIXTURES  # noqa: F401  (puts studio/trilha on sys.path)
import boardjob  # noqa: E402

FX = os.path.join(FIXTURES, "boardjob")
CJ = os.path.join(FX, "circuit.json")


def drawing():
    return json.load(open(os.path.join(FX, "board.handroute")))


class BoardJob(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = boardjob.build(CJ, drawing(), "fixture-board")

    def test_builds_clean_and_valid(self):
        r = self.res
        self.assertTrue(r["ok"], r["reasons"])
        self.assertEqual(boardjob.validate(r["job"]), [])

    def test_hole_counts(self):
        k = self.res["summary"]["by_kind"]
        self.assertEqual((k["plated"], k["peg"], k["mount"]), (43, 6, 4))
        self.assertEqual(self.res["summary"]["holes"], 53)

    def test_finished_sizes_untouched(self):
        # no kerf, no pullback: the diameters are the footprint's own
        ds = {h["d"] for h in self.res["job"]["holes"]}
        self.assertEqual(ds, {0.8, 0.9, 1.0, 1.3, 1.7, 3.2})

    def test_stamp_is_raios_and_stable(self):
        j = self.res["job"]
        core = {k: j.get(k) for k in ("outline", "holes", "copper_keep", "clear")}
        self.assertEqual(j["stamp"]["hash"], hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest())
        again = boardjob.build(CJ, drawing(), "fixture-board")["job"]
        self.assertEqual(again["stamp"]["hash"], j["stamp"]["hash"])
        self.assertIn("11/11 nets", j["stamp"]["verify"])

    def test_copper_regions_are_far_apart(self):
        from shapely.geometry import Polygon
        P = [Polygon(r) for r in self.res["job"]["copper_keep"]]
        close = [(i, j) for i in range(len(P)) for j in range(i) if P[i].distance(P[j]) < 0.271]
        self.assertEqual(close, [], "raio refuses regions closer than 0.271 mm")

    def test_recipe_warnings_are_not_hidden(self):
        w = self.res["warnings"]
        # recipe v2 (raio, 2026-11-05): floor Ø0.9 (no hole below it on the gambiarra), field proven to 66 mm; what is left
        # is the Ø3.2 mounts beyond the proven Ø1.8. The warnings come from raio's recipe file, whatever it says now.
        self.assertTrue(any("proven" in x["say"] for x in w), w)

    def test_check_button_recipe_rows_use_hole_not_pad_sizes(self):
        import netmap
        d = drawing()
        bd = netmap.extract(CJ, moves=d["moves"])
        w = boardjob.light_warnings(CJ, bd, [{"w": s["w"]} for s in d["strokes"]])
        self.assertTrue(any(x["level"] == "floor" for x in w))
        self.assertFalse(any("1.9" in x["say"] for x in w if x["level"] == "warn"))   # the pad ring is not the hole

    def test_refuses_an_open_net(self):
        d = drawing()
        d["strokes"] = d["strokes"][:40]
        r = boardjob.build(CJ, d, "open")
        self.assertFalse(r["ok"])
        self.assertIsNone(r["job"])
        self.assertTrue(any("open" in x or "not drawn" in x for x in r["reasons"]), r["reasons"])

    def test_read_only_on_the_drawing(self):
        with tempfile.TemporaryDirectory() as t:
            for n in ("circuit.json", "board.handroute"):
                shutil.copy(os.path.join(FX, n), t)
            before = hashlib.sha256(open(os.path.join(t, "board.handroute"), "rb").read()).hexdigest()
            out = os.path.join(t, "cut", "x.board.json")
            d = json.load(open(os.path.join(t, "board.handroute")))
            boardjob.write(boardjob.build(os.path.join(t, "circuit.json"), d, "x")["job"], out)
            self.assertTrue(os.path.exists(out))
            after = hashlib.sha256(open(os.path.join(t, "board.handroute"), "rb").read()).hexdigest()
            self.assertEqual(before, after)

    def test_raio_dry_run(self):
        raio = os.path.expanduser("~/.venvs/raio/bin/python")
        script = os.path.join(boardjob.RAIO_DIR, "raio.py")
        if not (os.path.exists(raio) and os.path.exists(script)):
            self.skipTest("raio not installed here")
        with tempfile.TemporaryDirectory() as t:       # a scratch COPY, never raio's inbox
            p = os.path.join(t, "fixture-board.board.json")
            boardjob.write(self.res["job"], p)
            subprocess.run([raio, script, "board", p, "--no-load"], capture_output=True, text=True, timeout=120)
            rp = os.path.join(t, "fixture-board.board.reply.json")
            cand = [f for f in os.listdir(t) if f.endswith(".reply.json")]
            self.assertTrue(cand, "raio wrote no reply: %s" % os.listdir(t))
            r = json.load(open(os.path.join(t, cand[0])))
            self.assertIn(r["status"], ("accepted", "refused", "waiting"))
            self.assertEqual(r["stamp"], self.res["job"]["stamp"]["hash"])
            # no stamp / geometry complaint: what raio says may only be recipe floors (holes below Ø1.0, trace rule)
            bad = [x for x in r.get("reasons", []) if "stamp" in x or "outside the outline" in x or "regions" in x]
            self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()


class IsolationRule(unittest.TestCase):
    """the laser reliably separates 0.271 mm or more (Edson, 2026-11-05): nothing closer goes to raio"""

    def test_close_regions_found_and_far_ones_not(self):
        from shapely.geometry import box
        import boardjob
        a, b, c = box(0, 0, 1, 1), box(1.2, 0, 2, 1), box(1.3, 0, 2, 1)
        near = boardjob.close_regions([a, b])
        self.assertEqual([(i, j) for i, j, *_ in near], [(1, 2)])        # 0.2 mm apart
        self.assertEqual(boardjob.close_regions([a, c]), [])             # 0.3 mm apart
        self.assertEqual(boardjob.ISOLATION, 0.271)

    def test_art_yields_to_the_circuit(self):
        import boardjob
        pads = [{"name": "A.1", "x": 0, "y": 0, "d": 1.0, "net": "N"}]
        cj = [{"type": "pcb_board", "width": 20, "height": 20, "center": {"x": 0, "y": 0}}]
        net = {"pts": [(0, 0), (4, 0)], "w": 0.5}
        near_art = {"pts": [(0, 1.0), (4, 1.0)], "w": 0.5}      # 0.25 mm clear of the net stroke: it must yield
        geo = boardjob.geometry(cj, [net, near_art], pads=pads)
        self.assertEqual(boardjob.close_regions(geo["keep"]), [])
