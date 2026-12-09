"""assembly.py: the polarity sheet reads the FINAL pads (moves applied), never the footprint (the 2026-11-05 capacitor)."""
import json, os, shutil, tempfile, unittest

from common import HERE, FIXTURES  # noqa: F401
import assembly  # noqa: E402
import netmap  # noqa: E402

FX = os.path.join(FIXTURES, "boardjob")


class Assembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="trilha-asm-")
        g = os.path.join(cls.dir, "dist", "index")
        os.makedirs(g)
        shutil.copy(os.path.join(FX, "circuit.json"), g)
        shutil.copy(os.path.join(FX, "board.handroute"), g)
        cls.doc = assembly.render(cls.dir)
        h = json.load(open(os.path.join(g, "board.handroute")))
        cls.bd = netmap.extract(os.path.join(g, "circuit.json"), moves=h.get("moves") or {})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def pad(self, n):
        return next(p for p in self.bd["pads"] if p["name"] == n)

    def test_plus_pads_are_on_the_supply_net_not_gnd(self):
        for comp, (pp, pm, *_r) in assembly.POLAR.items():
            if comp == "D_5V_R":
                continue
            self.assertNotEqual(self.pad("%s.%s" % (comp, pp))["net"], "GND", comp)
            self.assertEqual(self.pad("%s.%s" % (comp, pm))["net"], "GND", comp)

    def test_sheet_quotes_the_final_pad_coordinates(self):
        a, b = self.pad("C_BULK.POS"), self.pad("C_BULK.NEG")
        self.assertIn("(%.2f, %.2f)" % (a["x"], a["y"]), self.doc)
        self.assertIn("(%.2f, %.2f)" % (b["x"], b["y"]), self.doc)

    def test_every_polar_part_has_a_landmark_row(self):
        for comp in assembly.POLAR:
            self.assertIn("<b>%s</b>" % comp, self.doc)
        self.assertIn("hole", self.doc)


if __name__ == "__main__":
    unittest.main()
