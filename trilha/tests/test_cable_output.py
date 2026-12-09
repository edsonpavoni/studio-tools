"""Cable outputs (library/cable-output): the size follows the pin count, and the tscircuit part mirrors the rule."""
import json, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "library", "cable-output"))
import cable_output as co  # noqa: E402

TSX = os.path.join(ROOT, "..", "..", "artworks", "sunrise-sunset", "pcb", "gambiarra", "parts", "cableoutput.tsx")


class CableOutputRule(unittest.TestCase):
    def test_sizes_follow_n(self):
        w = [co.geometry(n)["body"][0] for n in range(1, 13)]
        self.assertEqual(w, sorted(w))
        self.assertAlmostEqual(co.geometry(3)["body"][0], 15.2)
        self.assertAlmostEqual(co.geometry(4)["body"][0], 18.4)
        self.assertEqual(co.geometry(4)["body"][1], 5.2)
        self.assertEqual(co.geometry(4, 2)["body"][1], 6.8)

    def test_rings_keep_one_mm(self):
        r = co.RULE
        for n in range(2, 13):
            for rows in (1, 2):
                p = co.geometry(n, rows)["pads"]
                for i in range(len(p)):
                    for j in range(i):
                        d = ((p[i][0] - p[j][0]) ** 2 + (p[i][1] - p[j][1]) ** 2) ** 0.5
                        self.assertGreaterEqual(d - r["ring"], 1.0 - 1e-9)

    def test_two_by_two_is_centred_row_major(self):
        g = co.geometry(4, 2)
        self.assertEqual(g["pads"][0], (-1.6, 1.6))
        self.assertEqual(g["pads"][3], (1.6, -1.6))

    def test_soft_rule_widths(self):   # cravado 2026-11-05: n1, n2 and every two-row cap are 6.8 wide, one-row n >= 3 is 5.2
        for n in (1, 2):
            self.assertEqual(co.geometry(n)["body"][1], 6.8, n)
        for n in range(3, 13):
            self.assertEqual(co.geometry(n)["body"][1], 5.2, n)
        for n in (4, 6, 8, 10, 12):
            self.assertEqual(co.geometry(n, 2)["body"][1], 6.8, n)
        self.assertEqual(co.geometry(1)["body"][0], 8.8)
        self.assertEqual(co.geometry(2)["body"][0], 12.0)

    def test_pegs_clear_the_last_pad(self):
        g = co.geometry(4)
        self.assertGreaterEqual(g["pegs"][1][0] - g["pads"][-1][0], co.RULE["peg_beyond_pad"] - 1e-9)

    @unittest.skipUnless(os.path.exists(TSX), "gambiarra project not on this machine")
    def test_tsx_mirrors_rule_json(self):
        text = open(TSX).read()
        m = re.search(r"const RULE = \{([^}]*)\}", text)
        self.assertTrue(m, "RULE constant not found in cableoutput.tsx")
        tsx = {k: float(v) for k, v in re.findall(r"(\w+):\s*([0-9.]+)", m.group(1))}
        r = co.RULE
        want = {"pitch": r["pitch"], "rowPitch": r["row_pitch"], "hole": r["hole"], "ring": r["ring"],
                "pegBeyondPad": r["peg_beyond_pad"], "pegHole": r["peg_hole"],
                "bodyBeyondPeg": r["body_beyond_peg"], "acrossMargin": r["across_margin"], "acrossMin": r["across_min"], "acrossSoft": r["across_soft"], "softMaxBody": r["soft_max_body"], "hang": r["hang"]}
        self.assertEqual(tsx, want)

    def test_cards_hold_the_box(self):
        c = co.card(3)
        self.assertEqual((c["box"]["w"]["v"], c["box"]["h"]["v"], c["box"]["z"]["v"]), (15.2, 5.2, 2.8))
        for n in (3, 4):
            d = json.load(open(os.path.join(ROOT, "library", "cable-output-n%d" % n, "card.json")))
            self.assertEqual(d["box"]["w"]["v"], co.geometry(n)["body"][0])

    def test_family_cards_exist(self):
        want = ["cable-output-n%d" % n for n in range(1, 13)] + ["cable-output-n%d-2rows" % n for n in range(2, 13, 2)]
        for cid in want:
            f = os.path.join(ROOT, "library", cid, "card.json")
            self.assertTrue(os.path.exists(f), cid)
            self.assertIn("box", json.load(open(f)))


if __name__ == "__main__":
    unittest.main()
